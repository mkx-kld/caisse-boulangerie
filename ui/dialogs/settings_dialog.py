# Fichier: ui/dialogs/settings_dialog.py
# Rôle: Fenêtre des réglages admin (pour l'instant : le fond de caisse).

import os
import tkinter as tk
from tkinter import ttk

from translations import get_text
from services.settings_service import get_fonds_de_caisse, set_fonds_de_caisse
from ..components.base_toplevel import DynamicToplevel
from ..components.input_popups import CalculatorPopup, demander
from services.backup_service import sauvegarder, lister_sauvegardes
from .user_dialogs import UtilisateursWindow, ChangerMotDePasseWindow
from .materiel_dialog import MaterielWindow
from .site_dialogs import MiseAJourWindow, SignalerWindow
import theme
from utils import nombre_simple
from ui.components.messages import erreur, succes
from ui.components.langue import bouton_langue


class ParametresWindow(DynamicToplevel):
    def __init__(self, parent):
        super().__init__(parent, title=get_text("settings_title"))

        cadre = tk.Frame(self, bg=theme.BLANC, padx=26, pady=14)
        cadre.pack(padx=12, pady=12, fill="both", expand=True)

        tk.Label(cadre, text=get_text("settings_title"), font=("Cairo", 22, "bold"), bg=theme.BLANC, fg=theme.FONCE).pack(pady=(0, 10))

        tk.Label(cadre, text=get_text("cash_float_label"), font=("Cairo", 16), bg=theme.BLANC).pack(anchor="e")
        ligne = tk.Frame(cadre, bg=theme.BLANC); ligne.pack(fill="x", pady=8)
        self.fonds_var = tk.StringVar(value=f"{nombre_simple(get_fonds_de_caisse())}")
        tk.Entry(ligne, textvariable=self.fonds_var, font=("Cairo", 20, "bold"), justify="center", relief="solid", bd=1, width=8).pack(side="right", ipady=6, fill="x", expand=True)
        tk.Button(ligne, text="✏️", font=("Cairo", 14), relief="flat", command=self._calculatrice).pack(side="right", padx=(0, 8))
        # Bouton « Enregistrer » sur la même ligne : la fenêtre reste assez basse pour un écran de 768 px
        tk.Button(ligne, text=get_text("save_button"), font=("Cairo", 14, "bold"), bg=theme.VERT, fg="white", relief="flat",
                  padx=10, command=self._enregistrer).pack(side="right", fill="y", padx=(0, 8))

        cfg = {'font': ("Cairo", 15, "bold"), 'fg': "white", 'relief': "flat", 'padx': 10}

        # --- Langue et matériel, puis comptes : deux boutons par ligne (la fenêtre tient sur 768 px) ---
        for faire_droite, faire_gauche in (
            (lambda r: tk.Button(r, text=get_text("hardware_button"), bg=theme.BARRE, command=lambda: MaterielWindow(self).show(), **cfg),
             lambda r: bouton_langue(r, font=("Cairo", 15, "bold"))),
            (lambda r: tk.Button(r, text=get_text("change_my_password_button"), bg=theme.BLEU, command=self._mon_mot_de_passe, **cfg),
             lambda r: tk.Button(r, text=get_text("users_button"), bg=theme.BLEU, command=self._utilisateurs, **cfg)),
            (lambda r: tk.Button(r, text=get_text("report_button"), bg=theme.ORANGE_FONCE, command=lambda: SignalerWindow(self).show(), **cfg),
             lambda r: tk.Button(r, text=get_text("updates_button"), bg=theme.TURQUOISE, command=lambda: MiseAJourWindow(self).show(), **cfg)),
        ):
            ttk.Separator(cadre, orient="horizontal").pack(fill="x", pady=12)
            rangee = tk.Frame(cadre, bg=theme.BLANC)
            rangee.pack(fill="x")
            rangee.columnconfigure((0, 1), weight=1, uniform="bouton")
            faire_droite(rangee).grid(row=0, column=0, sticky="ew", padx=4, ipady=5)
            faire_gauche(rangee).grid(row=0, column=1, sticky="ew", padx=4, ipady=5)

        # --- Sauvegardes ---
        ttk.Separator(cadre, orient="horizontal").pack(fill="x", pady=12)
        # Date de la dernière sauvegarde et bouton sur la même ligne
        rangee = tk.Frame(cadre, bg=theme.BLANC)
        rangee.pack(fill="x")
        rangee.columnconfigure((0, 1), weight=1, uniform="bouton")
        self.derniere_label = tk.Label(rangee, text="", font=("Cairo", 12), bg=theme.BLANC, fg=theme.TEXTE_DISCRET,
                                       wraplength=250, justify="right")
        self.derniere_label.grid(row=0, column=1, sticky="e", padx=(0, 5))
        tk.Button(rangee, text=get_text("backup_now_button"), bg=theme.VERT, command=self._sauvegarder, **cfg).grid(
            row=0, column=0, sticky="ew", padx=4, ipady=5)
        self._maj_derniere_sauvegarde()
        self.center_window()

    def _user_id(self):
        app = getattr(self.master, "controller", None)
        return getattr(app, "user_id", None)

    def _utilisateurs(self):
        UtilisateursWindow(self, self._user_id()).show()

    def _mon_mot_de_passe(self):
        if self._user_id() is not None:
            ChangerMotDePasseWindow(self, self._user_id()).show()

    def _maj_derniere_sauvegarde(self):
        copies = lister_sauvegardes()
        if copies:
            nom = os.path.basename(copies[0])[len("caisse_"):len("caisse_") + 19]   # AAAA-MM-JJ_HH-MM-SS
            date_txt = nom[:10] + " " + nom[11:].replace("-", ":")
            self.derniere_label.config(text=get_text("backup_last").format(date=date_txt))
        else:
            self.derniere_label.config(text=get_text("backup_none"))

    def _sauvegarder(self):
        chemin = sauvegarder("manuel")
        if chemin:
            succes(self, get_text("backup_done").format(path=chemin))
        else:
            erreur(self, get_text("backup_failed_warning"))
        self._maj_derniere_sauvegarde()

    def _calculatrice(self):
        demander(self, CalculatorPopup, self.fonds_var)

    def _enregistrer(self):
        ok, message = set_fonds_de_caisse("".join(self.fonds_var.get().split()).replace(",", "."))
        if ok:
            succes(self, get_text("settings_saved"))
        else:
            erreur(self, message)
