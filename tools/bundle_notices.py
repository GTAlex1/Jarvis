"""Collect wheel notices and verify them in the built Windows executable."""

import argparse
from hashlib import sha256
from importlib import metadata
import json
from pathlib import Path, PurePosixPath
import shutil
import sys
from zipfile import ZIP_DEFLATED, ZipFile

from PyInstaller.archive.readers import CArchiveReader


ROOT = Path(__file__).resolve().parents[1]
WHEELS = (
    "certifi", "cffi", "charset-normalizer", "colorama", "idna", "numpy",
    "pocketsphinx", "requests", "sounddevice", "srt", "tqdm", "urllib3",
)
NOTICE_PREFIXES = ("authors", "copying", "licence", "license", "notice")
MODEL_NOTICES = (
    "assets/Vosk-LICENSE.txt",
    "assets/vosk-model-small-es-0.42/README",
    "assets/vosk-model-spk-0.4/README.txt",
    "pocketsphinx/model/en-us/en-us/README",
)


def stage_wheel_notices(directory):
    for name in WHEELS:
        package = metadata.distribution(name)
        notices = [
            entry for entry in package.files or ()
            if entry.parts[0].endswith(".dist-info")
            and entry.name.lower().startswith(NOTICE_PREFIXES)
        ]
        if not any(entry.name.lower().startswith(("copying", "licence", "license")) for entry in notices):
            raise SystemExit(f"{name} {package.version} no incluye un texto de licencia en sus metadatos.")
        for entry in notices:
            target = directory / name / Path(*entry.parts[1:])
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(entry.locate(), target)


def inspect_executable(executable):
    archive = CArchiveReader(str(executable))
    entries = {name.replace("\\", "/"): name for name in archive.toc}
    python_archive = next(name for name in archive.toc if name.endswith(".pyz"))
    with executable.open("rb") as source:
        digest = sha256()
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    inventory = {
        "executable": executable.name,
        "size": executable.stat().st_size,
        "sha256": digest.hexdigest(),
        "embedded_archive": sorted(entries),
        "python_modules": sorted(archive.open_embedded_archive(python_archive).toc),
        "native_sha256": {
            path: sha256(archive.extract(entries[path])).hexdigest()
            for path in sorted(entries)
            if PurePosixPath(path).suffix.lower() in {".dll", ".pyd"}
        },
    }
    return archive, entries, inventory


def verify_notices(executable, staged):
    archive, entries, inventory = inspect_executable(executable)
    documents = ("THIRD_PARTY_NOTICES.md", "docs/licencias.md", "licenses/README.md")
    expected = {path: ROOT / path for path in documents}
    expected.update({
        path.relative_to(ROOT).as_posix(): path
        for path in sorted((ROOT / "licenses").glob("*.txt"))
    })
    expected.update({
        f"avisos-wheel/{path.relative_to(staged).as_posix()}": path
        for path in sorted(staged.rglob("*"))
        if path.is_file()
    })
    mandatory = (
        *MODEL_NOTICES,
        f"licenses/CPython-{sys.version.split()[0]}.txt",
        f"licenses/PyInstaller-{metadata.version('pyinstaller')}.txt",
    )
    missing = sorted((expected.keys() | set(mandatory)) - entries.keys())
    wheels = {PurePosixPath(path).parts[1] for path in expected if path.startswith("avisos-wheel/")}
    if missing or set(WHEELS) != wheels:
        raise SystemExit(f"Faltan avisos en {executable}: {missing} o wheels {sorted(set(WHEELS) - wheels)}.")

    notices = {path: archive.extract(entries[path]) for path in sorted(expected.keys() | set(mandatory))}
    altered = [path for path, data in notices.items()
               if not data.strip() or (path in expected and data != expected[path].read_bytes())]
    if altered:
        raise SystemExit(f"Avisos vacíos o alterados en {executable}: {altered}.")

    inventory["build_environment"] = {
        "python": sys.version.split()[0],
        "packages": dict(sorted((package.metadata["Name"], package.version) for package in metadata.distributions())),
    }
    inventory["verified_notices"] = {path: sha256(data).hexdigest() for path, data in notices.items()}
    inventory_file = executable.with_name("JARVIS-inventario.json")
    inventory_file.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with ZipFile(executable.with_name("JARVIS-avisos.zip"), "w", compression=ZIP_DEFLATED) as bundle:
        for path, contents in notices.items():
            bundle.writestr(path, contents)
    print(f"{len(notices)} avisos comprobados dentro de {executable}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path, nargs="?")
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--stage", type=Path, help="Copia los avisos de los wheels en este directorio.")
    command.add_argument("--verify", type=Path, help="Verifica los avisos del ejecutable contra este directorio.")
    command.add_argument("--inventory-only", action="store_true", help="Inventaría un binario histórico en JSON.")
    args = parser.parse_args()
    if args.stage is not None:
        stage_wheel_notices(args.stage)
    elif args.executable is None:
        parser.error("Indica la ruta de un ejecutable.")
    elif args.verify is not None:
        verify_notices(args.executable, args.verify)
    else:
        _, _, inventory = inspect_executable(args.executable)
        print(json.dumps(inventory, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
