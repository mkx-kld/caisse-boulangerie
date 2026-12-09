# Fichier: ui/components/style.py
# Rôle: Petits éléments communs à toutes les pages, pour garder le même style partout
#       (celui de la page de vente) : boutons plats, cartes blanches, tableaux lisibles.

import tkinter as tk
from tkinter import ttk

import theme


def appliquer_style_tableaux(racine):
    """Tableaux (Treeview) de TOUT le programme : police Cairo, lignes hautes, en-têtes en gras.
    C'est le seul endroit où leur style est défini (aucune page ne le redéfinit)."""
    style = ttk.Style(racine)
    style.configure("Treeview", font=(theme.POLICE, 13), rowheight=36)
    style.configure("Treeview.Heading", font=(theme.POLICE, 13, "bold"))
    style.map("Treeview", background=[("selected", theme.BLEU)], foreground=[("selected", theme.BLANC)])
    style.configure("TCombobox", padding=4)
    racine.option_add("*TCombobox*Listbox.font", (theme.POLICE, 13))


def bouton(parent, texte, couleur, commande, taille=14, **options):
    """Bouton plat de couleur, texte blanc, main au survol."""
    reglages = dict(text=texte, command=commande, font=(theme.POLICE, taille, "bold"), bg=couleur, fg=theme.BLANC,
                    activebackground=couleur, activeforeground=theme.BLANC, disabledforeground="#d5dbdf",
                    relief="flat", bd=0, padx=16, pady=6, cursor="hand2")
    reglages.update(options)
    return tk.Button(parent, **reglages)


def bouton_clair(parent, texte, couleur_texte, commande, taille=13, **options):
    """Bouton blanc bordé (actions secondaires : modifier, retour...)."""
    reglages = dict(text=texte, command=commande, font=(theme.POLICE, taille, "bold"), bg=theme.BLANC, fg=couleur_texte,
                    activebackground=theme.FOND, activeforeground=couleur_texte, relief="flat", bd=0,
                    highlightthickness=1, highlightbackground=theme.BORDURE, padx=14, pady=4, cursor="hand2")
    reglages.update(options)
    return tk.Button(parent, **reglages)


def activer(boutons, actif):
    """Active ou grise une liste de boutons."""
    for b in boutons:
        b.config(state="normal" if actif else "disabled", cursor="hand2" if actif else "arrow")


def carte(parent, **options):
    """Cadre blanc avec un fin contour, comme le panier."""
    reglages = dict(bg=theme.BLANC, highlightthickness=1, highlightbackground=theme.BORDURE)
    reglages.update(options)
    return tk.Frame(parent, **reglages)


def titre(parent, texte, taille=18, fond=theme.BLANC, **options):
    return tk.Label(parent, text=texte, font=(theme.POLICE, taille, "bold"), bg=fond, fg=theme.FONCE, **options)


def tableau(parent, colonnes, hauteur=10):
    """
    Tableau avec barre de défilement, de droite à gauche.
    colonnes : liste de (clé, titre, largeur), de GAUCHE à droite comme ttk les affiche
    (donc la première colonne lue en arabe est la dernière de la liste).
    Renvoie (cadre, treeview).
    """
    cadre = tk.Frame(parent, bg=theme.BLANC)
    cadre.rowconfigure(0, weight=1)
    cadre.columnconfigure(1, weight=1)
    arbre = ttk.Treeview(cadre, columns=[c[0] for c in colonnes], show="headings", height=hauteur)
    for cle, texte, largeur in colonnes:
        arbre.heading(cle, text=texte, anchor="e")
        arbre.column(cle, width=largeur, anchor="e", stretch=True)
    barre = ttk.Scrollbar(cadre, orient="vertical", command=arbre.yview)
    arbre.configure(yscrollcommand=barre.set)
    barre.grid(row=0, column=0, sticky="ns")      # barre à gauche : la lecture commence à droite
    arbre.grid(row=0, column=1, sticky="nsew")
    arbre.tag_configure("vert", foreground=theme.VERT)
    arbre.tag_configure("rouge", foreground=theme.ROUGE)
    arbre.tag_configure("gris", foreground=theme.TEXTE_DISCRET)
    return cadre, arbre


def vider(arbre):
    arbre.delete(*arbre.get_children())
