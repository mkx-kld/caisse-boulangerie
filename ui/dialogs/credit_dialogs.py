# Fichier: ui/dialogs/credit_dialogs.py
# AMÉLIORATIONS : Titres traduits, boutons plus grands, claviers virtuels ajoutés.

import tkinter as tk
from tkinter import ttk
from database.db_manager import execute_query, get_prix_pour_partenaire
from translations import get_text
from services.partner_service import PartnerService
from ..components.base_toplevel import DynamicToplevel
from ..components.input_popups import KeyboardPopup, CalculatorPopup, demander
from utils import format_currency, lire_nombre, nombre_simple
from services.stock_service import verifier_stock
from ..components.stock_alert import avertir_stock
import theme
from ui.components.messages import avertir, confirmer, erreur, succes
from ui.components.style import bouton, bouton_clair, carte, tableau, titre
from services.expense_service import ExpenseService

class CreateOrEditPrivateClientDialog(DynamicToplevel):
    def __init__(self, parent, client_info=None):
        self.client_info = client_info
        # Le titre est maintenant traduit
        title_key = "edit_client_title" if client_info else "create_private_client_button"
        super().__init__(parent, title=get_text(title_key))
        
        self.partner_service = PartnerService()
        # Style pour les boutons plus grands et lisibles
        btn_config = {'font': ("Cairo", 14, "bold"), 'relief': 'flat', 'fg': 'white', 'pady': 10}

        tk.Label(self, text=get_text("partner_name_label"), font=("Cairo", 14), bg=theme.FOND).pack(pady=(15,0))
        name_frame = tk.Frame(self, bg=theme.FOND); name_frame.pack(padx=20, pady=5, fill='x')
        self.nom_var = tk.StringVar(value=client_info['nom'] if client_info else "")
        tk.Entry(name_frame, textvariable=self.nom_var, font=("Cairo", 14), justify="right").pack(side='right', expand=True, fill='x')
        # Ajout du clavier virtuel
        tk.Button(name_frame, text="✏️", font=("Arial", 12), command=lambda: demander(self, KeyboardPopup, self.nom_var)).pack(side='right', padx=(0,5))

        tk.Label(self, text=get_text("partner_phone_label"), font=("Cairo", 14), bg=theme.FOND).pack(pady=(10,0))
        phone_frame = tk.Frame(self, bg=theme.FOND); phone_frame.pack(padx=20, pady=5, fill='x')
        self.tel_var = tk.StringVar(value=client_info['tel'] if client_info else "")
        tk.Entry(phone_frame, textvariable=self.tel_var, font=("Cairo", 14), justify="right").pack(side='right', expand=True, fill='x')
        # Ajout du pavé numérique
        tk.Button(phone_frame, text="✏️", font=("Arial", 12), command=lambda: demander(self, CalculatorPopup, self.tel_var)).pack(side='right', padx=(0,5))
        
        confirm_text_key = "save_button" if self.client_info else "confirm"
        tk.Button(self, text=get_text(confirm_text_key), command=self.confirm, bg=theme.VERT, **btn_config).pack(pady=20, fill="x", padx=20)
        
        self.center_window()

    def confirm(self):
        nom = self.nom_var.get().strip()
        tel = self.tel_var.get().strip()
        if not nom:
            avertir(self, get_text("partner_name_required"))
            return
        
        if self.client_info:
            success, message = self.partner_service.update_private_client(self.client_info['id'], nom, tel)
        else:
            success, message = self.partner_service.create_private_client(nom, tel)
        
        if success:
            succes(self, message)
            self.on_ok(True)
        else:
            erreur(self, message)


class PanierPartenaireWindow(DynamicToplevel):
    """
    Panier « à crédit » avec un partenaire, utilisé côté vendeur ET côté admin :
      - client (pro ou particulier) : livraison à crédit, à son prix spécial s'il en a un ;
        sa dette augmente (PartnerService.add_credit_sale).
      - fournisseur : achat à crédit de matières premières ou de produits achetés ;
        notre dette augmente (ExpenseService.record_supplier_credit_purchase).
    show() renvoie True si l'opération a été enregistrée.
    """

    def __init__(self, parent, user_id, partenaire_id):
        nom, self.type_partenaire = execute_query("SELECT nom, type_partenaire FROM partenaires WHERE id=?",
                                                  (partenaire_id,), fetch='one')
        self.fournisseur = self.type_partenaire == 'fournisseur'
        titre_fenetre = get_text("supplier_purchase_title").format(nom=nom) if self.fournisseur \
            else get_text("add_credit_sale_title").format(name=nom)
        super().__init__(parent, title=titre_fenetre)
        self.user_id, self.partenaire_id, self.panier = user_id, partenaire_id, []

        if self.fournisseur:
            produits = execute_query("SELECT id, nom, prix_achat FROM produits WHERE type='consommation' OR origine='achete' "
                                     "ORDER BY nom", fetch='all') or []
        else:
            produits = execute_query("SELECT id, nom, prix FROM produits WHERE type='vente' ORDER BY nom", fetch='all') or []
        self.produits = {nom_p: (pid, prix or 0) for pid, nom_p, prix in produits}

        cadre = carte(self, padx=18, pady=14)
        cadre.pack(fill="both", expand=True, padx=12, pady=12)
        cadre.columnconfigure(0, weight=1)
        cadre.rowconfigure(3, weight=1)
        titre(cadre, titre_fenetre, 18, anchor="e").grid(row=0, column=0, sticky="ew")

        # Ligne d'ajout : produit, quantité, prix, ➕ (de droite à gauche)
        ligne = tk.Frame(cadre, bg=theme.BLANC)
        ligne.grid(row=1, column=0, sticky="ew", pady=(10, 4))
        police = (theme.POLICE, 13)
        tk.Label(ligne, text=get_text("product_label_popup").rstrip(":"), font=police, bg=theme.BLANC).pack(side="right")
        self.combo = ttk.Combobox(ligne, values=list(self.produits), state="readonly", justify="right", font=police, width=22)
        self.combo.pack(side="right", padx=6)
        self.combo.bind("<<ComboboxSelected>>", self._produit_choisi)
        tk.Label(ligne, text=get_text("quantity_label_popup").rstrip(":"), font=police, bg=theme.BLANC).pack(side="right", padx=(8, 0))
        self.qte_var = tk.StringVar()
        tk.Entry(ligne, textvariable=self.qte_var, font=police, width=6, justify="center", relief="solid", bd=1).pack(side="right", padx=4)
        tk.Button(ligne, text="✏️", relief="flat", bg=theme.FOND, cursor="hand2",
                  command=lambda: demander(self, CalculatorPopup, self.qte_var)).pack(side="right")
        cle_prix = "price_label_popup" if self.fournisseur else "special_price_label"
        tk.Label(ligne, text=get_text(cle_prix).rstrip(":"), font=police, bg=theme.BLANC).pack(side="right", padx=(8, 0))
        self.prix_var = tk.StringVar()
        tk.Entry(ligne, textvariable=self.prix_var, font=police, width=8, justify="center", relief="solid", bd=1).pack(side="right", padx=4)
        bouton(ligne, "➕", theme.BLEU, self._ajouter, taille=13, padx=12, pady=2).pack(side="right", padx=(8, 0))

        # Le panier
        titre(cadre, get_text("purchase_list" if self.fournisseur else "delivery_list"), 14, anchor="e").grid(
            row=2, column=0, sticky="ew", pady=(8, 2))
        zone, self.arbre = tableau(cadre, [("total", get_text("col_total_popup"), 110), ("prix", get_text("col_price_popup"), 100),
                                           ("qte", get_text("col_quantity_popup"), 70), ("nom", get_text("col_product_popup"), 200)],
                                   hauteur=7)
        zone.grid(row=3, column=0, sticky="nsew")

        bas = tk.Frame(cadre, bg=theme.BLANC)
        bas.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        self.lbl_total = tk.Label(bas, font=(theme.POLICE, 16, "bold"), bg=theme.BLANC, fg=theme.FONCE)
        self.lbl_total.pack(side="right")
        bouton_clair(bas, get_text("remove_line_button"), theme.ROUGE, self._retirer).pack(side="left")
        cle_bouton = "confirm_supplier_credit_button" if self.fournisseur else "confirm_delivery_button"
        bouton(cadre, get_text(cle_bouton), theme.VERT, self._valider, taille=15, pady=8).grid(row=5, column=0, sticky="ew", pady=(10, 0))
        self._maj_total()
        self.center_window()

    def _produit_choisi(self, _e=None):
        produit_id, prix = self.produits[self.combo.get()]
        if not self.fournisseur:
            prix = get_prix_pour_partenaire(produit_id, self.partenaire_id) or 0
        self.prix_var.set(nombre_simple(prix))
        self.qte_var.set("1")

    def _ajouter(self):
        nom = self.combo.get()
        if not nom:
            avertir(self, get_text("fill_all_fields_warning"))
            return
        qte, prix = lire_nombre(self.qte_var.get()), lire_nombre(self.prix_var.get())
        if qte is None or qte <= 0 or prix is None or prix < 0:
            erreur(self, get_text("invalid_quantity_warning"))
            return
        self.panier.append({'id': self.produits[nom][0], 'nom': nom, 'qte': qte, 'prix': prix})
        self.arbre.insert("", "end", values=(format_currency(qte * prix), format_currency(prix), nombre_simple(qte), nom))
        self.combo.set("")
        self.qte_var.set("")
        self.prix_var.set("")
        self._maj_total()

    def _retirer(self):
        lignes = list(self.arbre.get_children())
        for iid in self.arbre.selection():
            del self.panier[lignes.index(iid)]
            lignes.remove(iid)
            self.arbre.delete(iid)
        self._maj_total()

    def _total(self):
        return round(sum(l['qte'] * l['prix'] for l in self.panier), 2)

    def _maj_total(self):
        self.lbl_total.config(text=f"{get_text('total_label').rstrip(':')}: {format_currency(self._total())}")

    def _valider(self):
        if not self.panier:
            avertir(self, get_text("cart_empty_warning"))
            return
        cle = "confirm_purchase_message" if self.fournisseur else "confirm_delivery_message"
        if not confirmer(self, get_text(cle).format(amount=format_currency(self._total()))):
            return
        if self.fournisseur:
            ok, message = ExpenseService.record_supplier_credit_purchase(self.partenaire_id, self.panier, self.user_id)
            alertes = []
        else:
            alertes = verifier_stock(self.panier)   # avant la vente ; la vente se fait quand même
            ok, message = PartnerService.add_credit_sale(self.partenaire_id, self.panier, self.user_id)
        if not ok:
            erreur(self, message)
            return
        if alertes:
            avertir_stock(self, alertes)
        else:
            succes(self, message)
        self.on_ok(True)


class RecordPaymentDialog(DynamicToplevel):
    def __init__(self, parent, controller, partenaire_id, partenaire_nom, solde_actuel):
        super().__init__(parent, title=get_text("register_payment_button"))
        self.controller = controller
        self.partner_service = PartnerService()
        self.partenaire_id = partenaire_id

        main_frame = tk.Frame(self, bg=theme.FOND, padx=30, pady=20)
        main_frame.pack(fill="both", expand=True)
        
        tk.Label(main_frame, text=f"{get_text('register_payment_for').format(nom=partenaire_nom)}", font=("Cairo", 20, "bold"), bg=theme.FOND).pack(pady=10)
        tk.Label(main_frame, text=f"{get_text('current_balance')}: {format_currency(solde_actuel)}", font=("Cairo", 14), bg=theme.FOND).pack(pady=5)
        
        tk.Label(main_frame, text=get_text("amount_paid"), font=("Cairo", 14), bg=theme.FOND).pack(pady=(10,0))
        self.montant_var = tk.StringVar()
        montant_entry = tk.Entry(main_frame, textvariable=self.montant_var, font=("Cairo", 14), justify="center", width=20, relief="solid", bd=1)
        montant_entry.pack(pady=5)
        
        tk.Button(main_frame, text=get_text("confirm_payment_button"), font=("Cairo", 14, "bold"), bg=theme.VERT, fg="white", command=self.validate_payment).pack(pady=20, fill="x", ipady=5)
        
        self.center_window()
        montant_entry.focus_set()

    def validate_payment(self):
        user_id = self.controller.user_id
        montant_str = self.montant_var.get()
        if not montant_str:
            erreur(self, get_text("invalid_amount_warning"))
            return

        try:
            montant = float(montant_str)
            if montant <= 0: raise ValueError
        except (ValueError, TypeError): 
            erreur(self, get_text("invalid_amount_warning"))
            return
        
        success, message = self.partner_service.record_payment(self.partenaire_id, montant, user_id)

        if success:
            succes(self, message)
            self.on_ok(True) # Succès
        else:
            erreur(self, message)