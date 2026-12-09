# Fichier: services/closure_service.py
# Rôle: Calculs de la clôture de caisse (fin de service / fin de journée).
#
# Règle importante : le "solde en caisse" ne compte QUE l'argent qui entre ou sort vraiment.
#   - Ventes comptant                        -> entrée  (+)
#   - Paiements de clients à crédit           -> entrée  (+)
#   - Salaires, dépenses, paiements fournisseurs, achats comptant -> sortie (-)
#   - Pertes d'invendus, consommation interne -> PAS d'argent : affichées à part, pour information.

import sqlite3
import traceback

from config import FONDS_DE_CAISSE
from database.db_manager import execute_query, transaction
from translations import get_text

# Types d'opérations qui ne font pas bouger l'argent de la caisse.
TYPES_SANS_ARGENT = ('Perte Invendus', 'Consommation')


def _somme(query, params):
    res = execute_query(query, params, fetch='one')
    return round(res[0], 2) if res and res[0] is not None else 0


def calculer_cloture(date_str, vendeur_id=None, fonds_de_caisse=FONDS_DE_CAISSE):
    """
    Calcule les chiffres de clôture pour une date (format AAAA-MM-JJ).
    vendeur_id=None -> toute la journée ; sinon seulement les opérations de ce vendeur.
    """
    filtre_v, params_v = ("", ()) if vendeur_id is None else (" AND vendeur_id = ?", (vendeur_id,))
    sans_argent = ",".join("?" * len(TYPES_SANS_ARGENT))

    total_ventes = _somme(
        f"SELECT SUM(total) FROM ventes WHERE date(date_vente) = ?{filtre_v}",
        (date_str, *params_v)
    )
    encaissements = _somme(
        f"SELECT SUM(montant) FROM transactions WHERE date(date) = ? AND montant > 0 "
        f"AND type_transaction NOT IN ({sans_argent}){filtre_v}",
        (date_str, *TYPES_SANS_ARGENT, *params_v)
    )
    depenses = _somme(
        f"SELECT SUM(montant) FROM transactions WHERE date(date) = ? AND montant < 0 "
        f"AND type_transaction NOT IN ({sans_argent}){filtre_v}",
        (date_str, *TYPES_SANS_ARGENT, *params_v)
    )
    pertes = _somme(
        f"SELECT SUM(montant) FROM transactions WHERE date(date) = ? "
        f"AND type_transaction IN ({sans_argent}){filtre_v}",
        (date_str, *TYPES_SANS_ARGENT, *params_v)
    )

    return {
        "fonds_de_caisse": fonds_de_caisse,
        "total_ventes": total_ventes,
        "encaissements": encaissements,      # positif
        "total_depenses": depenses,          # négatif
        "pertes": pertes,                    # négatif, pour information
        "solde_final": round(fonds_de_caisse + total_ventes + encaissements + depenses, 2),
    }


def enregistrer_invendus(invendus, user_id):
    """
    Enregistre les pertes d'invendus (sans argent) et remet le stock journalier à zéro,
    en une seule opération. `invendus` : liste de {'id', 'nom', 'qte', 'cout_perte'}.
    """
    try:
        with transaction() as cur:
            for item in invendus:
                description = get_text("unsold_loss_description").format(qte=item['qte'], nom=item['nom'])
                cur.execute(
                    "INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id) VALUES (?, ?, datetime('now', 'localtime'), ?, ?)",
                    (description, -abs(round(item['cout_perte'], 2)), 'Perte Invendus', user_id)
                )
                cur.execute("UPDATE produits SET stock = 0 WHERE id = ?", (item['id'],))
        return True
    except sqlite3.Error:
        traceback.print_exc()
        return False
