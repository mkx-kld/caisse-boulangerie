# Fichier: services/stats_service.py
# Rôle: Chiffres de la page « الإحصائيات » (admin).
#
# Définitions (les mêmes partout) :
#   - Ventes au comptoir  : somme des ventes encaissées (table ventes).
#   - Ventes à crédit     : marchandise livrée aux clients à crédit (pas encore payée).
#   - Chiffre d'affaires  : comptoir + crédit (tout ce qui a été vendu).
#   - Encaissements       : argent reçu des clients à crédit (paiements de dettes).
#   - Dépenses            : argent sorti de la caisse (achats, salaires, fournisseurs, divers).
#                           Les pertes d'invendus et la consommation ne sont PAS de l'argent sorti.
#   - Solde de caisse     : comptoir + encaissements - dépenses (ce que la caisse a gagné sur la période).

from datetime import date, timedelta

from database.db_manager import execute_query
from services.closure_service import TYPES_SANS_ARGENT

PERIODES = ("jour", "7j", "30j", "mois")


def periode(code, aujourdhui=None):
    """Renvoie (début, fin) au format AAAA-MM-JJ pour : jour, 7j, 30j, mois (mois en cours)."""
    fin = aujourdhui or date.today()
    if code == "jour":
        debut = fin
    elif code == "7j":
        debut = fin - timedelta(days=6)
    elif code == "30j":
        debut = fin - timedelta(days=29)
    elif code == "mois":
        debut = fin.replace(day=1)
    else:
        raise ValueError(code)
    return debut.isoformat(), fin.isoformat()


def _jours(debut, fin):
    d, f = date.fromisoformat(debut), date.fromisoformat(fin)
    return [(d + timedelta(days=i)).isoformat() for i in range((f - d).days + 1)]


def _valeur(query, params):
    row = execute_query(query, params, fetch='one')
    return (row[0] or 0) if row else 0


def resume(debut, fin):
    """Les chiffres clés de la période (voir les définitions en haut du fichier)."""
    p = (debut, fin)
    comptoir = _valeur("SELECT SUM(total) FROM ventes WHERE date(date_vente) BETWEEN ? AND ?", p)
    nb_ventes = _valeur("SELECT COUNT(*) FROM ventes WHERE date(date_vente) BETWEEN ? AND ?", p)
    credit = _valeur("SELECT SUM(montant_total) FROM livraisons_clients WHERE date(date_livraison) BETWEEN ? AND ?", p)
    encaissements = _valeur("SELECT SUM(montant) FROM transactions WHERE type_transaction = 'Paiement Client' "
                            "AND date(date) BETWEEN ? AND ?", p)
    marques = ",".join("?" * len(TYPES_SANS_ARGENT))
    depenses = -_valeur(f"SELECT SUM(montant) FROM transactions WHERE montant < 0 AND type_transaction NOT IN ({marques}) "
                        "AND date(date) BETWEEN ? AND ?", (*TYPES_SANS_ARGENT, *p))
    pertes = -_valeur(f"SELECT SUM(montant) FROM transactions WHERE type_transaction IN ({marques}) "
                      "AND date(date) BETWEEN ? AND ?", (*TYPES_SANS_ARGENT, *p))
    return {
        'comptoir': round(comptoir, 2),
        'nb_ventes': int(nb_ventes),
        'panier_moyen': round(comptoir / nb_ventes, 2) if nb_ventes else 0,
        'credit': round(credit, 2),
        'chiffre_affaires': round(comptoir + credit, 2),
        'encaissements': round(encaissements, 2),
        'depenses': round(depenses, 2),
        'pertes': round(pertes, 2),
        'solde_caisse': round(comptoir + encaissements - depenses, 2),
    }


def ventes_par_jour(debut, fin):
    """[(jour, comptoir, crédit)] pour CHAQUE jour de la période (0 les jours sans vente)."""
    comptoir = dict(execute_query("SELECT date(date_vente), SUM(total) FROM ventes WHERE date(date_vente) BETWEEN ? AND ? "
                                  "GROUP BY date(date_vente)", (debut, fin), fetch='all') or [])
    credit = dict(execute_query("SELECT date(date_livraison), SUM(montant_total) FROM livraisons_clients "
                                "WHERE date(date_livraison) BETWEEN ? AND ? GROUP BY date(date_livraison)",
                                (debut, fin), fetch='all') or [])
    return [(j, round(comptoir.get(j, 0) or 0, 2), round(credit.get(j, 0) or 0, 2)) for j in _jours(debut, fin)]


def ventes_par_heure(debut, fin):
    """{heure (0-23): (montant, nombre de ventes)} au comptoir : pour voir les heures de pointe."""
    lignes = execute_query("SELECT CAST(strftime('%H', date_vente) AS INTEGER), SUM(total), COUNT(*) FROM ventes "
                           "WHERE date(date_vente) BETWEEN ? AND ? GROUP BY 1", (debut, fin), fetch='all') or []
    return {h: (round(m or 0, 2), n) for h, m, n in lignes}


def meilleurs_produits(debut, fin, limite=10):
    """[(nom, quantité, montant)] les plus vendus (comptoir + crédit), du plus gros montant au plus petit."""
    lignes = execute_query("""
        SELECT nom, SUM(qte), SUM(montant) FROM (
            SELECT p.nom AS nom, d.quantite AS qte, d.quantite * d.prix_unitaire AS montant
            FROM details_vente d JOIN ventes v ON d.vente_id = v.id JOIN produits p ON d.produit_id = p.id
            WHERE date(v.date_vente) BETWEEN ? AND ?
            UNION ALL
            SELECT p.nom, l.quantite, l.montant_total
            FROM livraisons_clients l JOIN produits p ON l.produit_id = p.id
            WHERE date(l.date_livraison) BETWEEN ? AND ?
        ) GROUP BY nom ORDER BY SUM(montant) DESC, nom LIMIT ?
    """, (debut, fin, debut, fin, limite), fetch='all') or []
    return [(nom, qte or 0, round(montant or 0, 2)) for nom, qte, montant in lignes]
