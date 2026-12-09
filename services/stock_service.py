# Fichier: services/stock_service.py
# Rôle: Calcul unique des mouvements de stock (ventes, ventes à crédit, annulations).
#
# Règle :
#   - Produit SANS recette  -> on retire la quantité vendue du produit lui-même.
#   - Produit AVEC recette  -> on retire, pour CHAQUE ingrédient,
#                              quantité vendue x quantité d'ingrédient par unité.
#     Exemple : 10 baguettes avec 0.25 kg de pâte chacune -> on retire 2.5 kg de pâte.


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


def retirer_stock(cur, produit_id, quantite):
    """Retire du stock ce qu'a consommé la vente de `quantite` unités de `produit_id`."""
    for id_a_modifier, qte in mouvements_stock(cur, produit_id, quantite):
        cur.execute("UPDATE produits SET stock = stock - ? WHERE id = ?", (qte, id_a_modifier))


def remettre_stock(cur, produit_id, quantite):
    """Inverse de retirer_stock (utilisé quand on annule une vente)."""
    for id_a_modifier, qte in mouvements_stock(cur, produit_id, quantite):
        cur.execute("UPDATE produits SET stock = stock + ? WHERE id = ?", (qte, id_a_modifier))
