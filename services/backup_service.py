# Fichier: services/backup_service.py
# Rôle: Sauvegardes automatiques de la base de données.
#
# - Une copie est faite au démarrage (une fois par jour) et à chaque clôture de journée.
# - On garde les 30 copies les plus récentes ; les plus anciennes sont supprimées.
# - La copie utilise l'outil de sauvegarde de SQLite : elle est fiable même si l'application tourne.
# Les copies sont dans data/sauvegardes/ . Pour plus de sécurité, copiez ce dossier
# de temps en temps sur une clé USB.

import glob
import os
import sqlite3
import traceback
from datetime import datetime

import config

NB_A_GARDER = 30
PREFIXE = "caisse_"


def dossier_sauvegardes():
    return os.path.join(os.path.dirname(config.DB_PATH), "sauvegardes")


def lister_sauvegardes():
    """Chemins des sauvegardes, de la plus récente à la plus ancienne."""
    return sorted(glob.glob(os.path.join(dossier_sauvegardes(), f"{PREFIXE}*.db")), reverse=True)


def sauvegarder(raison="manuel", garder=NB_A_GARDER):
    """
    Copie la base dans data/sauvegardes/caisse_AAAA-MM-JJ_HH-MM-SS_<raison>.db
    Renvoie le chemin de la copie, ou None en cas d'échec.
    """
    if not os.path.exists(config.DB_PATH):
        return None
    dossier = dossier_sauvegardes()
    horodatage = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    chemin = os.path.join(dossier, f"{PREFIXE}{horodatage}_{raison}.db")

    source = destination = None
    try:
        os.makedirs(dossier, exist_ok=True)
        source = sqlite3.connect(config.DB_PATH)
        destination = sqlite3.connect(chemin)
        source.backup(destination)
    except (sqlite3.Error, OSError):  # une sauvegarde ratée ne doit jamais bloquer la caisse
        traceback.print_exc()
        if destination:
            destination.close(); destination = None
        if os.path.exists(chemin):
            os.remove(chemin)
        return None
    finally:
        if source: source.close()
        if destination: destination.close()

    nettoyer(garder)
    return chemin


def nettoyer(garder=NB_A_GARDER):
    """Supprime les sauvegardes en trop (les plus anciennes)."""
    for ancien in lister_sauvegardes()[garder:]:
        try:
            os.remove(ancien)
        except OSError:
            pass


def sauvegarde_du_jour_existe():
    aujourdhui = datetime.now().strftime("%Y-%m-%d")
    return any(os.path.basename(p).startswith(f"{PREFIXE}{aujourdhui}") for p in lister_sauvegardes())


def sauvegarde_au_demarrage():
    """Au lancement : une sauvegarde par jour au maximum."""
    if not sauvegarde_du_jour_existe():
        return sauvegarder("demarrage")
    return None
