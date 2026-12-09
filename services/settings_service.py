# Fichier: services/settings_service.py
# Rôle: Lire et modifier les réglages de l'application (table `parametres`).

import math

from database.db_manager import execute_query

FONDS_PAR_DEFAUT = 5000


def get_fonds_de_caisse():
    """Fond de caisse fixé par l'admin (5000 si rien n'est encore réglé)."""
    res = execute_query("SELECT valeur FROM parametres WHERE cle = 'fonds_de_caisse'", fetch='one')
    try:
        return float(res[0]) if res else FONDS_PAR_DEFAUT
    except (TypeError, ValueError):
        return FONDS_PAR_DEFAUT


def set_fonds_de_caisse(montant):
    """Change le fond de caisse. Renvoie (succès, message)."""
    try:
        montant = round(float(montant), 2)
    except (TypeError, ValueError):
        return False, "Montant invalide."
    if not math.isfinite(montant):      # refuse "nan" et "inf", que float() accepte
        return False, "Montant invalide."
    if montant < 0:
        return False, "Le fond de caisse ne peut pas être négatif."
    ok = execute_query(
        "INSERT OR REPLACE INTO parametres (cle, valeur) VALUES ('fonds_de_caisse', ?)",
        (str(montant),)
    )
    return (True, "OK") if ok else (False, "Erreur lors de l'enregistrement.")
