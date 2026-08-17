# Fichier: ui/theme.py
# Rôle: Constantes de la charte graphique "caisse-boulangerie" (CustomTkinter).
# Source: .claude/skills/caisse-boulangerie/SKILL-design.md
# Toute nouvelle page doit réutiliser ces constantes, jamais de couleurs inventées.

import customtkinter as ctk
import tkinter as tk
from tkinter import ttk

# --- Palette (codes exacts, ne pas modifier) ---
BG_PAGE = "#FBF3E7"        # Fond de page (crème)
BG_CARD = "#FFF9F0"        # Carte / panneau (crème clair)
WHITE = "#FFFFFF"          # Blanc pur (listes, champs)
ACCENT = "#C17A3F"         # Accent principal (caramel)
ACCENT_DARK = "#A0642E"    # Accent foncé (barres, titres)
TEXT_PRIMARY = "#4A3529"   # Texte principal (brun espresso)
TEXT_SECONDARY = "#8A5A2B" # Texte secondaire (brun clair)
BORDER = "#EAD8BC"         # Bordure (beige)
TOTAL_BANNER = "#4A3529"   # Bandeau du total (brun espresso)
CREAM_TEXT = BG_PAGE        # Texte crème sur fond foncé
SELECTION_BG = "#F2E0C4"   # Fond d'une ligne sélectionnée dans un tableau (beige clair, doux)

# --- Boutons d'action ---
SUCCESS = "#6B8E4E"  # Valider / confirmer
DANGER = "#C0503C"   # Annuler / supprimer

FONT_FAMILY = "Cairo"


def font(size, weight="normal", slant="roman"):
    """Raccourci pour une police Cairo cohérente sur tout l'écran."""
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight, slant=slant)


def apply_appearance():
    """Force le mode clair pour respecter la charte, quel que soit le thème système."""
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")  # neutre, on surcharge toutes les couleurs nous-mêmes

    # Thème ttk "clam" au lieu du thème natif Windows ("vista") : ce dernier
    # ignore silencieusement le fond personnalisé des en-têtes de Treeview
    # (Treeview.Heading), ce qui rendait le texte des en-têtes illisible
    # (texte clair sur fond natif clair, au lieu du fond caramel voulu).
    # "clam" respecte toutes les couleurs personnalisées et reste cohérent
    # avec le style plat de la charte.
    try:
        ttk.Style().theme_use("clam")
    except Exception:
        pass

    # Couleur de sélection commune à tous les tableaux (Treeview) de
    # l'appli : un beige clair plutôt que le caramel foncé, pour que le
    # texte (brun foncé) reste bien lisible sur la ligne sélectionnée.
    # Chaque panneau définit son propre style nommé (ex: "Stock.Treeview")
    # qui hérite de "Treeview", donc ce réglage sert de valeur par défaut
    # pour tout nouveau tableau qui n'a pas encore son style dédié.
    ttk.Style().map("Treeview", background=[("selected", SELECTION_BG)], foreground=[("selected", TEXT_PRIMARY)])

    # --- Menus déroulants (ttk.Combobox), une seule fois pour toute
    # l'appli : fond clair, texte brun, bordure beige, au lieu du gris/blanc
    # Windows par défaut.
    style = ttk.Style()
    style.configure(
        "TCombobox",
        fieldbackground=WHITE, background=WHITE, foreground=TEXT_PRIMARY,
        bordercolor=BORDER, arrowcolor=ACCENT_DARK, selectbackground=WHITE,
        selectforeground=TEXT_PRIMARY, padding=5, font=(FONT_FAMILY, 16),
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", WHITE), ("disabled", BORDER)],
        foreground=[("readonly", TEXT_PRIMARY)],
        selectbackground=[("readonly", WHITE)],
        selectforeground=[("readonly", TEXT_PRIMARY)],
        bordercolor=[("focus", ACCENT_DARK)],
    )

    # --- Menus déroulants CTkComboBox (widget CustomTkinter, différent du
    # ttk.Combobox ci-dessus) : leur liste déroulante est un tkinter.Menu
    # dont les couleurs par défaut viennent de ThemeManager.theme["DropdownMenu"]
    # (gris clair par défaut). On change ce défaut global une seule fois, pour
    # que toute CTkComboBox créée sans dropdown_fg_color/... explicite hérite
    # quand même de la charte (fond clair, texte brun). Le texte reste fixe
    # sur ce widget (pas de changement de couleur au survol côté Windows),
    # d'où un survol en beige clair plutôt qu'en caramel, pour rester lisible.
    try:
        from customtkinter import ThemeManager
        ThemeManager.theme["DropdownMenu"]["fg_color"] = WHITE
        ThemeManager.theme["DropdownMenu"]["hover_color"] = SELECTION_BG
        ThemeManager.theme["DropdownMenu"]["text_color"] = TEXT_PRIMARY
    except Exception:
        pass

    # La liste qui s'ouvre au clic n'est pas un widget ttk (un Listbox Tk
    # classique) : elle se règle via la base d'options, pas via ttk.Style.
    # Élément survolé/sélectionné en caramel foncé + texte clair (ACCENT_DARK
    # plutôt que ACCENT : contraste insuffisant pour du texte blanc dessus,
    # voir la charte).
    root = tk._default_root
    if root is not None:
        root.option_add("*TCombobox*Listbox.background", WHITE)
        root.option_add("*TCombobox*Listbox.foreground", TEXT_PRIMARY)
        root.option_add("*TCombobox*Listbox.selectBackground", ACCENT_DARK)
        root.option_add("*TCombobox*Listbox.selectForeground", WHITE)
        root.option_add("*TCombobox*Listbox.font", f"{{{FONT_FAMILY}}} 16")
