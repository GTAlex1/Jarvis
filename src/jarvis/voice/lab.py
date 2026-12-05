"""Opt-in, local comparison on the same microphone clips; no command dispatch."""
from dataclasses import dataclass
from pathlib import Path
from queue import Empty, SimpleQueue
from statistics import median
from subprocess import SubprocessError
from threading import Event, Thread
from time import monotonic, perf_counter, process_time

from jarvis.commands.parser import clean, parse
from jarvis.voice.wake_word import BYTES_PER_SECOND


def word_errors(expected, heard):
    expected, heard = clean(expected).split(), clean(heard).split()
    previous = list(range(len(heard) + 1))
    for i, word in enumerate(expected, 1):
        row = [i]
        for j, actual in enumerate(heard, 1):
            row.append(min(row[-1] + 1, previous[j] + 1, previous[j - 1] + (word != actual)))
        previous = row
    return previous[-1], len(expected)


@dataclass(frozen=True)
class Measurement:
    text: str
    errors: int
    words: int
    intent_hit: bool
    target_hit: bool | None
    opposite: bool
    milliseconds: int
    host_cpu_ms: int


def measure(expected, pcm, decode):
    begin, cpu = perf_counter(), process_time()
    text = decode(pcm)
    elapsed, spent = round((perf_counter() - begin) * 1000), round((process_time() - cpu) * 1000)
    wanted, got = parse(expected), parse(text)
    action = lambda result: result[:2] if result and result[0] == "system" else result[:1] if result else None
    targets = {"open", "close", "minimize", "restore", "focus", "place"}
    target_hit = clean(wanted[1]) == clean(got[1]) if (
        wanted and wanted[0] in targets and got and got[0] in targets
    ) else False if wanted and wanted[0] in targets else None
    opposite = bool(wanted and got and {wanted[0], got[0]} == {"open", "close"})
    errors, words = word_errors(expected, text)
    return Measurement(text, errors, words, action(wanted) == action(got), target_hit, opposite, elapsed, spent)


def summary(results):
    times = sorted(result.milliseconds for result in results)
    nominal = sum(result.words for result in results)
    goals = [result.target_hit for result in results if result.target_hit is not None]
    return (f"{len(results)} muestras · WER {100 * sum(r.errors for r in results) / max(nominal, 1):.1f}% · "
            f"intención {sum(r.intent_hit for r in results)}/{len(results)} · destino {sum(goals)}/{len(goals)} · "
            f"verbos opuestos {sum(r.opposite for r in results)} · "
            f"mediana {median(times):.0f} ms · p95 {times[(95 * len(times) + 99) // 100 - 1]} ms")


def grab(seconds, stop):
    from jarvis.voice.audio_input import capture_input, input_devices
    from jarvis.core.preferences import voice_settings

    settings = voice_settings()
    if stop.is_set():
        return b""
    with capture_input(input_devices(refresh=True), settings.device, stop, interface=settings.interface,
                       recover_interface=True) as capture:
        if capture is None:
            return b""
        end = monotonic() + seconds
        data = bytearray()
        while not stop.is_set() and monotonic() < end and len(data) < seconds * BYTES_PER_SECOND:
            data.extend(capture.read() or b"")
        return bytes(data[:seconds * BYTES_PER_SECOND]) if not stop.is_set() else b""


def vosk_audio(model, pcm):
    from jarvis.voice.recognition import decode_buffer

    return " ".join(result.text for result in decode_buffer(model, pcm, ()))


def run_lab():
    import tkinter as tk
    from tkinter import filedialog, ttk

    from jarvis.voice.whisper import whisper_cli
    from jarvis.voice.recognition import spanish_model

    root = tk.Tk()
    root.title("Evaluación de voz · JARVIS")
    root.minsize(565, 395)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(7, weight=1)
    ttk.Label(root, text="Pausa la escucha de JARVIS. Escribe la frase y dila sin «Jarvis».\n"
                        "La ventana no ejecuta órdenes ni guarda grabaciones.").grid(row=0, padx=10, pady=8, sticky="w")
    expected = ttk.Entry(root)
    expected.grid(row=1, padx=10, sticky="ew")
    expected.insert(0, "Abre Rocket League")
    executable, model_file = tk.StringVar(), tk.StringVar()
    gpu = tk.BooleanVar()

    def choose(variable, label, row):
        box = ttk.Frame(root)
        box.grid(row=row, sticky="ew", padx=10)
        ttk.Button(box, text=label,
                   command=lambda: variable.set(filedialog.askopenfilename(parent=root) or variable.get())).pack(side="left")
        ttk.Label(box, textvariable=variable, wraplength=365).pack(side="left")

    choose(executable, "whisper-cli opcional", 2)
    choose(model_file, "Modelo GGML opcional", 3)
    ttk.Checkbutton(root, text="Usar Vulkan si el binario lo admite", variable=gpu).grid(row=4, padx=10, sticky="w")
    status = ttk.Label(root, text="")
    status.grid(row=6, padx=10, sticky="w")
    output = tk.Text(root, height=10, wrap="word", state="disabled")
    output.grid(row=7, padx=10, pady=8, sticky="nsew")
    stop = Event()
    events = SimpleQueue()
    runs = {}
    vosk = None
    batch = 1

    def add_line(value):
        output.configure(state="normal")
        output.insert("end", value + "\n")
        output.see("end")
        output.configure(state="disabled")

    def work(phrase, binary, weights, vulkan):
        nonlocal vosk
        try:
            pcm = grab(6, stop)
            if not pcm:
                raise OSError("No se pudo abrir el micrófono o no se recibieron muestras.")
            if vosk is None:
                start = perf_counter()
                vosk = spanish_model()
                events.put(("note", f"Carga de Vosk: {round((perf_counter() - start) * 1000)} ms"))
            engines = {"Vosk": lambda data: vosk_audio(vosk, data)}
            if binary and weights:
                engines["whisper.cpp Vulkan" if vulkan else "whisper.cpp CPU"] = (
                    lambda data: whisper_cli(binary, weights, vulkan, data)
                )
            for name, decode in engines.items():
                try:
                    events.put(("result", (name, measure(phrase, pcm, decode))))
                except (OSError, ValueError, RuntimeError, SubprocessError) as error:
                    events.put(("note", f"{name}: {error}"))
        except (OSError, ValueError, RuntimeError, SubprocessError) as error:
            events.put(("note", str(error)))
        finally:
            events.put(("done", None))

    def receive():
        while True:
            try:
                kind, value = events.get_nowait()
            except Empty:
                break
            if kind == "result":
                name, result = value
                values = runs.setdefault(name, [])
                values.append(result)
                add_line(f"{name} · {result.milliseconds} ms · {result.text or '(sin palabras)'}\n{summary(values)}")
            elif kind == "note":
                add_line(value)
            else:
                button.configure(state="normal")
                batch_button.configure(state="normal" if runs else "disabled")
                status.configure(text="Prueba terminada")
        root.after(100, receive)

    def start():
        phrase, binary, weights = expected.get(), executable.get(), model_file.get()
        if not parse(phrase) or bool(binary) != bool(weights):
            status.configure(text="Introduce una orden de referencia y selecciona ambos archivos opcionales o ninguno.")
            return
        if binary and not (Path(binary).is_file() and Path(weights).is_file()):
            status.configure(text="Selecciona un binario y un modelo locales válidos.")
            return
        button.configure(state="disabled")
        batch_button.configure(state="disabled")
        status.configure(text="Escuchando durante seis segundos. Di la frase ahora.")
        Thread(target=work, args=(phrase, binary, weights, gpu.get())).start()

    def next_batch():
        nonlocal batch
        if not runs:
            return
        batch += 1
        runs.clear()
        batch_button.configure(state="disabled")
        add_line(f"\n══ Tanda {batch} ══")
        status.configure(text=f"Tanda {batch}: contadores a cero; se conservan los resultados anteriores.")

    def close():
        stop.set()
        root.destroy()

    controls = ttk.Frame(root)
    controls.grid(row=5, padx=10, pady=8, sticky="w")
    button = ttk.Button(controls, text="Grabar y comparar", command=start)
    button.pack(side="left")
    batch_button = ttk.Button(controls, text="Nueva tanda", command=next_batch, state="disabled")
    batch_button.pack(side="left", padx=(8, 0))
    add_line("══ Tanda 1 ══")
    root.protocol("WM_DELETE_WINDOW", close)
    root.after(100, receive)
    root.mainloop()
    return 0
