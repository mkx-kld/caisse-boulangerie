# Fichier: services/expense_service.py
# Rôle: Gère la logique des dépenses : récupération des listes et enregistrement des transactions.

import sqlite3
import traceback

from database.db_manager import execute_query, transaction

class ExpenseService:

    @staticmethod
    def get_consumable_products():
        """Récupère les produits de type 'consommation' (matières premières)."""
        return execute_query("SELECT id, nom, prix_achat, stock FROM produits WHERE type='consommation' ORDER BY nom", fetch='all') or []

    @staticmethod
    def get_resale_suppliers():
        """
        Récupère les fournisseurs de produits de revente.
        Un fournisseur de revente est un fournisseur qui a fourni un produit destiné à la vente directe (origine='achete').
        """
        query = """
            SELECT DISTINCT p.id, p.nom
            FROM partenaires p
            JOIN stock_entries se ON p.id = se.partenaire_id
            JOIN produits pr ON se.produit_id = pr.id
            WHERE p.type_partenaire = 'fournisseur' AND pr.origine = 'achete'
            ORDER BY p.nom
        """
        return execute_query(query, fetch='all') or []

    @staticmethod
    def get_employees():
        """Récupère la liste des employés avec leur salaire de référence."""
        return execute_query("SELECT id, nom, salaire FROM employes ORDER BY nom", fetch='all') or []

    @staticmethod
    def record_product_purchase(produit_id, quantite, prix_unitaire, fournisseur_id, user_id):
        """
        Enregistre l'achat d'un produit et met à jour le stock.
          - AVEC fournisseur : achat à crédit -> la dette envers le fournisseur augmente,
            AUCUN argent ne sort de la caisse maintenant (il sortira lors du paiement fournisseur).
          - SANS fournisseur : achat payé comptant -> sortie d'argent de la caisse.
        (Avant, les deux étaient faits en même temps : la dépense était comptée deux fois.)
        """
        cout_total = round(quantite * prix_unitaire, 2)
        try:
            with transaction() as cur:
                cur.execute(
                    "INSERT INTO stock_entries (produit_id, quantite_ajoutee, prix_achat_unitaire, cout_total, date_ajout, user_id, partenaire_id) VALUES (?, ?, ?, ?, datetime('now', 'localtime'), ?, ?)",
                    (produit_id, quantite, prix_unitaire, cout_total, user_id, fournisseur_id)
                )
                cur.execute("UPDATE produits SET stock = stock + ?, prix_achat = ? WHERE id = ?", (quantite, prix_unitaire, produit_id))

                if fournisseur_id:
                    cur.execute("UPDATE partenaires SET solde_credit = solde_credit - ? WHERE id = ?", (cout_total, fournisseur_id))
                else:
                    cur.execute("SELECT nom FROM produits WHERE id = ?", (produit_id,))
                    produit = cur.fetchone()
                    description = f"Achat: {quantite}x {produit[0] if produit else 'Inconnu'}"
                    cur.execute(
                        "INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id) VALUES (?, ?, datetime('now', 'localtime'), ?, ?)",
                        (description, -cout_total, 'Achat Produit', user_id)
                    )
            return True, "Achat enregistré avec succès."
        except sqlite3.Error:
            traceback.print_exc()
            return False, "Une erreur est survenue lors de l'enregistrement."

    @staticmethod
    def record_salary_payment(employee_id, montant, user_id):
        """Enregistre le paiement d'un salaire."""
        employe = execute_query("SELECT nom FROM employes WHERE id=?", (employee_id,), fetch='one')
        if not employe:
            return False, "Employé non trouvé."
            
        description = f"Paiement Salaire: {employe[0]}"
        montant_negatif = -abs(float(montant))
        
        query = "INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id) VALUES (?, ?, datetime('now', 'localtime'), ?, ?)"
        execute_query(query, (description, montant_negatif, 'Salaire', user_id))
        return True, "Salaire enregistré."

    @staticmethod
    def record_manual_expense(description, montant, user_id):
        """Enregistre une dépense manuelle diverse."""
        montant_negatif = -abs(float(montant))
        query = "INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id) VALUES (?, ?, datetime('now', 'localtime'), ?, ?)"
        execute_query(query, (description, montant_negatif, 'Dépense Manuelle', user_id))
        return True, "Dépense enregistrée."