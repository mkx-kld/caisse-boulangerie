# Fichier: ui/dialogs/change_dialog.py
# Rôle: Fenêtre de calcul de la monnaie à rendre au client, affichée à la
# confirmation d'une vente (remplace le simple message "vente enregistrée").

import customtkinter as ctk

from ..components.base_toplevel import DynamicToplevel
from utils import format_currency
from translations import get_text
from ..theme import WHITE, ACCENT, ACCENT_DARK, TEXT_PRIMARY, TEXT_SECONDARY, BORDER, SUCCESS, DANGER, font


class ChangeCalculatorWindow(DynamicToplevel):
    """
    Affiche le total de la vente, un champ + pavé numérique pour le montant
    reçu, et calcule la monnaie à rendre en direct. Ne valide que si le
    montant reçu couvre le total. self.show() retourne un dict
    {'montant_recu': float, 'monnaie_rendue': float} si le vendeur valide,
    ou None s'il annule.
    """

    def __init__(self, parent, total):
        super().__init__(parent, title=get_text("change_calculator_title"))
        self.total = total
        self.montant_var = ctk.StringVar(value="")

        # Libellé arabe et montant TOUJOURS sur deux lignes/labels séparés :
        # un nombre collé à du texte arabe sur la même ligne se fait couper
        # ou inverser par le rendu bidi de Tk (ex: "5410" affiché "0145" ou
        # tronqué). Le montant est un bloc latin isolé ("5410 DA"), jamais
        # mélangé littéralement avec le libellé dans la même chaîne/label.
        ctk.CTkLabel(self, text=get_text("total_label"), font=font(16), text_color=TEXT_SECONDARY).pack(pady=(20, 0), padx=25)
        ctk.CTkLabel(self, text=format_currency(total), font=font(30, "bold"), text_color=ACCENT_DARK).pack(pady=(0, 15), padx=25)

        ctk.CTkLabel(self, text=get_text("amount_received_label"), font=font(17), text_color=TEXT_PRIMARY).pack(pady=(0, 5))
        entry = ctk.CTkEntry(
            self, textvariable=self.montant_var, font=font(30, "bold"), height=54, corner_radius=8,
            border_color=BORDER, fg_color=WHITE, text_color=TEXT_PRIMARY, justify="center",
        )
        entry.pack(pady=(0, 12), padx=25, fill="x")

        calc_frame = ctk.CTkFrame(self, fg_color="transparent")
        calc_frame.pack(pady=(0, 10), padx=25)
        touches = ['7', '8', '9', '4', '5', '6', '1', '2', '3', 'C', '0', '←']
        for i, t in enumerate(touches):
            text_color = DANGER if t == 'C' else (ACCENT if t == '←' else TEXT_PRIMARY)
            ctk.CTkButton(
                calc_frame, text=t, font=font(22, "bold"), corner_radius=8, width=72, height=52,
                fg_color=WHITE, text_color=text_color, hover_color=BORDER, border_width=1, border_color=BORDER,
                command=lambda touche=t: self._on_touche(touche),
            ).grid(row=i // 3, column=i % 3, padx=4, pady=4)

        self.result_caption = ctk.CTkLabel(self, text="", font=font(16))
        self.result_caption.pack(pady=(5, 0), padx=25)
        self.result_amount = ctk.CTkLabel(self, text="", font=font(28, "bold"))
        self.result_amount.pack(pady=(0, 15), padx=25)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=(0, 20), padx=25, fill="x")
        btn_frame.columnconfigure((0, 1), weight=1)

        self.btn_valider = ctk.CTkButton(
            btn_frame, text=get_text("validate_encash_button"), font=font(19, "bold"), corner_radius=8, height=54,
            fg_color=SUCCESS, hover_color=ACCENT_DARK, text_color=WHITE, state="disabled", command=self._on_confirm,
        )
        self.btn_valider.grid(row=0, column=1, sticky="ew", padx=(6, 0), ipady=6)
        ctk.CTkButton(
            btn_frame, text=get_text("cancel"), font=font(19, "bold"), corner_radius=8, height=54,
            fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER,
            command=self.on_cancel,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6), ipady=6)

        self.montant_var.trace_add("write", self._recalculer)
        self._recalculer()
        self.center_window()
        entry.focus_set()

    def _on_touche(self, touche):
        current = self.montant_var.get()
        if touche == "C":
            self.montant_var.set("")
        elif touche == "←":
            self.montant_var.set(current[:-1])
        else:
            self.montant_var.set(current + touche)

    def _recalculer(self, *args):
        texte = self.montant_var.get().strip()
        try:
            recu = float(texte) if texte else None
        except ValueError:
            recu = None

        if recu is None:
            self.result_caption.configure(text="", text_color=TEXT_SECONDARY)
            self.result_amount.configure(text="", text_color=TEXT_SECONDARY)
            self.btn_valider.configure(state="disabled")
            return

        difference = recu - self.total
        if difference < 0:
            self.result_caption.configure(text=get_text("amount_missing_caption"), text_color=DANGER)
            self.result_amount.configure(text=format_currency(-difference), text_color=DANGER)
            self.btn_valider.configure(state="disabled")
        else:
            self.result_caption.configure(text=get_text("change_due_caption"), text_color=SUCCESS)
            self.result_amount.configure(text=format_currency(difference), text_color=SUCCESS)
            self.btn_valider.configure(state="normal")

    def _on_confirm(self):
        try:
            recu = float(self.montant_var.get())
        except ValueError:
            return
        if recu < self.total:
            return
        self.on_ok({'montant_recu': recu, 'monnaie_rendue': recu - self.total})
