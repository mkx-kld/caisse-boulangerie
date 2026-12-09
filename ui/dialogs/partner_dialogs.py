# Fichier: ui/dialogs/partner_dialogs.py
# Rôle: Fenêtres liées aux partenaires (vente/achat à crédit, tarifs spéciaux).

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import sqlite3
from translations import get_text
from database.db_manager import execute_query, get_prix_pour_partenaire, transaction
from services.partner_service import PartnerService
from services.stock_service import verifier_stock
from ..components.stock_alert import avertir_stock
from ..components.base_toplevel import DynamicToplevel
import theme
from utils import format_currency, nombre_simple


class VenteCreditWindow(DynamicToplevel):
    def __init__(self, parent, partenaire, on_success=None):
        title = get_text("credit_sale_for").format(nom=partenaire['nom']) if partenaire['type'] == 'client_pro' else f"تسجيل شراء من {partenaire['nom']}"
        super().__init__(parent, title=title)
        
        self.parent = parent
        self.partenaire = partenaire
        self.panier = []
        self.on_success_callback = on_success

        main_frame = tk.Frame(self, bg=theme.FOND, padx=15, pady=15)
        main_frame.pack(fill="both", expand=True)
        main_frame.columnconfigure(0, weight=1); main_frame.rowconfigure(2, weight=1)
        
        form_frame_text = get_text("add_product_to_delivery") if partenaire['type'] == 'client_pro' else "إضافة منتج للشراء"
        form_frame = tk.LabelFrame(main_frame, text=f" {form_frame_text} ", font=("Cairo", 14, "bold"), bg="white", padx=10, pady=10)
        form_frame.grid(row=0, column=0, sticky="ew", pady=(0,10))
        
        if partenaire['type'] == 'client_pro':
            produits_query = "SELECT id, nom, prix FROM produits WHERE type='vente' ORDER BY nom"
        else: # fournisseur
            produits_query = "SELECT id, nom, prix_achat FROM produits WHERE type='consommation' OR origine='achete' ORDER BY nom"
            
        produits_disponibles = execute_query(produits_query, fetch='all') or []
        produit_names = [p[1] for p in produits_disponibles]
        self.produits_map = {p[1]: {'id': p[0], 'prix': p[2] or 0} for p in produits_disponibles}

        tk.Label(form_frame, text=get_text("product_label"), font=("Cairo", 12), bg="white").pack(side="right", padx=5)
        self.combo_produits = ttk.Combobox(form_frame, values=produit_names, state="readonly", justify="right", font=("Cairo", 12))
        self.combo_produits.pack(side="right", padx=5)
        self.combo_produits.bind("<<ComboboxSelected>>", self.on_produit_select)
        
        tk.Label(form_frame, text=get_text("quantity_label"), font=("Cairo", 12), bg="white").pack(side="right", padx=5)
        self.qte_entry = tk.Entry(form_frame, font=("Cairo", 12), width=8, justify="center")
        self.qte_entry.pack(side="right", padx=5)
        
        prix_label_text = get_text("special_price_label") if partenaire['type'] == 'client_pro' else "السعر:"
        tk.Label(form_frame, text=prix_label_text, font=("Cairo", 12), bg="white").pack(side="right", padx=5)
        self.prix_entry = tk.Entry(form_frame, font=("Cairo", 12, "bold"), width=10, justify="center", relief="solid", bd=1)
        self.prix_entry.pack(side="right", padx=5)
        
        tk.Button(form_frame, text="➕", font=("Cairo", 12, "bold"), bg=theme.BLEU, fg="white", command=self.ajouter_au_panier).pack(side="right", padx=10)

        panier_frame_text = get_text("delivery_list") if partenaire['type'] == 'client_pro' else "قائمة المشتريات"
        panier_frame = tk.LabelFrame(main_frame, text=f" {panier_frame_text} ", font=("Cairo", 14, "bold"), bg="white", padx=10, pady=10)
        panier_frame.grid(row=2, column=0, sticky="nsew", pady=10)
        panier_frame.rowconfigure(0, weight=1); panier_frame.columnconfigure(0, weight=1)
        
        self.panier_tree = ttk.Treeview(panier_frame, columns=("total", "prix", "qte", "nom"), show="headings")
        self.panier_tree.heading("nom", text="المنتج", anchor="e"); self.panier_tree.column("nom", anchor="e")
        self.panier_tree.heading("qte", text="الكمية", anchor="center"); self.panier_tree.column("qte", anchor="center", width=80)
        self.panier_tree.heading("prix", text="السعر", anchor="center"); self.panier_tree.column("prix", anchor="center", width=100)
        self.panier_tree.heading("total", text="المجموع", anchor="e"); self.panier_tree.column("total", anchor="e", width=120)
        self.panier_tree.grid(row=0, column=0, sticky="nsew")
        
        confirm_button_text = get_text("confirm_delivery_button") if partenaire['type'] == 'client_pro' else "✔️ تأكيد الشراء وتسجيل الدين"
        tk.Button(main_frame, text=confirm_button_text, font=("Cairo", 16, "bold"), bg=theme.VERT, fg="white", command=self.valider_operation).grid(row=3, column=0, pady=10, sticky="ew")
        self.center_window()

    def on_produit_select(self, event):
        nom_produit = self.combo_produits.get(); _=event
        if not nom_produit: return
        produit_id = self.produits_map[nom_produit]['id']
        partenaire_id = self.partenaire['id']
        self.prix_entry.delete(0, tk.END)
        # :g garde les centimes (12.5) sans afficher de zéros inutiles (12 au lieu de 12.0)
        if self.partenaire['type'] == 'client_pro':
            prix_applicable = get_prix_pour_partenaire(produit_id, partenaire_id)
            self.prix_entry.insert(0, f"{nombre_simple((prix_applicable or 0))}")
        else:
            prix_achat_defaut = self.produits_map[nom_produit].get('prix', 0)
            self.prix_entry.insert(0, f"{nombre_simple((prix_achat_defaut or 0))}")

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
        if not self.panier: messagebox.showwarning(get_text("warning"), "القائمة فارغة.", parent=self); return
        montant_total = round(sum(item['total'] for item in self.panier), 2)
        date_operation = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        user_id = self.parent.main_controller.user_id

        if self.partenaire['type'] == 'client_pro':
            confirm_msg = get_text("confirm_delivery_message").format(amount=montant_total)
            if not messagebox.askyesno(get_text("confirm"), confirm_msg, parent=self): return
            # Même logique que côté vendeur : recettes comprises, tout ou rien
            alertes = verifier_stock(self.panier)  # avant la vente ; la vente se fait quand même
            success, message = PartnerService.add_credit_sale(self.partenaire['id'], self.panier, user_id)
            if not success:
                messagebox.showerror(get_text("error"), message, parent=self); return
            if alertes:
                avertir_stock(self, alertes)
            else:
                messagebox.showinfo(get_text("success"), get_text("delivery_success_message"), parent=self)
        else: # Achat à crédit chez un fournisseur : stock + dette, pas de sortie d'argent maintenant
            confirm_msg = f"هل أنت متأكد من تسجيل شراء بمبلغ {format_currency(montant_total)}؟\nسيتم إضافة هذا المبلغ إلى دين المورد."
            if not messagebox.askyesno("تأكيد الشراء", confirm_msg, parent=self): return
            try:
                with transaction() as cur:
                    for item in self.panier:
                        cur.execute(
                            "INSERT INTO stock_entries (produit_id, quantite_ajoutee, prix_achat_unitaire, cout_total, date_ajout, user_id, partenaire_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (item['id'], item['qte'], item['prix'], round(item['total'], 2), date_operation, user_id, self.partenaire['id'])
                        )
                        cur.execute("UPDATE produits SET stock = stock + ?, prix_achat = ? WHERE id = ?", (item['qte'], item['prix'], item['id']))
                    cur.execute("UPDATE partenaires SET solde_credit = solde_credit - ? WHERE id = ?", (montant_total, self.partenaire['id']))
            except sqlite3.Error as e:
                messagebox.showerror(get_text("error"), str(e), parent=self); return
            messagebox.showinfo("نجاح", "تم تسجيل عملية الشراء بنجاح.", parent=self)
        
        if self.on_success_callback:
            self.on_success_callback()
        self.destroy()


# --- FENÊTRE DE PAIEMENT ---
# Cette classe est déjà correcte, mais incluse ici pour avoir le fichier complet.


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
                messagebox.showwarning(get_text("warning"), get_text("invalid_price_warning"), parent=self)
        messagebox.showinfo(get_text("success"), get_text("save_prices_success"), parent=self)
        self.destroy()
