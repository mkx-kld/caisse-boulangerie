# Fichier: ui/admin_panels/produits_panel.py
# Version 4.1 - Entièrement traduite via get_text

import tkinter as tk
import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
import os
from PIL import Image, ImageOps

from database.db_manager import execute_query, transaction
from ui.components.app_dialogs import GestionCategoriesWindow # sera déplacé dans product_dialogs
from ui.components.input_popups import CalculatorPopup, KeyboardPopup
from translations import get_text, get_display_name
from ..theme import BG_PAGE, BG_CARD, WHITE, ACCENT, ACCENT_DARK, TEXT_PRIMARY, TEXT_SECONDARY, BORDER, SUCCESS, DANGER, SELECTION_BG, font

MAX_INGREDIENTS = 4  # nombre de lignes ingrédient+quantité visibles dans le formulaire de recette

class ProduitsPanel(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=BG_PAGE, corner_radius=0)
        self.controller = controller
        self.photo_path = None
        self.selected_produit_id = None
        self.all_products_map = {}

        # Dictionnaires de traduction
        self.type_display_map = {get_text("product_type_sale"): "vente", get_text("product_type_consumption"): "consommation"}
        self.type_reverse_map = {v: k for k, v in self.type_display_map.items()}
        self.origine_display_map = {get_text("product_origin_local"): "local", get_text("product_origin_bought"): "achete"}
        self.origine_reverse_map = {v: k for k, v in self.origine_display_map.items()}
        self.mode_gestion_map = {get_text("stock_mode_permanent"): "permanent", get_text("stock_mode_daily"): "quotidien"}
        self.mode_gestion_reverse_map = {v: k for k, v in self.mode_gestion_map.items()}

        style = ttk.Style(self)
        style.configure("TEntry", font=("Cairo", 17), padding=5)
        style.configure("TCombobox", font=("Cairo", 17), padding=5)
        self.option_add('*TCombobox*Listbox.font', ('Cairo', 17))
        style.configure("Treeview", font=("Cairo", 17), rowheight=42, background=WHITE, fieldbackground=WHITE, foreground=TEXT_PRIMARY, borderwidth=0)
        style.configure("Treeview.Heading", font=("Cairo", 19, "bold"), background=ACCENT_DARK, foreground=WHITE, borderwidth=0)
        style.map('Treeview', background=[('selected', SELECTION_BG)], foreground=[('selected', TEXT_PRIMARY)])
        style.map('Treeview.Heading', background=[('active', ACCENT_DARK)])

        self.creer_widgets()
        self.charger_donnees_initiales()

    def creer_widgets(self):
        ctk.CTkLabel(self, text=get_text("products_panel_title"), font=font(32, "bold"), text_color=TEXT_PRIMARY).pack(pady=(20, 10))

        # --- Deux onglets (même style que les catégories de l'écran de
        # vente) : le formulaire prenait presque tout l'écran et écrasait la
        # liste. Chacun a maintenant toute la hauteur disponible.
        tab_bar = ctk.CTkFrame(self, fg_color="transparent")
        tab_bar.pack(pady=(0, 10))
        self.produits_tab_definitions = [
            ("form", get_text("product_form_title")),
            ("list", get_text("product_list_title_admin")),
        ]
        tab_font = font(18, "bold")
        self.produits_tab_buttons = {}
        for key, label in self.produits_tab_definitions:
            largeur = max(180, tab_font.measure(label) + 50)
            btn = ctk.CTkButton(
                tab_bar, text=label, font=tab_font, height=46, width=largeur,
                corner_radius=8, command=lambda k=key: self.show_produits_tab(k),
                fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER,
                border_width=1, border_color=BORDER,
            )
            btn.pack(side="right", padx=4)
            self.produits_tab_buttons[key] = btn

        content_area = ctk.CTkFrame(self, fg_color="transparent")
        content_area.pack(fill="both", expand=True, padx=25, pady=(0, 20))
        content_area.columnconfigure(0, weight=1)
        content_area.rowconfigure(0, weight=1)

        tab_form = ctk.CTkFrame(content_area, fg_color="transparent")
        tab_list = ctk.CTkFrame(content_area, fg_color="transparent")
        self.produits_tab_frames = {"form": tab_form, "list": tab_list}
        for frame in self.produits_tab_frames.values():
            frame.grid(row=0, column=0, sticky="nsew")

        self._creer_onglet_formulaire(tab_form)
        self._creer_onglet_liste(tab_list)

        self.show_produits_tab("form")

    def show_produits_tab(self, key):
        """Affiche l'onglet demandé et met en évidence son bouton (comme les catégories de l'écran de vente)."""
        self.produits_tab_frames[key].tkraise()
        for k, btn in self.produits_tab_buttons.items():
            if k == key:
                btn.configure(fg_color=ACCENT_DARK, text_color=WHITE, hover_color=ACCENT, border_width=0)
            else:
                btn.configure(fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1)

    def _creer_onglet_formulaire(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)

        main_form_frame = ctk.CTkFrame(parent, fg_color="transparent")
        main_form_frame.grid(row=0, column=0, sticky="new")
        main_form_frame.columnconfigure(0, weight=1)

        form_fields_frame = tk.LabelFrame(main_form_frame, text=f" {get_text('product_form_title')} ", font=("Cairo", 19, "bold"), bg=WHITE, fg=ACCENT_DARK, bd=1, relief="solid", labelanchor="ne", padx=10, pady=10)
        form_fields_frame.grid(row=0, column=0, sticky="nsew")
        form_fields_frame.columnconfigure(1, weight=1)

        self.creer_champs_formulaire(form_fields_frame)

        photo_frame = ctk.CTkFrame(main_form_frame, fg_color=WHITE, corner_radius=12, border_width=1, border_color=BORDER)
        photo_frame.grid(row=0, column=1, sticky="ns", padx=(10, 0))
        self.photo_label = tk.Label(photo_frame, text=get_text("no_photo"), font=("Cairo", 17), bg=BG_CARD, fg=TEXT_SECONDARY, width=20, height=10)
        self.photo_label.pack(padx=10, pady=10)
        ctk.CTkButton(
            photo_frame, text=get_text("choose_photo"), font=font(17, "bold"), corner_radius=8, height=44,
            fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER,
            command=self.choisir_photo,
        ).pack(padx=10, pady=(0, 10), fill="x")

        button_frame = ctk.CTkFrame(parent, fg_color="transparent")
        button_frame.grid(row=1, column=0, pady=20)
        btn_config = {'font': font(17, "bold"), 'text_color': WHITE, 'corner_radius': 8, 'width': 150, 'height': 48}
        ctk.CTkButton(button_frame, text=get_text("clear_fields_button"), fg_color=TEXT_SECONDARY, hover_color=ACCENT_DARK, **btn_config, command=self.vider_champs).pack(side="right", padx=10, ipady=12)
        ctk.CTkButton(button_frame, text=get_text("delete_selected_button"), fg_color=DANGER, hover_color=ACCENT_DARK, **btn_config, command=self.supprimer_produit).pack(side="right", padx=10, ipady=12)
        ctk.CTkButton(button_frame, text=get_text("edit_selected_button"), fg_color=ACCENT_DARK, hover_color=ACCENT, **btn_config, command=self.modifier_produit).pack(side="right", padx=10, ipady=12)
        ctk.CTkButton(button_frame, text=get_text("add_product_button"), fg_color=SUCCESS, hover_color=ACCENT_DARK, **btn_config, command=self.ajouter_produit).pack(side="right", padx=10, ipady=12)

    def _creer_onglet_liste(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)

        tree_container = tk.LabelFrame(parent, text=f" {get_text('product_list_title_admin')} ", font=("Cairo", 19, "bold"), bg=WHITE, fg=ACCENT_DARK, bd=1, relief="solid", labelanchor="ne")
        tree_container.grid(row=0, column=0, sticky="nsew")
        tree_container.rowconfigure(0, weight=1)
        tree_container.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(tree_container, columns=("composition", "stock", "prix_vente", "nom"), show="headings")
        self.tree.heading("nom", text=get_text("col_name"), anchor="e"); self.tree.column("nom", anchor="e", width=400)
        self.tree.heading("prix_vente", text=get_text("col_selling_price"), anchor="center"); self.tree.column("prix_vente", anchor="center", width=150)
        self.tree.heading("stock", text=get_text("col_stock"), anchor="center"); self.tree.column("stock", anchor="center", width=150)
        self.tree.heading("composition", text=get_text("col_composition"), anchor="e"); self.tree.column("composition", anchor="e", width=300)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.grid(row=0, column=1, sticky='ns')
        self.tree.bind("<<TreeviewSelect>>", self.on_item_select)

    def creer_champs_formulaire(self, parent):
        font_label = ("Cairo", 17); font_entry = ("Cairo", 16)
        parent.columnconfigure(1, weight=1)

        self.nom_var = tk.StringVar(); self.nom_ar_var = tk.StringVar(); self.prix_vente_var = tk.StringVar(); self.prix_achat_var = tk.StringVar()
        self.categorie_var = tk.StringVar(); self.type_var = tk.StringVar(); self.origine_var = tk.StringVar()
        self.mode_gestion_var = tk.StringVar()
        self.categories_id_map = {}  # nom affiché (bilingue) -> id de catégorie
        # Jusqu'à MAX_INGREDIENTS lignes ingrédient + quantité pour la recette.
        self.ingredient_vars = [tk.StringVar() for _ in range(MAX_INGREDIENTS)]
        self.qte_ingredient_vars = [tk.StringVar() for _ in range(MAX_INGREDIENTS)]
        self.ingredient_combos = []

        row = 0
        tk.Label(parent, text=get_text("product_name"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).grid(row=row, column=3, padx=5, pady=5, sticky="e")
        ttk.Entry(parent, textvariable=self.nom_var, font=font_entry, justify="right").grid(row=row, column=1, columnspan=2, sticky="ew", padx=5)
        ctk.CTkButton(parent, text="✏️", font=font(16), width=32, height=44, corner_radius=8, fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER, command=lambda: self.open_popup(KeyboardPopup, self.nom_var)).grid(row=row, column=0, padx=(5, 0))
        row += 1

        tk.Label(parent, text=get_text("product_name_ar"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).grid(row=row, column=3, padx=5, pady=5, sticky="e")
        ttk.Entry(parent, textvariable=self.nom_ar_var, font=font_entry, justify="right").grid(row=row, column=1, columnspan=2, sticky="ew", padx=5)
        ctk.CTkButton(parent, text="✏️", font=font(16), width=32, height=44, corner_radius=8, fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER, command=lambda: self.open_popup(KeyboardPopup, self.nom_ar_var)).grid(row=row, column=0, padx=(5, 0))
        row += 1

        tk.Label(parent, text=get_text("selling_price"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).grid(row=row, column=3, padx=5, pady=5, sticky="e")
        ttk.Entry(parent, textvariable=self.prix_vente_var, font=font_entry, justify="right").grid(row=row, column=1, columnspan=2, sticky="ew", padx=5)
        ctk.CTkButton(parent, text="✏️", font=font(16), width=32, height=44, corner_radius=8, fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER, command=lambda: self.open_popup(CalculatorPopup, self.prix_vente_var)).grid(row=row, column=0, padx=(5, 0))
        row += 1

        recette_frame = tk.LabelFrame(parent, text=f" {get_text('product_composition_title')} ", font=("Cairo", 17, "bold"), bg=WHITE, fg=ACCENT_DARK, bd=1, relief="solid", labelanchor="ne", padx=10, pady=10)
        recette_frame.grid(row=row, column=0, columnspan=4, sticky="ew", padx=5, pady=10)
        recette_frame.columnconfigure(2, weight=1)

        # En-têtes de colonnes une seule fois (au lieu de répéter les
        # libellés sur les 4 lignes) : "المكوّن" à droite (le plus important,
        # en premier en lecture RTL), "الكمية المستخدمة" à sa gauche.
        tk.Label(recette_frame, text=get_text("composed_of"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).grid(row=0, column=2, padx=5, pady=(0, 6), sticky="e")
        tk.Label(recette_frame, text=get_text("quantity_used"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).grid(row=0, column=1, padx=5, pady=(0, 6), sticky="e")

        self.ingredient_combos = []
        for i in range(MAX_INGREDIENTS):
            qte_entry = ctk.CTkEntry(
                recette_frame, textvariable=self.qte_ingredient_vars[i], font=font(16), justify="right",
                height=44, width=110, fg_color=WHITE, border_color=BORDER, text_color=TEXT_PRIMARY,
            )
            qte_entry.grid(row=i + 1, column=1, padx=5, pady=4, sticky="ew")

            ingredient_combo = ctk.CTkComboBox(
                recette_frame, variable=self.ingredient_vars[i], font=font(16), justify="right",
                height=44, state="readonly", fg_color=WHITE, border_color=BORDER, text_color=TEXT_PRIMARY,
                button_color=ACCENT, button_hover_color=ACCENT_DARK, dropdown_font=font(16),
                dropdown_fg_color=WHITE, dropdown_hover_color=SELECTION_BG, dropdown_text_color=TEXT_PRIMARY,
            )
            ingredient_combo.grid(row=i + 1, column=2, padx=5, pady=4, sticky="ew")
            self.ingredient_combos.append(ingredient_combo)
        row += 1

        tk.Label(parent, text=get_text("product_origin"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).grid(row=row, column=3, padx=5, pady=5, sticky="e")
        self.origine_combo = ttk.Combobox(parent, textvariable=self.origine_var, font=font_entry, justify="right", state="readonly", values=list(self.origine_display_map.keys()))
        self.origine_combo.grid(row=row, column=1, columnspan=2, padx=5, pady=5, sticky="ew")
        row += 1

        tk.Label(parent, text=get_text("purchase_price"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).grid(row=row, column=3, padx=5, pady=5, sticky="e")
        ttk.Entry(parent, textvariable=self.prix_achat_var, font=font_entry, justify="right").grid(row=row, column=1, columnspan=2, padx=5, pady=5, sticky="ew")
        ctk.CTkButton(parent, text="✏️", font=font(16), width=32, height=44, corner_radius=8, fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER, command=lambda: self.open_popup(CalculatorPopup, self.prix_achat_var)).grid(row=row, column=0, padx=(5, 0))
        row += 1

        tk.Label(parent, text=get_text("product_category"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).grid(row=row, column=3, padx=5, pady=5, sticky="e")
        cat_frame = ctk.CTkFrame(parent, fg_color="transparent")
        cat_frame.grid(row=row, column=1, columnspan=2, padx=5, pady=5, sticky="ew")
        cat_frame.columnconfigure(1, weight=1)
        ctk.CTkButton(cat_frame, text="⚙️", font=ctk.CTkFont(size=17), width=32, height=44, corner_radius=8, fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER, command=self.ouvrir_gestion_categories).grid(row=0, column=0, padx=(0, 10))
        self.categorie_combo = ttk.Combobox(cat_frame, textvariable=self.categorie_var, font=font_entry, justify="right", state="readonly")
        self.categorie_combo.grid(row=0, column=1, sticky="ew")
        row += 1

        tk.Label(parent, text=get_text("product_type"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).grid(row=row, column=3, padx=5, pady=5, sticky="e")
        self.type_combo = ttk.Combobox(parent, textvariable=self.type_var, font=font_entry, justify="right", state="readonly", values=list(self.type_display_map.keys()))
        self.type_combo.grid(row=row, column=1, columnspan=2, padx=5, pady=5, sticky="ew")
        row += 1

        tk.Label(parent, text=get_text("stock_management_mode"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).grid(row=row, column=3, padx=5, pady=5, sticky="e")
        self.mode_gestion_combo = ttk.Combobox(parent, textvariable=self.mode_gestion_var, font=font_entry, justify="right", state="readonly", values=list(self.mode_gestion_map.keys()))
        self.mode_gestion_combo.grid(row=row, column=1, columnspan=2, padx=5, pady=5, sticky="ew")

    def charger_donnees_initiales(self):
        self.charger_categories()
        self.charger_all_products_for_recipe()
        self.charger_produits()
        self.vider_champs()

    def charger_all_products_for_recipe(self):
        # Nom affiché selon la langue courante (repli sur le français) : sert
        # à la fois à peupler les listes déroulantes et, dans on_item_select,
        # à retrouver le nom à afficher pour un ingredient_id donné.
        all_prods = execute_query("SELECT id, nom, nom_ar FROM produits ORDER BY nom", fetch='all') or []
        self.all_products_map = {get_display_name(nom, nom_ar): prod_id for prod_id, nom, nom_ar in all_prods}
        valeurs = [get_text("no_ingredient")] + list(self.all_products_map.keys())
        for combo in self.ingredient_combos:
            combo.configure(values=valeurs)


    def charger_produits(self):
        for row in self.tree.get_children(): self.tree.delete(row)

        produits = execute_query("SELECT id, nom, nom_ar, prix, stock FROM produits ORDER BY nom", fetch='all') or []

        # Un produit peut désormais avoir plusieurs ingrédients : on les
        # regroupe par produit AVANT d'insérer dans la liste, plutôt qu'une
        # ligne par ingrédient (ce qui provoquerait un identifiant dupliqué
        # dans le Treeview dès qu'un produit a plus d'un ingrédient).
        comp_rows = execute_query(
            "SELECT comp.produit_final_id, ing.nom, ing.nom_ar, comp.quantite_ingredient "
            "FROM produit_composition comp JOIN produits ing ON comp.ingredient_id = ing.id",
            fetch='all'
        ) or []
        compositions = {}
        for prod_id, ing_nom, ing_nom_ar, ing_qte in comp_rows:
            ing_affiche = get_display_name(ing_nom, ing_nom_ar)
            compositions.setdefault(prod_id, []).append(f"{ing_qte} x {ing_affiche}")

        for prod_id, nom, nom_ar, prix, stock in produits:
            nom_affiche = get_display_name(nom, nom_ar)
            composition_text = get_text("list_separator").join(compositions.get(prod_id, []))
            self.tree.insert("", "end", iid=prod_id, values=(composition_text, stock, int(prix or 0), nom_affiche))

    def on_item_select(self, event=None):
        selection = self.tree.selection()
        if not selection: return
        self.selected_produit_id = selection[0]

        prod_query = "SELECT * FROM produits WHERE id=?"
        p = execute_query(prod_query, (self.selected_produit_id,), fetch='one')
        if not p: return

        self.vider_champs(keep_selection=True)

        self.nom_var.set(p[1])
        self.prix_achat_var.set(p[2] or "")
        self.prix_vente_var.set(p[3] or "")
        self.nom_ar_var.set(p[11] or "")

        cat_row = execute_query("SELECT nom, nom_ar FROM categories WHERE id=?", (p[5],), fetch='one')
        if cat_row: self.categorie_var.set(get_display_name(cat_row[0], cat_row[1]))

        self.type_var.set(self.type_reverse_map.get(p[6], ""))
        self.origine_var.set(self.origine_reverse_map.get(p[7], ""))
        self.photo_path = p[8]
        self.mode_gestion_var.set(self.mode_gestion_reverse_map.get(p[10], ""))

        # Charger la recette (jusqu'à MAX_INGREDIENTS lignes)
        comp_query = "SELECT ingredient_id, quantite_ingredient FROM produit_composition WHERE produit_final_id = ?"
        comp_res = execute_query(comp_query, (self.selected_produit_id,), fetch='all') or []
        for i in range(MAX_INGREDIENTS):
            if i < len(comp_res):
                ing_id, ing_qte = comp_res[i]
                ing_name = next((name for name, pid in self.all_products_map.items() if pid == ing_id), "")
                self.ingredient_vars[i].set(ing_name)
                self.qte_ingredient_vars[i].set(ing_qte)
            else:
                self.ingredient_vars[i].set(get_text("no_ingredient"))
                self.qte_ingredient_vars[i].set("")

        self.afficher_photo()

        # La liste doit servir à choisir un produit à modifier/supprimer, pas
        # seulement à le consulter : la sélection (clic ou double-clic) bascule
        # directement sur le formulaire déjà rempli, prêt à éditer.
        self.show_produits_tab("form")

    def _get_form_data(self):
        data = {}
        data['nom'] = self.nom_var.get().strip()
        data['nom_ar'] = self.nom_ar_var.get().strip()
        data['prix_vente'] = self.prix_vente_var.get().strip() or '0'
        data['prix_achat'] = self.prix_achat_var.get().strip() or '0'

        data['categorie_id'] = self.categories_id_map.get(self.categorie_var.get())

        data['type_db'] = self.type_display_map.get(self.type_var.get())
        data['origine_db'] = self.origine_display_map.get(self.origine_var.get())
        data['mode_gestion_db'] = self.mode_gestion_map.get(self.mode_gestion_var.get())

        # Données de la recette : une entrée (nom, quantité) par ligne remplie.
        data['ingredients'] = [
            (self.ingredient_vars[i].get(), self.qte_ingredient_vars[i].get().strip())
            for i in range(MAX_INGREDIENTS)
        ]

        return data

    def _save_product(self, query, params):
        """
        Enregistre le produit (INSERT ou UPDATE) et sa recette (composition)
        dans UNE SEULE transaction : soit les deux réussissent et sont
        commités ensemble, soit une erreur survient et rien n'est écrit. Un
        produit ne doit jamais pouvoir se retrouver enregistré sans sa
        recette (ex: crash entre le DELETE de l'ancienne composition et
        l'INSERT de la nouvelle).

        Retourne True si tout a été enregistré, False sinon (le formulaire
        n'est alors pas rechargé, pour que l'utilisateur puisse corriger).
        """
        data = self._get_form_data()

        # Valide TOUTES les lignes d'ingrédient AVANT de toucher la base :
        # si une quantité est invalide, on ne doit rien écrire du tout (ni
        # le produit, ni la recette), plutôt que sauvegarder le produit avec
        # une recette incomplète. Les lignes vides ou "(Aucun)" sont ignorées.
        ingredients_valides = []  # liste de (ingredient_id, quantite_float)
        for ing_name, ing_qte_str in data['ingredients']:
            if not ing_name or ing_name == get_text("no_ingredient") or not ing_qte_str:
                continue
            ing_id = self.all_products_map.get(ing_name)
            if not ing_id:
                continue
            try:
                qte_float = float(ing_qte_str)
            except ValueError:
                messagebox.showwarning(get_text("warning"), get_text("invalid_ingredient_quantity_warning"), parent=self)
                return False
            ingredients_valides.append((ing_id, qte_float))

        try:
            with transaction() as cur:
                cur.execute(query, params)
                # Pour un UPDATE, l'id est déjà connu ; pour un INSERT, on
                # récupère l'id de la ligne qui vient d'être créée.
                produit_id = self.selected_produit_id if "UPDATE" in query.upper() else cur.lastrowid

                cur.execute("DELETE FROM produit_composition WHERE produit_final_id = ?", (produit_id,))
                for ing_id, qte_float in ingredients_valides:
                    cur.execute(
                        "INSERT INTO produit_composition (produit_final_id, ingredient_id, quantite_ingredient) VALUES (?, ?, ?)",
                        (produit_id, ing_id, qte_float)
                    )
        except Exception as e:
            print(f"Erreur lors de la sauvegarde du produit: {e}")
            messagebox.showerror(get_text("error"), "Impossible de sauvegarder le produit.", parent=self)
            return False

        return True

    def ajouter_produit(self):
        data = self._get_form_data()
        if not data['nom']: messagebox.showwarning(get_text("warning"), get_text("name_required_warning"), parent=self); return
        query = "INSERT INTO produits (nom, nom_ar, prix, prix_achat, categorie_id, origine, type, mode_gestion, photo_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
        params = (data['nom'], data['nom_ar'] or None, data['prix_vente'], data['prix_achat'], data['categorie_id'], data['origine_db'], data['type_db'], data['mode_gestion_db'], self.photo_path)
        if self._save_product(query, params):
            messagebox.showinfo(get_text("success"), get_text("product_added_success"), parent=self)
            self.charger_donnees_initiales()
            self.show_produits_tab("list")

    def modifier_produit(self):
        if not self.selected_produit_id: messagebox.showwarning(get_text("warning"), get_text("select_product_to_edit_warning"), parent=self); return
        data = self._get_form_data()
        if not data['nom']: messagebox.showwarning(get_text("warning"), get_text("name_required_warning"), parent=self); return
        query = "UPDATE produits SET nom=?, nom_ar=?, prix=?, prix_achat=?, categorie_id=?, origine=?, type=?, mode_gestion=?, photo_path=? WHERE id=?"
        params = (data['nom'], data['nom_ar'] or None, data['prix_vente'], data['prix_achat'], data['categorie_id'], data['origine_db'], data['type_db'], data['mode_gestion_db'], self.photo_path, self.selected_produit_id)
        if self._save_product(query, params):
            messagebox.showinfo(get_text("success"), get_text("product_edited_success"), parent=self)
            self.charger_donnees_initiales()
            self.show_produits_tab("list")

    def vider_champs(self, keep_selection=False):
        if not keep_selection:
            self.selected_produit_id = None
            if self.tree.selection(): self.tree.selection_remove(self.tree.selection()[0])

        self.photo_path = None
        self.nom_var.set(""); self.nom_ar_var.set(""); self.prix_vente_var.set(""); self.prix_achat_var.set("")
        self.categorie_var.set(""); self.type_var.set(""); self.origine_var.set("")
        self.mode_gestion_var.set("")
        for i in range(MAX_INGREDIENTS):
            self.ingredient_vars[i].set(get_text("no_ingredient"))
            self.qte_ingredient_vars[i].set("")

        self.vider_apercu_photo()

    # --- Fonctions utilitaires (inchangées) ---
    def open_popup(self, popup_class, target_var):
        new_value = popup_class(self, initial_value=target_var.get()).show()
        if new_value is not None: target_var.set(new_value)

    def supprimer_produit(self):
        if not self.selected_produit_id: messagebox.showwarning(get_text("warning"), get_text("select_product_to_delete_warning"), parent=self); return
        if messagebox.askyesno(get_text("confirm_delete_title"), get_text("product_delete_confirm"), parent=self):
            execute_query("DELETE FROM produits WHERE id=?", (self.selected_produit_id,))
            messagebox.showinfo(get_text("success"), get_text("product_deleted_success"), parent=self)
            self.charger_donnees_initiales()

    def choisir_photo(self):
        filepath = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg")])
        if filepath: self.photo_path = filepath; self.afficher_photo()

    def afficher_photo(self):
        if self.photo_path and os.path.exists(self.photo_path):
            try:
                img = Image.open(self.photo_path); img = ImageOps.exif_transpose(img); img.thumbnail((200, 200))
                photo = ctk.CTkImage(light_image=img, size=img.size)
                self.photo_label.config(image=photo, text=""); self.photo_label.image = photo
            except Exception: self.vider_apercu_photo()
        else: self.vider_apercu_photo()

    def vider_apercu_photo(self):
        self.photo_label.config(image="", text=get_text("no_photo")); self.photo_label.image = None

    def ouvrir_gestion_categories(self):
        GestionCategoriesWindow(self)

    def charger_categories(self):
        rows = execute_query("SELECT id, nom, nom_ar FROM categories ORDER BY nom ASC", fetch='all') or []
        self.categories_id_map = {get_display_name(nom, nom_ar): cat_id for cat_id, nom, nom_ar in rows}
        self.categorie_combo['values'] = list(self.categories_id_map.keys())
