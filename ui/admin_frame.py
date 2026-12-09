# Fichier: ui/admin_frame.py
# Ce frame principal gère la navigation entre les différents panneaux d'administration.

import tkinter as tk

# Imports des NOUVEAUX panneaux depuis le dossier admin_panels
from .admin_panels.produits_panel import ProduitsPanel
from .admin_panels.employes_panel import EmployesPanel
from .admin_panels.activites_panel import ActivitesPanel
from .admin_panels.stock_panel import StockPanel
from .admin_panels.partenaires_panel import PartenairesPanel
from .admin_panels.clotures_panel import CloturesPanel
# On importe aussi le frame vendeur pour l'inclure dans l'interface admin
from .vendeur_frame import VendeurFrame
from .dialogs.settings_dialog import ParametresWindow
from translations import get_text
import theme

class AdminFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=theme.FOND)
        self.controller = controller

        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        # --- Menu de navigation supérieur ---
        self.menu = tk.Frame(self, bg="#dddddd")
        self.menu.grid(row=0, column=0, sticky="ew")

        # --- Conteneur pour le contenu principal ---
        self.content = tk.Frame(self, bg=theme.BLANC)
        self.content.grid(row=1, column=0, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        # --- Initialisation de tous les panneaux ---
        self.frames = {}
        # On utilise les nouveaux noms de classes pour les panneaux
        # Note: Les noms de fichiers ont été changés (ex: produits.py -> produits_panel.py)
        # et les classes renommées (ex: ProduitsFrame -> ProduitsPanel) pour plus de clarté.
        self.frames["produits"] = ProduitsPanel(self.content, self)
        self.frames["employes"] = EmployesPanel(self.content, self)
        self.frames["vendeur"] = VendeurFrame(self.content, self)
        self.frames["activites"] = ActivitesPanel(self.content, self)
        self.frames["stock"] = StockPanel(self.content, self)
        self.frames["partenaires"] = PartenairesPanel(self.content, self)
        self.frames["clotures"] = CloturesPanel(self.content, self)

        for frame in self.frames.values():
            frame.grid(row=0, column=0, sticky="nsew")

        # --- Création des boutons du menu ---
        btn_config = {'font': ("Cairo", 16), 'fg': 'white', 'padx': 20, 'pady': 5, 'relief': 'flat'}
        
        tk.Button(self.menu, text="🛒 واجهة البيع", bg=theme.VERT, **btn_config, command=self.afficher_vendeur).pack(side="right", padx=10, pady=5)
        tk.Button(self.menu, text="📦 المنتجات", bg=theme.BLEU, **btn_config, command=self.afficher_produits).pack(side="right", padx=10, pady=5)
        tk.Button(self.menu, text="📈 المخزون", bg=theme.VIOLET_NAV, **btn_config, command=self.afficher_stock).pack(side="right", padx=10, pady=5)
        tk.Button(self.menu, text="🤝 الشركاء", bg=theme.TURQUOISE, **btn_config, command=self.afficher_partenaires).pack(side="right", padx=10, pady=5)
        tk.Button(self.menu, text="👷 الموظفين", bg=theme.ORANGE, **btn_config, command=self.afficher_employes).pack(side="right", padx=10, pady=5)
        tk.Button(self.menu, text="📊 النشاط اليومي", bg=theme.ROUGE, **btn_config, command=self.afficher_activites).pack(side="right", padx=10, pady=5)
        tk.Button(self.menu, text=get_text("closures_history_button"), bg=theme.FONCE, **btn_config, command=self.afficher_clotures).pack(side="right", padx=10, pady=5)
        tk.Button(self.menu, text=get_text("settings_button"), bg=theme.BARRE, **btn_config, command=self.ouvrir_parametres).pack(side="left", padx=10, pady=5)


        # Afficher la page par défaut au lancement
        self.afficher_vendeur()
    
    def afficher_clotures(self):
        """Historique des clôtures de caisse (écarts)."""
        self.frames["clotures"].charger_donnees()
        self.frames["clotures"].tkraise()

    def ouvrir_parametres(self):
        """Réglages admin : fond de caisse."""
        ParametresWindow(self).show()

    def on_show(self):
        """Appelé par MainApp à l'affichage : met à jour le nom affiché dans la page de vente."""
        self.frames["vendeur"].on_show()

    def afficher_vendeur(self):
        """Affiche le panneau de vente."""
        self.frames["vendeur"].on_show()
        self.frames["vendeur"].tkraise()

    def afficher_produits(self):
        """Affiche le panneau de gestion des produits et rafraîchit ses données."""
        self.frames["produits"].charger_donnees_initiales()
        self.frames["produits"].tkraise()

    def afficher_employes(self):
        """Affiche le panneau de gestion des employés et rafraîchit ses données."""
        self.frames["employes"].charger_employes()
        self.frames["employes"].tkraise()

    def afficher_activites(self):
        # La fonction charger_donnees va maintenant appliquer les filtres par défaut (aujourd'hui)
        self.frames["activites"].charger_donnees()
        self.frames["activites"].tkraise()

    def afficher_stock(self):
        """Affiche le panneau de gestion du stock et rafraîchit ses données."""
        self.frames["stock"].charger_donnees_page()
        self.frames["stock"].tkraise()
    
    def afficher_partenaires(self):
        """Affiche le panneau de gestion des partenaires et rafraîchit ses données."""
        self.frames["partenaires"].charger_partenaires()
        self.frames["partenaires"].tkraise()
