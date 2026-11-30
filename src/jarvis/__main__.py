"""Launch the desktop assistant or its existing console."""
import sys


def main():
    if sys.argv[1:] == ["--console"]:
        from jarvis.windows.desktop import main as console

        return console()

    from jarvis.ui.gui import main as gui

    return gui()


if __name__ == "__main__":
    sys.exit(main())
