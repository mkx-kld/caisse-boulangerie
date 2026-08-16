# Fichier: ui/theme.py
# Rôle: Constantes de la charte graphique "caisse-boulangerie" (CustomTkinter).
# Source: .claude/skills/caisse-boulangerie/SKILL-design.md
# Toute nouvelle page doit réutiliser ces constantes, jamais de couleurs inventées.

import customtkinter as ctk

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
