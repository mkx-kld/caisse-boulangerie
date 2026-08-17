# Fichier: ui/vendeur_panels/credit_management_frame.py

import tkinter as tk
import customtkinter as ctk
from tkinter import ttk
from datetime import date, datetime
from database.db_manager import execute_query
from tkcalendar import Calendar # Librairie pour le calendrier

from translations import get_text
from services.partner_service import PartnerService
from utils import format_currency
from ..dialogs.credit_dialogs import CreateOrEditPrivateClientDialog, RecordPaymentDialog, AddSaleToCreditDialog
from ..theme import BG_PAGE, BG_CARD, WHITE, ACCENT, ACCENT_DARK, TEXT_PRIMARY, TEXT_SECONDARY, BORDER, SUCCESS, DANGER, SELECTION_BG, font
from ..components.message_dialogs import show_info, show_warning, show_error, ask_yes_no

class CreditManagementFrame(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=BG_PAGE, corner_radius=0)
        self.controller = controller
        self.main_controller = controller.main_controller
        self.partner_service = PartnerService()
        self.selected_partner_id = None
        self.selected_partner_type = None
        self.client_rows = {}  # client_id -> (row_frame, name_label, amount_label)

        self.type_reverse_map = {'client_pro': get_text("partner_type_pro_client"), 'client_particulier': get_text("partner_type_private_client")}
        self.btn_config = {'font': font(17, "bold"), 'text_color': WHITE, 'corner_radius': 8, 'height': 44}

        # --- Style Treeview (lisibilité tactile, mêmes couleurs que l'écran de vente) ---
        style = ttk.Style(self)
        style.configure("Credit.Treeview", font=("Cairo", 16), rowheight=42, background=WHITE, fieldbackground=WHITE, foreground=TEXT_PRIMARY, borderwidth=0)
        style.configure("Credit.Treeview.Heading", font=("Cairo", 18, "bold"), background=ACCENT_DARK, foreground=WHITE, borderwidth=0)
        style.map('Credit.Treeview', background=[('selected', SELECTION_BG)], foreground=[('selected', TEXT_PRIMARY)])
        style.map('Credit.Treeview.Heading', background=[('active', ACCENT_DARK)], foreground=[('active', WHITE)])

        self.columnconfigure(0, weight=1); self.columnconfigure(1, weight=2); self.columnconfigure(2, weight=1)
        self.rowconfigure(1, weight=1)
        ctk.CTkLabel(self, text=get_text("credit_management_title"), font=font(28, "bold"), text_color=TEXT_PRIMARY).grid(row=0, column=0, columnspan=3, pady=20)

        self.create_daily_history_panel()
        self.create_client_history_panel()
        self.create_client_list_panel()

        self.load_clients()
        self.load_daily_history(date.today().strftime("%Y-%m-%d"))

    # --- Aide : titre au-dessus d'une carte, puis la carte elle-même ---
    def _create_panel(self, column, padx, title_text):
        """Crée un conteneur (titre au-dessus + carte en dessous, sans chevauchement) et le place en colonne."""
        outer = ctk.CTkFrame(self, fg_color="transparent")
        outer.grid(row=1, column=column, sticky="nsew", padx=padx, pady=10)
        outer.rowconfigure(1, weight=1)
        outer.columnconfigure(0, weight=1)

        # wraplength (plutôt que de laisser un texte trop long se faire
        # rogner) : un titre plus long que sa colonne passe sur 2 lignes au
        # lieu d'être coupé.
        title_label = ctk.CTkLabel(
            outer, text=title_text, font=font(19, "bold"), text_color=TEXT_PRIMARY,
            anchor="e", justify="right", wraplength=380,
        )
        title_label.grid(row=0, column=0, sticky="ew", padx=6, pady=(0, 8))

        card = ctk.CTkFrame(outer, fg_color=BG_CARD, corner_radius=12, border_width=1, border_color=BORDER)
        card.grid(row=1, column=0, sticky="nsew")
        card.rowconfigure(0, weight=1)
        card.columnconfigure(0, weight=1)

        return outer, title_label, card

    def create_daily_history_panel(self):
        outer, _, card = self._create_panel(0, (10, 5), get_text("daily_debts_title"))
        card.rowconfigure(0, weight=0)
        card.rowconfigure(1, weight=1)

        # --- Calendrier restylé aux couleurs boulangerie (au lieu du gris/bleu Windows par défaut) ---
        cal_wrap = ctk.CTkFrame(card, fg_color=WHITE, corner_radius=10, border_width=1, border_color=ACCENT)
        cal_wrap.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))

        self.cal = Calendar(
            cal_wrap, font=("Cairo", 12),
            background=ACCENT_DARK, foreground=WHITE, bordercolor=BORDER,
            headersbackground=BG_CARD, headersforeground=ACCENT_DARK,
            normalbackground=WHITE, normalforeground=TEXT_PRIMARY,
            weekendbackground=BG_CARD, weekendforeground=TEXT_PRIMARY,
            selectbackground=ACCENT_DARK, selectforeground=WHITE,
            othermonthbackground=BG_PAGE, othermonthforeground=TEXT_SECONDARY,
            othermonthwebackground=BG_PAGE, othermonthweforeground=TEXT_SECONDARY,
        )
        self.cal.pack(padx=6, pady=6, fill="x")
        self.cal.bind("<<CalendarSelected>>", self.on_date_select)

        tree_wrap = ctk.CTkFrame(card, fg_color="transparent")
        tree_wrap.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        tree_wrap.rowconfigure(0, weight=1)
        tree_wrap.columnconfigure(0, weight=1)

        self.daily_history_tree = ttk.Treeview(tree_wrap, columns=("amount", "details", "client"), show="headings", style="Credit.Treeview")
        self.daily_history_tree.heading("client", text=get_text("col_client_daily")); self.daily_history_tree.column("client", anchor="e")
        self.daily_history_tree.heading("details", text=get_text("col_details_daily")); self.daily_history_tree.column("details", anchor="e")
        self.daily_history_tree.heading("amount", text=get_text("col_amount_daily")); self.daily_history_tree.column("amount", width=100, anchor="e")
        self.daily_history_tree.tag_configure('credit', foreground=DANGER)
        self.daily_history_tree.grid(row=0, column=0, sticky="nsew")

    def create_client_history_panel(self):
        outer, title_label, card = self._create_panel(1, 5, get_text("no_client_selected"))
        self.client_history_title_label = title_label
        card.rowconfigure(0, weight=0)
        card.rowconfigure(1, weight=1)

        # Bandeau bien visible du solde total du client sélectionné : sans
        # ça, il fallait additionner soi-même les lignes de l'historique pour
        # savoir combien le client doit. Couleur selon le sens du solde,
        # comme dans la liste des clients à gauche (SUCCESS = créance pour la
        # boulangerie/le client doit, DANGER = la boulangerie doit au client).
        self.client_debt_banner = ctk.CTkLabel(
            card, text=get_text("client_total_zero_label"), font=font(18, "bold"),
            text_color=WHITE, fg_color=TEXT_SECONDARY, corner_radius=8, height=44,
        )
        self.client_debt_banner.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))

        tree_wrap = ctk.CTkFrame(card, fg_color="transparent")
        tree_wrap.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        tree_wrap.rowconfigure(0, weight=1)
        tree_wrap.columnconfigure(0, weight=1)

        self.history_tree = ttk.Treeview(tree_wrap, columns=("amount", "desc", "date"), show="headings", style="Credit.Treeview")
        self.history_tree.heading("date", text=get_text("col_date")); self.history_tree.column("date", width=150, anchor="e")
        self.history_tree.heading("desc", text=get_text("col_description")); self.history_tree.heading("amount", text=get_text("col_amount")); self.history_tree.column("amount", width=120, anchor="e")
        self.history_tree.tag_configure('gain', foreground=SUCCESS); self.history_tree.tag_configure('perte', foreground=DANGER)
        self.history_tree.grid(row=0, column=0, sticky="nsew")
        # Défilement indispensable : sans scrollbar, un client avec beaucoup
        # de transactions avait des lignes invisibles et inaccessibles.
        history_scrollbar = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=history_scrollbar.set)
        history_scrollbar.grid(row=0, column=1, sticky="ns")

        # Empilés (au lieu de côte à côte) : la colonne du milieu n'est pas
        # assez large pour que les deux libellés complets tiennent côte à
        # côte sans être coupés, même en réduisant les marges.
        action_frame = ctk.CTkFrame(card, fg_color="transparent")
        action_frame.grid(row=2, column=0, padx=12, pady=(0, 12), sticky="ew")
        # Les textes get_text(...) contiennent déjà leur icône (🚚, 💰...) —
        # ne pas en ajouter une deuxième ici.
        self.add_sale_button = ctk.CTkButton(action_frame, text=get_text("add_delivery_button"), state="disabled", command=self.add_sale_to_client, **self.btn_config, fg_color=ACCENT_DARK, hover_color=ACCENT)
        self.add_sale_button.pack(fill="x", pady=(0, 6), ipady=12)
        self.payment_button = ctk.CTkButton(action_frame, text=get_text("process_payment_button"), state="disabled", command=self.record_payment, **self.btn_config, fg_color=SUCCESS, hover_color=ACCENT_DARK)
        self.payment_button.pack(fill="x", ipady=12)

    def create_client_list_panel(self):
        outer, _, card = self._create_panel(2, (5, 10), get_text("credit_clients_list"))

        self.client_list_scroll = ctk.CTkScrollableFrame(card, fg_color="transparent")
        self.client_list_scroll.grid(row=0, column=0, sticky="nsew", padx=8, pady=(8, 4))
        self.client_list_scroll.columnconfigure(0, weight=1)

        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="ew")
        # "edit_client_title" n'a pas d'icône dans sa traduction, donc on en
        # ajoute une ; "create_private_client_button" et "delete_button" en
        # ont déjà une, on ne la double pas.
        # "Ajouter" seul sur sa ligne, puis "Modifier"/"Supprimer" côte à
        # côte en dessous : les 3 boutons ne tiennent pas sur une seule
        # ligne sans couper leur texte, même en réduisant les marges.
        ctk.CTkButton(btn_frame, text=get_text("create_private_client_button"), command=self.create_private_client, **self.btn_config, fg_color=SUCCESS, hover_color=ACCENT_DARK).pack(fill='x', pady=(0, 6), ipady=12)

        edit_delete_row = ctk.CTkFrame(btn_frame, fg_color="transparent")
        edit_delete_row.pack(fill="x")
        # "edit_client_title" n'a pas d'icône dans sa traduction, donc on en
        # ajoute une ; "delete_button" en a déjà une, on ne la double pas.
        self.edit_button = ctk.CTkButton(edit_delete_row, text="📝 " + get_text("edit_client_title"), command=self.edit_private_client, state="disabled", **self.btn_config, fg_color=ACCENT_DARK, hover_color=ACCENT)
        self.edit_button.pack(side="left", expand=True, fill='x', padx=(0, 4), ipady=12)
        self.delete_button = ctk.CTkButton(edit_delete_row, text=get_text("delete_button"), command=self.delete_private_client, state="disabled", **self.btn_config, fg_color=DANGER, hover_color=ACCENT_DARK)
        self.delete_button.pack(side="left", expand=True, fill='x', padx=(4, 0), ipady=12)

    def on_date_select(self, event=None):
        selected_date = self.cal.selection_get().strftime("%Y-%m-%d")
        self.load_daily_history(selected_date)

    def load_daily_history(self, date_str):
        for i in self.daily_history_tree.get_children(): self.daily_history_tree.delete(i)
        daily_sales = self.partner_service.get_credit_sales_for_day(date_str)
        for client, prod, qte, total in daily_sales:
            details = f"{qte}x {prod}"
            self.daily_history_tree.insert("", "end", values=(format_currency(total), details, client), tags=('credit',))

    def load_clients(self):
        """Reconstruit la liste des clients à crédit, une ligne lisible par
        client (nom à droite, montant à gauche, séparateur discret)."""
        for widget in self.client_list_scroll.winfo_children():
            widget.destroy()
        self.client_rows.clear()

        clients = self.partner_service.get_all_credit_clients()
        still_present = False
        for index, (client_id, nom, p_type, solde) in enumerate(clients):
            if client_id == self.selected_partner_id:
                still_present = True
            self._create_client_row(index, client_id, nom, p_type, solde)

        if not still_present:
            self.clear_right_panel()
        elif self.selected_partner_id is not None:
            self._highlight_selected_row()

    # Un nom de client long ne doit jamais pousser le montant hors du cadre :
    # le montant (et le type) gardent une largeur FIXE (weight=0, donc jamais
    # écrasée par le reste), seul le nom absorbe l'espace restant et se
    # tronque avec "…". IMPORTANT : le label du nom n'a PAS de largeur fixe
    # imposée — avec anchor="e", un CTkLabel dont le texte dépasse une
    # largeur fixe se met à clipper le DÉBUT du texte (le canvas interne
    # n'affiche que la portion collée au bord droit), ce qui coupait "Restaurant"
    # en "estaurant…" au lieu de tronquer proprement à la fin. En laissant le
    # label s'auto-dimensionner sur une chaîne déjà courte, aucun clipping
    # supplémentaire ne peut se produire.
    _NAME_MAX_CHARS = 12

    def _create_client_row(self, index, client_id, nom, p_type, solde):
        row = ctk.CTkFrame(self.client_list_scroll, fg_color=WHITE, corner_radius=8, border_width=0)
        row.grid(row=index * 2, column=0, sticky="ew", pady=(0, 0))
        row.columnconfigure(0, weight=0)
        row.columnconfigure(1, weight=0)
        row.columnconfigure(2, weight=1)

        amount_color = SUCCESS if solde > 0 else (DANGER if solde < 0 else TEXT_SECONDARY)
        type_affiche = self.type_reverse_map.get(p_type, p_type)
        nom_affiche = nom if len(nom) <= self._NAME_MAX_CHARS else nom[:self._NAME_MAX_CHARS].rstrip() + "…"

        ctk.CTkLabel(row, text=format_currency(solde), font=font(17, "bold"), text_color=amount_color, anchor="w", width=100).grid(row=0, column=0, sticky="w", padx=12, pady=10)
        ctk.CTkLabel(row, text=type_affiche, font=font(13), text_color=TEXT_SECONDARY, anchor="center", width=70).grid(row=0, column=1, padx=6, pady=10)
        ctk.CTkLabel(row, text=nom_affiche, font=font(17, "bold"), text_color=TEXT_PRIMARY, anchor="e").grid(row=0, column=2, sticky="e", padx=12, pady=10)

        for widget in (row,) + tuple(row.winfo_children()):
            widget.bind("<Button-1>", lambda e, cid=client_id: self._on_client_row_click(cid))

        # Léger séparateur entre les lignes.
        separator = ctk.CTkFrame(self.client_list_scroll, fg_color=BORDER, height=1)
        separator.grid(row=index * 2 + 1, column=0, sticky="ew", padx=8, pady=4)

        self.client_rows[client_id] = row

    def _highlight_selected_row(self):
        for client_id, row in self.client_rows.items():
            if client_id == self.selected_partner_id:
                # BG_CARD est trop proche du blanc pour se voir : BORDER
                # (beige plus saturé) donne un contraste net avec les
                # lignes non sélectionnées.
                row.configure(fg_color=BORDER, border_width=2, border_color=ACCENT_DARK)
            else:
                row.configure(fg_color=WHITE, border_width=0)

    def _on_client_row_click(self, client_id):
        self.selected_partner_id = client_id
        self._highlight_selected_row()
        self._load_selected_client_details()

    def _load_selected_client_details(self):
        if self.selected_partner_id is None:
            self.clear_right_panel(); return

        partner_data = execute_query("SELECT nom, type_partenaire, solde_credit FROM partenaires WHERE id=?", (self.selected_partner_id,), fetch='one')
        if not partner_data:
            self.clear_right_panel(); return
        self.selected_partner_type = partner_data[1]

        self.client_history_title_label.configure(text=get_text('client_history_title').format(name=partner_data[0]))
        self._update_debt_banner(partner_data[2] or 0)
        self.add_sale_button.configure(state="normal"); self.payment_button.configure(state="normal")

        if self.selected_partner_type == 'client_particulier':
            self.edit_button.configure(state="normal"); self.delete_button.configure(state="normal")
        else:
            self.edit_button.configure(state="disabled"); self.delete_button.configure(state="disabled")

        self.load_history()

    def _update_debt_banner(self, solde):
        """Bandeau du solde total du client sélectionné, avec le même code
        couleur que la liste des clients (voir _create_client_row)."""
        if solde > 0:
            texte = get_text("client_total_due_label").format(amount=format_currency(solde))
            couleur = SUCCESS
        elif solde < 0:
            texte = get_text("client_total_credit_label").format(amount=format_currency(abs(solde)))
            couleur = DANGER
        else:
            texte = get_text("client_total_zero_label")
            couleur = TEXT_SECONDARY
        self.client_debt_banner.configure(text=texte, fg_color=couleur)

    def refresh_selected_client(self):
        """Recharge les détails du client actuellement sélectionné (après un dialogue)."""
        if self.selected_partner_id is not None:
            self._load_selected_client_details()

    def load_history(self):
        for i in self.history_tree.get_children(): self.history_tree.delete(i)
        history_items = []
        trans_history = execute_query("SELECT date, description, montant FROM transactions WHERE partenaire_id = ? ORDER BY date DESC", (self.selected_partner_id,), fetch='all') or []
        for date, desc, montant in trans_history:
            history_items.append({'date': datetime.fromisoformat(date), 'desc': desc, 'montant': montant})

        delivery_history = execute_query("SELECT l.date_livraison, l.quantite, l.prix_vente_unitaire, p.nom FROM livraisons_clients l JOIN produits p ON l.produit_id=p.id WHERE l.partenaire_id = ?", (self.selected_partner_id,), fetch='all') or []
        for date, qte, prix, prod_name in delivery_history:
            desc = f"Vente: {qte}x {prod_name}"
            montant = qte * prix
            history_items.append({'date': datetime.fromisoformat(date), 'desc': desc, 'montant': montant})

        history_items.sort(key=lambda x: x['date'], reverse=True)
        for item in history_items:
            tag = 'gain' if item['montant'] > 0 else 'perte'
            self.history_tree.insert("", "end", values=(format_currency(item['montant']), item['desc'], item['date'].strftime('%Y-%m-%d %H:%M')), tags=(tag,))

    def clear_right_panel(self):
        self.selected_partner_id = None; self.selected_partner_type = None
        self.client_history_title_label.configure(text=get_text("no_client_selected"))
        self.client_debt_banner.configure(text=get_text("client_total_zero_label"), fg_color=TEXT_SECONDARY)
        for i in self.history_tree.get_children(): self.history_tree.delete(i)
        self.add_sale_button.configure(state="disabled"); self.payment_button.configure(state="disabled")
        self.edit_button.configure(state="disabled"); self.delete_button.configure(state="disabled")
        self._highlight_selected_row()

    def create_private_client(self):
        dialog = CreateOrEditPrivateClientDialog(self)
        if dialog.show(): self.load_clients()

    def edit_private_client(self):
        if not self.selected_partner_id or self.selected_partner_type != 'client_particulier': return
        client_data = execute_query("SELECT nom, telephone FROM partenaires WHERE id=?", (self.selected_partner_id,), fetch='one')
        client_info = {'id': self.selected_partner_id, 'nom': client_data[0], 'tel': client_data[1]}
        dialog = CreateOrEditPrivateClientDialog(self, client_info=client_info)
        if dialog.show(): self.load_clients()

    def delete_private_client(self):
        if not self.selected_partner_id or self.selected_partner_type != 'client_particulier': return
        if ask_yes_no(get_text("confirm_delete_title"), get_text("item_delete_confirm"), parent=self):
            success, message = self.partner_service.delete_private_client(self.selected_partner_id)
            if success: show_info(get_text("success"), message, parent=self); self.load_clients()
            else: show_error(get_text("error"), message, parent=self)

    def add_sale_to_client(self):
        if not self.selected_partner_id: return
        partner_data = execute_query("SELECT nom, solde_credit FROM partenaires WHERE id=?", (self.selected_partner_id,), fetch='one')
        partner_info = {'id': self.selected_partner_id, 'nom': partner_data[0]}
        dialog = AddSaleToCreditDialog(self, self.main_controller, partner_info)
        if dialog.show(): self.load_clients(); self.refresh_selected_client()

    def record_payment(self):
        if not self.selected_partner_id: return
        partner_data = execute_query("SELECT nom, solde_credit FROM partenaires WHERE id=?", (self.selected_partner_id,), fetch='one')
        dialog = RecordPaymentDialog(self, self.main_controller, self.selected_partner_id, partner_data[0], partner_data[1])
        if dialog.show(): self.load_clients(); self.refresh_selected_client()
