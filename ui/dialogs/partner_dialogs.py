# Fichier: ui/dialogs/partner_dialogs.py
# Rôle: Tarifs spéciaux d'un partenaire (le panier à crédit est dans credit_dialogs.py).

import tkinter as tk
from tkinter import ttk
from translations import get_text
from database.db_manager import execute_query
from ..components.base_toplevel import DynamicToplevel
import theme
from utils import format_currency
from ui.components.messages import avertir, succes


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
        main_frame = tk.Frame(self, bg=theme.FOND, padx=10, pady=10)
        main_frame.pack(expand=True, fill="both")

        title_text = f"{get_text('special_prices_for')} : {partenaire_nom}"
        tk.Label(main_frame, text=title_text, font=("Cairo", 20, "bold"), bg=theme.FOND, fg=theme.FONCE).pack(pady=15)

        canvas_frame = tk.Frame(main_frame)
        canvas_frame.pack(expand=True, fill="both", padx=10)
        canvas = tk.Canvas(canvas_frame, bg="white", highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="white")
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # --- LOGIQUE DYNAMIQUE ---
        if partenaire_type == 'client_pro':
            # Pour un client, on affiche les produits à vendre.
            query = "SELECT id, nom, prix FROM produits WHERE type='vente' ORDER BY nom"
            default_price_col_key = "col_default_price"
        
        elif partenaire_type == 'fournisseur':
            # Pour un fournisseur, on affiche les matières premières ET les produits de revente.
            query = "SELECT id, nom, prix_achat FROM produits WHERE type='consommation' OR origine='achete' ORDER BY nom"
            default_price_col_key = "col_default_purchase_price"
        
        else:
            query = "" 
            default_price_col_key = "col_default_price"

        produits_a_afficher = execute_query(query, fetch='all') if query else []
        # --- FIN DE LA LOGIQUE DYNAMIQUE ---

        # ... (le reste de la classe pour afficher les produits et sauvegarder ne change pas) ...
        header_frame = tk.Frame(scrollable_frame, bg=theme.BARRE, pady=5)
        header_frame.pack(fill='x')
        header_frame.columnconfigure((0, 1, 2), weight=1)
        tk.Label(header_frame, text=get_text("col_special_price"), font=("Cairo", 12, "bold"), bg=theme.BARRE, fg="white").grid(row=0, column=0)
        tk.Label(header_frame, text=get_text(default_price_col_key), font=("Cairo", 12, "bold"), bg=theme.BARRE, fg="white").grid(row=0, column=1)
        tk.Label(header_frame, text=get_text("col_product_name"), font=("Cairo", 12, "bold"), bg=theme.BARRE, fg="white").grid(row=0, column=2)

        prix_speciaux_existants = execute_query("SELECT produit_id, prix_special FROM partenaire_prix WHERE partenaire_id = ?", (self.partenaire_id,), fetch='all') or []
        prix_map = {prod_id: prix for prod_id, prix in prix_speciaux_existants}

        for prod_id, nom, prix_defaut in produits_a_afficher:
            row_frame = tk.Frame(scrollable_frame, bg="white", highlightbackground="#dfe6e9", highlightthickness=1)
            row_frame.pack(fill="x", pady=2, padx=2)
            row_frame.columnconfigure((0, 1, 2), weight=1)
            prix_special_var = tk.StringVar()
            prix_special_entry = tk.Entry(row_frame, textvariable=prix_special_var, font=("Cairo", 12, "bold"), width=12, justify="center", relief="solid", bd=1, fg=theme.ORANGE_FONCE)
            prix_special_entry.grid(row=0, column=0, pady=5)
            if prod_id in prix_map: prix_special_var.set(int(prix_map[prod_id]))
            
            prix_defaut_affiche = prix_defaut or 0
            tk.Label(row_frame, text=format_currency(prix_defaut_affiche), font=("Cairo", 12), bg="white").grid(row=0, column=1)
            tk.Label(row_frame, text=nom, font=("Cairo", 12), bg="white", anchor="e").grid(row=0, column=2, sticky="ew", padx=(0, 10))
            self.entries[prod_id] = prix_special_var

        save_button = tk.Button(main_frame, text=get_text("save_prices_button"), font=("Cairo", 14, "bold"), bg=theme.VERT, fg="white", relief="raised", bd=2, command=self.sauvegarder_prix, pady=8)
        save_button.pack(pady=15, padx=10, fill="x")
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
                avertir(self, get_text("invalid_price_warning"))
        succes(self, get_text("save_prices_success"))
        self.destroy()
