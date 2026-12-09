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

from database.db_manager import execute_query, transaction
from services.settings_service import get_fonds_de_caisse
from translations import get_text

# Types d'opérations qui ne font pas bouger l'argent de la caisse.
TYPES_SANS_ARGENT = ('Perte Invendus', 'Consommation')


def _somme(query, params):
    res = execute_query(query, params, fetch='one')
    return round(res[0], 2) if res and res[0] is not None else 0


def calculer_cloture(date_str, vendeur_id=None, fonds_de_caisse=None):
    """
    Calcule les chiffres de clôture pour une date (format AAAA-MM-JJ).
    vendeur_id=None -> toute la journée ; sinon seulement les opérations de ce vendeur.
    fonds_de_caisse=None -> on prend le fond réglé par l'admin.
    """
    if fonds_de_caisse is None:
        fonds_de_caisse = get_fonds_de_caisse()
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


def calculer_ecart(montant_attendu, montant_compte):
    """
    Écart = argent compté - argent attendu.
      0        -> la caisse est juste
      négatif  -> il MANQUE de l'argent
      positif  -> il y a de l'argent EN TROP
    """
    return round(montant_compte - montant_attendu, 2)


def enregistrer_cloture(type_cloture, vendeur_id, chiffres, montant_compte):
    """Enregistre une clôture dans l'historique. Renvoie l'écart calculé, ou None en cas d'erreur."""
    ecart = calculer_ecart(chiffres['solde_final'], montant_compte)
    ok = execute_query(
        """INSERT INTO clotures (date_cloture, type_cloture, vendeur_id, fonds_de_caisse, total_ventes,
               encaissements, total_depenses, pertes, montant_attendu, montant_compte, ecart)
           VALUES (datetime('now', 'localtime'), ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (type_cloture, vendeur_id, chiffres['fonds_de_caisse'], chiffres['total_ventes'],
         chiffres['encaissements'], chiffres['total_depenses'], chiffres['pertes'],
         chiffres['solde_final'], round(montant_compte, 2), ecart)
    )
    return ecart if ok else None


def lister_clotures(date_debut, date_fin, vendeur_id=None):
    """
    Historique des clôtures entre deux dates (incluses), les plus récentes en premier.
    Renvoie une liste de dictionnaires.
    """
    query = """
        SELECT c.id, c.date_cloture, c.type_cloture, c.vendeur_id, u.username,
               c.fonds_de_caisse, c.total_ventes, c.encaissements, c.total_depenses, c.pertes,
               c.montant_attendu, c.montant_compte, c.ecart
        FROM clotures c
        LEFT JOIN users u ON c.vendeur_id = u.id
        WHERE date(c.date_cloture) BETWEEN ? AND ?
    """
    params = [date_debut, date_fin]
    if vendeur_id is not None:
        query += " AND c.vendeur_id = ?"
        params.append(vendeur_id)
    query += " ORDER BY c.date_cloture DESC, c.id DESC"

    colonnes = ("id", "date_cloture", "type_cloture", "vendeur_id", "nom_vendeur",
                "fonds_de_caisse", "total_ventes", "encaissements", "total_depenses", "pertes",
                "solde_final", "montant_compte", "ecart")
    return [dict(zip(colonnes, row)) for row in execute_query(query, tuple(params), fetch='all') or []]


def resumer_clotures(clotures):
    """Totaux pour le bas de l'écran : nombre de clôtures, total des écarts, total manquant, total en trop."""
    ecarts = [c['ecart'] or 0 for c in clotures]
    return {
        "nombre": len(clotures),
        "total_ecart": round(sum(ecarts), 2),
        "total_manque": round(sum(e for e in ecarts if e < 0), 2),
        "total_trop": round(sum(e for e in ecarts if e > 0), 2),
    }


def lister_vendeurs():
    """Utilisateurs pouvant faire une clôture : (id, nom)."""
    return execute_query("SELECT id, username FROM users ORDER BY username", fetch='all') or []
