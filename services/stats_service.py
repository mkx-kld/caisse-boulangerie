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

import calendar
from datetime import date, timedelta

from database.db_manager import execute_query
from services.closure_service import TYPES_SANS_ARGENT

MODES = ("jour", "mois", "annee", "tout")     # vues « calendrier » : un jour, un mois, une année, toutes les années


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


# ---------------------------------------------------------------------------
# Vues « calendrier » : on choisit un jour, un mois ou une année et on recule dans le temps.
# ---------------------------------------------------------------------------

def _moins_un_an(d):
    """Même date l'année d'avant (le 29 février devient le 28)."""
    try:
        return d.replace(year=d.year - 1)
    except ValueError:
        return d.replace(year=d.year - 1, day=28)


def premiere_date():
    """Date de la toute première vente (comptoir ou crédit), ou None si la base est vide."""
    row = execute_query("SELECT MIN(d) FROM (SELECT MIN(date(date_vente)) AS d FROM ventes "
                        "UNION ALL SELECT MIN(date(date_livraison)) FROM livraisons_clients)", fetch='one')
    return date.fromisoformat(row[0]) if row and row[0] else None


def bornes(mode, ref, aujourdhui=None):
    """(début, fin) en dates pour la vue `mode` qui contient le jour `ref`."""
    aujourdhui = aujourdhui or date.today()
    if mode == "jour":
        return ref, ref
    if mode == "mois":
        return ref.replace(day=1), ref.replace(day=calendar.monthrange(ref.year, ref.month)[1])
    if mode == "annee":
        return date(ref.year, 1, 1), date(ref.year, 12, 31)
    if mode == "tout":
        return (premiere_date() or aujourdhui), aujourdhui
    raise ValueError(mode)


def decaler(mode, ref, pas):
    """Jour de référence avancé (pas > 0) ou reculé (pas < 0) d'un jour, d'un mois ou d'une année."""
    if mode == "jour":
        return ref + timedelta(days=pas)
    if mode == "mois":
        m = ref.month - 1 + pas
        annee, mois = ref.year + m // 12, m % 12 + 1
        return date(annee, mois, min(ref.day, calendar.monthrange(annee, mois)[1]))
    if mode == "annee":
        try:
            return ref.replace(year=ref.year + pas)
        except ValueError:
            return ref.replace(year=ref.year + pas, day=28)
    return ref


def periode_comparaison(mode, debut, fin, aujourdhui=None):
    """
    Période à laquelle on compare (ou None) :
      jour        -> le même jour de la semaine précédente
      mois, année -> la même période un an avant.
    Pour une période en cours, on compare à la même longueur (ex. 1er au 9 décembre
    contre 1er au 9 décembre de l'an dernier), sinon la comparaison serait injuste.
    """
    aujourdhui = aujourdhui or date.today()
    if mode == "tout" or debut > aujourdhui:
        return None
    fin = min(fin, aujourdhui)
    if mode == "jour":
        return debut - timedelta(days=7), fin - timedelta(days=7)
    return _moins_un_an(debut), _moins_un_an(fin)


def variation(actuel, ancien):
    """Évolution en % (arrondie), ou None si rien à comparer."""
    if not ancien:
        return None
    return round((actuel - ancien) / abs(ancien) * 100)


def ventes_par_mois(annee):
    """[(mois 1-12, comptoir, crédit)] pour les 12 mois de l'année."""
    debut, fin = f"{annee}-01-01", f"{annee}-12-31"
    comptoir = dict(execute_query("SELECT CAST(strftime('%m', date_vente) AS INTEGER), SUM(total) FROM ventes "
                                  "WHERE date(date_vente) BETWEEN ? AND ? GROUP BY 1", (debut, fin), fetch='all') or [])
    credit = dict(execute_query("SELECT CAST(strftime('%m', date_livraison) AS INTEGER), SUM(montant_total) "
                                "FROM livraisons_clients WHERE date(date_livraison) BETWEEN ? AND ? GROUP BY 1",
                                (debut, fin), fetch='all') or [])
    return [(m, round(comptoir.get(m, 0) or 0, 2), round(credit.get(m, 0) or 0, 2)) for m in range(1, 13)]


def ventes_par_annee(aujourdhui=None):
    """[(année, comptoir, crédit)] de la première année de ventes jusqu'à l'année en cours."""
    aujourdhui = aujourdhui or date.today()
    premiere = premiere_date()
    if not premiere:
        return [(aujourdhui.year, 0, 0)]
    comptoir = dict(execute_query("SELECT CAST(strftime('%Y', date_vente) AS INTEGER), SUM(total) FROM ventes GROUP BY 1",
                                  fetch='all') or [])
    credit = dict(execute_query("SELECT CAST(strftime('%Y', date_livraison) AS INTEGER), SUM(montant_total) "
                                "FROM livraisons_clients GROUP BY 1", fetch='all') or [])
    return [(a, round(comptoir.get(a, 0) or 0, 2), round(credit.get(a, 0) or 0, 2))
            for a in range(premiere.year, aujourdhui.year + 1)]
