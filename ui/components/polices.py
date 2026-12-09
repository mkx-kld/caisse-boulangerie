# Fichier: ui/components/polices.py
# Rôle: Charge la police Cairo livrée avec le programme (assets/fonts),
#       pour qu'elle s'affiche même si elle n'est pas installée sur l'ordinateur.
# Police Cairo : licence SIL Open Font License (voir assets/fonts/OFL.txt).

import os
import sys

DOSSIER_POLICES = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "fonts")


def charger_polices():
    """Rend les polices du dossier assets/fonts utilisables par ce programme (Windows). Renvoie le nombre chargé."""
    if sys.platform != "win32" or not os.path.isdir(DOSSIER_POLICES):
        return 0
    import ctypes
    FR_PRIVATE = 0x10  # visible seulement par ce programme, rien n'est installé dans Windows
    charge = 0
    for nom in os.listdir(DOSSIER_POLICES):
        if nom.lower().endswith(".ttf"):
            chemin = os.path.join(DOSSIER_POLICES, nom)
            charge += ctypes.windll.gdi32.AddFontResourceExW(chemin, FR_PRIVATE, 0) > 0
    return charge
