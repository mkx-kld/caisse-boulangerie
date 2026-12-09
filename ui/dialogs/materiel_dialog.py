# Fichier: ui/dialogs/materiel_dialog.py
# Rôle: Fenêtre « Matériel » (admin) : choisir où sont branchés l'imprimante de tickets,
#       l'afficheur client et le lecteur de codes-barres, et les essayer.

import tkinter as tk
from tkinter import ttk

from translations import get_text
from services import materiel_service as mat
from ..components.base_toplevel import DynamicToplevel
import theme
from ui.components.messages import erreur, succes

POLICE = (theme.POLICE, 13)
POLICE_GRAS = (theme.POLICE, 13, "bold")


class MaterielWindow(DynamicToplevel):
    def __init__(self, parent):
        super().__init__(parent, title=get_text("hardware_title"))
        self.reglages = mat.lire_reglages()
        self.vars = {cle: tk.StringVar(value=valeur) for cle, valeur in self.reglages.items()}
        self.choix = {}          # clé -> {texte affiché: valeur enregistrée}
        self.combos = {}

        tk.Label(self, text=get_text("hardware_title"), font=(theme.POLICE, 22, "bold"), bg=theme.FOND,
                 fg=theme.FONCE).grid(row=0, column=0, columnspan=2, pady=(14, 8))

        imprimante = self._cadre(get_text("hw_printer_section"), row=1, column=1, rowspan=2)
        afficheur = self._cadre(get_text("hw_display_section"), row=1, column=0)
        scanner = self._cadre(get_text("hw_scanner_section"), row=2, column=0)

        # --- Imprimante ---
        self._liste(imprimante, 0, get_text("hw_connection"), "imprimante", width=30)
        self._liste(imprimante, 1, get_text("hw_speed"), "imprimante_vitesse", [str(v) for v in mat.VITESSES])
        self._liste(imprimante, 2, get_text("hw_paper"), "papier", ["58", "80"], suffixe=" mm")
        self._saisie(imprimante, 3, get_text("hw_header_1"), "entete_1")
        self._saisie(imprimante, 4, get_text("hw_header_2"), "entete_2")
        self._saisie(imprimante, 5, get_text("hw_footer"), "pied")
        self.ticket_auto = tk.BooleanVar(value=self.reglages["ticket_auto"] == "1")
        self.tiroir_auto = tk.BooleanVar(value=self.reglages["tiroir_auto"] == "1")
        for rang, (texte, var) in enumerate(((get_text("hw_auto_ticket"), self.ticket_auto),
                                             (get_text("hw_auto_drawer"), self.tiroir_auto)), start=6):
            tk.Checkbutton(imprimante, text=texte, variable=var, font=POLICE, bg=theme.BLANC, anchor="e",
                           activebackground=theme.BLANC).grid(row=rang, column=0, columnspan=2, sticky="e", pady=2)
        boutons = tk.Frame(imprimante, bg=theme.BLANC)
        boutons.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self._bouton(boutons, get_text("hw_test_print"), theme.BLEU, self._essai_ticket).pack(side="right", fill="x", expand=True, padx=(4, 0))
        self._bouton(boutons, get_text("hw_open_drawer"), theme.GRIS, self._tiroir).pack(side="right", fill="x", expand=True, padx=(0, 4))

        # --- Afficheur ---
        self._liste(afficheur, 0, get_text("hw_connection"), "afficheur", width=24)
        self._liste(afficheur, 1, get_text("hw_speed"), "afficheur_vitesse", [str(v) for v in mat.VITESSES])
        tk.Label(afficheur, text=get_text("hw_display_hint"), font=(theme.POLICE, 11), bg=theme.BLANC,
                 fg=theme.TEXTE_DISCRET).grid(row=2, column=0, columnspan=2, sticky="e")
        self._bouton(afficheur, get_text("hw_test_display"), theme.BLEU, self._essai_afficheur).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        # --- Lecteur de codes-barres ---
        self._liste(scanner, 0, get_text("hw_connection"), "scanner", width=24)
        self._liste(scanner, 1, get_text("hw_speed"), "scanner_vitesse", [str(v) for v in mat.VITESSES])
        tk.Label(scanner, text=get_text("hw_scanner_hint"), font=(theme.POLICE, 11), bg=theme.BLANC,
                 fg=theme.TEXTE_DISCRET).grid(row=2, column=0, columnspan=2, sticky="e")
        self.essai_code = tk.Entry(scanner, font=(theme.POLICE, 16, "bold"), justify="center", relief="solid", bd=1)
        self.essai_code.grid(row=3, column=0, columnspan=2, sticky="ew", ipady=4)

        # --- Bas de la fenêtre ---
        bas = tk.Frame(self, bg=theme.FOND)
        bas.grid(row=3, column=0, columnspan=2, sticky="ew", padx=14, pady=(4, 14))
        self._bouton(bas, get_text("save_button"), theme.VERT, self._enregistrer, taille=15).pack(side="right", fill="x", expand=True, padx=(6, 0))
        self._bouton(bas, get_text("hw_refresh"), theme.GRIS, self._remplir_listes, taille=15).pack(side="right", padx=(0, 6))

        self._remplir_listes()
        self.center_window()

    # ------------------------------------------------------------------ construction
    def _cadre(self, titre, row, column, rowspan=1):
        cadre = tk.LabelFrame(self, text=titre, font=(theme.POLICE, 15, "bold"), bg=theme.BLANC, fg=theme.FONCE,
                              padx=14, pady=8, labelanchor="ne")
        cadre.grid(row=row, column=column, rowspan=rowspan, sticky="nsew", padx=8, pady=6)
        cadre.columnconfigure(0, weight=1)
        return cadre

    def _etiquette(self, cadre, rang, texte):
        tk.Label(cadre, text=texte, font=POLICE, bg=theme.BLANC).grid(row=rang, column=1, sticky="e", padx=(8, 0), pady=3)

    def _liste(self, cadre, rang, texte, cle, valeurs=None, suffixe="", width=12):
        self._etiquette(cadre, rang, texte)
        combo = ttk.Combobox(cadre, font=POLICE, state="readonly", justify="right", width=width)
        combo.grid(row=rang, column=0, sticky="ew", pady=3)
        self.combos[cle] = combo
        if valeurs is not None:
            self._valeurs(cle, {v + suffixe: v for v in valeurs})

    def _saisie(self, cadre, rang, texte, cle):
        self._etiquette(cadre, rang, texte)
        tk.Entry(cadre, textvariable=self.vars[cle], font=POLICE, justify="right", relief="solid", bd=1).grid(
            row=rang, column=0, sticky="ew", pady=3, ipady=2)

    def _bouton(self, parent, texte, couleur, commande, taille=13):
        return tk.Button(parent, text=texte, font=(theme.POLICE, taille, "bold"), bg=couleur, fg="white",
                         activebackground=couleur, activeforeground="white", relief="flat", cursor="hand2",
                         pady=4, command=commande)

    def _valeurs(self, cle, choix):
        """Remplit une liste ({texte affiché: valeur}) et y remet la valeur choisie."""
        actuelle = self._valeur(cle) if cle in self.choix else self.vars[cle].get()
        if actuelle and actuelle not in choix.values():
            choix[actuelle] = actuelle            # appareil débranché : on garde quand même le réglage
        self.choix[cle] = choix
        self.combos[cle]["values"] = list(choix)
        texte = next((t for t, v in choix.items() if v == actuelle), next(iter(choix)))
        self.combos[cle].set(texte)

    def _valeur(self, cle):
        return self.choix[cle].get(self.combos[cle].get(), "")

    def _remplir_listes(self):
        ports = {texte: port for port, texte in mat.ports_com()}
        imprimantes = {get_text("hw_windows_printer").format(name=nom): mat.PREFIXE_WINDOWS + nom
                       for nom in mat.imprimantes_windows()}
        self._valeurs("imprimante", {get_text("hw_none"): "", **imprimantes, **ports})
        self._valeurs("afficheur", {get_text("hw_none"): "", **ports})
        self._valeurs("scanner", {get_text("hw_usb_keyboard"): "", **ports})

    # ------------------------------------------------------------------ actions
    def _reglages_saisis(self):
        reglages = {cle: var.get().strip() for cle, var in self.vars.items()}
        for cle in self.combos:
            reglages[cle] = self._valeur(cle)
        reglages["ticket_auto"] = "1" if self.ticket_auto.get() else "0"
        reglages["tiroir_auto"] = "1" if self.tiroir_auto.get() else "0"
        return reglages

    def _enregistrer(self):
        if mat.enregistrer_reglages(self._reglages_saisis()):
            succes(self, get_text("hw_saved"))
            self.destroy()
        else:
            erreur(self, get_text("save_error"))

    def _essai_ticket(self):
        reglages = self._reglages_saisis()
        if reglages["imprimante"]:
            mat.imprimer_essai(reglages)

    def _tiroir(self):
        reglages = self._reglages_saisis()
        mat.ouvrir_tiroir(reglages)

    def _essai_afficheur(self):
        reglages = self._reglages_saisis()
        if reglages["afficheur"]:
            mat.afficher("BIENVENUE", "1,250 DA", reglages)

    def code_lu(self, code):
        """Code reçu d'un lecteur sur port COM pendant que la fenêtre est ouverte."""
        self.essai_code.delete(0, tk.END)
        self.essai_code.insert(0, code)

    def show(self):
        self.wait_window()
        return None
