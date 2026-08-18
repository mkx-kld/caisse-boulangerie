# Fichier: ui/sales_page/cart_panel.py
# Rôle: Affiche le panier, permet de supprimer des articles. Affiche l'historique des ventes du jour.

import customtkinter as ctk
from tkinter import ttk
from services.sales_service import SalesService
from utils import format_currency
from translations import get_text
from ..theme import WHITE, ACCENT_DARK, TEXT_PRIMARY, TEXT_SECONDARY, BORDER, SUCCESS, DANGER, CREAM_TEXT, SELECTION_BG, font
from ..components.message_dialogs import show_info, show_warning, show_error, ask_yes_no


class CartPanel(ctk.CTkFrame):
    def __init__(self, parent, controller, on_cart_update_callback):
        super().__init__(parent, fg_color=WHITE, corner_radius=12, border_width=1, border_color=BORDER, width=450)
        self.controller = controller
        self.on_cart_update = on_cart_update_callback
        self.sales_service = SalesService()
        self.panier = []
        self.mode_affichage_milieu = 'panier'

        self.grid_propagate(False)
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        self._create_widgets()
        self._toggle_view_to_cart()

    def _create_widgets(self):
        self.label_titre_milieu = ctk.CTkLabel(self, text="", font=font(28, "bold"), text_color=TEXT_PRIMARY)
        self.label_titre_milieu.grid(row=0, column=0, pady=10)

        tree_container = ctk.CTkFrame(self, fg_color="transparent")
        tree_container.grid(row=1, column=0, sticky="nsew", padx=10)
        tree_container.rowconfigure(0, weight=1)
        tree_container.columnconfigure(0, weight=1)

        style = ttk.Style(self)
        style.configure(
            "Panier.Treeview", font=("Cairo", 17), rowheight=44,
            background=WHITE, fieldbackground=WHITE, foreground=TEXT_PRIMARY, borderwidth=0,
        )
        style.map("Panier.Treeview", background=[("selected", SELECTION_BG)], foreground=[("selected", TEXT_PRIMARY)])
        # Le thème ttk "clam" (voir apply_appearance) applique correctement
        # le fond personnalisé des en-têtes : texte crème bien lisible dessus.
        style.configure(
            "Panier.Treeview.Heading", font=("Cairo", 19, "bold"),
            background=ACCENT_DARK, foreground=CREAM_TEXT, borderwidth=0,
        )
        style.map("Panier.Treeview.Heading", background=[("active", ACCENT_DARK)], foreground=[("active", CREAM_TEXT)])

        # --- Treeview pour le Panier ---
        # Ordre de gauche à droite : Total, Prix, Quantité, Produit — pour
        # une interface arabe (droite à gauche), Produit est ainsi le
        # premier lu, tout à droite. Largeurs calées sur les titres complets
        # (avec minwidth) pour qu'aucun en-tête ne soit tronqué.
        self.panier_tree = ttk.Treeview(tree_container, columns=("total", "prix", "qte", "nom"), show="headings", style="Panier.Treeview")
        self.panier_tree.heading("total", text=get_text("total_col"), anchor="e")
        self.panier_tree.column("total", width=95, minwidth=95, anchor="e", stretch=False)
        self.panier_tree.heading("prix", text=get_text("price_col"), anchor="e")
        self.panier_tree.column("prix", width=85, minwidth=85, anchor="e", stretch=False)
        self.panier_tree.heading("qte", text=get_text("quantity_col"), anchor="center")
        self.panier_tree.column("qte", width=100, minwidth=100, anchor="center", stretch=False)
        self.panier_tree.heading("nom", text=get_text("product_col"), anchor="e")
        self.panier_tree.column("nom", width=140, minwidth=120, anchor="e", stretch=True)


        # --- Treeview pour l'Historique ---
        self.historique_tree = ttk.Treeview(tree_container, columns=("details", "total", "heure"), show="headings", style="Panier.Treeview")
        # ... (les headings et columns de l'historique_tree)
        self.historique_tree.heading("heure", text=get_text("time_col"), anchor="e")
        self.historique_tree.column("heure", width=100, anchor="e")
        self.historique_tree.heading("total", text=get_text("total_label"), anchor="e")
        self.historique_tree.column("total", width=100, anchor="e")
        self.historique_tree.heading("details", text=get_text("product_col"), anchor="e")
        self.historique_tree.column("details", width=230, anchor="e")


        # --- Boutons ---
        self.panier_btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.panier_btn_frame.grid(row=2, column=0, pady=10)

        btn_panier_config = {'font': font(17, "bold"), 'corner_radius': 8, 'height': 48}
        self.btn_suppr_article = ctk.CTkButton(self.panier_btn_frame, text=get_text("delete_product_button"), fg_color=DANGER, hover_color=ACCENT_DARK, text_color=WHITE, command=self._delete_cart_item, **btn_panier_config)
        self.btn_historique = ctk.CTkButton(self.panier_btn_frame, text=get_text("daily_log_button"), fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER, command=self._toggle_view_to_history, **btn_panier_config)
        self.btn_retour_panier = ctk.CTkButton(self.panier_btn_frame, text=get_text("return_to_cart_button"), fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER, command=self._toggle_view_to_cart, **btn_panier_config)
        self.btn_suppr_vente = ctk.CTkButton(self.panier_btn_frame, text=get_text("delete_sale_button"), fg_color=DANGER, hover_color=ACCENT_DARK, text_color=WHITE, command=self._delete_sale_from_history, **btn_panier_config)

    # --- Méthodes Publiques ---
    def add_item_to_cart(self, item):
        """Ajoute un article au panier."""
        if self.mode_affichage_milieu == 'historique':
            show_warning(get_text("warning"), get_text("return_to_cart_warning"), parent=self)
            return
        self.panier.append(item)
        self._update_cart_display()

    def get_cart_items(self):
        return self.panier

    def clear_cart(self):
        self.panier.clear()
        self._update_cart_display()

    # --- Méthodes Privées ---
    def _update_cart_display(self):
        for i in self.panier_tree.get_children(): self.panier_tree.delete(i)
        total = 0
        for item in self.panier:
            total_ligne = item['prix'] * item['qte']
            self.panier_tree.insert("", "end", values=(format_currency(total_ligne), format_currency(item['prix']), item['qte'], item.get('nom_affiche', item['nom'])))
            total += total_ligne
        # Notifie le parent du nouveau total
        self.on_cart_update(total)

    def _delete_cart_item(self):
        selected_item = self.panier_tree.selection()
        if not selected_item:
            show_warning(get_text("warning"), get_text("select_item_to_delete_warning"), parent=self)
            return
        index = self.panier_tree.index(selected_item[0])
        del self.panier[index]
        self._update_cart_display()

    def _load_history(self):
        for i in self.historique_tree.get_children(): self.historique_tree.delete(i)
        historique = self.sales_service.get_daily_sales_history()
        for vente in historique:
            details = vente['details']
            # Montant reçu / monnaie rendue : absent pour les ventes
            # enregistrées avant cette fonctionnalité (valeurs NULL en base).
            if vente.get('montant_recu') is not None:
                details += (
                    f" — {get_text('received_label_short')} {format_currency(vente['montant_recu'])}"
                    f" / {get_text('change_label_short')} {format_currency(vente['monnaie_rendue'])}"
                )
            self.historique_tree.insert("", "end", iid=vente['id'], values=(details, format_currency(vente['total']), vente['heure']))

    def _delete_sale_from_history(self):
        selected_item = self.historique_tree.selection()
        if not selected_item:
            show_warning(get_text("warning"), get_text("select_sale_to_delete_warning"), parent=self)
            return
        if not ask_yes_no(get_text("confirm_delete_title"), get_text("confirm_delete_sale_message"), parent=self):
            return

        vente_id = selected_item[0]
        self.sales_service.delete_sale_from_history(vente_id)
        self._load_history()

    def _toggle_view_to_history(self):
        self.mode_affichage_milieu = 'historique'
        self.label_titre_milieu.configure(text=get_text("daily_history_title"))
        self.panier_tree.grid_remove()
        self.historique_tree.grid(row=0, column=0, sticky="nsew")
        self.btn_suppr_article.pack_forget()
        self.btn_historique.pack_forget()
        self.btn_retour_panier.pack(side="right", padx=5)
        if self.controller.main_controller.role == 'admin':
            self.btn_suppr_vente.pack(side="right", padx=5)
        self._load_history()

    def _toggle_view_to_cart(self):
        self.mode_affichage_milieu = 'panier'
        self.label_titre_milieu.configure(text=get_text("current_cart_title"))
        self.historique_tree.grid_remove()
        self.panier_tree.grid(row=0, column=0, sticky="nsew")
        self.btn_retour_panier.pack_forget()
        self.btn_suppr_vente.pack_forget()
        self.btn_suppr_article.pack(side="right", padx=5)
        self.btn_historique.pack(side="right", padx=5)
