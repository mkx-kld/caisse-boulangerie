# Fichier: services/sales_service.py
# Rôle: Gère toute la logique métier et les interactions avec la base de données pour les ventes.

from datetime import datetime
from database.db_manager import execute_query, transaction
from translations import get_text, get_display_name

class SalesService:
    @staticmethod
    def get_categories_for_sale():
        """
        Récupère les catégories de produits destinés à la vente : (nom_fr,
        nom_ar) par catégorie. nom_fr reste l'identifiant utilisé pour
        filtrer les produits (get_products_by_category) ; nom_ar ne sert
        qu'à choisir le texte affiché selon la langue courante.
        """
        query = "SELECT DISTINCT c.nom, c.nom_ar FROM categories c JOIN produits p ON c.id = p.categorie_id WHERE p.type = 'vente' ORDER BY c.nom"
        return execute_query(query, fetch='all') or []

    @staticmethod
    def get_products_by_category(categorie):
        """Récupère les produits d'une catégorie spécifique (categorie = nom français, identifiant inchangé)."""
        query = "SELECT p.nom, p.nom_ar, p.prix, p.photo_path FROM produits p JOIN categories c ON p.categorie_id = c.id WHERE c.nom = ? AND p.type = 'vente' ORDER BY p.nom"
        return execute_query(query, (categorie,), fetch='all') or []

    @staticmethod
    def record_sale(panier, vendeur_id, montant_recu=None, monnaie_rendue=None):
        """
        Enregistre une vente complète (vente, détails, mise à jour stock) de
        façon atomique : soit tout est enregistré, soit rien ne l'est.
        Pour un produit composé, CHAQUE ingrédient de sa composition est
        décrémenté selon sa quantité (quantite_ingredient).

        montant_recu / monnaie_rendue sont optionnels (traçabilité de la
        monnaie rendue au client) : None si non renseignés, comme pour
        toutes les ventes enregistrées avant l'ajout de cette fonctionnalité.
        """
        if not panier or vendeur_id is None:
            return None

        total_vente = sum(item['prix'] * item['qte'] for item in panier)

        try:
            with transaction() as cur:
                cur.execute(
                    "INSERT INTO ventes (total, date_vente, vendeur_id, montant_recu, monnaie_rendue) VALUES (?, datetime('now', 'localtime'), ?, ?, ?)",
                    (total_vente, vendeur_id, montant_recu, monnaie_rendue)
                )
                vente_id = cur.lastrowid

                for item in panier:
                    cur.execute("SELECT id FROM produits WHERE nom = ?", (item['nom'],))
                    produit_row = cur.fetchone()
                    if not produit_row:
                        continue
                    produit_id = produit_row[0]

                    cur.execute(
                        "INSERT INTO details_vente (vente_id, produit_id, quantite, prix_unitaire) VALUES (?, ?, ?, ?)",
                        (vente_id, produit_id, item['qte'], item['prix'])
                    )

                    # Décrémente le stock : tous les ingrédients si produit composé,
                    # sinon le produit lui-même.
                    cur.execute(
                        "SELECT ingredient_id, quantite_ingredient FROM produit_composition WHERE produit_final_id = ?",
                        (produit_id,)
                    )
                    composition = cur.fetchall()
                    if composition:
                        for ingredient_id, quantite_ingredient in composition:
                            cur.execute(
                                "UPDATE produits SET stock = stock - ? WHERE id = ?",
                                (item['qte'] * quantite_ingredient, ingredient_id)
                            )
                    else:
                        cur.execute(
                            "UPDATE produits SET stock = stock - ? WHERE id = ?",
                            (item['qte'], produit_id)
                        )
            return vente_id
        except Exception as e:
            print(f"Erreur lors de l'enregistrement de la vente: {e}")
            return None

    @staticmethod
    def get_daily_sales_history():
        """Récupère l'historique des ventes pour la journée en cours."""
        today_date = datetime.now().strftime('%Y-%m-%d')
        ventes = execute_query(
            "SELECT id, time(date_vente), total, montant_recu, monnaie_rendue FROM ventes WHERE date(date_vente) = ? ORDER BY date_vente DESC",
            (today_date,), fetch='all'
        ) or []

        sales_history = []
        for vente_id, heure, total, montant_recu, monnaie_rendue in ventes:
            details_list = execute_query(
                "SELECT p.nom, p.nom_ar, dv.quantite FROM details_vente dv JOIN produits p ON p.id = dv.produit_id WHERE dv.vente_id = ?",
                (vente_id,), fetch='all'
            ) or []
            details_str = get_text("list_separator").join([f"{qte}x {get_display_name(nom, nom_ar)}" for nom, nom_ar, qte in details_list])
            sales_history.append({
                "id": vente_id,
                "heure": heure.split('.')[0][:5],
                "total": total,
                "details": details_str,
                "montant_recu": montant_recu,
                "monnaie_rendue": monnaie_rendue,
            })
        return sales_history

    @staticmethod
    def delete_sale_from_history(vente_id):
        """
        Supprime une vente et restaure le stock, de façon atomique.
        Utilise EXACTEMENT la même logique de composition que record_sale,
        mais dans le sens inverse (restauration au lieu de décrémentation).
        """
        try:
            with transaction() as cur:
                cur.execute(
                    "SELECT produit_id, quantite FROM details_vente WHERE vente_id = ?",
                    (vente_id,)
                )
                details_vente = cur.fetchall()

                for produit_id, qte in details_vente:
                    cur.execute(
                        "SELECT ingredient_id, quantite_ingredient FROM produit_composition WHERE produit_final_id = ?",
                        (produit_id,)
                    )
                    composition = cur.fetchall()
                    if composition:
                        for ingredient_id, quantite_ingredient in composition:
                            cur.execute(
                                "UPDATE produits SET stock = stock + ? WHERE id = ?",
                                (qte * quantite_ingredient, ingredient_id)
                            )
                    else:
                        cur.execute(
                            "UPDATE produits SET stock = stock + ? WHERE id = ?",
                            (qte, produit_id)
                        )

                cur.execute("DELETE FROM ventes WHERE id = ?", (vente_id,))
            return True
        except Exception as e:
            print(f"Erreur lors de la suppression de la vente: {e}")
            return False