# Fichier: ui/components/app_dialogs.py
# Version 2.0 - Ajout de la fenêtre de transformation de stock

import tkinter as tk
import customtkinter as ctk
from tkinter import ttk, messagebox
from datetime import datetime
import os
from PIL import Image, ImageOps

from translations import get_text, get_display_name

# Imports depuis nos nouveaux modules
from .base_toplevel import DynamicToplevel
from .input_popups import CalculatorPopup, KeyboardPopup, CalendarPopup
from database.db_manager import execute_query, get_prix_pour_partenaire, transaction
from services.partner_service import PartnerService

from utils import format_currency
from ..theme import (
    BG_PAGE, BG_CARD, WHITE, ACCENT, ACCENT_DARK, TEXT_PRIMARY, TEXT_SECONDARY,
    BORDER, SUCCESS, DANGER, CREAM_TEXT, font,
)


# --- NOUVELLE FENÊTRE: Transformation de Stock ---
class TransformationStockWindow(DynamicToplevel):
    """
    Fenêtre pour transformer une quantité d'un produit de stock en un autre.
    Ex: Transformer 20 "Baguette Nature" en 20 "Pain au Sésame".
    """
    def __init__(self, parent):
        super().__init__(parent, title=get_text("stock_transform_title"))
        self.parent = parent
        # Récupérer le contrôleur principal pour l'ID utilisateur
        self.main_controller = self.parent.main_controller

        # Charger uniquement les produits marqués comme "produit de stock"
        stock_prods = execute_query("SELECT id, nom FROM produits WHERE gere_en_stock = 1 ORDER BY nom", fetch='all') or []
        self.stock_products_map = {name: prod_id for prod_id, name in stock_prods}
        product_names = list(self.stock_products_map.keys())

        # --- Interface ---
        ctk.CTkLabel(self, text=get_text("stock_transform_header"), font=font(26, "bold"), text_color=TEXT_PRIMARY).pack(pady=20, padx=40)

        form_frame = ctk.CTkFrame(self, fg_color="transparent")
        form_frame.pack(fill="x", padx=20, pady=10)
        form_frame.columnconfigure(1, weight=1)

        # Produit Source
        ctk.CTkLabel(form_frame, text=get_text("source_product_label"), font=font(19), text_color=TEXT_PRIMARY).grid(row=0, column=2, padx=10, pady=10, sticky="e")
        self.source_var = ctk.StringVar()
        source_combo = ttk.Combobox(form_frame, textvariable=self.source_var, values=product_names, state="readonly", font=("Cairo", 17), justify="right")
        source_combo.grid(row=0, column=1, sticky="ew")

        # Quantité
        ctk.CTkLabel(form_frame, text=get_text("quantity_to_transform_label"), font=font(19), text_color=TEXT_PRIMARY).grid(row=1, column=2, padx=10, pady=10, sticky="e")
        qte_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        qte_frame.grid(row=1, column=1, sticky="ew")
        qte_frame.columnconfigure(0, weight=1)
        self.qte_var = ctk.StringVar()
        qte_entry = ctk.CTkEntry(qte_frame, textvariable=self.qte_var, font=font(17), height=40, justify="center", corner_radius=8, border_color=BORDER, fg_color=WHITE, text_color=TEXT_PRIMARY)
        qte_entry.grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(
            qte_frame, text="✏️", font=font(16), width=36, height=44, corner_radius=8,
            fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER,
            command=lambda: self.open_popup(CalculatorPopup, self.qte_var),
        ).grid(row=0, column=1, padx=(5, 0))

        # Produit Destination
        ctk.CTkLabel(form_frame, text=get_text("dest_product_label"), font=font(19), text_color=TEXT_PRIMARY).grid(row=2, column=2, padx=10, pady=10, sticky="e")
        self.dest_var = ctk.StringVar()
        dest_combo = ttk.Combobox(form_frame, textvariable=self.dest_var, values=product_names, state="readonly", justify="right", font=("Cairo", 17))
        dest_combo.grid(row=2, column=1, sticky="ew")

        # Bouton de validation
        ctk.CTkButton(
            self, text=get_text("confirm_transfer_button"), font=font(19, "bold"), corner_radius=8, height=48,
            fg_color=SUCCESS, hover_color=ACCENT_DARK, text_color=WHITE, command=self.valider,
        ).pack(pady=20, padx=20, fill="x", ipady=16)

        self.center_window()

    def open_popup(self, popup_class, target_var):
        new_value = popup_class(self, initial_value=target_var.get()).show()
        if new_value is not None and new_value.isdigit():
            target_var.set(new_value)

    def valider(self):
        source_name = self.source_var.get()
        dest_name = self.dest_var.get()
        qte_str = self.qte_var.get()

        # --- Validation des entrées ---
        if not all([source_name, dest_name, qte_str]):
            messagebox.showwarning(get_text("empty_fields_title"), get_text("fill_all_fields_warning"), parent=self)
            return

        if source_name == dest_name:
            messagebox.showerror(get_text("error"), get_text("cannot_transfer_to_self_error"), parent=self)
            return

        try:
            quantite = int(qte_str)
            if quantite <= 0: raise ValueError
        except ValueError:
            messagebox.showerror(get_text("error"), get_text("invalid_quantity_warning"), parent=self)
            return

        source_id = self.stock_products_map.get(source_name)
        dest_id = self.stock_products_map.get(dest_name)

        # --- Vérification du stock disponible ---
        current_stock_res = execute_query("SELECT stock FROM produits WHERE id = ?", (source_id,), fetch='one')
        if not current_stock_res or current_stock_res[0] < quantite:
            messagebox.showerror(get_text("insufficient_stock_title"), get_text("insufficient_stock_for_transfer_error").format(product=source_name), parent=self)
            return

        # --- Exécution des requêtes ---
        if messagebox.askyesno(get_text("confirm_transfer_title"), get_text("confirm_transfer_message").format(qte=quantite, source=source_name, dest=dest_name), parent=self):
            user_id = self.main_controller.user_id
            date_trans = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            try:
                with transaction() as cur:
                    # 1. Soustraire du stock source
                    cur.execute("UPDATE produits SET stock = stock - ? WHERE id = ?", (quantite, source_id))
                    # 2. Ajouter au stock destination
                    cur.execute("UPDATE produits SET stock = stock + ? WHERE id = ?", (quantite, dest_id))
                    # 3. Enregistrer la transformation pour la traçabilité
                    cur.execute(
                        "INSERT INTO stock_transformations (source_produit_id, destination_produit_id, quantite, date_transformation, user_id) VALUES (?, ?, ?, ?, ?)",
                        (source_id, dest_id, quantite, date_trans, user_id)
                    )
            except Exception as e:
                print(f"Erreur lors de la transformation de stock: {e}")
                messagebox.showerror(get_text("error"), get_text("transfer_error"), parent=self)
                return

            messagebox.showinfo(get_text("success"), get_text("transfer_success"), parent=self)
            self.parent.charger_donnees_page() # Rafraîchir le panneau parent
            self.destroy()


class EmployeDetailsWindow(DynamicToplevel):
    """Fenêtre affichant les détails et l'historique de paiement d'un employé."""
    def __init__(self, parent, employe_id):
        super().__init__(parent, title=get_text("employee_details_title"))
        self.parent = parent
        self.employe_id = employe_id
        self.creer_widgets()
        self.charger_donnees()
        self.center_window()

    def creer_widgets(self):
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        main_frame.columnconfigure(0, weight=1); main_frame.rowconfigure(1, weight=1)

        info_frame = tk.LabelFrame(main_frame, text=get_text("personal_info_label"), font=("Cairo", 19, "bold"), bg=WHITE, fg=ACCENT_DARK, bd=1, relief="solid", labelanchor="ne")
        info_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        self.photo_label = tk.Label(info_frame, text=get_text("no_photo"), font=("Cairo", 16), bg=BG_CARD, fg=TEXT_SECONDARY, width=15, height=8)
        self.photo_label.grid(row=0, column=2, rowspan=4, padx=20, pady=10)
        self.nom_label = tk.Label(info_frame, text=get_text("employee_name_field").format(value=""), font=("Cairo", 17), bg=WHITE, fg=TEXT_PRIMARY, anchor="e"); self.nom_label.grid(row=0, column=1, sticky="e", padx=10)
        self.poste_label = tk.Label(info_frame, text=get_text("employee_position_field").format(value=""), font=("Cairo", 17), bg=WHITE, fg=TEXT_PRIMARY, anchor="e"); self.poste_label.grid(row=1, column=1, sticky="e", padx=10)
        self.salaire_label = tk.Label(info_frame, text=get_text("employee_salary_field").format(value=""), font=("Cairo", 17), bg=WHITE, fg=TEXT_PRIMARY, anchor="e"); self.salaire_label.grid(row=2, column=1, sticky="e", padx=10)
        self.certificat_label = tk.Label(info_frame, text=get_text("employee_cert_field").format(value=""), font=("Cairo", 17), bg=WHITE, fg=TEXT_PRIMARY, anchor="e"); self.certificat_label.grid(row=3, column=1, sticky="e", padx=10)

        hist_frame = tk.LabelFrame(main_frame, text=get_text("payment_history_label"), font=("Cairo", 19, "bold"), bg=WHITE, fg=ACCENT_DARK, bd=1, relief="solid", labelanchor="ne")
        hist_frame.grid(row=1, column=0, sticky="nsew"); hist_frame.rowconfigure(0, weight=1); hist_frame.columnconfigure(0, weight=1)
        tree = ttk.Treeview(hist_frame, columns=("commentaire", "date", "montant"), show="headings", style="Employes.Treeview")
        tree.heading("montant", text=get_text("col_amount")); tree.column("montant", anchor="center", width=150)
        tree.heading("date", text=get_text("col_date")); tree.column("date", anchor="center", width=200)
        tree.heading("commentaire", text=get_text("col_comment")); tree.column("commentaire", anchor="e")
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        nom_employe_res = execute_query("SELECT nom FROM employes WHERE id=?", (self.employe_id,), fetch='one')
        if not nom_employe_res: return
        nom_employe = nom_employe_res[0]

        # NB: le préfixe "دفع راتب:" est le format de description enregistré en base
        # par expenses_management_frame.py — indépendant de la langue de l'interface.
        paiements = execute_query("SELECT montant, date, description FROM transactions WHERE type_transaction='Salaire' AND description LIKE ? ORDER BY date DESC", (f"%{nom_employe}%",), fetch='all') or []
        for montant, date, commentaire in paiements:
            date_formattee = datetime.fromisoformat(date).strftime('%Y-%m-%d %H:%M')
            commentaire_propre = commentaire.replace(f"دفع راتب: {nom_employe}", "").strip("- ")
            tree.insert("", tk.END, values=(commentaire_propre, date_formattee, f"{abs(int(montant))} {get_text('currency_symbol')}"))

    def charger_donnees(self):
        employe_data = execute_query("SELECT nom, poste, salaire, photo_path, date_certificat FROM employes WHERE id=?", (self.employe_id,), fetch='one')
        if not employe_data: self.destroy(); return

        nom, poste, salaire, photo_path, date_cert = employe_data
        self.nom_label.config(text=get_text("employee_name_field").format(value=nom))
        self.poste_label.config(text=get_text("employee_position_field").format(value=poste))
        self.salaire_label.config(text=get_text("employee_salary_field").format(value=f"{int(salaire or 0)} {get_text('currency_symbol')}"))
        self.certificat_label.config(text=get_text("employee_cert_field").format(value=date_cert or get_text("cert_date_not_set")))

        if photo_path and os.path.exists(photo_path):
            try:
                img = Image.open(photo_path); img = ImageOps.exif_transpose(img); img.thumbnail((150, 150))
                photo = ctk.CTkImage(light_image=img, size=img.size)
                self.photo_label.config(image=photo, text=""); self.photo_label.image = photo
            except Exception: pass

class GestionCategoriesWindow(DynamicToplevel):
    """Fenêtre pour gérer les catégories de produits."""
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title(get_text("categories_management_title"))
        self.geometry("500x600")
        self.configure(fg_color=BG_PAGE)
        self.transient(parent)
        self.grab_set()

        ctk.CTkLabel(self, text=get_text("categories_management_title"), font=font(26, "bold"), text_color=TEXT_PRIMARY).pack(pady=20)

        list_frame = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=12, border_width=1, border_color=BORDER)
        list_frame.pack(pady=10, padx=20, fill="both", expand=True)

        self.listbox = tk.Listbox(list_frame, font=("Cairo", 19), justify="right", height=10, bg=WHITE, fg=TEXT_PRIMARY, relief="flat", selectbackground=ACCENT, selectforeground=WHITE, highlightthickness=0)
        self.listbox.pack(side="right", fill="both", expand=True, padx=(0, 10), pady=10)

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="left", fill="y", pady=10)

        form_frame = ctk.CTkFrame(self, fg_color="transparent")
        form_frame.pack(pady=10, padx=20, fill="x")

        ctk.CTkLabel(form_frame, text=get_text("category_name_label"), font=font(19), text_color=TEXT_PRIMARY).pack(anchor="e")

        # --- Ajout du clavier virtuel ---
        entry_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        entry_frame.pack(fill="x", pady=5)
        entry_frame.columnconfigure(0, weight=1)

        self.entry_var = ctk.StringVar()
        self.entry_categorie = ctk.CTkEntry(entry_frame, textvariable=self.entry_var, font=font(19), height=40, justify="right", corner_radius=8, border_color=BORDER, fg_color=WHITE, text_color=TEXT_PRIMARY)
        self.entry_categorie.grid(row=0, column=0, sticky="ew")

        ctk.CTkButton(
            entry_frame, text="✏️", font=font(17), width=36, height=44, corner_radius=8,
            fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER,
            command=self.open_keyboard,
        ).grid(row=0, column=1, padx=(5, 0))
        # --- FIN DE LA MODIFICATION ---

        ctk.CTkLabel(form_frame, text=get_text("category_name_ar_label"), font=font(19), text_color=TEXT_PRIMARY).pack(anchor="e", pady=(8, 0))

        entry_ar_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        entry_ar_frame.pack(fill="x", pady=5)
        entry_ar_frame.columnconfigure(0, weight=1)

        self.entry_ar_var = ctk.StringVar()
        self.entry_categorie_ar = ctk.CTkEntry(entry_ar_frame, textvariable=self.entry_ar_var, font=font(19), height=40, justify="right", corner_radius=8, border_color=BORDER, fg_color=WHITE, text_color=TEXT_PRIMARY)
        self.entry_categorie_ar.grid(row=0, column=0, sticky="ew")

        ctk.CTkButton(
            entry_ar_frame, text="✏️", font=font(17), width=36, height=44, corner_radius=8,
            fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER,
            command=self.open_keyboard_ar,
        ).grid(row=0, column=1, padx=(5, 0))

        button_container = ctk.CTkFrame(form_frame, fg_color="transparent")
        button_container.pack(pady=10)

        btn_config = {'font': font(16, "bold"), 'text_color': WHITE, 'corner_radius': 8, 'height': 44}

        ctk.CTkButton(button_container, text=get_text("add_button"), fg_color=SUCCESS, hover_color=ACCENT_DARK, **btn_config, command=self.ajouter).pack(side="right", padx=5, ipady=10)
        ctk.CTkButton(button_container, text=get_text("edit_button_short"), fg_color=ACCENT_DARK, hover_color=ACCENT, **btn_config, command=self.renommer).pack(side="right", padx=5, ipady=10)
        ctk.CTkButton(button_container, text=get_text("delete_button"), fg_color=DANGER, hover_color=ACCENT_DARK, **btn_config, command=self.supprimer).pack(side="right", padx=5, ipady=10)

        self.listbox.bind("<<ListboxSelect>>", self.on_select)
        self.charger_categories()
        self.center_window()
        self.protocol("WM_DELETE_WINDOW", self.fermer)

    def open_keyboard(self):
        """Ouvre le clavier virtuel pour l'entrée de catégorie."""
        new_value = KeyboardPopup(self, initial_value=self.entry_var.get()).show()
        if new_value is not None:
            self.entry_var.set(new_value)

    def open_keyboard_ar(self):
        """Ouvre le clavier virtuel pour le nom arabe de la catégorie."""
        new_value = KeyboardPopup(self, initial_value=self.entry_ar_var.get()).show()
        if new_value is not None:
            self.entry_ar_var.set(new_value)

    def charger_categories(self):
        self.listbox.delete(0, tk.END)
        # Nom français : identifiant interne inchangé (clé unique, sert aux
        # requêtes ci-dessous) ; le nom arabe n'est que de l'affichage.
        # self.categories_data garde les deux, dans le même ordre que la liste.
        categories = execute_query("SELECT nom, nom_ar FROM categories ORDER BY nom ASC", fetch='all') or []
        self.categories_data = categories
        for nom, nom_ar in categories:
            self.listbox.insert(tk.END, get_display_name(nom, nom_ar))

    def on_select(self, event=None):
        selection = self.listbox.curselection()
        if selection:
            nom, nom_ar = self.categories_data[selection[0]]
            self.entry_var.set(nom)
            self.entry_ar_var.set(nom_ar or "")

    def ajouter(self):
        nouveau_nom = self.entry_var.get().strip()
        nouveau_nom_ar = self.entry_ar_var.get().strip()
        if not nouveau_nom: messagebox.showwarning(get_text("warning"), get_text("category_name_empty_error"), parent=self); return
        if execute_query("SELECT id FROM categories WHERE nom = ?", (nouveau_nom,), fetch='one'): messagebox.showerror(get_text("error"), get_text("category_already_exists_error"), parent=self); return
        execute_query("INSERT INTO categories (nom, nom_ar) VALUES (?, ?)", (nouveau_nom, nouveau_nom_ar or None))
        self.charger_categories()
        self.entry_var.set(""); self.entry_ar_var.set("")

    def renommer(self):
        selection = self.listbox.curselection()
        if not selection: messagebox.showwarning(get_text("warning"), get_text("select_category_to_edit_warning"), parent=self); return
        ancien_nom, _ = self.categories_data[selection[0]]
        nouveau_nom = self.entry_var.get().strip()
        nouveau_nom_ar = self.entry_ar_var.get().strip()
        if not nouveau_nom: messagebox.showwarning(get_text("warning"), get_text("category_name_empty_error"), parent=self); return
        if nouveau_nom != ancien_nom and execute_query("SELECT id FROM categories WHERE nom = ?", (nouveau_nom,), fetch='one'): messagebox.showerror(get_text("error"), get_text("category_name_used_error"), parent=self); return
        execute_query("UPDATE categories SET nom = ?, nom_ar = ? WHERE nom = ?", (nouveau_nom, nouveau_nom_ar or None, ancien_nom))
        self.charger_categories()
        self.entry_var.set(""); self.entry_ar_var.set("")

    def supprimer(self):
        selection = self.listbox.curselection()
        if not selection: messagebox.showwarning(get_text("warning"), get_text("select_category_to_delete_warning"), parent=self); return
        nom_a_supprimer, _ = self.categories_data[selection[0]]
        nom_affiche = self.listbox.get(selection[0])
        if messagebox.askyesno(get_text("confirm_delete_title"), get_text("delete_category_confirm").format(name=nom_affiche), parent=self):
            execute_query("DELETE FROM categories WHERE nom = ?", (nom_a_supprimer,))
            self.charger_categories()
            self.entry_var.set(""); self.entry_ar_var.set("")

    def fermer(self):
        self.parent.charger_donnees_initiales()
        self.destroy()


# --- FENÊTRE D'ACHAT/VENTE À CRÉDIT ---
# Cette classe est maintenant corrigée pour bien enregistrer les achats
class VenteCreditWindow(DynamicToplevel):
    def __init__(self, parent, partenaire, on_success=None):
        title = get_text("credit_sale_for").format(nom=partenaire['nom']) if partenaire['type'] == 'client_pro' else get_text("purchase_registration_for").format(name=partenaire['nom'])
        super().__init__(parent, title=title)

        self.parent = parent
        self.partenaire = partenaire
        self.panier = []
        self.on_success_callback = on_success

        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=15, pady=15)
        main_frame.columnconfigure(0, weight=1); main_frame.rowconfigure(2, weight=1)

        form_frame_text = get_text("add_product_to_delivery") if partenaire['type'] == 'client_pro' else get_text("add_product_to_purchase")
        form_frame = tk.LabelFrame(main_frame, text=f" {form_frame_text} ", font=("Cairo", 17, "bold"), bg=WHITE, fg=ACCENT_DARK, bd=1, relief="solid", labelanchor="ne")
        form_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        if partenaire['type'] == 'client_pro':
            produits_query = "SELECT id, nom, prix FROM produits WHERE type='vente' ORDER BY nom"
        else: # fournisseur
            produits_query = "SELECT id, nom, prix_achat FROM produits WHERE type='consommation' OR origine='achete' ORDER BY nom"

        produits_disponibles = execute_query(produits_query, fetch='all') or []
        produit_names = [p[1] for p in produits_disponibles]
        self.produits_map = {p[1]: {'id': p[0], 'prix': p[2] or 0} for p in produits_disponibles}

        tk.Label(form_frame, text=get_text("product_label"), font=("Cairo", 16), bg=WHITE, fg=TEXT_PRIMARY).pack(side="right", padx=5, pady=8)
        self.combo_produits = ttk.Combobox(form_frame, values=produit_names, state="readonly", justify="right", font=("Cairo", 16))
        self.combo_produits.pack(side="right", padx=5, pady=8)
        self.combo_produits.bind("<<ComboboxSelected>>", self.on_produit_select)

        tk.Label(form_frame, text=get_text("quantity_label"), font=("Cairo", 16), bg=WHITE, fg=TEXT_PRIMARY).pack(side="right", padx=5, pady=8)
        self.qte_entry = tk.Entry(form_frame, font=("Cairo", 16), width=8, justify="center", relief="solid", bd=1)
        self.qte_entry.pack(side="right", padx=5, pady=8)

        prix_label_text = get_text("special_price_label") if partenaire['type'] == 'client_pro' else get_text("price_label_short")
        tk.Label(form_frame, text=prix_label_text, font=("Cairo", 16), bg=WHITE, fg=TEXT_PRIMARY).pack(side="right", padx=5, pady=8)
        self.prix_entry = tk.Entry(form_frame, font=("Cairo", 16, "bold"), width=10, justify="center", relief="solid", bd=1)
        self.prix_entry.pack(side="right", padx=5, pady=8)

        ctk.CTkButton(
            form_frame, text="➕", font=font(16, "bold"), width=36, height=44, corner_radius=8,
            fg_color=ACCENT_DARK, hover_color=ACCENT, text_color=WHITE, command=self.ajouter_au_panier,
        ).pack(side="right", padx=10, pady=8)

        panier_frame_text = get_text("delivery_list") if partenaire['type'] == 'client_pro' else get_text("purchase_list")
        panier_frame = tk.LabelFrame(main_frame, text=f" {panier_frame_text} ", font=("Cairo", 17, "bold"), bg=WHITE, fg=ACCENT_DARK, bd=1, relief="solid", labelanchor="ne")
        panier_frame.grid(row=2, column=0, sticky="nsew", pady=10)
        panier_frame.rowconfigure(0, weight=1); panier_frame.columnconfigure(0, weight=1)

        self.panier_tree = ttk.Treeview(panier_frame, columns=("total", "prix", "qte", "nom"), show="headings")
        self.panier_tree.heading("nom", text=get_text("product_col"), anchor="e"); self.panier_tree.column("nom", anchor="e")
        self.panier_tree.heading("qte", text=get_text("quantity_col"), anchor="center"); self.panier_tree.column("qte", anchor="center", width=80)
        self.panier_tree.heading("prix", text=get_text("price_col"), anchor="center"); self.panier_tree.column("prix", anchor="center", width=100)
        self.panier_tree.heading("total", text=get_text("total_col"), anchor="e"); self.panier_tree.column("total", anchor="e", width=120)
        self.panier_tree.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        confirm_button_text = get_text("confirm_delivery_button") if partenaire['type'] == 'client_pro' else get_text("confirm_purchase_and_debt")
        ctk.CTkButton(
            main_frame, text=confirm_button_text, font=font(19, "bold"), corner_radius=8, height=48,
            fg_color=SUCCESS, hover_color=ACCENT_DARK, text_color=WHITE, command=self.valider_operation,
        ).grid(row=3, column=0, pady=10, sticky="ew", ipady=14)
        self.center_window()

    def on_produit_select(self, event):
        nom_produit = self.combo_produits.get(); _=event
        if not nom_produit: return
        produit_id = self.produits_map[nom_produit]['id']
        partenaire_id = self.partenaire['id']
        self.prix_entry.delete(0, tk.END)
        if self.partenaire['type'] == 'client_pro':
            prix_applicable = get_prix_pour_partenaire(produit_id, partenaire_id)
            self.prix_entry.insert(0, str(int(prix_applicable or 0)))
        else:
            prix_achat_defaut = self.produits_map[nom_produit].get('prix', 0)
            self.prix_entry.insert(0, str(int(prix_achat_defaut)))

    def ajouter_au_panier(self):
        nom = self.combo_produits.get(); qte_str = self.qte_entry.get(); prix_str = self.prix_entry.get()
        if not all([nom, qte_str, prix_str]): messagebox.showerror(get_text("error"), get_text("fill_all_fields_warning"), parent=self); return
        try:
            qte = int(qte_str); prix = float(prix_str)
            if qte <= 0 or prix < 0: raise ValueError
        except ValueError: messagebox.showerror(get_text("error"), get_text("invalid_amount_warning"), parent=self); return
        produit_id = self.produits_map[nom]['id']
        total_ligne = qte * prix
        self.panier.append({'id': produit_id, 'nom': nom, 'qte': qte, 'prix': prix, 'total': total_ligne})
        self.panier_tree.insert("", "end", values=(f"{total_ligne:.2f}", f"{prix:.2f}", qte, nom))
        self.combo_produits.set(''); self.qte_entry.delete(0, tk.END); self.prix_entry.delete(0, tk.END)

    def valider_operation(self):
        if not self.panier: messagebox.showwarning(get_text("warning"), get_text("list_empty_warning"), parent=self); return
        montant_total = sum(item['total'] for item in self.panier)
        date_operation = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        if self.partenaire['type'] == 'client_pro':
            confirm_msg = get_text("confirm_delivery_message").format(amount=montant_total)
            if not messagebox.askyesno(get_text("confirm"), confirm_msg, parent=self): return
            # Réutilise la même logique atomique et compatible produits composés
            # que le reste de l'application (une seule source de vérité pour le stock).
            user_id = self.parent.main_controller.user_id
            success, message = PartnerService.add_credit_sale(self.partenaire['id'], self.panier, user_id)
            if not success:
                messagebox.showerror(get_text("error"), message, parent=self)
                return
            messagebox.showinfo(get_text("success"), get_text("delivery_success_message"), parent=self)
        else: # Achat
            confirm_msg = get_text("confirm_purchase_message").format(amount=f"{montant_total:.2f} {get_text('currency_symbol')}")
            if not messagebox.askyesno(get_text("confirm_purchase_title"), confirm_msg, parent=self): return
            user_id = self.parent.main_controller.user_id
            try:
                with transaction() as cur:
                    for item in self.panier:
                        cur.execute(
                            "INSERT INTO stock_entries (produit_id, quantite_ajoutee, prix_achat_unitaire, cout_total, date_ajout, user_id, partenaire_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (item['id'], item['qte'], item['prix'], item['total'], date_operation, user_id, self.partenaire['id'])
                        )
                        cur.execute("UPDATE produits SET stock = stock + ? WHERE id = ?", (item['qte'], item['id']))
                    cur.execute("UPDATE partenaires SET solde_credit = solde_credit - ? WHERE id = ?", (montant_total, self.partenaire['id']))
            except Exception as e:
                print(f"Erreur lors de l'enregistrement de l'achat fournisseur: {e}")
                messagebox.showerror(get_text("error"), get_text("purchase_record_error"), parent=self)
                return
            messagebox.showinfo(get_text("success"), get_text("purchase_record_success"), parent=self)

        if self.on_success_callback:
            self.on_success_callback()
        self.destroy()


class NotificationsWindow(DynamicToplevel):
    """Fenêtre affichant les notifications importantes (certificats, etc.)."""
    def __init__(self, parent, notifications):
        super().__init__(parent, modal=False)
        self.title(get_text("notifications_title"))
        self.configure(fg_color=BG_PAGE)
        self.transient(parent); self.resizable(False, False)

        ctk.CTkLabel(self, text=get_text("notifications_header"), font=font(26, "bold"), text_color=TEXT_PRIMARY).pack(pady=(20, 10), padx=20)

        # Liste défilante : quel que soit le nombre d'employés en alerte en
        # même temps, le bouton de fermeture ci-dessous reste toujours
        # visible et accessible (la fenêtre modale ne peut jamais rester
        # bloquée avec des notifications hors champ et impossibles à fermer).
        list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        for notif in notifications:
            notif_frame = ctk.CTkFrame(list_frame, fg_color=WHITE, corner_radius=12, border_width=1, border_color=BORDER)
            notif_frame.pack(pady=8, fill="x")
            icon = "⚠️" if notif['type'] == 'expiree' else "🔔"
            icon_color = DANGER if notif['type'] == 'expiree' else ACCENT
            ctk.CTkLabel(notif_frame, text=icon, font=ctk.CTkFont(size=28), text_color=icon_color).pack(side="right", padx=15, pady=10)
            text_frame = ctk.CTkFrame(notif_frame, fg_color="transparent")
            text_frame.pack(side="right", fill="x", expand=True, pady=10)
            ctk.CTkLabel(text_frame, text=get_text(notif['titre']), font=font(19, "bold"), text_color=TEXT_PRIMARY, anchor="e").pack(fill="x")
            ctk.CTkLabel(text_frame, text=get_text("employee_field").format(name=notif['nom']), font=font(17), text_color=TEXT_PRIMARY, anchor="e").pack(fill="x")
            ctk.CTkLabel(text_frame, text=get_text(notif['details_key']).format(days=notif['jours']), font=font(16, slant="italic"), text_color=TEXT_SECONDARY, anchor="e").pack(fill="x")

        ctk.CTkButton(
            self, text=get_text("acknowledge_button"), font=font(17, "bold"), corner_radius=8, height=48,
            fg_color=ACCENT_DARK, hover_color=ACCENT, text_color=WHITE, command=self.destroy, width=200,
        ).pack(pady=20, ipady=14)

        self.center_window(notifications)

    def center_window(self, notifications):
        self.update_idletasks()
        width = 600
        height = 150 + (len(notifications) * 100)
        if height > 700: height = 700
        parent_x = self.master.winfo_x(); parent_y = self.master.winfo_y()
        parent_width = self.master.winfo_width(); parent_height = self.master.winfo_height()
        x = parent_x + (parent_width // 2) - (width // 2)
        y = parent_y + (parent_height // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class GererTarifsPartenaireWindow(DynamicToplevel):
    """
    Fenêtre pour définir des prix spéciaux pour un partenaire.
    Affiche les produits pertinents selon que le partenaire
    est un client (produits de vente) ou un fournisseur (tous produits achetables).
    """
    def __init__(self, parent, partenaire_id, partenaire_nom, partenaire_type):
        super().__init__(parent, title=get_text("manage_prices_title"))
        self.partenaire_id = partenaire_id
        self.entries = {}

        # ... (le reste de l'interface graphique ne change pas) ...
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(expand=True, fill="both", padx=10, pady=10)

        title_text = f"{get_text('special_prices_for')} : {partenaire_nom}"
        ctk.CTkLabel(main_frame, text=title_text, font=font(24, "bold"), text_color=TEXT_PRIMARY).pack(pady=15)

        canvas_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        canvas_frame.pack(expand=True, fill="both", padx=10)
        canvas = tk.Canvas(canvas_frame, bg=WHITE, highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=WHITE)
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # --- LOGIQUE DYNAMIQUE ---
        if partenaire_type == 'client_pro':
            # Pour un client, on affiche les produits à vendre.
            query = "SELECT id, nom, nom_ar, prix FROM produits WHERE type='vente' ORDER BY nom"
            default_price_col_key = "col_default_price"

        elif partenaire_type == 'fournisseur':
            # Pour un fournisseur, on affiche les matières premières ET les produits de revente.
            query = "SELECT id, nom, nom_ar, prix_achat FROM produits WHERE type='consommation' OR origine='achete' ORDER BY nom"
            default_price_col_key = "col_default_purchase_price"

        else:
            query = ""
            default_price_col_key = "col_default_price"

        produits_a_afficher = execute_query(query, fetch='all') if query else []
        # --- FIN DE LA LOGIQUE DYNAMIQUE ---

        # ... (le reste de la classe pour afficher les produits et sauvegarder ne change pas) ...
        header_frame = tk.Frame(scrollable_frame, bg=ACCENT_DARK, pady=5)
        header_frame.pack(fill='x')
        header_frame.columnconfigure((0, 1, 2), weight=1)
        tk.Label(header_frame, text=get_text("col_special_price"), font=("Cairo", 16, "bold"), bg=ACCENT_DARK, fg=CREAM_TEXT).grid(row=0, column=0)
        tk.Label(header_frame, text=get_text(default_price_col_key), font=("Cairo", 16, "bold"), bg=ACCENT_DARK, fg=CREAM_TEXT).grid(row=0, column=1)
        tk.Label(header_frame, text=get_text("col_product_name"), font=("Cairo", 16, "bold"), bg=ACCENT_DARK, fg=CREAM_TEXT).grid(row=0, column=2)

        prix_speciaux_existants = execute_query("SELECT produit_id, prix_special FROM partenaire_prix WHERE partenaire_id = ?", (self.partenaire_id,), fetch='all') or []
        prix_map = {prod_id: prix for prod_id, prix in prix_speciaux_existants}

        for prod_id, nom, nom_ar, prix_defaut in produits_a_afficher:
            row_frame = tk.Frame(scrollable_frame, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
            row_frame.pack(fill="x", pady=2, padx=2)
            row_frame.columnconfigure((0, 1, 2), weight=1)
            prix_special_var = tk.StringVar()
            prix_special_entry = tk.Entry(row_frame, textvariable=prix_special_var, font=("Cairo", 16, "bold"), width=12, justify="center", relief="solid", bd=1, fg=ACCENT)
            prix_special_entry.grid(row=0, column=0, pady=5)
            if prod_id in prix_map: prix_special_var.set(int(prix_map[prod_id]))

            prix_defaut_affiche = prix_defaut or 0
            tk.Label(row_frame, text=f"{int(prix_defaut_affiche)} {get_text('currency_symbol')}", font=("Cairo", 16), bg=WHITE, fg=TEXT_PRIMARY).grid(row=0, column=1)
            tk.Label(row_frame, text=get_display_name(nom, nom_ar), font=("Cairo", 16), bg=WHITE, fg=TEXT_PRIMARY, anchor="e").grid(row=0, column=2, sticky="ew", padx=(0, 10))
            self.entries[prod_id] = prix_special_var

        save_button = ctk.CTkButton(
            main_frame, text=get_text("save_prices_button"), font=font(17, "bold"), corner_radius=8, height=48,
            fg_color=SUCCESS, hover_color=ACCENT_DARK, text_color=WHITE, command=self.sauvegarder_prix,
        )
        save_button.pack(pady=15, padx=10, fill="x", ipady=14)
        self.geometry("700x600")
        self.center_window()

    def sauvegarder_prix(self):
        for produit_id, prix_var in self.entries.items():
            prix_special_str = prix_var.get().strip()
            if not prix_special_str:
                execute_query("DELETE FROM partenaire_prix WHERE partenaire_id = ? AND produit_id = ?", (self.partenaire_id, produit_id))
                continue
            try:
                prix_special = float(prix_special_str)
                execute_query("INSERT OR REPLACE INTO partenaire_prix (partenaire_id, produit_id, prix_special) VALUES (?, ?, ?)", (self.partenaire_id, produit_id, prix_special))
            except ValueError:
                messagebox.showwarning(get_text("warning"), get_text("invalid_price_warning"), parent=self)
        messagebox.showinfo(get_text("success"), get_text("save_prices_success"), parent=self)
        self.destroy()
