"""Run the optional local whisper.cpp executable on one audio sample."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave


def whisper_cli(binary, model, use_gpu, audio):
    binary, model = Path(binary).resolve(), Path(model).resolve()
    with TemporaryDirectory(prefix="jarvis-corpus-") as folder:
        clip = Path(folder) / "synthetic.wav"
        with wave.open(str(clip), "wb") as stream:
            stream.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            stream.writeframes(audio)
        command = [str(binary), "-m", str(model), "-f", str(clip), "-l", "es",
                   "-t", "2", "-bs", "1", "-nt", "-np"]
        if not use_gpu:
            command.append("-ng")
        result = subprocess.run(command, text=True, encoding="utf-8", check=True,
                                capture_output=True, timeout=40)
        return " ".join(result.stdout.split())
