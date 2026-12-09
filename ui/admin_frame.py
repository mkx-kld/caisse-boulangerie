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
from .admin_panels.stats_panel import StatsPanel
# On importe aussi le frame vendeur pour l'inclure dans l'interface admin
from .vendeur_frame import VendeurFrame
from .dialogs.settings_dialog import ParametresWindow
from .dialogs.site_dialogs import MiseAJourWindow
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
        self.panneau_actif = None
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
        self.frames["stats"] = StatsPanel(self.content, self)

        for frame in self.frames.values():
            frame.grid(row=0, column=0, sticky="nsew")

        # --- Création des boutons du menu ---
        # Boutons de même largeur qui se partagent la ligne : rien ne déborde, même sur un petit écran
        btn_config = {'font': (theme.POLICE, 12, "bold"), 'fg': 'white', 'activeforeground': 'white', 'padx': 0,
                      'relief': 'flat', 'bd': 0, 'pady': 6, 'cursor': 'hand2'}
        boutons = [
            (get_text("admin_sales_button"), theme.VERT, self.afficher_vendeur),
            (get_text("products_page_button"), theme.BLEU, self.afficher_produits),
            (get_text("stock_page_button"), theme.VIOLET_NAV, self.afficher_stock),
            (get_text("partners_page_button"), theme.TURQUOISE, self.afficher_partenaires),
            (get_text("employees_page_button"), theme.ORANGE, self.afficher_employes),
            (get_text("activity_page_button"), theme.ROUGE, self.afficher_activites),
            (get_text("stats_button"), theme.INDIGO_NAV, self.afficher_stats),
            (get_text("closures_history_button"), theme.FONCE, self.afficher_clotures),
            (get_text("settings_button"), theme.BARRE, self.ouvrir_parametres),
        ]
        n = len(boutons)
        for i, (texte, couleur, action) in enumerate(boutons):
            colonne = n - 1 - i   # de droite à gauche ; « الإعدادات » finit tout à gauche
            tk.Button(self.menu, text=texte, bg=couleur, activebackground=couleur, command=action,
                      **btn_config).grid(row=0, column=colonne, sticky="ew", padx=3, pady=6)
            self.menu.columnconfigure(colonne, weight=1, uniform="menu")


        # Afficher la page par défaut au lancement
        self.afficher_vendeur()

    def montrer_bandeau_maj(self, info):
        """Bandeau en bas de l'écran admin : une nouvelle version du programme est disponible."""
        if getattr(self, "bandeau_maj", None):
            self.bandeau_maj.destroy()
        self.bandeau_maj = tk.Frame(self, bg=theme.TURQUOISE)
        self.bandeau_maj.grid(row=2, column=0, sticky="ew")
        tk.Label(self.bandeau_maj, text=get_text("update_banner").format(version=info["version"]),
                 font=(theme.POLICE, 13, "bold"), bg=theme.TURQUOISE, fg="white").pack(side="right", padx=16, pady=4)
        tk.Button(self.bandeau_maj, text=get_text("update_banner_button"), font=(theme.POLICE, 12, "bold"),
                  bg="white", fg=theme.TURQUOISE, relief="flat", padx=14, cursor="hand2",
                  command=lambda: MiseAJourWindow(self, info).show()).pack(side="right", pady=4)
    
    def _montrer(self, cle):
        """Met un panneau au premier plan et retient lequel (pour le lecteur de codes-barres)."""
        self.panneau_actif = cle
        self.frames[cle].tkraise()

    def afficher_stats(self):
        """Statistiques : chiffre d'affaires, heures de pointe, produits les plus vendus."""
        self.frames["stats"].charger_donnees()
        self._montrer("stats")

    def afficher_clotures(self):
        """Historique des clôtures de caisse (écarts)."""
        self.frames["clotures"].charger_donnees()
        self._montrer("clotures")

    def ouvrir_parametres(self):
        """Réglages admin : fond de caisse."""
        ParametresWindow(self).show()

    def on_show(self):
        """Appelé par MainApp à l'affichage : met à jour le nom affiché dans la page de vente."""
        self.frames["vendeur"].on_show()

    def afficher_vendeur(self):
        """Affiche le panneau de vente."""
        self.frames["vendeur"].on_show()
        self._montrer("vendeur")

    def afficher_produits(self):
        """Affiche le panneau de gestion des produits et rafraîchit ses données."""
        self.frames["produits"].charger_donnees_initiales()
        self._montrer("produits")

    def afficher_employes(self):
        """Affiche le panneau de gestion des employés et rafraîchit ses données."""
        self.frames["employes"].charger_employes()
        self._montrer("employes")

    def afficher_activites(self):
        # La fonction charger_donnees va maintenant appliquer les filtres par défaut (aujourd'hui)
        self.frames["activites"].charger_donnees()
        self._montrer("activites")

    def afficher_stock(self):
        """Affiche le panneau de gestion du stock et rafraîchit ses données."""
        self.frames["stock"].charger_donnees_page()
        self._montrer("stock")
    
    def afficher_partenaires(self):
        """Affiche le panneau de gestion des partenaires et rafraîchit ses données."""
        self.frames["partenaires"].charger_partenaires()
        self._montrer("partenaires")
