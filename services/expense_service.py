# Fichier: services/expense_service.py
# Rôle: Gère la logique des dépenses : récupération des listes et enregistrement des transactions.

import sqlite3
import traceback

from translations import get_text
from database.db_manager import execute_query, transaction
from utils import nombre_simple, libelle_operation

def _entree_stock(cur, produit_id, quantite, prix_unitaire, user_id, fournisseur_id):
    """Une ligne d'achat : entrée en stock + nouveau prix d'achat. Renvoie le coût de la ligne."""
    cout = round(quantite * prix_unitaire, 2)
    cur.execute(
        "INSERT INTO stock_entries (produit_id, quantite_ajoutee, prix_achat_unitaire, cout_total, date_ajout, user_id, "
        "partenaire_id) VALUES (?, ?, ?, ?, datetime('now', 'localtime'), ?, ?)",
        (produit_id, quantite, prix_unitaire, cout, user_id, fournisseur_id))
    cur.execute("UPDATE produits SET stock = stock + ?, prix_achat = ? WHERE id = ?", (quantite, prix_unitaire, produit_id))
    return cout


class ExpenseService:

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
            return False, get_text("purchase_need_supplier")
        if quantite <= 0 or prix_unitaire < 0:
            return False, get_text("invalid_qty_or_price")

        try:
            with transaction() as cur:
                cout_total = _entree_stock(cur, produit_id, quantite, prix_unitaire, user_id, fournisseur_id)

                if paye_comptant and not fournisseur_id:
                    # Achat comptant sans fournisseur (ex: au marché) : simple sortie d'argent
                    cur.execute("SELECT nom FROM produits WHERE id = ?", (produit_id,))
                    produit = cur.fetchone()
                    description = get_text("desc_purchase").format(qte=nombre_simple(quantite), nom=produit[0] if produit else "?")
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
                        (f"{libelle_operation('Paiement Fournisseur')}: {fournisseur[0] if fournisseur else ''}", -cout_total, 'Paiement Fournisseur', user_id, fournisseur_id)
                    )
                else:
                    cur.execute("UPDATE partenaires SET solde_credit = solde_credit - ? WHERE id = ?", (cout_total, fournisseur_id))
            return True, get_text("purchase_saved")
        except sqlite3.Error:
            traceback.print_exc()
            return False, get_text("save_error")

    @staticmethod
    def record_supplier_credit_purchase(fournisseur_id, panier, user_id):
        """
        Achat de plusieurs produits à CRÉDIT chez un fournisseur (panier : [{'id', 'qte', 'prix'}]) :
        le stock monte, la dette envers le fournisseur augmente, aucun argent ne sort de la caisse.
        Tout ou rien.
        """
        if not fournisseur_id:
            return False, get_text("purchase_need_supplier")
        if not panier:
            return False, get_text("cart_empty_warning")
        if any(l['qte'] <= 0 or l['prix'] < 0 for l in panier):
            return False, get_text("invalid_qty_or_price")
        try:
            with transaction() as cur:
                total = sum(_entree_stock(cur, l['id'], l['qte'], l['prix'], user_id, fournisseur_id) for l in panier)
                cur.execute("UPDATE partenaires SET solde_credit = solde_credit - ? WHERE id = ?", (round(total, 2), fournisseur_id))
            return True, get_text("purchase_saved")
        except sqlite3.Error:
            traceback.print_exc()
            return False, get_text("save_error")

    @staticmethod
    def record_salary_payment(employee_id, montant, user_id):
        """Enregistre le paiement d'un salaire."""
        employe = execute_query("SELECT nom FROM employes WHERE id=?", (employee_id,), fetch='one')
        if not employe:
            return False, get_text("employee_not_found")
            
        description = get_text("salary_description").format(nom=employe[0])
        montant_negatif = -abs(float(montant))
        
        query = "INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id) VALUES (?, ?, datetime('now', 'localtime'), ?, ?)"
        if execute_query(query, (description, montant_negatif, 'Salaire', user_id)) is None:
            return False, get_text("save_error")
        return True, get_text("salary_saved")

    @staticmethod
    def record_manual_expense(description, montant, user_id):
        """Enregistre une dépense manuelle diverse."""
        montant_negatif = -abs(float(montant))
        query = "INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id) VALUES (?, ?, datetime('now', 'localtime'), ?, ?)"
        if execute_query(query, (description, montant_negatif, 'Dépense Manuelle', user_id)) is None:
            return False, get_text("save_error")
        return True, get_text("expense_saved")

    @staticmethod
    def get_today_expenses(user_id=None):
        """
        Sorties d'argent du jour : (heure, type, description, montant négatif).
        user_id donné : seulement celles de ce vendeur.
        """
        query = ("SELECT strftime('%H:%M', date), type_transaction, description, montant FROM transactions "
                 "WHERE date(date) = date('now', 'localtime') AND montant < 0")
        params = ()
        if user_id is not None:
            query += " AND vendeur_id = ?"
            params = (user_id,)
        return execute_query(query + " ORDER BY date DESC", params, fetch='all') or []