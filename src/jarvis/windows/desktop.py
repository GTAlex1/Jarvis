from collections import deque
from dataclasses import replace
import ctypes as c
from ctypes import wintypes as w
from pathlib import PureWindowsPath
import os
import re
import subprocess
import sys
import unicodedata
from jarvis.commands.parser import HELP, parse, rectangle
from jarvis.core.dialogue import Clarification, SelectedCommand, TargetOption
from jarvis.applications.catalog import Application, Identity, labels, name_key, resolve
from jarvis.applications.lifecycle import LifecycleMonitor, product_owner
from jarvis.applications.launch import LaunchMonitor, launch_verified, matches_identity
from jarvis.windows.catalog import catalog, start_application, valid_route, web_identity
from jarvis.windows.instances import WindowsInstances
from jarvis.windows.visibility import WindowsVisibility
from jarvis.windows.actions import window_denied
from jarvis.windows.monitors import DisplayMetadata
from jarvis.core.monitors import Display, covers_work_area, reference_screen, select_display
from jarvis.security.permissions import ALLOW, BLOCK, classify
from jarvis.voice.context import ContextOrder, ContextTitle, TARGET_ACTIONS
from jarvis.security.authorization import ExitAction, LocalApproval, PowerAction, RejectedAction


def normalize(value):
    return "".join(
        ch for ch in unicodedata.normalize("NFD", value.lower())
        if not unicodedata.combining(ch)
    ).strip().rstrip(".!?")


APP_NAMES = {
    "code": ("Visual Studio Code", "VSCode", "VS Code", "Visual"),
    "chrome": ("Google Chrome", "Chrome"),
    "msedge": ("Microsoft Edge", "Edge"),
    "firefox": ("Firefox", "Mozilla Firefox"),
    "explorer": ("Explorador de archivos", "Explorador", "File Explorer"),
    "notepad": ("Bloc de notas", "Notepad"),
    "calc": ("Calculadora", "Calculator"),
    "calculatorapp": ("Calculadora", "Calculator"),
    "winword": ("Microsoft Word", "Word"),
    "excel": ("Microsoft Excel", "Excel"),
    "powerpnt": ("Microsoft PowerPoint", "PowerPoint"),
}


def parse_move(command):
    parsed = parse(command)
    if parsed and parsed[0] == "place":
        _, title, position, screen = parsed
        legacy = {"left": "izquierda", "right": "derecha", "full": "completa"}
        return title, legacy.get(position, position), screen


def app_label(executable):
    return APP_NAMES.get(normalize(executable), (executable,))[0]


def matching_windows(windows, query, exact_only=False):
    exact = [
        window for window in windows
        if query == normalize(window[1])
        or query in {
            normalize(name)
            for name in (window[2], *APP_NAMES.get(normalize(window[2]), ()))
            if name
        }
    ]
    if exact or exact_only:
        return exact
    return [window for window in windows if query in normalize(window[1])]


SYSTEM_LOCATIONS = {
    "configuracion": "ms-settings:", "ajustes": "ms-settings:",
    "configuracion de pantalla": "ms-settings:display",
    "configuracion de sonido": "ms-settings:sound",
    "wifi": "ms-settings:network-wifi", "bluetooth": "ms-settings:bluetooth",
    "windows update": "ms-settings:windowsupdate",
    "descargas": "shell:Downloads", "documentos": "shell:Personal",
    "imagenes": "shell:My Pictures", "papelera": "shell:RecycleBinFolder",
}
SYSTEM_EXECUTABLES = {
    "explorador": "explorer.exe", "explorador de archivos": "explorer.exe",
    "administrador de tareas": "System32/Taskmgr.exe",
    "bloc de notas": "System32/notepad.exe", "calculadora": "System32/calc.exe",
}
SOURCE_LABELS = {"steam": "Steam", "epic": "Epic Games", "riot": "Riot Client",
                 "hoyoplay": "HoYoPlay", "xbox": "Xbox", "ea": "EA App",
                 "ubisoft": "Ubisoft Connect", "battlenet": "Battle.net", "gog": "GOG Galaxy",
                 "start": "Windows", "shortcut": "Acceso directo", "registry": "Registro",
                 "portable": "Portable"}


LAUNCHER_NAMES = {"epicgameslauncher": "Epic Games", "riotclientservices": "Riot Client",
                  "riotclientux": "Riot Client", "hoyoplay": "HoYoPlay", "eadesktop": "EA App",
                  "ubisoftconnect": "Ubisoft Connect", "galaxyclient": "GOG Galaxy",
                  "minecraftlauncher": "Minecraft Launcher", "battle.net": "Battle.net"}
KNOWN_GAMES = {"rocketleague": "Rocket League", "genshinimpact": "Genshin Impact",
               "starrail": "Honkai: Star Rail", "valorant-win64-shipping": "VALORANT"}
TECHNICAL_SUFFIX = re.compile(
    r"\s*[([][^()\[\]]*(?:32-bit|64-bit|dx\d+|cooked|vulkan|shipping|build\s+\d|opengl)[^()\[\]]*[)\]]$", re.I)
LAUNCHER_TITLE = re.compile(r"^(?:(?:iniciador|lanzador|cliente) de (?:los )?)| (?:launcher|iniciador|lanzador)$", re.I)


def commercial_title(value):
    return LAUNCHER_TITLE.sub("", TECHNICAL_SUFFIX.sub("", value)).strip() or value


def canonical_windows_name(caption, executable, installed=()):
    stem = PureWindowsPath(executable).stem.casefold() if executable.lower().endswith(".exe") else executable.casefold()
    if stem in LAUNCHER_NAMES:
        return LAUNCHER_NAMES[stem]
    names = tuple(dict.fromkeys(commercial_title(app.name) for app in installed))
    if len(names) == 1:
        return names[0]
    if stem in KNOWN_GAMES:
        return KNOWN_GAMES[stem]
    return APP_NAMES.get(stem, (commercial_title(caption),))[0]


def app_names(application):
    known = tuple(alias for key, group in APP_NAMES.items()
                  if normalize(application.name) in {normalize(item) for item in (key, *group)}
                  for alias in (key, *group))
    return (*labels(application), commercial_title(application.name), *known,
            f"{application.name} {SOURCE_LABELS.get(application.source, application.source)}")


def app_option(application):
    return TargetOption(commercial_title(application.name), (application.name, application.route.kind,
                                           application.route.value, application.source))

def half(bounds, side):
    x, y, right, bottom = bounds
    middle = x + (right - x) // 2
    if side == "izquierda":
        return x, y, middle - x, bottom - y
    return middle, y, right - middle, bottom - y


class AmbiguousTarget(ValueError):
    def __init__(self, written, kind, options):
        super().__init__(written)
        self.clarification = Clarification(written, tuple(options), kind)


class MonitorInfo(c.Structure):
    _fields_ = [
        ("size", w.DWORD), ("monitor", w.RECT), ("work", w.RECT),
        ("flags", w.DWORD), ("device", w.WCHAR * 32)
    ]


class Desktop:
    def __init__(self):
        self.api = c.WinDLL("user32", use_last_error=True)
        self.kernel = c.WinDLL("kernel32", use_last_error=True)
        self.kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        self.kernel.OpenProcess.restype = w.HANDLE
        self.kernel.QueryFullProcessImageNameW.argtypes = [
            w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD),
        ]
        self.kernel.QueryFullProcessImageNameW.restype = w.BOOL
        self.kernel.CloseHandle.argtypes = [w.HANDLE]
        self.kernel.CloseHandle.restype = w.BOOL
        self.window_callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        self.monitor_callback = c.WINFUNCTYPE(
            w.BOOL, w.HMONITOR, w.HDC, c.POINTER(w.RECT), w.LPARAM
        )
        signatures = {
            "SetProcessDpiAwarenessContext": ([w.HANDLE], w.BOOL),
            "EnumDisplayMonitors": ([w.HDC, c.POINTER(w.RECT), self.monitor_callback, w.LPARAM], w.BOOL),
            "GetMonitorInfoW": ([w.HMONITOR, c.POINTER(MonitorInfo)], w.BOOL),
            "EnumWindows": ([self.window_callback, w.LPARAM], w.BOOL),
            "PostMessageW": ([w.HWND, w.UINT, w.WPARAM, w.LPARAM], w.BOOL),
            "SetForegroundWindow": ([w.HWND], w.BOOL),
            "GetForegroundWindow": ([], w.HWND),
            "IsWindow": ([w.HWND], w.BOOL),
            "LockWorkStation": ([], w.BOOL),
            "keybd_event": ([w.BYTE, w.BYTE, w.DWORD, c.c_size_t], None),
            "GetShellWindow": ([], w.HWND),
            "GetWindowThreadProcessId": ([w.HWND, c.POINTER(w.DWORD)], w.DWORD),
            "IsWindowVisible": ([w.HWND], w.BOOL),
            "GetWindowTextLengthW": ([w.HWND], c.c_int),
            "GetWindowTextW": ([w.HWND, w.LPWSTR, c.c_int], c.c_int),
            "IsZoomed": ([w.HWND], w.BOOL),
            "IsIconic": ([w.HWND], w.BOOL),
            "ShowWindow": ([w.HWND, c.c_int], w.BOOL),
            "SetWindowPos": ([w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT], w.BOOL),
            "GetWindowRect": ([w.HWND, c.POINTER(w.RECT)], w.BOOL),
            "GetDpiForWindow": ([w.HWND], w.UINT),
        }
        for name, (args, result) in signatures.items():
            function = getattr(self.api, name)
            function.argtypes = args
            function.restype = result
        self.api.SetProcessDpiAwarenessContext(c.c_void_p(-4))
        self.instances = WindowsInstances(self.api, self.kernel)
        self.visibility = WindowsVisibility(self.api)
        self.display_metadata = DisplayMetadata(self.api)
        self.index = catalog()
        self.window_owners = {}
        self.index.refresh()
        self.launch_results = deque(maxlen=12)
        self.on_launch = lambda _result: None
        self.launch_monitor = LaunchMonitor(self.running, start_application, self.launch_changed)
        from jarvis.core.preferences import lifecycle_settings
        self.lifecycle_settings = lifecycle_settings()
        self.lifecycle = LifecycleMonitor(self.running, self.close_launcher, self.lifecycle_changed,
                                          self.launch_monitor.has_pending)

    def lifecycle_changed(self, message):
        from jarvis.applications.launch import LaunchResult
        self.launch_changed(LaunchResult("cierre", message))

    def close_launcher(self, candidate):
        if candidate not in self.snapshot_windows()[1].values():
            return False
        return bool(self.api.PostMessageW(candidate.window, 0x0010, 0, 0))

    def context_names(self):
        return tuple(dict.fromkeys(name for app in self.index.entries for name in
                                   (commercial_title(app.name), *app.aliases)))[:3500]

    def launch_changed(self, result):
        self.launch_results.append(result.message)
        self.on_launch(result)

    def launch_status(self):
        return "\n".join(tuple(self.launch_results)[-4:]) or "Todavía no hay resultados de arranque."

    def verified_open(self, application):
        application = replace(application, name=commercial_title(application.name))
        monitor = getattr(self, "launch_monitor", None)
        return (monitor.submit(application) if monitor is not None
                else launch_verified(application, self.running, start_application).message)

    def close(self):
        self.lifecycle.close()
        self.launch_monitor.close()
        self.index.close()

    def displays(self, with_metadata=True):
        displays = {}
        handles = {}

        @self.monitor_callback
        def collect(handle, _dc, _rect, _data):
            info = MonitorInfo()
            info.size = c.sizeof(info)
            if self.api.GetMonitorInfoW(handle, c.byref(info)):
                number = re.search(r"DISPLAY(\d+)$", info.device, re.I)
                if number:
                    work = info.work
                    physical = info.monitor
                    number = int(number[1])
                    metadata = self.display_metadata.describe(handle, info.device) if with_metadata else ()
                    displays[number] = Display(number, (physical.left, physical.top, physical.right, physical.bottom),
                                               (work.left, work.top, work.right, work.bottom), bool(info.flags & 1), *metadata)
                    handles[handle] = number
            return True

        if not self.api.EnumDisplayMonitors(None, None, collect, 0):
            raise c.WinError(c.get_last_error())
        return displays, handles

    def screens(self):
        return {number: (display.work, display.primary)
                for number, display in self.displays(with_metadata=False)[0].items()}

    def list_screens(self):
        from jarvis.core.preferences import display_aliases
        aliases = display_aliases()
        return "\n".join(
            f"{number}: {item.bounds}" + (" (principal)" if item.primary else "")
            + (f" · {label}" if (label := item.description(aliases.get(item.identifier, ""))) else "")
            + (f" · {item.dpi * 100 // 96} %" if item.dpi else "")
            for number, item in sorted(self.displays()[0].items())
        ) or "No encontré pantallas."

    def snapshot_windows(self):
        windows = []
        owners = {}
        processes = {}
        shell_window = self.api.GetShellWindow()

        def read(pid):
            if pid not in processes:
                processes[pid] = self.instances.read(pid)
            return processes[pid]

        @self.window_callback
        def collect(handle, _data):
            if handle != shell_window and self.visibility.accepts(handle):
                title = c.create_unicode_buffer(self.api.GetWindowTextLengthW(handle) + 1)
                if self.api.GetWindowTextW(handle, title, len(title)):
                    owner = self.instances.window(handle, read)
                    owners[handle] = owner
                    windows.append((handle, title.value, PureWindowsPath(owner.executable).stem))
            return True

        if not self.api.EnumWindows(collect, 0):
            raise c.WinError(c.get_last_error())
        return windows, owners

    def windows(self):
        windows, self.window_owners = self.snapshot_windows()
        return windows

    def running(self):
        _, window_owners = self.snapshot_windows()
        owners = tuple(window_owners.values())
        visible = {owner.pid for owner in owners}
        return (*owners, *(item for item in self.instances.all() if item.pid not in visible))

    def applications(self):
        cached = self.index.snapshot(wait=True)
        available = tuple(app for app in cached if valid_route(app))
        if len(available) < len(cached):
            self.index.refresh(force=True)
        return available

    def refresh_applications(self):
        self.index.refresh(force=True)
        return "Estoy actualizando el catálogo de aplicaciones en segundo plano."

    def open_app(self, title, selection=None, voice=False):
        if selection is None and title in SYSTEM_LOCATIONS:
            os.startfile(SYSTEM_LOCATIONS[title])
            return f"Solicité abrir «{title}»."
        if selection is None and title in SYSTEM_EXECUTABLES:
            application = self.system_application(title)
            return self.verified_open(application)
        application = self.choose_application(title, selection)
        if application is None:
            if getattr(self, "index", None) is not None:
                windows = self.window_matches(title)
                if len(windows[0]) == 1 and not windows[1]:
                    return self.window_action("focus", title, self.window_option(windows[0][0]).target)
            raise ValueError(f"No encontré «{title}» en el catálogo. Consulta «aplicaciones» o «ventanas».")
        if not isinstance(application, Application):
            # Embedded users of Desktop.applications from the original API can supply Start tuples.
            os.startfile("shell:AppsFolder\\" + application[1])
            return f"Solicité a Windows que abriera «{application[0]}»."
        return self.verified_open(application)

    def system_application(self, title):
        path = str(PureWindowsPath(os.environ["SystemRoot"]) / SYSTEM_EXECUTABLES[title])
        evidence = [Identity("exe", path)]
        if title in {"calculadora", "calculator"}:
            evidence.append(Identity("aumid", "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"))
        if title == "bloc de notas":
            evidence.append(Identity("aumid", "Microsoft.WindowsNotepad_8wekyb3d8bbwe!App"))
        return Application(title, "windows", Identity("file", path), tuple(evidence))

    def choose_application(self, title, selection=None, voice=False):
        if selection is None and (title in SYSTEM_LOCATIONS or title in SYSTEM_EXECUTABLES):
            return None
        apps = self.applications()
        options = {
            app.key if isinstance(app, Application) else ("appsfolder", app[1].casefold()):
            (app, app_option(app)) if isinstance(app, Application) else (app, TargetOption(app[0], app))
            for app in apps
        }.values()
        if selection is not None:
            for app, option in options:
                if option.target == selection:
                    return app
            raise ValueError("La aplicación elegida ya no está disponible. Vuelve a pedir la orden.")
        lookup = lambda item: app_names(item[0]) if isinstance(item[0], Application) else (item[0][0],)
        matches, approximate = resolve(title, options, lookup)
        if len(matches) > 1 or approximate:
            duplicated = len({name_key(option.label) for _, option in matches}) < len(matches)
            choices = tuple(TargetOption(
                f"{option.label} ({SOURCE_LABELS.get(app.source, app.source)})"
                if duplicated and isinstance(app, Application) else option.label, option.target
            ) for app, option in matches)
            heading = "Encontré varias aplicaciones" if len(choices) > 1 else "Encontré una aplicación parecida"
            raise AmbiguousTarget(heading + ":\n" + "\n".join(
                f"{index}. {option.label}" for index, option in enumerate(choices, 1)), "aplicaciones", choices)
        return matches[0][0] if matches else None

    def minimize(self, title, selection=None, voice=False):
        matches, approximate = self.window_matches(title) if not voice and selection is None else ((), False)
        if approximate or len({normalize(window[2]) for window in matches}) != 1:
            matches = (self.select_window(title, selection, voice),)
        results = []
        for window in matches:
            handle = window[0]
            name = self.window_label(window)
            if not self.api.IsIconic(handle):
                self.api.ShowWindow(handle, 6)
            results.append(f"Minimicé «{name}»." if self.api.IsIconic(handle) else f"No pude minimizar «{name}».")
        return "\n".join(results)

    def window_apps(self, window, entries):
        owner = getattr(self, "window_owners", {}).get(window[0])
        if owner is None:
            return ()
        matches = tuple(app for app in entries if matches_identity(app, owner))
        return (tuple(app for app in matches if any(i.kind == "webapp" for i in app.evidence))
                if web_identity(owner.aumid) else matches)

    def window_label(self, window, installed=None):
        if installed is None:
            index = getattr(self, "index", None)
            installed = self.window_apps(window, index.snapshot() if index else ())
        return canonical_windows_name(window[1], window[2], installed)

    def window_option(self, window, distinguish=False):
        owner = getattr(self, "window_owners", {}).get(window[0])
        token = (owner.pid, owner.started) if owner else ()
        label = self.window_label(window)
        if distinguish and name_key(label) != name_key(window[1]):
            label = f"{label} · {window[1]}"
        return TargetOption(label, (*window, *token))

    def window_matches(self, title):
        windows = self.windows()
        index = getattr(self, "index", None)
        entries = index.snapshot() if index else ()

        def names(window):
            _, caption, exe = window
            installed = self.window_apps(window, entries)
            aliases = (alias for app in installed for alias in app_names(app))
            segments = tuple(re.split(r" (?:[-–—|·]) ", caption))
            label = self.window_label(window, installed)
            owner = getattr(self, "window_owners", {}).get(window[0])
            executable = () if owner and web_identity(owner.aumid) else (exe, *APP_NAMES.get(normalize(exe), ()))
            return (label, caption, *executable, *segments, *aliases)
        return resolve(title, windows, names)

    def select_window(self, title, selection=None, voice=False):
        if selection is not None:
            for window in self.windows():
                option = self.window_option(window)
                if option.target == selection:
                    return window
                if len(selection) == 5 and window[0] == selection[0] and option.target[2:] == selection[2:]:
                    return window
            raise ValueError("La ventana elegida ha cambiado o se ha cerrado. Vuelve a pedir la orden.")
        matches, approximate = self.window_matches(title)
        if not matches:
            raise ValueError(f"No encontré una ventana de «{title}». Puedes usar «abre {title}».")
        if len(matches) > 1 or approximate:
            labels = [self.window_label(window) for window in matches]
            options = [self.window_option(window, labels.count(label) > 1)
                       for window, label in zip(matches, labels)]
            names = "\n".join(f"{i}. {option.label}" for i, option in enumerate(options, 1))
            heading = "Hay varias ventanas" if len(matches) > 1 else "Encontré una ventana parecida"
            raise AmbiguousTarget(f"{heading}. Comprueba el destino:\n{names}",
                                  "ventanas", options)
        return matches[0]

    def window_action(self, action, title, selection=None, voice=False, launcher="", guard=None):
        handle, name, _ = (self.select_window(title, selection, voice) if selection or voice
                           else self.select_window(title))
        name = self.window_label((handle, name, _))
        if action == "close":
            if guard and not guard():
                return RejectedAction("Se canceló la acción de voz.", "cancelada")
            owner = getattr(self, "window_owners", {}).get(handle)
            catalog = self.index.entries if getattr(self, "lifecycle", None) else ()
            game = product_owner(owner, catalog) if owner and owner.started else None
            if not self.api.PostMessageW(handle, 0x0010, 0, 0):  # WM_CLOSE
                error = c.get_last_error()
                if error == 5:
                    pid = self.instances.owner(handle)
                    return RejectedAction(window_denied(name, self.instances.elevated(pid)), "acceso_denegado")
                raise c.WinError(error)
            if game:
                include = launcher != "keep" and self.lifecycle_settings.allows(game, launcher == "associated")
                authorized = lambda: self.lifecycle_settings.allows(game, launcher == "associated") and (
                    guard is None or guard()
                )
                if self.lifecycle.submit(game, owner, catalog, include, authorized):
                    return f"Solicité cerrar «{name}». Comprobaré el cierre en segundo plano."
            if launcher == "associated":
                return f"Solicité cerrar «{name}». No pude verificar un launcher asociado."
            if self.api.IsWindow(handle) == 0:
                return f"Cerré «{name}»."
            return f"Solicité cerrar «{name}». Revisa si la aplicación pide guardar cambios."
        if action == "restore":
            self.api.ShowWindow(handle, 1)  # SW_SHOWNORMAL, also for a previously maximized window
            if self.api.IsIconic(handle) or self.api.IsZoomed(handle):
                return f"«{name}» no pudo restaurarse."
            return f"Restauré «{name}»."
        if action == "focus":
            if self.api.IsIconic(handle):
                self.api.ShowWindow(handle, 9)
            self.api.SetForegroundWindow(handle)
            if self.api.GetForegroundWindow() == handle:
                return f"«{name}» está en primer plano."
            return f"Windows impidió poner «{name}» en primer plano. Selecciónala desde la barra de tareas."
        raise ValueError("Acción de ventana desconocida.")

    def move(self, title, side, screen, selection=None, voice=False):
        position = {"izquierda": "left", "derecha": "right", "completa": "full"}.get(side, side)
        handle, name, _ = (self.select_window(title, selection, voice) if selection or voice
                           else self.select_window(title))
        if hasattr(self, "display_metadata"):
            from jarvis.core.preferences import display_aliases
            named = isinstance(screen, tuple) and screen[0] == "alias"
            displays, handles = self.displays(with_metadata=named)
            current = handles.get(self.display_metadata.monitor_for_window(handle, 2))
            display = select_display(displays, screen, reference_screen(screen, current),
                                     display_aliases() if named else None)
            screens = {number: (item.work, item.primary) for number, item in displays.items()}
            screen = display.number if display else None
        else:
            screens = self.screens()
            if screen in (None, 0):
                screen = next((number for number, (_, primary) in screens.items() if primary), None)
        if screen not in screens:
            return "No encontré una pantalla que coincida con la posición solicitada. Escribe «pantallas» para ver la distribución."
        name = self.window_label((handle, name, _))
        was_maximized = self.api.IsZoomed(handle)
        if was_maximized or self.api.IsIconic(handle):
            self.api.ShowWindow(handle, 1)  # Restore to normal size before positioning
        old = w.RECT()
        if not self.api.GetWindowRect(handle, c.byref(old)):
            raise c.WinError(c.get_last_error())
        target = rectangle(screens[screen][0], position, (old.right-old.left, old.bottom-old.top))
        if not self.api.SetWindowPos(handle, None, *target, 0x0014):
            raise c.WinError(c.get_last_error())
        maximize = position == "full" or (position == "monitor" and was_maximized)
        if maximize:
            self.api.ShowWindow(handle, 3)
        actual = w.RECT()
        if not self.api.GetWindowRect(handle, c.byref(actual)):
            raise c.WinError(c.get_last_error())
        measured = (actual.left, actual.top, actual.right-actual.left, actual.bottom-actual.top)
        if maximize:
            bounds = (actual.left, actual.top, actual.right, actual.bottom)
            dpi = self.api.GetDpiForWindow(handle) if hasattr(self, "display_metadata") else 96
            if self.api.IsZoomed(handle) and covers_work_area(bounds, screens[screen][0], max(12, dpi // 8)):
                return f"Maximicé «{name}» en la pantalla {screen}."
            return f"No confirmé la maximización de «{name}» en la pantalla {screen}. Rectángulo observado {measured}."
        if measured != target:
            return f"Moví «{name}», pero su tamaño o posición quedó en {measured} frente al área solicitada {target}."
        return f"Coloqué «{name}» en la pantalla {screen}, en {measured}."

    def system_action(self, action):
        if action == "lock":
            if not self.api.LockWorkStation():
                raise c.WinError(c.get_last_error())
            return "Solicité bloquear la sesión de Windows."
        shortcuts = {
            "desktop": (0x5B, 0x44), "task_view": (0x5B, 0x09),
            "minimize_all": (0x5B, 0x4D), "restore_all": (0x5B, 0x10, 0x4D),
            "screenshot": (0x5B, 0x10, 0x53), "screenshot_full": (0x5B, 0x2C),
            "volume_up": (0xAF,), "volume_down": (0xAE,), "mute": (0xAD,),
            "play_pause": (0xB3,), "next_track": (0xB0,), "previous_track": (0xB1,),
        }
        keys = shortcuts[action]
        try:
            for key in keys:
                self.api.keybd_event(key, 0, 0, 0)
        finally:
            for key in reversed(keys):
                self.api.keybd_event(key, 0, 0x0002, 0)
        labels = {
            "desktop": "alternar el escritorio", "task_view": "abrir la vista de tareas",
            "minimize_all": "minimizar todas las ventanas", "restore_all": "restaurar las ventanas minimizadas en conjunto",
            "screenshot": "seleccionar un recorte de pantalla", "screenshot_full": "guardar una captura de pantalla",
            "volume_up": "subir un paso el volumen",
            "volume_down": "bajar un paso el volumen", "mute": "alternar el silencio",
            "play_pause": "alternar reproducción y pausa", "next_track": "pasar a la siguiente pista",
            "previous_track": "volver a la pista anterior",
        }
        return f"Envié a Windows la orden de {labels[action]}."


def execute(desktop, command, conversational=False, selection=None, policy=None, approved=False, guard=None):
    parsed = parse(command)
    if not parsed:
        return "No entendí la orden. Escribe «ayuda» para ver los comandos disponibles."
    action, *args = parsed
    if action == "compound":
        return "Oí más de una acción. Pídeme cada una por separado; no ejecuté ninguna de esta frase."
    if action == "cancel_order":
        return "De acuerdo. Cancelé la orden pendiente."
    if action == "prohibit":
        return f"De acuerdo, no {args[0]} «{args[1]}»." if args else "De acuerdo, no ejecutaré esa orden."
    if isinstance(command, ContextOrder) and action in TARGET_ACTIONS:
        if command.target_uncertain and action == "open" and args[0] in (*SYSTEM_LOCATIONS, *SYSTEM_EXECUTABLES):
            return RejectedAction("No oí con claridad el nombre. Di Jarvis y repite la orden completa.", "destino_incierto")
        args[0] = ContextTitle(args[0], command.hypotheses, target_uncertain=command.target_uncertain,
                               secondary=command.secondary)
    target = {"selection": selection} if selection is not None else {}
    if policy is not None:
        target["voice"] = True
    category = classify(parsed, normalize(selection[0]) if action == "open" and selection else "")
    try:
        # Resolve before authorizing so aliases cannot disguise administrative apps.
        if policy is not None and action == "open":
            if policy.method(category) == BLOCK:
                return RejectedAction("Esa acción está bloqueada en Seguridad y permisos.", "politica")
            app = desktop.choose_application(args[0], selection, voice=True)
            if app is not None:
                option = app_option(app) if isinstance(app, Application) else TargetOption(app[0], app)
                candidates = app_names(app) if isinstance(app, Application) else (option.label,)
                if any(classify(parsed, name_key(name)) == "administration" for name in candidates):
                    category = "administration"
                selection = option.target
                target["selection"] = selection
        if policy is not None and not approved:
            method = policy.method(category)
            if method == BLOCK:
                return RejectedAction("Esa acción está bloqueada en Seguridad y permisos.", "politica")
            if method != ALLOW:
                if action == "close":
                    window = desktop.select_window(args[0], selection, voice=True)
                    chosen = SelectedCommand(command, desktop.window_option(window))
                    return LocalApproval(chosen, f"Cerrar la ventana «{chosen.option.label}»", method, category)
                chosen = SelectedCommand(command, TargetOption(selection[0], selection)) if selection else command
                label = "Salir de JARVIS" if action == "exit" else command.capitalize()
                return LocalApproval(chosen, label, method, category)
        if category == "power":
            return PowerAction(args[0])
        if action == "help":
            return HELP
        if action == "screens":
            return desktop.list_screens()
        if action == "windows":
            return "\n".join(
                label if label == window[1] else f"{label} · {window[1]}"
                for window in desktop.windows() for label in (desktop.window_label(window),)
            ) or "No encontré ventanas."
        if action == "apps":
            return "\n".join(
                f"{commercial_title(app.name)} · {SOURCE_LABELS.get(app.source, app.source)}"
                + {"unavailable": " · sin ruta de arranque", "provider_client": " · requiere Jugar en el cliente"}.get(app.route.kind, "")
                if isinstance(app, Application) else app[0] for app in desktop.applications()
            ) or "No encontré aplicaciones indexadas."
        if action == "launcher_review":
            return "Para proteger partidas y descargas, necesito comprobar cada relación al cerrar su videojuego."
        if action == "launch_status":
            return desktop.launch_status()
        if action == "refresh_apps":
            return desktop.refresh_applications()
        if action == "open":
            if guard is not None and not guard():
                return RejectedAction("Se canceló la acción de voz.", "cancelada")
            return desktop.open_app(*args, **target)
        if action == "minimize":
            return desktop.minimize(*args, **target)
        if action == "place":
            return desktop.move(*args, **target)
        if action == "system":
            return desktop.system_action(*args)
        if action == "exit":
            if policy is not None:
                return ExitAction()
            return "Usa «Salir de JARVIS» en la bandeja o escribe «salir»."
        if action == "close":
            if len(args) == 2:
                target["launcher"] = args.pop()
            if guard is not None:
                target["guard"] = guard
        return desktop.window_action(action, *args, **target)
    except AmbiguousTarget as error:
        return error.clarification if conversational else str(error)
    except ValueError as error:
        return RejectedAction(str(error), "destino_o_entrada") if policy is not None else str(error)
    except OSError as error:
        if getattr(error, "winerror", None) == 1223:
            return RejectedAction("Se canceló el permiso de Windows. La aplicación no se abrió.", "uac_cancelado")
        if getattr(error, "winerror", None) in {5, 740}:
            return RejectedAction("Windows no concedió los permisos necesarios para esa acción.", "acceso_denegado")
        raise


def main():
    if sys.platform != "win32":
        print("JARVIS necesita Windows 10 o 11 para controlar el escritorio.")
        return 1
    from jarvis.core.assistant import Assistant
    from jarvis.windows.tray import single_instance

    with single_instance() as first:
        if not first:
            print("JARVIS ya está abierto. Puedes usar su panel o salir desde la bandeja.")
            return 1
        assistant = Assistant()
        try:
            return console(assistant)
        finally:
            assistant.close()


def console(assistant):
    print("JARVIS · La entrada por voz se gestiona desde la bandeja.\n" + HELP)
    while True:
        try:
            command = input("\nTú > ").strip()
            if not command:
                continue
            if parse(command) == ("exit",):
                return 0
            result = assistant.execute(command, conversational=True)
            if isinstance(result, Clarification):
                print(result.written)
                choice = input("Número de opción (vacío para cancelar) > ").strip()
                if not choice.isdecimal() or len(choice) > 5 or not 1 <= int(choice) <= len(result.options):
                    continue
                result = assistant.execute(SelectedCommand(command, result.options[int(choice) - 1]))
            print("Usa el panel de JARVIS para apagar o reiniciar." if isinstance(result, PowerAction) else result)
        except (EOFError, KeyboardInterrupt):
            return 0
        except (OSError, subprocess.TimeoutExpired) as error:
            print(f"No se pudo completar la orden: {error}")


if __name__ == "__main__":
    sys.exit(main())
