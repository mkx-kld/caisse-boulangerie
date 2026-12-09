# Fichier: services/sales_service.py
# Rôle: Gère toute la logique métier et les interactions avec la base de données pour les ventes.

import sqlite3
import traceback
from datetime import datetime

from database.db_manager import execute_query, transaction
from services.stock_service import retirer_stock, remettre_stock
from translations import get_text


class SalesService:
    @staticmethod
    def get_categories_for_sale():
        """Récupère les catégories de produits destinés à la vente."""
        query = "SELECT DISTINCT c.nom FROM categories c JOIN produits p ON c.id = p.categorie_id WHERE p.type = 'vente' ORDER BY c.nom"
        return [row[0] for row in execute_query(query, fetch='all') or []]

    @staticmethod
    def get_products_by_category(categorie):
        """Récupère les produits d'une catégorie : (id, nom, prix, photo_path)."""
        query = "SELECT p.id, p.nom, p.prix, p.photo_path FROM produits p JOIN categories c ON p.categorie_id = c.id WHERE c.nom = ? AND p.type = 'vente' ORDER BY p.nom"
        return execute_query(query, (categorie,), fetch='all') or []

    @staticmethod
    def calculer_total(panier):
        """Total d'un panier : somme de prix x quantité, arrondi au centime."""
        return round(sum(item['prix'] * item['qte'] for item in panier), 2)

    @staticmethod
    def record_sale(panier, vendeur_id):
        """
        Enregistre une vente complète (vente, détails, mise à jour stock) en UNE seule opération :
        si une étape échoue, rien n'est enregistré.
        Renvoie l'id de la vente, ou None en cas d'échec.
        """
        if not panier or vendeur_id is None:
            return None

        total_vente = SalesService.calculer_total(panier)
        try:
            with transaction() as cur:
                cur.execute(
                    "INSERT INTO ventes (total, date_vente, vendeur_id) VALUES (?, datetime('now', 'localtime'), ?)",
                    (total_vente, vendeur_id)
                )
                vente_id = cur.lastrowid

                for item in panier:
                    produit_id = item.get('id')
                    if produit_id is None:
                        cur.execute("SELECT id FROM produits WHERE nom = ?", (item['nom'],))
                        row = cur.fetchone()
                        if not row:
                            raise ValueError(f"Produit introuvable : {item['nom']}")
                        produit_id = row[0]

                    cur.execute(
                        "INSERT INTO details_vente (vente_id, produit_id, quantite, prix_unitaire) VALUES (?, ?, ?, ?)",
                        (vente_id, produit_id, item['qte'], item['prix'])
                    )
                    retirer_stock(cur, produit_id, item['qte'])
            return vente_id
        except (sqlite3.Error, ValueError):
            traceback.print_exc()
            return None

    @staticmethod
    def get_daily_sales_history():
        """Récupère l'historique des ventes pour la journée en cours."""
        today_date = datetime.now().strftime('%Y-%m-%d')
        ventes = execute_query(
            "SELECT id, time(date_vente), total FROM ventes WHERE date(date_vente) = ? ORDER BY date_vente DESC",
            (today_date,), fetch='all'
        ) or []

        sales_history = []
        for vente_id, heure, total in ventes:
            details_list = execute_query(
                "SELECT p.nom, dv.quantite FROM details_vente dv JOIN produits p ON p.id = dv.produit_id WHERE dv.vente_id = ?",
                (vente_id,), fetch='all'
            ) or []
            details_str = get_text("list_separator").join([f"{qte}x {nom}" for nom, qte in details_list])
            sales_history.append({
                "id": vente_id,
                "heure": heure.split('.')[0],
                "total": total,
                "details": details_str
            })
        return sales_history

    @staticmethod
    def delete_sale_from_history(vente_id):
        """
        Supprime une vente et remet le stock exactement comme il était
        (ingrédients compris pour les produits avec recette).
        Renvoie True si la suppression a réussi.
        """
        try:
            with transaction() as cur:
                cur.execute("SELECT produit_id, quantite FROM details_vente WHERE vente_id = ?", (vente_id,))
                for prod_id, qte in cur.fetchall():
                    if prod_id is not None:
                        remettre_stock(cur, prod_id, qte)
                cur.execute("DELETE FROM details_vente WHERE vente_id = ?", (vente_id,))
                cur.execute("DELETE FROM ventes WHERE id = ?", (vente_id,))
            return True
        except sqlite3.Error:
            traceback.print_exc()
            return False
