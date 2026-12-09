# Fichier: ui/dialogs/stock_dialogs.py
# Rôle: Fenêtres liées au stock (transformation d'un produit en un autre).

import tkinter as tk
from tkinter import ttk
from datetime import datetime
from database.db_manager import execute_query
from ..components.base_toplevel import DynamicToplevel
from ..components.input_popups import CalculatorPopup, demander
import theme
from translations import get_text
from ui.components.messages import avertir, confirmer, erreur, succes


class TransformationStockWindow(DynamicToplevel):
    """
    Fenêtre pour transformer une quantité d'un produit de stock en un autre.
    Ex: Transformer 20 "Baguette Nature" en 20 "Pain au Sésame".
    """
    def __init__(self, parent):
        super().__init__(parent, title=get_text("transfer_title"))
        self.parent = parent
        # Récupérer le contrôleur principal pour l'ID utilisateur
        self.main_controller = self.parent.main_controller

        # Charger uniquement les produits marqués comme "produit de stock"
        stock_prods = execute_query("SELECT id, nom FROM produits WHERE gere_en_stock = 1 ORDER BY nom", fetch='all') or []
        self.stock_products_map = {name: prod_id for prod_id, name in stock_prods}
        product_names = list(self.stock_products_map.keys())

        # --- Interface ---
        tk.Label(self, text=get_text("transfer_heading"), font=("Cairo", 22, "bold"), bg=theme.FOND).pack(pady=20, padx=40)
        
        form_frame = tk.Frame(self, bg=theme.FOND, padx=20, pady=10)
        form_frame.pack(fill="x")
        form_frame.columnconfigure(1, weight=1)

        # Produit Source
        tk.Label(form_frame, text=get_text("transfer_from"), font=("Cairo", 16), bg=theme.FOND).grid(row=0, column=2, padx=10, pady=10, sticky="e")
        self.source_var = tk.StringVar()
        source_combo = ttk.Combobox(form_frame, textvariable=self.source_var, values=product_names, state="readonly", font=("Cairo", 14), justify="right")
        source_combo.grid(row=0, column=1, sticky="ew")

        # Quantité
        tk.Label(form_frame, text=get_text("transfer_qty"), font=("Cairo", 16), bg=theme.FOND).grid(row=1, column=2, padx=10, pady=10, sticky="e")
        qte_frame = tk.Frame(form_frame, bg=theme.FOND)
        qte_frame.grid(row=1, column=1, sticky="ew")
        qte_frame.columnconfigure(0, weight=1)
        self.qte_var = tk.StringVar()
        qte_entry = tk.Entry(qte_frame, textvariable=self.qte_var, font=("Cairo", 14), justify="center", relief="solid", bd=1)
        qte_entry.grid(row=0, column=0, sticky="ew")
        tk.Button(qte_frame, text="✏️", font=("Cairo", 12), command=lambda: demander(self, CalculatorPopup, self.qte_var)).grid(row=0, column=1, padx=(5,0))

        # Produit Destination
        tk.Label(form_frame, text=get_text("transfer_to"), font=("Cairo", 16), bg=theme.FOND).grid(row=2, column=2, padx=10, pady=10, sticky="e")
        self.dest_var = tk.StringVar()
        dest_combo = ttk.Combobox(form_frame, textvariable=self.dest_var, values=product_names, state="readonly", font=("Cairo", 14), justify="right")
        dest_combo.grid(row=2, column=1, sticky="ew")

        # Bouton de validation
        tk.Button(self, text=get_text("transfer_confirm_button"), font=("Cairo", 16, "bold"), bg=theme.VERT, fg="white", relief="flat", height=2, command=self.valider).pack(pady=20, padx=20, fill="x")
        
        self.center_window()

    def valider(self):
        source_name = self.source_var.get()
        dest_name = self.dest_var.get()
        qte_str = self.qte_var.get()

        # --- Validation des entrées ---
        if not all([source_name, dest_name, qte_str]):
            avertir(self, get_text("fill_all_fields_warning"), get_text("empty_fields_title"))
            return
        
        if source_name == dest_name:
            erreur(self, get_text("transfer_same_product"))
            return

        try:
            quantite = int(qte_str)
            if quantite <= 0: raise ValueError
        except ValueError:
            erreur(self, get_text("invalid_quantity_warning"))
            return

        source_id = self.stock_products_map.get(source_name)
        dest_id = self.stock_products_map.get(dest_name)

        # --- Vérification du stock disponible ---
        current_stock_res = execute_query("SELECT stock FROM produits WHERE id = ?", (source_id,), fetch='one')
        if not current_stock_res or current_stock_res[0] < quantite:
            erreur(self, get_text("transfer_stock_insufficient").format(product=source_name), get_text("stock_insufficient_title"))
            return

        # --- Exécution des requêtes ---
        if confirmer(self, get_text("transfer_confirm_message").format(qte=quantite, source=source_name, dest=dest_name), get_text("transfer_confirm_title")):
            # 1. Soustraire du stock source
            execute_query("UPDATE produits SET stock = stock - ? WHERE id = ?", (quantite, source_id))
            
            # 2. Ajouter au stock destination
            execute_query("UPDATE produits SET stock = stock + ? WHERE id = ?", (quantite, dest_id))
            
            # 3. Enregistrer la transaction pour la traçabilité
            user_id = self.main_controller.user_id
            date_trans = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            execute_query(
                "INSERT INTO stock_transformations (source_produit_id, destination_produit_id, quantite, date_transformation, user_id) VALUES (?, ?, ?, ?, ?)",
                (source_id, dest_id, quantite, date_trans, user_id)
            )

            succes(self, get_text("transfer_done"))
            self.parent.charger_donnees_page() # Rafraîchir le panneau parent
            self.destroy()
