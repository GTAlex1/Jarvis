"""Local preview and assignment of persistent display aliases."""
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from jarvis.commands.parser import clean, POSITIONS, SPOKEN_NUMBERS
from jarvis.core.monitors import map_rectangles
from jarvis.core.preferences import display_aliases, save_display_aliases


class DisplayDialog(tk.Toplevel):
    def __init__(self, parent, detect):
        super().__init__(parent)
        self.title("Pantallas · JARVIS")
        self.detect = detect
        self.displays = {}
        self.aliases = display_aliases()
        self.canvas = tk.Canvas(self, height=235, background="#0b1020", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=12, pady=(12, 6))
        self.list = tk.Listbox(self, height=6)
        self.list.pack(fill="x", padx=12)
        self.list.bind("<Double-Button-1>", lambda _: self.edit_alias())
        self.canvas.bind("<Configure>", lambda _: self.draw())
        ttk.Button(self, text="Asignar o quitar alias", command=self.edit_alias).pack(pady=10)
        self.minsize(430, 360)
        self.refresh()

    def refresh(self):
        try:
            updated, _ = self.detect()
        except OSError:
            updated = {}
        if updated != self.displays:
            self.displays = updated
            self.populate()
        self.after(2500, self.refresh)

    def populate(self):
        self.list.delete(0, tk.END)
        for number, display in sorted(self.displays.items()):
            description = display.description(self.aliases.get(display.identifier, ""))
            label = f"{number}" + (" (principal)" if display.primary else "")
            self.list.insert(tk.END, label + (f" · {description}" if description else ""))
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        if min(width, height) < 30:
            return
        for number, rect in map_rectangles(self.displays, width, height).items():
            x1, y1, x2, y2 = rect
            self.canvas.create_rectangle(*rect, outline="#00e5ff" if self.displays[number].primary else "#8596bf",
                                         fill="#18243f", width=2)
            self.canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=str(number), fill="#e5e7eb",
                                    font=("Segoe UI", 14, "bold"))

    def edit_alias(self):
        selection = self.list.curselection()
        if not selection:
            return
        item = self.displays[sorted(self.displays)[selection[0]]]
        if not item.identifier:
            messagebox.showinfo("Pantallas", "Windows no expone un identificador único para esta pantalla.", parent=self)
            return
        alias = simpledialog.askstring("Pantallas", "Alias para el monitor. Déjalo vacío para quitarlo.",
                                       initialvalue=self.aliases.get(item.identifier, ""), parent=self)
        if alias is None:
            return
        key = clean(alias)
        if (len(alias) > 48 or key.isdecimal() or key in ("principal", *POSITIONS, *SPOKEN_NUMBERS)
                or key and any(clean(value) == key and identifier != item.identifier
                               for identifier, value in self.aliases.items())):
            messagebox.showerror("Pantallas", "Introduce un alias único que pueda decirse como nombre.", parent=self)
            return
        updated = self.aliases.copy()
        if key:
            updated[item.identifier] = alias.strip()
        else:
            updated.pop(item.identifier, None)
        try:
            save_display_aliases(updated)
        except OSError as error:
            messagebox.showerror("Pantallas", str(error), parent=self)
            return
        self.aliases = updated
        self.populate()
