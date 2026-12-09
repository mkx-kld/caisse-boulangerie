# Fichier: ui/vendeur_frame.py
# Rôle: "Chef d'orchestre" qui assemble et coordonne les différents panneaux de la page de vente.

import tkinter as tk
from datetime import datetime
import time

from translations import get_text
from services.closure_service import calculer_cloture, enregistrer_cloture, enregistrer_invendus
from services.stock_service import verifier_stock
from services.backup_service import sauvegarder
from .components.stock_alert import avertir_stock

# --- NOUVELLE STRUCTURE D'IMPORTS ---
# Panneaux de la page de vente directe
from .sales_page.product_panel import ProductPanel
from .sales_page.cart_panel import CartPanel
from services.sales_service import SalesService
from services import materiel_service

# Nouveaux panneaux pour les autres fonctions du vendeur
from .vendeur_panels.credit_management_frame import CreditManagementFrame
from .vendeur_panels.expenses_management_frame import ExpensesManagementFrame

# Dialogues de clôture
from .dialogs.closure_dialogs import DemandeClotureWindow, InvendusWindow, ComptageCaisseWindow, RapportClotureWindow
import theme
from ui.components.messages import avertir, confirmer, erreur, succes


class VendeurFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=theme.FOND)
        self.controller = controller
        # Le main_controller est la classe MainApp, pour accéder aux données globales
        self.main_controller = controller.controller if hasattr(controller, 'controller') else controller
        self.sales_service = SalesService()
        self.page_active = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=0) # Barre du haut
        self.rowconfigure(1, weight=1) # Contenu principal

        self._create_top_bar()
        self._create_main_container()
        
        # Afficher la page de vente par défaut
        self.show_sales_page()

    def _create_top_bar(self):
        """Barre du haut : vendeur et date à droite, pages au milieu, fermeture de la caisse à gauche."""
        barre = tk.Frame(self, bg=theme.FONCE, height=64)
        barre.grid(row=0, column=0, sticky="ew")
        barre.pack_propagate(False)

        self.label_vendeur_actif = tk.Label(barre, text="", font=(theme.POLICE, 14, "bold"), bg=theme.FONCE, fg=theme.BLANC)
        self.label_vendeur_actif.pack(side="right", padx=20)

        tk.Button(barre, text=get_text("nav_close_register"), font=theme.BOUTON, bg=theme.ORANGE_FONCE, fg=theme.BLANC,
                  activebackground="#d35400", activeforeground=theme.BLANC, relief="flat", bd=0, padx=18, cursor="hand2",
                  command=self.cloturer_session).pack(side="left", padx=16, pady=10, fill="y")

        nav = tk.Frame(barre, bg=theme.FONCE)
        nav.pack(side="right", padx=10, pady=10, fill="y")
        self.boutons_nav = {}
        for cle, texte, action in (("sales", "nav_sales", self.show_sales_page), ("credit", "nav_credits", self.show_credit_page),
                                   ("expenses", "nav_expenses", self.show_expenses_page), ("history", "nav_history", self.show_history)):
            btn = tk.Button(nav, text=get_text(texte), font=theme.BOUTON, fg=theme.BLANC, activeforeground=theme.BLANC,
                            relief="flat", bd=0, padx=18, cursor="hand2", command=action)
            btn.pack(side="right", padx=4, fill="y")
            self.boutons_nav[cle] = btn
        self._marquer_nav("sales")

    def _marquer_nav(self, actif):
        """Le bouton de la page affichée est bleu, les autres gris foncé."""
        for cle, btn in self.boutons_nav.items():
            couleur = theme.BLEU if cle == actif else theme.BARRE
            btn.config(bg=couleur, activebackground=couleur)

    def _create_main_container(self):
        """Crée le conteneur qui affichera les différentes pages (vente, crédit, etc.)."""
        self.main_container = tk.Frame(self, bg=theme.FOND)
        self.main_container.grid(row=1, column=0, sticky="nsew")
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        # --- Création des différentes pages ---
        self.pages = {}

        # Page 1: Vente directe
        sales_page_frame = tk.Frame(self.main_container, bg=theme.FOND)
        self.pages["sales"] = sales_page_frame
        sales_page_frame.grid(row=0, column=0, sticky="nsew")
        sales_page_frame.columnconfigure(0, weight=1)
        sales_page_frame.rowconfigure(0, weight=1)
        # Produits à droite, panier à gauche (lecture de droite à gauche)
        self.product_panel = ProductPanel(sales_page_frame, on_product_click=self.handle_product_click)
        self.product_panel.grid(row=0, column=1, sticky="nsew", padx=16, pady=16)
        self.cart_panel = CartPanel(sales_page_frame, controller=self, on_cart_change=self.handle_cart_change)
        self.cart_panel.grid(row=0, column=0, sticky="nsw", padx=(16, 0), pady=16)
        sales_page_frame.columnconfigure(0, weight=0)
        sales_page_frame.columnconfigure(1, weight=1)

        # Page 2: Gestion des crédits
        credit_page_frame = CreditManagementFrame(self.main_container, controller=self)
        self.pages["credit"] = credit_page_frame
        credit_page_frame.grid(row=0, column=0, sticky="nsew")

        # Page 3: Gestion des dépenses
        expenses_page_frame = ExpensesManagementFrame(self.main_container, self)
        self.pages["expenses"] = expenses_page_frame
        expenses_page_frame.grid(row=0, column=0, sticky="nsew")

    def show_page(self, page_name):
        """Affiche une page spécifique en la mettant au premier plan."""
        page = self.pages.get(page_name)
        self.page_active = page_name
        if page:
            if hasattr(page, 'charger_donnees'):
                page.charger_donnees()
            page.tkraise()

    def show_sales_page(self):
        self.show_page("sales")
        self._marquer_nav("sales")
        self.cart_panel.montrer_panier()

    def show_history(self):
        """Historique des ventes du jour, affiché à la place du panier."""
        self.show_page("sales")
        self._marquer_nav("history")
        self.cart_panel.montrer_historique()

    def show_credit_page(self):
        self.show_page("credit")
        self._marquer_nav("credit")
        self.pages["credit"].load_clients()

    def show_expenses_page(self):
        self.show_page("expenses")
        self._marquer_nav("expenses")
        if hasattr(self.pages["expenses"], 'charger_donnees'):
             self.pages["expenses"].charger_donnees()

    def handle_product_click(self, produit):
        """Un clic sur une carte produit = 1 de plus dans le panier."""
        self._marquer_nav("sales")
        self.cart_panel.add_item_to_cart({'id': produit.get('id'), 'nom': produit['nom'], 'qte': 1, 'prix': produit['prix']})

    def handle_cart_change(self, quantites):
        self.product_panel.maj_quantites(quantites)
        if hasattr(self, "cart_panel"):    # (le panier s'annonce déjà pendant sa propre construction)
            materiel_service.afficher_total(self.cart_panel.total())    # afficheur client

    def handle_confirm_sale(self):
        """Enregistre la vente du panier. Renvoie True si elle est enregistrée."""
        panier = self.cart_panel.get_cart_items()
        if not panier:
            succes(self, get_text("cart_empty_info"), get_text("info"))
            return False

        id_vendeur = self.main_controller.user_id
        if id_vendeur is None:
            erreur(self, get_text("no_user_connected_error"))
            return False

        # On regarde le stock AVANT la vente ; la vente est faite quand même (stock négatif autorisé)
        alertes = verifier_stock(panier)

        recu = self.cart_panel._argent_recu()
        vente_id = self.sales_service.record_sale(panier, id_vendeur)
        if not vente_id:
            erreur(self, get_text("sale_record_error"))
            return False
        self.cart_panel.clear_cart()
        materiel_service.apres_vente(vente_id, recu)   # ticket, tiroir, monnaie sur l'afficheur
        if alertes:
            avertir_stock(self, alertes)
        # Pas de fenêtre « vente réussie » : le bouton devient vert « تم ✓ », le vendeur enchaîne
        return True

    def handle_cancel_cart(self):
        panier = self.cart_panel.get_cart_items()
        if panier and confirmer(self, get_text("confirm_cancellation_message"), get_text("confirm_cancellation_title")):
            self.cart_panel.clear_cart()
    
    def on_show(self, event=None):
        self.product_panel.load_data()   # produits ajoutés ou modifiés par l'admin
        self._maj_entete()

    def _maj_entete(self):
        """Nom du vendeur, date et heure (mis à jour chaque minute)."""
        nom_vendeur = self.main_controller.nom_utilisateur or get_text("user_not_defined")
        self.label_vendeur_actif.config(text=get_text("seller_line").format(name=nom_vendeur, date=time.strftime("%Y-%m-%d  %H:%M")))
        if getattr(self, "_minuteur", None):
            self.after_cancel(self._minuteur)
        self._minuteur = self.after(30000, self._maj_entete)
            
    def cloturer_session(self):
        choix = DemandeClotureWindow(self).show()
        if not choix: return
        
        id_utilisateur = self.main_controller.user_id
        if choix == 'service' and id_utilisateur is None:
            erreur(self, get_text("no_user_for_closure_error"))
            return

        # 1. Fin de journée : déclarer les invendus (pas encore enregistrés)
        invendus = []
        if choix == 'journee':
            invendus = InvendusWindow(self).show()
            if invendus is None: return

        # 2. Compter l'argent de la caisse (si on annule ici, rien n'est enregistré)
        montant_compte = ComptageCaisseWindow(self).show()
        if montant_compte is None: return

        # 3. Enregistrer les invendus, puis calculer et enregistrer la clôture
        if invendus and not enregistrer_invendus(invendus, id_utilisateur):
            erreur(self, get_text("sale_record_error"))
            return

        self.afficher_rapport_final(choix, montant_compte)

    def afficher_rapport_final(self, type_rapport, montant_compte):
        nom_vendeur_rapport = None
        id_vendeur = self.main_controller.user_id
        today = datetime.now().strftime('%Y-%m-%d')

        if type_rapport == 'service':
            titre_rapport = get_text("service_end_report_title")
            nom_vendeur_rapport = self.main_controller.nom_utilisateur
            chiffres = calculer_cloture(today, vendeur_id=id_vendeur)
        else:  # 'journee'
            titre_rapport = get_text("final_daily_report_title")
            chiffres = calculer_cloture(today)

        ecart = enregistrer_cloture(type_rapport, id_vendeur, chiffres, montant_compte)
        if ecart is None:
            # La clôture n'a PAS été enregistrée : on ne montre pas de rapport "réussi"
            # et on ne déconnecte pas, pour que le vendeur puisse refaire la clôture.
            erreur(self, get_text("closure_save_error"))
            return

        if type_rapport == 'journee' and not sauvegarder("cloture"):
            avertir(self, get_text("backup_failed_warning"))

        report_data = {
            "titre_rapport": titre_rapport, "nom_vendeur": nom_vendeur_rapport,
            "date": today, "heure": datetime.now().strftime('%H:%M:%S'),
            "montant_compte": montant_compte, "ecart": ecart,
            **chiffres,
        }

        RapportClotureWindow(self, report_data).show()

        if type_rapport == 'service':
            self.cart_panel.clear_cart()
            self.main_controller.logout()