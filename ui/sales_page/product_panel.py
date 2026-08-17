# Fichier: ui/sales_page/product_panel.py
# Rôle: Affiche les catégories et les produits. Notifie le parent lorsqu'un produit est sélectionné.

import customtkinter as ctk
import os
from PIL import Image, ImageOps
from services.sales_service import SalesService
from utils import format_currency
from translations import get_text, get_display_name
from ..theme import BG_PAGE, BG_CARD, WHITE, ACCENT, ACCENT_DARK, TEXT_PRIMARY, TEXT_SECONDARY, BORDER, font


# Taille FIXE de toutes les cartes produits, quel que soit le nom : la
# grille reste parfaitement régulière (voir _load_products_by_category).
CARD_WIDTH = 136
CARD_HEIGHT = 162
NAME_ZONE_HEIGHT = 36
NAME_MAX_CHARS = 24

# Largeur "slot" par carte (carte + marges) : sert à calculer combien de
# colonnes tiennent dans la largeur réellement disponible.
CARD_SLOT_WIDTH = CARD_WIDTH + 20
MIN_COLUMNS = 1
MAX_COLUMNS = 8
DEFAULT_COLUMNS = 5

CARD_IMAGE_SIZE = (100, 85)
PLACEHOLDER_SIZE = 62
CLICK_FLASH_MS = 180
RESIZE_DEBOUNCE_MS = 120

CATEGORY_ICONS = {
    "Boissons": "🥤",
    "Pains": "🍞",
    "Viennoiseries": "🥐",
    "Pâtisserie": "🍰",
    "Sandwichs": "🥪",
}
DEFAULT_ICON = "🥖"


class ProductPanel(ctk.CTkFrame):
    def __init__(self, parent, on_product_select_callback):
        super().__init__(parent, fg_color=BG_PAGE, corner_radius=0)
        self.on_product_select = on_product_select_callback
        self.sales_service = SalesService()
        self.images_produits = []
        self.categorie_buttons = {}
        self.categorie_active = None
        self.empty_label = None
        self.current_cards = []
        self.card_columns = DEFAULT_COLUMNS
        self._resize_job = None
        self._cat_resize_job = None

        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        self._create_widgets()
        self.load_data()

    def _create_widgets(self):
        self.categorie_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.categorie_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        self.produit_frame = ctk.CTkScrollableFrame(
            self, fg_color=WHITE, corner_radius=12, border_width=1, border_color=BORDER,
        )
        self.produit_frame.grid(row=1, column=0, sticky="nsew")
        # Pas de poids sur les colonnes : les cartes restent compactes et se
        # tassent en haut à gauche au lieu de s'étirer avec de grands vides.

        # Grille responsive : dès que la largeur disponible change (fenêtre
        # redimensionnée), on recalcule le nombre de colonnes et on
        # re-dispose les cartes déjà créées, pour qu'aucune ne soit jamais
        # coupée sur le côté — elles passent à la ligne à la place.
        self.produit_frame.bind("<Configure>", self._on_produit_frame_resize)
        # Même principe pour la barre de catégories : elle repasse à la
        # ligne au lieu de couper les noms quand la largeur diminue.
        self.categorie_frame.bind("<Configure>", self._on_categorie_frame_resize)

    def load_data(self):
        """Charge les catégories et les produits de la première catégorie."""
        self._load_categories()
        if self.liste_categories:
            self._load_products_by_category(self.liste_categories[0][0])
        else:
            self._show_empty_state()

    def _show_empty_state(self):
        """Affiche un message si aucun produit à vendre n'est configuré."""
        for widget in self.produit_frame.winfo_children():
            widget.destroy()
        self.current_cards = []
        self.empty_label = ctk.CTkLabel(
            self.produit_frame, text=get_text("no_products_configured"),
            font=font(19), text_color=TEXT_SECONDARY,
        )
        self.empty_label.grid(row=0, column=0, pady=60)

    def _compute_columns(self):
        """Nombre de colonnes qui tiennent dans la largeur actuellement visible."""
        largeur = self.produit_frame.winfo_width()
        if largeur <= 1:
            return self.card_columns
        colonnes = max(MIN_COLUMNS, largeur // CARD_SLOT_WIDTH)
        return min(MAX_COLUMNS, colonnes)

    def _on_produit_frame_resize(self, event=None):
        """Débounce le recalcul de colonnes pendant un redimensionnement continu."""
        if self._resize_job is not None:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(RESIZE_DEBOUNCE_MS, self._apply_resize)

    def _apply_resize(self):
        self._resize_job = None
        nouvelles_colonnes = self._compute_columns()
        if nouvelles_colonnes != self.card_columns:
            self.card_columns = nouvelles_colonnes
            self._relayout_cards()

    def _relayout_cards(self):
        """Replace les cartes déjà créées selon le nombre de colonnes actuel,
        sans les recréer (pas de rechargement des images ni de la logique)."""
        for index, card in enumerate(self.current_cards):
            row, col = divmod(index, self.card_columns)
            card.grid_configure(row=row, column=col)

    def _load_categories(self):
        # Liste de (nom_fr, nom_ar) : nom_fr reste l'identifiant utilisé pour
        # filtrer les produits et retrouver l'icône, inchangé ; nom_ar ne sert
        # qu'à choisir le texte affiché sur les boutons selon la langue.
        self.liste_categories = self.sales_service.get_categories_for_sale()
        self._categorie_font = font(17, "bold")
        self._rebuild_categorie_bar()

    def _on_categorie_frame_resize(self, event=None):
        if self._cat_resize_job is not None:
            self.after_cancel(self._cat_resize_job)
        self._cat_resize_job = self.after(RESIZE_DEBOUNCE_MS, self._rebuild_categorie_bar)

    def _rebuild_categorie_bar(self):
        """
        (Re)construit la barre de catégories en la répartissant sur autant
        de lignes que nécessaire pour qu'aucun nom ne soit jamais tronqué.

        Chaque ligne est un sous-conteneur indépendant (pack), PAS une
        grille partagée : dans une grille Tk, une colonne prend la largeur
        du plus large bouton qui l'occupe, même sur une autre ligne, ce qui
        ferait déborder une ligne de boutons plus étroits.
        """
        self._cat_resize_job = None
        if not self.liste_categories:
            return

        for widget in self.categorie_frame.winfo_children():
            widget.destroy()
        self.categorie_buttons.clear()

        largeur_dispo = self.categorie_frame.winfo_width()
        if largeur_dispo <= 1:
            largeur_dispo = self.winfo_width() or 900

        # cat_fr identifie la catégorie (filtrage, icône) ; cat_affiche est le
        # texte du bouton selon la langue courante.
        categories_affichage = [(nom_fr, get_display_name(nom_fr, nom_ar)) for nom_fr, nom_ar in self.liste_categories]

        gap = 8
        rows, current_row, current_width = [], [], 0
        for cat_fr, cat_affiche in categories_affichage:
            btn_w = max(90, self._categorie_font.measure(cat_affiche) + 50)
            supplement = btn_w if not current_row else btn_w + gap
            if current_row and current_width + supplement > largeur_dispo:
                rows.append(current_row)
                current_row, current_width = [], 0
                supplement = btn_w
            current_row.append((cat_fr, cat_affiche))
            current_width += supplement
        if current_row:
            rows.append(current_row)

        for row in rows:
            row_frame = ctk.CTkFrame(self.categorie_frame, fg_color="transparent")
            row_frame.pack(fill="x", pady=2)
            for cat_fr, cat_affiche in row:  # ordre RTL : le premier de la ligne est le plus à droite
                largeur_btn = max(90, self._categorie_font.measure(cat_affiche) + 50)
                btn = ctk.CTkButton(
                    row_frame, text=cat_affiche, font=self._categorie_font, height=48, width=largeur_btn,
                    corner_radius=8, command=lambda c=cat_fr: self._load_products_by_category(c),
                    fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER,
                    border_width=1, border_color=BORDER,
                )
                btn.pack(side="right", padx=4)
                self.categorie_buttons[cat_fr] = btn

        if self.categorie_active:
            self._set_categorie_active(self.categorie_active)

    def _set_categorie_active(self, categorie):
        """Met en évidence le bouton de la catégorie actuellement affichée."""
        self.categorie_active = categorie
        for cat, btn in self.categorie_buttons.items():
            if cat == categorie:
                btn.configure(fg_color=ACCENT_DARK, text_color=WHITE, hover_color=ACCENT, border_width=0)
            else:
                btn.configure(fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1)

    def _load_products_by_category(self, categorie):
        for widget in self.produit_frame.winfo_children():
            widget.destroy()
        self.images_produits.clear()
        self._set_categorie_active(categorie)

        produits = self.sales_service.get_products_by_category(categorie)
        if not produits:
            self._show_empty_state()
            return

        icone_categorie = CATEGORY_ICONS.get(categorie, DEFAULT_ICON)
        self.current_cards = []
        self.card_columns = self._compute_columns()

        for nom, nom_ar, prix, photo_path in produits:
            nom_affiche_complet = get_display_name(nom, nom_ar)
            card = ctk.CTkFrame(
                self.produit_frame, fg_color=BG_CARD, corner_radius=10, border_width=1, border_color=BORDER,
                width=CARD_WIDTH, height=CARD_HEIGHT,
            )
            card.grid(padx=5, pady=5)
            card.grid_propagate(False)
            card.pack_propagate(False)
            self.current_cards.append(card)

            photo_image = None
            if photo_path and os.path.exists(photo_path):
                try:
                    img = Image.open(photo_path)
                    img = ImageOps.exif_transpose(img)
                    img.thumbnail(CARD_IMAGE_SIZE)
                    photo_image = ctk.CTkImage(light_image=img, size=img.size)
                    self.images_produits.append(photo_image)
                except Exception:
                    photo_image = None

            # Utilise une fonction lambda pour passer les données au callback.
            # 'nom' (français) reste l'identifiant transmis à la vente
            # (recherche du produit en base, inchangé) ; 'nom_affiche' ne sert
            # qu'à l'affichage dans la suite du flux (calculatrice, panier).
            command = lambda n=nom, na=nom_affiche_complet, p=int(prix): self.on_product_select({'nom': n, 'nom_affiche': na, 'prix': p})

            clickable_widgets = [card]

            if photo_image is not None:
                img_button = ctk.CTkButton(
                    card, image=photo_image, text="", fg_color=WHITE, hover_color=BORDER,
                    corner_radius=8, width=CARD_IMAGE_SIZE[0], height=CARD_IMAGE_SIZE[1], command=command,
                )
                img_button.pack(padx=6, pady=(6, 2))
            else:
                # Pas de photo : pastille ronde caramel avec une icône selon
                # la catégorie, au lieu d'un rectangle blanc vide.
                placeholder_wrap = ctk.CTkFrame(card, fg_color="transparent", width=CARD_IMAGE_SIZE[0], height=CARD_IMAGE_SIZE[1])
                placeholder_wrap.pack(padx=6, pady=(6, 2))
                placeholder_wrap.pack_propagate(False)
                img_button = ctk.CTkButton(
                    placeholder_wrap, image=None, text=icone_categorie, font=ctk.CTkFont(size=22),
                    fg_color=ACCENT, hover_color=ACCENT_DARK, text_color=WHITE,
                    corner_radius=PLACEHOLDER_SIZE // 2, width=PLACEHOLDER_SIZE, height=PLACEHOLDER_SIZE,
                    command=command,
                )
                img_button.place(relx=0.5, rely=0.5, anchor="center")
                # La pastille ronde ne couvre pas tout le cadre réservé à
                # l'image : la marge autour d'elle doit rester cliquable elle
                # aussi, sinon une bonne partie de la carte reste une zone morte.
                clickable_widgets.append(placeholder_wrap)

            # Retour visuel au clic : la bordure de la carte s'allume en
            # caramel pendant l'appui, pour que le vendeur voie clairement
            # que le produit a été touché.
            img_button.bind("<Button-1>", lambda e, c=card: self._flash_card(c), add="+")

            # Zone de nom à hauteur fixe (jusqu'à 2 lignes) : la carte ne
            # change jamais de taille, même avec un nom long — au-delà de
            # NAME_MAX_CHARS, le nom est raccourci avec "…".
            nom_affiche = nom_affiche_complet if len(nom_affiche_complet) <= NAME_MAX_CHARS else nom_affiche_complet[:NAME_MAX_CHARS - 1].rstrip() + "…"
            name_zone = ctk.CTkFrame(card, fg_color="transparent", width=CARD_WIDTH - 12, height=NAME_ZONE_HEIGHT)
            name_zone.pack(pady=(0, 0))
            name_zone.pack_propagate(False)
            name_label = ctk.CTkLabel(
                name_zone, text=nom_affiche, font=font(14, "bold"), text_color=TEXT_PRIMARY,
                fg_color="transparent", wraplength=CARD_WIDTH - 16, justify="center",
            )
            name_label.pack(expand=True)
            clickable_widgets.extend([name_zone, name_label])

            price_label = ctk.CTkLabel(
                card, text=format_currency(prix), font=font(14, "bold"),
                text_color=ACCENT_DARK, fg_color="transparent",
            )
            price_label.pack(pady=(0, 6))
            clickable_widgets.append(price_label)

            # Toute la carte doit être touchable, pas seulement le petit logo :
            # même clic (sélection du produit) + même effet visuel (bordure
            # qui s'allume) sur le cadre, le nom, le prix et la marge autour
            # de la pastille — plus aucune zone morte sur la carte.
            for widget in clickable_widgets:
                widget.bind("<Button-1>", lambda e, cmd=command, c=card: (cmd(), self._flash_card(c)))

        self._relayout_cards()

    def _flash_card(self, card):
        """Allume brièvement la bordure de la carte au clic (retour visuel)."""
        try:
            card.configure(border_color=ACCENT, border_width=2)
            self.after(CLICK_FLASH_MS, lambda: self._unflash_card(card))
        except Exception:
            pass

    def _unflash_card(self, card):
        try:
            if card.winfo_exists():
                card.configure(border_color=BORDER, border_width=1)
        except Exception:
            pass
