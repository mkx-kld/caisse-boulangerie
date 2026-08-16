# Fichier: ui/admin_frame.py
# Ce frame principal gère la navigation entre les différents panneaux d'administration.

import customtkinter as ctk

import translations
from translations import get_text
# Imports des NOUVEAUX panneaux depuis le dossier admin_panels
from .admin_panels.produits_panel import ProduitsPanel
from .admin_panels.employes_panel import EmployesPanel
from .admin_panels.activites_panel import ActivitesPanel
from .admin_panels.stock_panel import StockPanel
from .admin_panels.partenaires_panel import PartenairesPanel
# On importe aussi le frame vendeur pour l'inclure dans l'interface admin
from .vendeur_frame import VendeurFrame
from .theme import BG_PAGE, WHITE, ACCENT, ACCENT_DARK, CREAM_TEXT, TEXT_SECONDARY, BORDER, font

class AdminFrame(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=BG_PAGE, corner_radius=0)
        self.controller = controller

        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        # --- Menu de navigation supérieur ---
        self.menu = ctk.CTkFrame(self, fg_color=ACCENT_DARK, corner_radius=0)
        self.menu.grid(row=0, column=0, sticky="ew")

        # --- Conteneur pour le contenu principal ---
        self.content = ctk.CTkFrame(self, fg_color=BG_PAGE, corner_radius=0)
        self.content.grid(row=1, column=0, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        # --- Initialisation de tous les panneaux ---
        self.frames = {}
        self.frames["produits"] = ProduitsPanel(self.content, self)
        self.frames["employes"] = EmployesPanel(self.content, self)
        self.frames["vendeur"] = VendeurFrame(self.content, self, show_language_button=False)
        self.frames["activites"] = ActivitesPanel(self.content, self)
        self.frames["stock"] = StockPanel(self.content, self)
        self.frames["partenaires"] = PartenairesPanel(self.content, self)

        for frame in self.frames.values():
            frame.grid(row=0, column=0, sticky="nsew")

        # --- Création des boutons du menu ---
        btn_config = {
            'font': font(19), 'text_color': TEXT_SECONDARY, 'fg_color': WHITE,
            'hover_color': BORDER, 'border_width': 1, 'border_color': BORDER, 'corner_radius': 8,
            'height': 44,
        }

        # Boutons de navigation : conservés dans un dict pour pouvoir mettre
        # en évidence celui de la page actuellement affichée (onglet actif
        # persistant, comme les catégories de l'écran de vente).
        self.nav_buttons = {}

        btn = ctk.CTkButton(self.menu, text=get_text("admin_sales_page_button"), **btn_config, command=self.afficher_vendeur)
        btn.pack(side="right", padx=8, pady=8)
        self.nav_buttons["vendeur"] = btn

        btn = ctk.CTkButton(self.menu, text=get_text("products_page_button"), **btn_config, command=self.afficher_produits)
        btn.pack(side="right", padx=8, pady=8)
        self.nav_buttons["produits"] = btn

        btn = ctk.CTkButton(self.menu, text=get_text("stock_page_button"), **btn_config, command=self.afficher_stock)
        btn.pack(side="right", padx=8, pady=8)
        self.nav_buttons["stock"] = btn

        btn = ctk.CTkButton(self.menu, text=get_text("partners_page_button"), **btn_config, command=self.afficher_partenaires)
        btn.pack(side="right", padx=8, pady=8)
        self.nav_buttons["partenaires"] = btn

        btn = ctk.CTkButton(self.menu, text=get_text("employees_page_button"), **btn_config, command=self.afficher_employes)
        btn.pack(side="right", padx=8, pady=8)
        self.nav_buttons["employes"] = btn

        btn = ctk.CTkButton(self.menu, text=get_text("activity_page_button"), **btn_config, command=self.afficher_activites)
        btn.pack(side="right", padx=8, pady=8)
        self.nav_buttons["activites"] = btn

        # Bouton de changement de langue, à gauche du menu
        other_lang = "fr" if translations.current_language == "ar" else "ar"
        ctk.CTkButton(
            self.menu, text=get_text("language_switch_button"), **{**btn_config, 'width': 60},
            command=lambda: translations.set_language(other_lang),
        ).pack(side="left", padx=8, pady=8)

        # Afficher la page par défaut au lancement
        self.afficher_vendeur()

    def _set_active_nav(self, key):
        """
        Met en évidence de façon persistante le bouton de la page
        actuellement affichée. La barre du menu est déjà ACCENT_DARK : un
        bouton actif de la même couleur s'y fondrait sans aucun cadre
        visible, d'où la bordure crème qui le détache du fond.
        """
        for nom, btn in self.nav_buttons.items():
            if nom == key:
                btn.configure(fg_color=ACCENT_DARK, text_color=WHITE, hover_color=ACCENT, border_width=2, border_color=CREAM_TEXT)
            else:
                btn.configure(fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER)

    def afficher_vendeur(self):
        """Affiche le panneau de vente."""
        self.frames["vendeur"].tkraise()
        self._set_active_nav("vendeur")

    def afficher_produits(self):
        """Affiche le panneau de gestion des produits et rafraîchit ses données."""
        self.frames["produits"].charger_donnees_initiales()
        self.frames["produits"].tkraise()
        self._set_active_nav("produits")

    def afficher_employes(self):
        """Affiche le panneau de gestion des employés et rafraîchit ses données."""
        self.frames["employes"].charger_employes()
        self.frames["employes"].tkraise()
        self._set_active_nav("employes")

    def afficher_activites(self):
        # La fonction charger_donnees va maintenant appliquer les filtres par défaut (aujourd'hui)
        self.frames["activites"].charger_donnees()
        self.frames["activites"].tkraise()
        self._set_active_nav("activites")

    def afficher_stock(self):
        """Affiche le panneau de gestion du stock et rafraîchit ses données."""
        self.frames["stock"].charger_donnees_page()
        self.frames["stock"].tkraise()
        self._set_active_nav("stock")

    def afficher_partenaires(self):
        """Affiche le panneau de gestion des partenaires et rafraîchit ses données."""
        self.frames["partenaires"].charger_partenaires()
        self.frames["partenaires"].tkraise()
        self._set_active_nav("partenaires")
