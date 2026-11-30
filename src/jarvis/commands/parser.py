"""Spanish command parsing and window geometry, independent of Win32."""
import re
import unicodedata

from jarvis.voice.wake_word import WAKE_WORD
from jarvis.commands.words import colloquial_verb
WAKE_PREFIX = re.compile(r"^(?:oye )?" + re.escape(WAKE_WORD.casefold()) + r"[, ]+")


def clean(value):
    value = "".join(ch for ch in unicodedata.normalize("NFD", value.lower())
                    if not unicodedata.combining(ch))
    value = " ".join(value.strip().rstrip(".!?").split())
    return WAKE_PREFIX.sub("", value)


# Keep corrections explicit so an application name is never guessed.
POSITIONS = {
    "izquierda": "left", "izquieda": "left", "derecha": "right",
    "arriba": "top", "superior": "top", "abajo": "bottom", "inferior": "bottom",
    "arriba izquierda": "top_left", "superior izquierda": "top_left",
    "izquierda arriba": "top_left", "arriba derecha": "top_right",
    "superior derecha": "top_right", "derecha arriba": "top_right",
    "abajo izquierda": "bottom_left", "inferior izquierda": "bottom_left",
    "izquierda abajo": "bottom_left", "abajo derecha": "bottom_right",
    "inferior derecha": "bottom_right", "derecha abajo": "bottom_right",
    "centro": "center", "centrado": "center",
    "full screen": "full", "left": "left", "right": "right", "top left": "top_left",
    "top right": "top_right", "bottom left": "bottom_left", "bottom right": "bottom_right",
    "pantalla completa": "full", "maximizado": "full", "maximizada": "full",
}
POSITION_PATTERN = "|".join(re.escape(name) for name in sorted(POSITIONS, key=len, reverse=True))
ORDINAL_SCREENS = {"primera": 1, "primer": 1, "segunda": 2, "segundo": 2,
                   "tercera": 3, "tercer": 3, "cuarta": 4, "cuarto": 4}
ORDINAL_SCREEN = re.compile(r" (primera|primer|segunda|segundo|tercera|tercer|cuarta|cuarto) (pantalla|monitor)$")
RELATIVE_SCREEN = re.compile(
    r" (?:(?:a|en) (?:la |el )?|al |del )?(?:pantalla|monitor) "
    r"(?:(?:fisicamente )?(?:situad[oa]|ubicad[oa]) |de )?"
    r"(?:(?:la|el) )?(arriba|abajo|izquierda|derecha|superior|inferior|encima|debajo)"
    r"(?: (del (?:monitor |la pantalla )?actual))?$"
)
NAMED_SCREEN = re.compile(r" (?:(?:a|en) (?:la |el )?|al |del )?(?:pantalla|monitor) (.+)$")
SCREEN = re.compile(r" (?:(?:a|en|de) (?:la |el )?|al |del )?(?:pantalla|monitor) (\d+|principal|actual)$")
ACTIONS = {
    "abre": "open", "abrir": "open", "inicia": "open",
    "cierra": "close", "cerrar": "close",
    "minimiza": "minimize", "minimizar": "minimize",
    "restaura": "restore", "restaurar": "restore",
    "enfoca": "focus", "enfocar": "focus", "activa": "focus",
    "open": "open", "launch": "open", "close": "close", "minimize": "minimize",
    "maximize": "maximize", "restore": "restore", "focus": "focus",
    "maximiza": "maximize", "maximizar": "maximize",
    "centra": "center", "centrar": "center",
}
SYSTEM_COMMANDS = {
    "show desktop": "desktop", "task view": "task_view", "minimize all windows": "minimize_all",
    "restore all windows": "restore_all", "lock the computer": "lock", "lock computer": "lock",
    "shut down the computer": "shutdown", "shut down computer": "shutdown",
    "restart the computer": "restart", "restart computer": "restart",
    "volume up": "volume_up", "volume down": "volume_down", "pause music": "play_pause",
    "play music": "play_pause", "next track": "next_track", "previous track": "previous_track",
    "take a screenshot": "screenshot", "capture the entire screen": "screenshot_full",
    "apaga el ordenador": "shutdown", "apaga el equipo": "shutdown", "apaga el pc": "shutdown",
    "apagar el ordenador": "shutdown", "apagar el equipo": "shutdown",
    "reinicia el ordenador": "restart", "reinicia el equipo": "restart", "reinicia el pc": "restart",
    "reiniciar el ordenador": "restart", "reiniciar el equipo": "restart",
    "muestra el escritorio": "desktop", "mostrar escritorio": "desktop",
    "escritorio": "desktop",
    "minimiza todo": "minimize_all", "minimiza todas las ventanas": "minimize_all",
    "restaura todas las ventanas": "restore_all",
    "vista de tareas": "task_view",
    "bloquea el equipo": "lock", "bloquear equipo": "lock", "bloquea el pc": "lock",
    "sube el volumen": "volume_up", "sube volumen": "volume_up",
    "baja el volumen": "volume_down", "baja volumen": "volume_down",
    "silencia": "mute", "silenciar": "mute", "silencia el sonido": "mute",
    "silencia o activa el sonido": "mute", "mute": "mute",
    "pausa musica": "play_pause", "pausa la musica": "play_pause",
    "reproduce musica": "play_pause", "reproducir o pausar": "play_pause",
    "siguiente cancion": "next_track", "anterior cancion": "previous_track",
    "captura de pantalla": "screenshot", "recorte de pantalla": "screenshot",
    "captura toda la pantalla": "screenshot_full", "haz una captura de toda la pantalla": "screenshot_full",
}
SPOKEN_NUMBERS = ("uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez")
SPOKEN_SCREEN = re.compile(r" (?:pantalla|monitor) (" + "|".join(SPOKEN_NUMBERS) + r")$")
LIST_COMMANDS = {
    "ventanas": "windows", "lista ventanas": "windows",
    "aplicaciones": "apps", "programas": "apps", "lista aplicaciones": "apps",
    "estado del arranque": "launch_status", "estado de lanzamiento": "launch_status",
    "actualiza aplicaciones": "refresh_apps", "actualizar catalogo": "refresh_apps",
    "pantallas": "screens", "monitores": "screens", "lista pantallas": "screens",
    "help": "help", "list windows": "windows", "list apps": "apps",
    "refresh apps": "refresh_apps", "launch status": "launch_status",
    "ayuda": "help", "ayudame": "help", "dime como puedes ayudarme": "help",
    "que puedes hacer": "help", "comandos": "help", "salir": "exit",
}


def target_name(value):
    return re.sub(r"^(?:(?:el|la|the) )?(?:(?:ventana|pestana)(?: de)? )?(?:el |la )?", "", value).strip()


ENGLISH_REQUEST = re.compile(r"^(?:(?:please|could you|can you|would you)[, ]+)+")
ENGLISH_VERB = re.compile(r"^(?:open|launch|close|minimize|maximize|restore|focus|move|put) ")
ENGLISH_NEGATION = re.compile(r"\b(?:never|do not|don['’]t|if|unless|suppose|imagine)\b")


PROHIBITION = re.compile(
    r"^(?:no|nunca) (?:me )?(cierres?|cerrar|quites?|quitar|abras?|abrir|inicies?|"
    r"reinicies?|reiniciar|apagues?|apagar|muevas?|mover|minimices?|maximices?|"
    r"restaures?|enfoques?|bloquees?|captures?) (?:me )?(.+)$"
)
POWER_PROHIBITIONS = {"reiniciaré", "apagaré"}
CANCEL_ORDERS = {"cancela", "no hagas eso", "no lo hagas", "dejalo", "cancela la orden anterior",
                 "cancela la ultima orden", "cancela la accion pendiente"}
NEGATIVE_VERBS = {
    "cierr": "cerraré", "cerr": "cerraré", "quit": "cerraré", "abr": "abriré",
    "inici": "iniciaré", "reinici": "reiniciaré", "apag": "apagaré", "muev": "moveré",
    "mov": "moveré", "minimic": "minimizaré", "maximic": "maximizaré",
    "restaur": "restauraré", "enfoqu": "enfocaré", "bloque": "bloquearé", "captur": "capturaré",
}


def prohibition(text):
    if text in CANCEL_ORDERS:
        return "cancel_order",
    match = PROHIBITION.fullmatch(text)
    if match:
        verb, argument = match.groups()
        # An isolated clitic before a named target can be a Vosk segmentation
        # error. It is used only for the no-effect prohibition response.
        argument = re.sub(r"^(?:se|me|le) (?=\S)", "", argument)
        if (clauses := compound_clauses(text)) and (first := PROHIBITION.fullmatch(clauses[0])):
            argument = re.sub(r"^(?:se|me|le) (?=\S)", "", first[2])
        stem = re.sub(r"(?:ar|ir|es?|as?)$", "", verb)
        verb = NEGATIVE_VERBS.get(stem, verb)
        return "prohibit", verb, target_name(argument)
    # A prefixed negation with unsupported grammar remains a no-op.
    if text.startswith(("no ", "nunca ", "jamas ")):
        return "prohibit",
    return None



CLAUSE_SEPARATOR = re.compile(
    r"(?:(?:,|;)\s*(?:(?:y|and|pero)\s+)?|\s+(?:y|and|pero|o)\s+)(?:(?:luego|despues|then)\s+)?"
)


def explicit_clause(text):
    text = re.sub(r"^(?:(?:no|nunca|me) )+", "", text.strip())
    if text in SYSTEM_COMMANDS:
        return True
    verb = colloquial_verb(text.partition(" ")[0])
    return verb in ACTIONS or verb in {"mueve", "pon", "reinicia", "apaga", "bloquea",
                                      "move", "put", "restart", "lock", "cancela"}


def compound_clauses(text):
    if text in SYSTEM_COMMANDS or not explicit_clause(text):
        return ()
    cuts = [match for match in CLAUSE_SEPARATOR.finditer(text) if explicit_clause(text[match.end():])]
    if not cuts:
        return ()
    starts, ends = [0, *(m.end() for m in cuts)], [*(m.start() for m in cuts), len(text)]
    return tuple(text[a:b].strip() for a, b in zip(starts, ends))


def compound_order(text):
    return bool(compound_clauses(text))


def parse(command):
    from jarvis.commands.language import normalize_order
    value = normalize_order(command)
    if not value:
        return None
    if negation := prohibition(value):
        return negation
    english = ENGLISH_REQUEST.sub("", value)
    if ENGLISH_VERB.match(english):
        if ENGLISH_NEGATION.search(english):
            return None
        value = re.sub(r"[, ]+please$", "", english)
    requested = re.sub(r"^(?:(?:por favor|porfa|puedes|podrias|quiero que)[ ,]+)+", "", value)
    if compound_order(requested):
        return "compound",
    if value == "cierra los launchers que no estoy utilizando":
        return ("launcher_review",)
    lifecycle = re.fullmatch(
        r"(?:cierra|cerrar) (.+?)(?: y (?:su|el) (?:launcher|iniciador)|,? pero deja (.+?) abierto)",
        value,
    )
    if lifecycle and not re.search(r"\b(?:no|nunca|si|cuando|salvo)\b", lifecycle[1]):
        return "close", target_name(lifecycle[1]), "keep" if lifecycle[2] else "associated"
    if value in LIST_COMMANDS:
        return (LIST_COMMANDS[value],)
    if value in SYSTEM_COMMANDS:
        return "system", SYSTEM_COMMANDS[value]
    if ENGLISH_VERB.match(value):
        value = re.sub(r" (?:to|on) (?:the )?(?:screen|monitor) (\d+)$", r" monitor \1", value)
    if match := ORDINAL_SCREEN.search(value):
        value = value[:match.start()] + f" {match[2]} {ORDINAL_SCREENS[match[1]]}"
    if match := SPOKEN_SCREEN.search(value):
        value = value[:match.start(1)] + str(SPOKEN_NUMBERS.index(match[1]) + 1)
    screen = None
    if match := RELATIVE_SCREEN.search(value):
        direction = {"encima": "top", "debajo": "bottom"}.get(match[1]) or POSITIONS[match[1]]
        screen = ("relative_current" if match[2] else "relative", direction)
        value = value[:match.start()]
    elif match := SCREEN.search(value):
        key = match[1]
        screen = 0 if key == "principal" else ("current", "") if key == "actual" else int(key)
        if key.isdecimal() and screen < 1:
            return None
        value = value[:match.start()]
    elif match := NAMED_SCREEN.search(value):
        if not value.startswith(tuple(action + " " for action in ACTIONS if action not in {"maximiza", "centra"})) and match[1] != "completa":
            screen = ("alias", match[1])
            value = value[:match.start()]
    value = re.sub(r"\b(parte|mitad) de (arriba|abajo|derecha|izquierda)\b", r"\1 \2", value)
    value = re.sub(r" del (?:monitor|pantalla)$", "", value)
    verb, _, argument = value.partition(" ")
    if verb in ACTIONS and argument:
        action = ACTIONS[verb]
        title = target_name(argument)
        if not title:
            return None
        if action in {"maximize", "center"}:
            return "place", title, "full" if action == "maximize" else "center", screen
        if screen is not None:
            return None
        return action, title

    if ENGLISH_NEGATION.search(value) and re.search(r"\b(?:open|close|move|put|minimize)\b", value):
        return None
    value = re.sub(r"^(?:mueve|mover|pon|poner|coloca|colocar|move|put) ", "", value)
    value = re.sub(r" (?:to|on) (?:the )?(?=left$|right$|top |bottom |full screen$)", " ", value)
    match = re.fullmatch(
        rf"(.+?) (?:(?:a|en) (?:la |el )?|al )?(?:(?:la |el )?(?:mitad|esquina|parte) )?({POSITION_PATTERN})",
        value,
    )
    if match:
        title = target_name(match[1])
        if title:
            return "place", title, POSITIONS[match[2]], screen
    if screen is not None and target_name(value):
        return "place", target_name(value), "monitor", screen
    return None



INTENT_LABELS = {
    "open": "abrir", "close": "cerrar", "place": "mover", "focus": "enfocar",
    "restore": "restaurar", "minimize": "minimizar", "prohibit": "prohibición",
    "cancel_order": "cancelar", "system": "operación de Windows",
}


def intent_labels(command):
    from jarvis.commands.language import normalize_order

    text = normalize_order(command)
    parts = compound_clauses(text) or (text,)
    labels = []
    for part in parts:
        if intent := parse(part):
            labels.append(INTENT_LABELS.get(intent[0], intent[0]))
        elif explicit_clause(part):
            labels.append("acción incompleta")
    return tuple(labels)

def rectangle(bounds, position, size):
    left, top, right, bottom = bounds
    mid_x, mid_y = left + (right-left)//2, top + (bottom-top)//2
    cells = {
        "left": (left, top, mid_x, bottom), "right": (mid_x, top, right, bottom),
        "top": (left, top, right, mid_y), "bottom": (left, mid_y, right, bottom),
        "top_left": (left, top, mid_x, mid_y), "top_right": (mid_x, top, right, mid_y),
        "bottom_left": (left, mid_y, mid_x, bottom), "bottom_right": (mid_x, mid_y, right, bottom),
    }
    if position in cells:
        x, y, r, b = cells[position]
        return x, y, r-x, b-y
    width, height = min(size[0], right-left), min(size[1], bottom-top)
    if position in {"center", "monitor"}:
        return left + (right-left-width)//2, top + (bottom-top-height)//2, width, height
    if position == "full":
        return left, top, width, height
    raise ValueError("Posición desconocida.")


HELP = """VENTANAS
abre VSCode · cierra Chrome · restaura Firefox · enfoca Spotify
minimiza Chrome · maximiza VSCode · centra el Explorador

POSICIONES
VSCode izquierda · Chrome derecha monitor 2
Firefox arriba · Bloc de notas abajo
VSCode esquina superior izquierda · Chrome esquina inferior derecha
Firefox arriba derecha · Explorador abajo izquierda
mueve VSCode a la pantalla 2 · VSCode pantalla completa
Añade «pantalla principal» o «monitor 2» a cualquier posición.
«Monitor de arriba» cambia de monitor. «Parte de arriba del monitor» usa su mitad superior.

WINDOWS
abre configuración · abre administrador de tareas · abre descargas
abre documentos · abre explorador · abre calculadora
escritorio · vista de tareas · minimiza todo · restaura todas las ventanas
captura de pantalla · bloquea el equipo
apaga el equipo · reinicia el equipo · cancela

MULTIMEDIA
sube volumen · baja volumen · silencia o activa el sonido
reproducir o pausar · siguiente canción · anterior canción

CONSULTAS
ventanas · aplicaciones · actualiza aplicaciones · estado del arranque\npantallas · ayuda · salir

Si hay varias ventanas, usa un título más específico.
Cerrar solicita el cierre normal y permite que la aplicación pregunte si quieres guardar.
Escritorio, sonido y reproducción alternan su estado como las teclas de Windows.
Pantalla completa maximiza la ventana. El recorte abre la selección de Windows."""
