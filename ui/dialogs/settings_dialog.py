# Fichier: ui/dialogs/settings_dialog.py
# Rôle: Fenêtre des réglages admin (pour l'instant : le fond de caisse).

import tkinter as tk
from tkinter import messagebox

from translations import get_text
from services.settings_service import get_fonds_de_caisse, set_fonds_de_caisse
from ..components.base_toplevel import DynamicToplevel
from ..components.input_popups import CalculatorPopup


class ParametresWindow(DynamicToplevel):
    def __init__(self, parent):
        super().__init__(parent, title=get_text("settings_title"))

        cadre = tk.Frame(self, bg="#ffffff", padx=30, pady=25)
        cadre.pack(padx=20, pady=20, fill="both", expand=True)

        tk.Label(cadre, text=get_text("settings_title"), font=("Cairo", 22, "bold"), bg="#ffffff", fg="#2c3e50").pack(pady=(0, 20))

        tk.Label(cadre, text=get_text("cash_float_label"), font=("Cairo", 16), bg="#ffffff").pack(anchor="e")
        ligne = tk.Frame(cadre, bg="#ffffff"); ligne.pack(fill="x", pady=8)
        self.fonds_var = tk.StringVar(value=f"{get_fonds_de_caisse():g}")
        tk.Entry(ligne, textvariable=self.fonds_var, font=("Cairo", 20, "bold"), justify="center", relief="solid", bd=1, width=12).pack(side="right", ipady=6, fill="x", expand=True)
        tk.Button(ligne, text="✏️", font=("Cairo", 14), relief="flat", command=self._calculatrice).pack(side="right", padx=(0, 8))

        tk.Button(cadre, text=get_text("save_button"), font=("Cairo", 16, "bold"), bg="#27ae60", fg="white", relief="flat", command=self._enregistrer).pack(fill="x", pady=(20, 0), ipady=6)
        self.center_window()

    def _calculatrice(self):
        valeur = CalculatorPopup(self, initial_value=self.fonds_var.get()).show()
        if valeur is not None:
            self.fonds_var.set(valeur)

    def _enregistrer(self):
        ok, message = set_fonds_de_caisse(self.fonds_var.get().replace(",", ".").replace(" ", ""))
        if ok:
            messagebox.showinfo(get_text("success"), get_text("settings_saved"), parent=self)
            self.on_ok(True)
        else:
            messagebox.showerror(get_text("error"), message, parent=self)
