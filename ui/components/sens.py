# Fichier: ui/components/sens.py
# Rôle: Sens de lecture de l'écran, écrit UNE fois pour tout le programme.
#
#   Les écrans sont construits pour l'arabe (de droite à gauche) : le nom à droite, les boutons
#   rangés depuis la droite, le texte collé à droite...
#   En français, activer_gauche_a_droite() retourne tout l'écran comme dans un miroir,
#   sans toucher aux écrans eux-mêmes :
#     - pack(side="right")          -> side="left"   (et inversement)
#     - anchor="e" / sticky="e"     -> "w"           (ne <-> nw, se <-> sw)
#     - justify="right"             -> "left"
#     - grid(column=0) à droite     -> colonne miroir (la 1re colonne passe à gauche)
#     - padx=(10, 0)                -> padx=(0, 10)
#     - colonnes des tableaux       -> ordre inversé (le nom passe à gauche)
#   Les dessins (Canvas) ne sont pas retournés : un graphique se lit pareil. Un écran qui place
#   des widgets dans un Canvas regarde lui-même translations.droite_a_gauche().

import tkinter as tk
from tkinter import ttk

# Colonne miroir : la colonne c devient MIROIR - c. Les colonnes vides d'une grille ne prennent
# aucune place, donc décaler toute la grille vers les grands numéros ne change rien à l'affichage.
MIROIR = 100

_COTE = {"left": "right", "right": "left"}
_LETTRES = str.maketrans("ew", "we")

_actif = False


def _ancre(valeur):
    """'e' -> 'w', 'ne' -> 'nw', 'center' inchangé, ('n', 'e') -> 'nw'."""
    if isinstance(valeur, (tuple, list)):
        valeur = "".join(str(v) for v in valeur)
    if not isinstance(valeur, str) or valeur in ("center", ""):
        return valeur
    return valeur.translate(_LETTRES)


def _retourner(options):
    """Retourne gauche/droite dans un dictionnaire d'options Tk (sur place)."""
    for cle in ("side", "justify"):
        if cle in options and str(options[cle]) in _COTE:
            options[cle] = _COTE[str(options[cle])]
    for cle in ("anchor", "sticky", "labelanchor"):
        if cle in options:
            options[cle] = _ancre(options[cle])
    if isinstance(options.get("padx"), (tuple, list)) and len(options["padx"]) == 2:
        options["padx"] = tuple(reversed(options["padx"]))   # marge (gauche, droite) -> (droite, gauche)
    return options


def _colonne_miroir(options):
    """grid(column=c, columnspan=n) -> colonne miroir, en gardant la même largeur."""
    if "column" in options:
        largeur = int(options.get("columnspan", 1))
        options["column"] = MIROIR - int(options["column"]) - (largeur - 1)


def activer_gauche_a_droite():
    """À appeler une fois, avant de créer les écrans, quand la langue se lit de gauche à droite."""
    global _actif
    if _actif:
        return
    _actif = True

    # --- pack ---
    pack_origine = tk.Pack.pack_configure

    def pack(self, cnf={}, **kw):
        return pack_origine(self, _retourner({**cnf, **kw}))
    tk.Pack.pack_configure = tk.Pack.pack = pack
    tk.Widget.pack = pack

    # --- grid : côté (sticky) et colonne ---
    grid_origine = tk.Grid.grid_configure

    def grid(self, cnf={}, **kw):
        options = _retourner({**cnf, **kw})
        if "column" not in options and not getattr(self, "_deja_en_grille", False):
            options["column"] = 0          # Tk met column=0 par défaut : il faut aussi le retourner
        _colonne_miroir(options)           # (un widget remis en place sans colonne garde la sienne)
        self._deja_en_grille = True
        return grid_origine(self, options)
    tk.Grid.grid_configure = tk.Grid.grid = grid
    tk.Widget.grid = grid

    colonne_origine = tk.Misc.grid_columnconfigure

    def columnconfigure(self, index, cnf={}, **kw):
        if isinstance(index, int) or (isinstance(index, str) and index.isdigit()):
            index = MIROIR - int(index)
        elif isinstance(index, (tuple, list)):
            index = [MIROIR - int(i) for i in index]
        return colonne_origine(self, index, cnf, **kw)
    tk.Misc.grid_columnconfigure = tk.Misc.columnconfigure = columnconfigure

    # --- options des widgets : anchor, justify à la création et dans configure() ---
    creation_origine = tk.BaseWidget.__init__

    def creation(self, master, widgetName, cnf={}, kw={}, extra=()):
        options = _retourner({**cnf, **kw}) if widgetName not in ("canvas",) else {**cnf, **kw}
        return creation_origine(self, master, widgetName, options, {}, extra)
    tk.BaseWidget.__init__ = creation

    configure_origine = tk.Misc.configure

    def configure(self, cnf=None, **kw):
        if isinstance(self, tk.Canvas) or (cnf is not None and not isinstance(cnf, dict)):
            return configure_origine(self, cnf, **kw)     # lecture d'une option, ou dessin
        options = _retourner({**(cnf or {}), **kw})
        if isinstance(self, ttk.Treeview) and "displaycolumns" in options:
            options["displaycolumns"] = _ordre_inverse(options["displaycolumns"])
        if not options and cnf is None:
            return configure_origine(self)
        return configure_origine(self, options)
    tk.Misc.configure = tk.Misc.config = configure
    tk.Misc.__setitem__ = lambda self, cle, valeur: configure(self, {cle: valeur})
    ttk.Treeview.configure = ttk.Treeview.config = configure

    # --- tableaux : colonnes dans l'ordre inverse, texte collé à gauche ---
    tableau_origine = ttk.Treeview.__init__

    def tableau(self, master=None, **kw):
        tableau_origine(self, master, **kw)
        affichees = self["displaycolumns"]
        if tuple(affichees) == ("#all",):
            affichees = self["columns"]
        if affichees:
            configure_origine(self, {"displaycolumns": tuple(reversed(tuple(affichees)))})
    ttk.Treeview.__init__ = tableau

    for nom in ("column", "heading"):
        origine = getattr(ttk.Treeview, nom)

        def methode(self, colonne, option=None, _origine=origine, **kw):
            return _origine(self, colonne, option, **_retourner(kw))
        setattr(ttk.Treeview, nom, methode)


def _ordre_inverse(colonnes):
    if colonnes in ("#all", ("#all",)) or isinstance(colonnes, str):
        return colonnes
    return tuple(reversed(tuple(colonnes)))
