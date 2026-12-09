# Fichier: config.py
# Ce fichier contient les constantes globales de l'application.

import os
import sys

# Chemin de base du projet
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Mode démonstration : « python main.py --demo » ouvre une base de test remplie de fausses ventes
# (créée par « python outils/remplir_demo.py »). Elle est dans son propre dossier, avec ses
# propres sauvegardes : la vraie base et ses sauvegardes ne sont jamais touchées.
DEMO = "--demo" in sys.argv
DOSSIER_DEMO = os.path.join(BASE_DIR, "data", "demo")

# Chemin vers la base de données
DB_PATH = os.path.join(DOSSIER_DEMO, "demo.db") if DEMO else os.path.join(BASE_DIR, "data", "caisse.db")

# Le fond de caisse n'est plus ici : il est réglé par l'admin (Paramètres) et stocké dans la base.
