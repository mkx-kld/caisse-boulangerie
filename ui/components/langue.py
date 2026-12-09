# Fichier: ui/components/langue.py
# Rôle: Bouton « 🌐 Français / 🌐 العربية » : change la langue du programme.
#       Le choix est gardé (data/langue.json) et le programme redémarre tout seul dans la nouvelle langue.

import subprocess
import sys
import tkinter as tk

import theme
import translations
from translations import get_text


def changer_langue(widget):
    """Passe à l'autre langue, puis relance le programme (tous les écrans sont refaits)."""
    nouvelle = "fr" if translations.current_language == "ar" else "ar"
    translations.enregistrer_langue(nouvelle)
    widget._root().destroy()   # ferme toutes les fenêtres
    subprocess.Popen([sys.executable] + sys.argv)
    sys.exit(0)


def bouton_langue(parent, **options):
    """Bouton qui affiche l'AUTRE langue (celle vers laquelle on passe)."""
    style = {'font': (theme.POLICE, 13, "bold"), 'bg': theme.BLEU, 'fg': "white", 'activebackground': theme.BLEU,
             'activeforeground': "white", 'relief': "flat", 'cursor': "hand2", 'padx': 12}
    style.update(options)
    bouton = tk.Button(parent, text=get_text("language_button"), **style)
    bouton.config(command=lambda: changer_langue(bouton))
    return bouton
