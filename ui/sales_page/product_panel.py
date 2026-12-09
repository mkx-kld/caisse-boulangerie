# Fichier: ui/sales_page/product_panel.py
# Rôle: Catégories en onglets + cartes produits. Un clic sur une carte ajoute 1 produit au panier.
#       Une pastille bleue sur la carte montre combien il y en a déjà dans le panier.

import tkinter as tk
from tkinter import ttk

from services.sales_service import SalesService
from translations import get_text, droite_a_gauche
from utils import format_currency, nombre_simple
from ui.components.icones import image_produit
import theme

LARGEUR_CARTE = 210
HAUTEUR_CARTE = 140
ESPACE = 12


class ProductPanel(tk.Frame):
    def __init__(self, parent, on_product_click):
        super().__init__(parent, bg=theme.FOND)
        self.on_product_click = on_product_click
        self.categorie_active = None
        self.cartes = []            # [(frame, produit)]
        self.pastilles = {}         # id produit -> Label de la pastille
        self.quantites = {}         # id produit -> quantité dans le panier
        self.nb_colonnes = 0

        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        self._creer_widgets()
        self.load_data()

    # --- Construction ---
    def _creer_widgets(self):
        self.onglets = tk.Frame(self, bg=theme.FOND)
        self.onglets.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        zone = tk.Frame(self, bg=theme.FOND)
        zone.grid(row=1, column=0, sticky="nsew")
        zone.rowconfigure(0, weight=1)
        zone.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(zone, bg=theme.FOND, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        barre = ttk.Scrollbar(zone, orient="vertical", command=self.canvas.yview)
        barre.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=barre.set)

        self.grille = tk.Frame(self.canvas, bg=theme.FOND)
        self.fenetre_grille = self.canvas.create_window((0, 0), window=self.grille, anchor="ne" if droite_a_gauche() else "nw")
        self.canvas.bind("<Configure>", self._on_resize)
        self.grille.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        # Molette de la souris
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._molette))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _molette(self, event):
        if self.grille.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-event.delta / 120), "units")

    # --- Données ---
    def load_data(self):
        """Recharge les catégories et garde la catégorie choisie si elle existe encore."""
        self.categories = SalesService.get_categories_for_sale()
        if self.categorie_active not in self.categories:
            self.categorie_active = self.categories[0] if self.categories else None
        self._dessiner_onglets()
        self._charger_produits()

    def _dessiner_onglets(self):
        for w in self.onglets.winfo_children():
            w.destroy()
        for cat in self.categories:
            actif = cat == self.categorie_active
            tk.Button(
                self.onglets, text=cat, font=(theme.POLICE, 15, "bold"), relief="flat", bd=0, cursor="hand2",
                bg=theme.BLEU if actif else theme.BLANC, fg=theme.BLANC if actif else theme.FONCE,
                activebackground=theme.BLEU, activeforeground=theme.BLANC,
                highlightthickness=2, highlightbackground=theme.BLEU if actif else theme.BORDURE,
                padx=22, pady=4, command=lambda c=cat: self.choisir_categorie(c),
            ).pack(side="right", padx=(0, 10))

    def choisir_categorie(self, categorie):
        self.categorie_active = categorie
        self._dessiner_onglets()
        self._charger_produits()

    def _charger_produits(self):
        for w in self.grille.winfo_children():
            w.destroy()
        self.cartes.clear()
        self.pastilles.clear()
        if not self.categorie_active:
            tk.Label(self.grille, text=get_text("no_products_in_category"), font=(theme.POLICE, 15),
                     bg=theme.FOND, fg=theme.TEXTE_DISCRET).grid(row=0, column=0, padx=20, pady=40)
            return
        for produit_id, nom, prix, photo_path in SalesService.get_products_by_category(self.categorie_active):
            produit = {'id': produit_id, 'nom': nom, 'prix': float(prix or 0), 'photo': photo_path}
            self.cartes.append((self._creer_carte(produit), produit))
        self.nb_colonnes = 0
        self._placer_cartes()
        self.canvas.yview_moveto(0)

    def _creer_carte(self, produit):
        carte = tk.Frame(self.grille, bg=theme.BLANC, width=LARGEUR_CARTE, height=HAUTEUR_CARTE, cursor="hand2",
                         highlightthickness=2, highlightbackground=theme.BLANC, highlightcolor=theme.BLEU)
        carte.grid_propagate(False)
        carte.columnconfigure(1, weight=1)
        carte.rowconfigure(0, weight=1)

        icone = tk.Label(carte, image=image_produit(produit['photo'], self.categorie_active, 56), bg=theme.BLANC)
        icone.grid(row=0, column=2, padx=(6, 12), pady=(12, 0), sticky="ne")
        nom = tk.Label(carte, text=produit['nom'], font=(theme.POLICE, 13, "bold"), bg=theme.BLANC, fg=theme.FONCE,
                       justify="right", anchor="ne", wraplength=LARGEUR_CARTE - 96)
        nom.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(8, 0))
        prix = tk.Label(carte, text=format_currency(produit['prix']), font=(theme.POLICE, 16, "bold"),
                        bg=theme.BLANC, fg=theme.VERT, anchor="e")
        prix.grid(row=1, column=1, columnspan=2, sticky="se", padx=12, pady=(0, 6))

        pastille = tk.Label(carte, text="", font=(theme.POLICE, 12, "bold"), bg=theme.BLEU, fg=theme.BLANC, padx=8)
        self.pastilles[produit['id']] = pastille
        self._maj_pastille(produit['id'])

        def clic(_event=None, p=produit):
            self.on_product_click(p)

        def survol(actif, c=carte):
            c.configure(highlightbackground=theme.BLEU if actif else theme.BLANC)

        for w in (carte, icone, nom, prix, pastille):
            w.bind("<Button-1>", clic)
            w.bind("<Enter>", lambda e: survol(True))
            w.bind("<Leave>", lambda e: survol(False))
        return carte

    def _on_resize(self, event):
        # grille collée à droite en arabe, à gauche en français
        self.canvas.coords(self.fenetre_grille, event.width if droite_a_gauche() else 0, 0)
        self._placer_cartes()

    def _placer_cartes(self):
        largeur = max(self.canvas.winfo_width(), LARGEUR_CARTE + ESPACE)
        colonnes = max(1, largeur // (LARGEUR_CARTE + ESPACE))
        if colonnes == self.nb_colonnes:
            return
        self.nb_colonnes = colonnes
        for i, (carte, _) in enumerate(self.cartes):
            # de droite à gauche : la première carte est en haut à droite
            carte.grid(row=i // colonnes, column=colonnes - 1 - (i % colonnes), padx=(ESPACE, 0), pady=(0, ESPACE))

    # --- Pastilles de quantité ---
    def maj_quantites(self, quantites):
        """quantites : {id produit: quantité dans le panier}."""
        self.quantites = dict(quantites)
        for pid in self.pastilles:
            self._maj_pastille(pid)

    def _maj_pastille(self, pid):
        pastille = self.pastilles.get(pid)
        if not pastille:
            return
        qte = self.quantites.get(pid, 0)
        if qte:
            pastille.config(text=nombre_simple(qte))
            pastille.grid(row=1, column=0, sticky="sw", padx=12, pady=(0, 10))
        else:
            pastille.grid_remove()
