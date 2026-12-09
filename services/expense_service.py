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
    def get_purchasable_products():
        """
        Produits que le vendeur peut acheter : matières premières (type 'consommation')
        et produits achetés pour être revendus (origine 'achete').
        Renvoie (id, nom, prix_achat, stock).
        """
        return execute_query(
            "SELECT id, nom, prix_achat, stock FROM produits WHERE type = 'consommation' OR origine = 'achete' ORDER BY nom",
            fetch='all'
        ) or []

    @staticmethod
    def get_suppliers(inclure_solde=False):
        """
        Tous les fournisseurs : (id, nom, solde_credit). Solde négatif = on leur doit.
        Le solde n'est renvoyé que si inclure_solde=True (réservé à l'admin) ; sinon il vaut None.
        """
        colonne_solde = "solde_credit" if inclure_solde else "NULL"
        return execute_query(
            f"SELECT id, nom, {colonne_solde} FROM partenaires WHERE type_partenaire = 'fournisseur' ORDER BY nom",
            fetch='all'
        ) or []

    @staticmethod
    def get_resale_suppliers():
        """Fournisseurs pour l'onglet 'Paiement fournisseur' : tous les fournisseurs (id, nom)."""
        return [(fid, nom) for fid, nom, _ in ExpenseService.get_suppliers()]

    @staticmethod
    def get_employees():
        """Récupère la liste des employés avec leur salaire de référence."""
        return execute_query("SELECT id, nom, salaire FROM employes ORDER BY nom", fetch='all') or []

    @staticmethod
    def record_product_purchase(produit_id, quantite, prix_unitaire, fournisseur_id, user_id, paye_comptant=None):
        """
        Enregistre l'achat d'un produit et met à jour le stock.
          - Payé COMPTANT (avec ou sans fournisseur) : l'argent sort de la caisse maintenant,
            la dette du fournisseur ne bouge pas.
          - À CRÉDIT (fournisseur obligatoire) : la dette envers le fournisseur augmente,
            AUCUN argent ne sort de la caisse maintenant (il sortira lors du paiement fournisseur).
        Par défaut : à crédit s'il y a un fournisseur, comptant sinon.
        """
        if paye_comptant is None:
            paye_comptant = fournisseur_id is None
        if not paye_comptant and not fournisseur_id:
            return False, "Un achat à crédit nécessite un fournisseur."
        if quantite <= 0 or prix_unitaire < 0:
            return False, "Quantité ou prix invalide."

        cout_total = round(quantite * prix_unitaire, 2)
        try:
            with transaction() as cur:
                cur.execute(
                    "INSERT INTO stock_entries (produit_id, quantite_ajoutee, prix_achat_unitaire, cout_total, date_ajout, user_id, partenaire_id) VALUES (?, ?, ?, ?, datetime('now', 'localtime'), ?, ?)",
                    (produit_id, quantite, prix_unitaire, cout_total, user_id, fournisseur_id)
                )
                cur.execute("UPDATE produits SET stock = stock + ?, prix_achat = ? WHERE id = ?", (quantite, prix_unitaire, produit_id))

                if paye_comptant and not fournisseur_id:
                    # Achat comptant sans fournisseur (ex: au marché) : simple sortie d'argent
                    cur.execute("SELECT nom FROM produits WHERE id = ?", (produit_id,))
                    produit = cur.fetchone()
                    description = f"Achat: {quantite:g}x {produit[0] if produit else 'Inconnu'}"
                    cur.execute(
                        "INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id) VALUES (?, ?, datetime('now', 'localtime'), ?, ?)",
                        (description, -cout_total, 'Achat Produit', user_id)
                    )
                elif paye_comptant:
                    # Achat comptant chez un fournisseur = achat + paiement immédiat :
                    # sa dette ne bouge pas au final, l'argent sort de la caisse, et son historique reste juste.
                    cur.execute("SELECT nom FROM partenaires WHERE id = ?", (fournisseur_id,))
                    fournisseur = cur.fetchone()
                    cur.execute(
                        "INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id, partenaire_id) VALUES (?, ?, datetime('now', 'localtime'), ?, ?, ?)",
                        (f"Paiement Fournisseur: {fournisseur[0] if fournisseur else ''}", -cout_total, 'Paiement Fournisseur', user_id, fournisseur_id)
                    )
                else:
                    cur.execute("UPDATE partenaires SET solde_credit = solde_credit - ? WHERE id = ?", (cout_total, fournisseur_id))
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