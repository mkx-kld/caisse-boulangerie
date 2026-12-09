# Fichier: services/stock_service.py
# Rôle: Calcul unique des mouvements de stock (ventes, ventes à crédit, annulations).
#
# Règle :
#   - Produit SANS recette  -> on retire la quantité vendue du produit lui-même.
#   - Produit AVEC recette  -> on retire, pour CHAQUE ingrédient,
#                              quantité vendue x quantité d'ingrédient par unité.
#     Exemple : 10 baguettes avec 0.25 kg de pâte chacune -> on retire 2.5 kg de pâte.

from utils import nombre_simple


def mouvements_stock(cur, produit_id, quantite):
    """
    Renvoie la liste des (id_produit, quantité) à retirer du stock
    quand on vend `quantite` unités du produit `produit_id`.
    """
    cur.execute(
        "SELECT ingredient_id, quantite_ingredient FROM produit_composition WHERE produit_final_id = ?",
        (produit_id,)
    )
    recette = cur.fetchall()
    if not recette:
        return [(produit_id, quantite)]
    return [(ingredient_id, quantite * (qte_ingredient or 0)) for ingredient_id, qte_ingredient in recette]


def verifier_stock(panier):
    """
    Liste les produits dont le stock va passer en négatif avec ce panier.
    C'est un simple AVERTISSEMENT : la vente reste autorisée.

    On ne vérifie que les produits dont le stock est suivi, c'est-à-dire :
    marqués "géré en stock", OU qui ont déjà reçu du stock, OU dont le stock n'est pas à zéro.
    (Sinon un pain fait sur place, jamais mis en stock, déclencherait l'alerte à chaque vente.)

    Renvoie une liste de {'nom', 'stock', 'besoin'}.
    """
    from database.db_manager import transaction  # import local : ce module reste utilisable sans base

    besoins = {}
    with transaction() as cur:
        for item in panier:
            if item.get('id') is None:
                continue
            for id_stock, qte in mouvements_stock(cur, item['id'], item['qte']):
                besoins[id_stock] = besoins.get(id_stock, 0) + qte

        alertes = []
        for id_stock, besoin in besoins.items():
            cur.execute(
                """SELECT nom, stock, gere_en_stock,
                          EXISTS(SELECT 1 FROM stock_entries WHERE produit_id = produits.id)
                   FROM produits WHERE id = ?""",
                (id_stock,)
            )
            row = cur.fetchone()
            if not row:
                continue
            nom, stock, gere, a_des_entrees = row
            stock = stock or 0
            suivi = gere == 1 or a_des_entrees or stock != 0
            if suivi and stock - besoin < 0:
                alertes.append({'nom': nom, 'stock': round(stock, 3), 'besoin': round(besoin, 3)})
    return alertes


def texte_alerte_stock(alertes, modele):
    """Met en forme les alertes avec le modèle traduit (une ligne par produit)."""
    return "\n".join(modele.format(nom=a['nom'], stock=nombre_simple(a['stock']), besoin=nombre_simple(a['besoin'])) for a in alertes)


def retirer_stock(cur, produit_id, quantite):
    """Retire du stock ce qu'a consommé la vente de `quantite` unités de `produit_id`."""
    for id_a_modifier, qte in mouvements_stock(cur, produit_id, quantite):
        cur.execute("UPDATE produits SET stock = stock - ? WHERE id = ?", (qte, id_a_modifier))


def remettre_stock(cur, produit_id, quantite):
    """Inverse de retirer_stock (utilisé quand on annule une vente)."""
    for id_a_modifier, qte in mouvements_stock(cur, produit_id, quantite):
        cur.execute("UPDATE produits SET stock = stock + ? WHERE id = ?", (qte, id_a_modifier))
