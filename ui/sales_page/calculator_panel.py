# Fichier: ui/sales_page/calculator_panel.py
# Rôle: Affiche la calculatrice pour la quantité, le total, et les boutons de validation/annulation de vente.

import customtkinter as ctk
from translations import get_text
from utils import format_currency
from ..theme import WHITE, ACCENT, ACCENT_DARK, TOTAL_BANNER, CREAM_TEXT, TEXT_PRIMARY, TEXT_SECONDARY, BORDER, SUCCESS, DANGER, font
from ..components.message_dialogs import show_info, show_warning, show_error, ask_yes_no


class CalculatorPanel(ctk.CTkFrame):
    def __init__(self, parent, on_add_item_callback, on_confirm_sale_callback, on_cancel_cart_callback):
        super().__init__(parent, fg_color=WHITE, corner_radius=12, border_width=1, border_color=BORDER, width=420)

        self.on_add_item = on_add_item_callback
        self.on_confirm_sale = on_confirm_sale_callback
        self.on_cancel_cart = on_cancel_cart_callback

        self.produit_selectionne = None
        self.nouvelle_saisie_calc = True

        self.grid_propagate(False)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self.rowconfigure(3, weight=0)

        self._create_widgets()

    def _create_widgets(self):
        # --- Zone du Total ---
        total_frame = ctk.CTkFrame(self, fg_color=TOTAL_BANNER, corner_radius=12)
        total_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)

        self.total_var = ctk.StringVar(value=format_currency(0))
        ctk.CTkLabel(total_frame, text=get_text("total_label"), font=font(30, "bold"), text_color=CREAM_TEXT).pack(side="right", padx=15, pady=10)
        ctk.CTkLabel(total_frame, textvariable=self.total_var, font=font(30, "bold"), text_color=CREAM_TEXT).pack(side="left", padx=15, pady=10)

        # --- Label du produit sélectionné ---
        self.label_produit_selectionne = ctk.CTkLabel(self, text=get_text("select_product_prompt"), font=font(19, slant="italic"), text_color=TEXT_SECONDARY)
        self.label_produit_selectionne.grid(row=1, column=0, pady=(10, 0))

        # --- Calculatrice ---
        calc_frame = ctk.CTkFrame(self, fg_color="transparent")
        calc_frame.grid(row=2, column=0, pady=5, padx=10, sticky="nsew")
        calc_frame.columnconfigure((0, 1, 2), weight=1)
        calc_frame.rowconfigure((1, 2, 3, 4), weight=1)

        self.entry_calc = ctk.CTkEntry(calc_frame, font=font(32, "bold"), justify="center", corner_radius=8, border_color=BORDER, fg_color=WHITE, text_color=TEXT_PRIMARY)
        self.entry_calc.grid(row=0, column=0, columnspan=3, pady=10, ipady=16, sticky="ew")

        boutons_calc = [("3", 1, 0), ("2", 1, 1), ("1", 1, 2), ("6", 2, 0), ("5", 2, 1), ("4", 2, 2), ("9", 3, 0), ("8", 3, 1), ("7", 3, 2), ("←", 4, 0), ("0", 4, 1), ("C", 4, 2)]
        btn_calc_font = font(24, "bold")
        for text, r, c in boutons_calc:
            btn = ctk.CTkButton(
                calc_frame, text=text, font=btn_calc_font, corner_radius=8,
                fg_color=WHITE, text_color=TEXT_PRIMARY, hover_color=BORDER,
                border_width=1, border_color=BORDER, command=lambda t=text: self._handle_calc_press(t),
            )
            btn.grid(row=r, column=c, padx=3, pady=3, sticky="nsew", ipady=20)

        ctk.CTkButton(
            calc_frame, text=get_text("add_quantity_button"), font=font(22, "bold"), corner_radius=8,
            fg_color=ACCENT_DARK, hover_color=ACCENT, text_color=WHITE, command=self._validate_quantity,
        ).grid(row=5, column=0, columnspan=3, pady=(10, 5), sticky="ew", ipady=16)

        # --- Boutons d'action principaux ---
        # "Enregistrer la vente" (action principale, grand) et "Annuler le
        # panier" (destructif, rare) sont volontairement très espacés et de
        # tailles différentes : sur écran tactile, un doigt qui glisse après
        # avoir validé ne doit jamais atterrir sur le bouton d'annulation.
        btn_action_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_action_frame.grid(row=3, column=0, pady=15, padx=10, sticky="s")

        ctk.CTkButton(
            btn_action_frame, text=get_text("confirm_sale_button"), font=font(22, "bold"),
            text_color=WHITE, corner_radius=8, fg_color=SUCCESS, hover_color=TOTAL_BANNER,
            command=self.on_confirm_sale,
        ).pack(fill="x", ipady=12)

        # Grand vide (≈36px) entre les deux boutons : évite tout appui
        # accidentel sur "Annuler" juste après avoir validé une vente.
        ctk.CTkFrame(btn_action_frame, fg_color="transparent", height=36).pack()

        ctk.CTkButton(
            btn_action_frame, text=get_text("cancel_cart_button"), font=font(16, "bold"),
            text_color=WHITE, corner_radius=8, fg_color=DANGER, hover_color=TOTAL_BANNER,
            width=150, height=44, command=self.on_cancel_cart,
        ).pack()

    def set_selected_product(self, produit):
        """Méthode publique pour mettre à jour le produit sélectionné depuis l'extérieur."""
        self.produit_selectionne = produit
        nom_affiche = produit.get('nom_affiche', produit['nom'])
        self.label_produit_selectionne.configure(text=f"{nom_affiche} - {format_currency(produit['prix'])}", font=font(22, "bold"), text_color=ACCENT)
        self.entry_calc.focus_set()
        self.entry_calc.delete(0, ctk.END)
        self.entry_calc.insert(0, "1")
        self.nouvelle_saisie_calc = True

    def update_total(self, total_amount):
        """Méthode publique pour mettre à jour le total."""
        self.total_var.set(format_currency(total_amount))

    def _validate_quantity(self):
        """Valide la quantité et notifie le parent pour ajouter au panier."""
        qte_str = self.entry_calc.get()
        if not self.produit_selectionne:
            show_warning(get_text("warning"), get_text("select_product_warning"), parent=self)
            return
        if not qte_str.isdigit() or int(qte_str) <= 0:
            show_warning(get_text("warning"), get_text("invalid_quantity_warning"), parent=self)
            return

        # Notifie le parent via le callback
        self.on_add_item(self.produit_selectionne, int(qte_str))

        # Réinitialise l'état
        self.entry_calc.delete(0, ctk.END)
        self.produit_selectionne = None
        self.nouvelle_saisie_calc = True
        self.label_produit_selectionne.configure(text=get_text("select_product_prompt"), font=font(19, slant="italic"), text_color=TEXT_SECONDARY)

    def _handle_calc_press(self, touche):
        """Gère les appuis sur les touches de la calculatrice."""
        if self.nouvelle_saisie_calc and touche not in ["C", "←"]:
            self.entry_calc.delete(0, ctk.END)
            self.nouvelle_saisie_calc = False

        current_text = self.entry_calc.get()
        if touche == "C":
            self.entry_calc.delete(0, ctk.END)
        elif touche == "←":
            self.entry_calc.delete(len(current_text) - 1, ctk.END)
        else:
            self.entry_calc.insert(ctk.END, touche)
