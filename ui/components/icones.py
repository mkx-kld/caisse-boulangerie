# Fichier: ui/components/icones.py
# Rôle: Petites images des cartes produits.
#   - Si le produit a une photo : la photo, recadrée en carré aux coins arrondis.
#   - Sinon : une icône dessinée selon la catégorie (pain, viennoiserie, gâteau, boisson, autre).
# Les icônes sont dessinées en grand puis réduites, pour des bords lisses.

import os
from tkinter import filedialog

from PIL import Image, ImageDraw, ImageOps, ImageTk

from translations import get_text

ECHELLE = 4  # on dessine 4 fois plus grand, puis on réduit

# Mots qui permettent de reconnaître la famille d'une catégorie (nom en arabe ou en français)
FAMILLES = {
    "pain": ("خبز", "باقيت", "كسرة", "pain", "baguette"),
    "viennoiserie": ("معجن", "كرواسون", "viennois", "croissant"),
    "gateau": ("حلو", "كعك", "قاطو", "gateau", "gâteau", "patisserie", "pâtisserie"),
    "boisson": ("مشروب", "عصير", "قهوة", "boisson", "jus", "café"),
}

COULEURS = {  # (fond, trait)
    "pain": ("#fef5e7", "#d68910"),
    "viennoiserie": ("#fdf2e9", "#ca6f1e"),
    "gateau": ("#fdedec", "#c0392b"),
    "boisson": ("#ebf5fb", "#2874a6"),
    "autre": ("#eafaf1", "#1e8449"),
}

_cache = {}


def famille_de(nom_categorie):
    nom = (nom_categorie or "").lower()
    for famille, mots in FAMILLES.items():
        if any(m in nom for m in mots):
            return famille
    return "autre"


def _dessiner(famille, taille):
    fond, trait = COULEURS[famille]
    T = taille * ECHELLE
    img = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, T - 1, T - 1), radius=T // 4, fill=fond)
    e = max(2, T // 22)  # épaisseur du trait
    u = T / 24  # une "unité" : le dessin est pensé sur une grille de 24

    def p(x, y):
        return (x * u, y * u)

    if famille == "pain":  # baguette en diagonale avec ses entailles
        base = Image.new("RGBA", (T, T), (0, 0, 0, 0))
        b = ImageDraw.Draw(base)
        b.rounded_rectangle((T * .14, T * .40, T * .86, T * .60), radius=T * .1, outline=trait, width=e)
        for x in (.34, .48, .62):
            b.line((T * x, T * .56, T * (x + .07), T * .44), fill=trait, width=e)
        img.alpha_composite(base.rotate(35, resample=Image.BICUBIC))
    elif famille == "viennoiserie":  # croissant : 5 bourrelets, du bout vers le centre
        lobes = [(2.5, 12.5, 7.5, 17), (16.5, 12.5, 21.5, 17), (5, 8.5, 11, 17.5), (13, 8.5, 19, 17.5), (8.5, 6, 15.5, 18)]
        for x1, y1, x2, y2 in lobes:
            d.ellipse((*p(x1, y1), *p(x2, y2)), fill=fond, outline=trait, width=e)
    elif famille == "gateau":  # gâteau avec sa bougie
        d.rectangle((*p(5, 13), *p(19, 19.5)), outline=trait, width=e)
        d.line((*p(4, 19.5), *p(20, 19.5)), fill=trait, width=e)
        d.arc((*p(5, 13.5), *p(12, 17.5)), start=0, end=180, fill=trait, width=e)
        d.arc((*p(12, 13.5), *p(19, 17.5)), start=0, end=180, fill=trait, width=e)
        d.line((*p(12, 13), *p(12, 9.5)), fill=trait, width=e)
        d.ellipse((*p(11, 5.8), *p(13, 8.4)), fill=trait)
    elif famille == "boisson":  # tasse fumante
        d.rounded_rectangle((*p(5, 9), *p(16, 19)), radius=3 * u, outline=trait, width=e)
        d.arc((*p(13.5, 11), *p(19.5, 16.5)), start=270, end=90, fill=trait, width=e)
        for x in (8.5, 12.5):
            d.line((*p(x, 4), *p(x, 6.8)), fill=trait, width=e)
    else:  # sac de courses
        d.rounded_rectangle((*p(5, 9), *p(19, 20)), radius=2 * u, outline=trait, width=e)
        d.arc((*p(8.5, 4.5), *p(15.5, 12)), start=180, end=360, fill=trait, width=e)
    return img.resize((taille, taille), Image.LANCZOS)


def _photo(chemin, taille):
    img = ImageOps.exif_transpose(Image.open(chemin)).convert("RGBA")
    img = ImageOps.fit(img, (taille * 2, taille * 2), Image.LANCZOS)
    masque = Image.new("L", img.size, 0)
    ImageDraw.Draw(masque).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius=img.width // 4, fill=255)
    img.putalpha(masque)
    return img.resize((taille, taille), Image.LANCZOS)


def image_produit(photo_path, nom_categorie, taille=56):
    """PhotoImage pour une carte produit : la photo si elle existe, sinon l'icône de la catégorie."""
    if photo_path and os.path.exists(photo_path):
        cle = ("photo", photo_path, taille, os.path.getmtime(photo_path))
        if cle not in _cache:
            try:
                _cache[cle] = ImageTk.PhotoImage(_photo(photo_path, taille))
            except Exception:
                _cache[cle] = None
        if _cache[cle] is not None:
            return _cache[cle]
    famille = famille_de(nom_categorie)
    cle = ("icone", famille, taille)
    if cle not in _cache:
        _cache[cle] = ImageTk.PhotoImage(_dessiner(famille, taille))
    return _cache[cle]


# ---------------------------------------------------------------------------
# Aperçu de photo (produit, employé) : une seule fonction pour tout le programme
# ---------------------------------------------------------------------------

def afficher_photo(label, chemin, taille=170):
    """Montre la photo `chemin` dans le Label (réduite à `taille` px) ; sinon « لا توجد صورة »."""
    photo = None
    if chemin and os.path.exists(chemin):
        try:
            img = ImageOps.exif_transpose(Image.open(chemin))
            img.thumbnail((taille, taille))
            photo = ImageTk.PhotoImage(img)
        except Exception:
            photo = None
    label.config(image=photo or "", text="" if photo else get_text("no_photo"))
    label.image = photo          # garder une référence, sinon Tk efface l'image


def choisir_photo(parent):
    """Fenêtre de choix d'une image ; renvoie son chemin, ou None si on annule."""
    return filedialog.askopenfilename(parent=parent, filetypes=[("Images", "*.png *.jpg *.jpeg")]) or None
