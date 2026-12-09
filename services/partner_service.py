# Fichier: services/partner_service.py
# Rôle: Logique des partenaires (clients pro, clients particuliers, fournisseurs).
#
# Convention du solde (partenaires.solde_credit) :
#   solde > 0  -> le partenaire NOUS doit de l'argent (client à crédit)
#   solde < 0  -> NOUS devons de l'argent au partenaire (fournisseur)

import sqlite3
import traceback
from datetime import datetime

from translations import get_text
from database.db_manager import execute_query, transaction
from services.stock_service import retirer_stock
from utils import format_currency, libelle_operation

TYPES_CLIENT = ('client_pro', 'client_particulier')


class PartnerService:
    @staticmethod
    def get_all_credit_clients():
        """Récupère TOUS les clients (pro et particuliers), même avec un solde à zéro."""
        return execute_query("SELECT id, nom, type_partenaire, solde_credit FROM partenaires WHERE type_partenaire IN ('client_pro', 'client_particulier') ORDER BY nom", fetch='all') or []

    @staticmethod
    def create_private_client(nom, telephone):
        if execute_query("SELECT id FROM partenaires WHERE nom = ?", (nom,), fetch='one'):
            return None, get_text("client_name_exists")
        query = "INSERT INTO partenaires (nom, telephone, type_partenaire, mode_paiement, solde_credit) VALUES (?, ?, 'client_particulier', 'crédit', 0)"
        client_id = execute_query(query, (nom, telephone))
        return (client_id, get_text("client_created")) if client_id else (None, get_text("create_error"))

    @staticmethod
    def update_private_client(client_id, nom, telephone):
        if execute_query("SELECT id FROM partenaires WHERE nom = ? AND id != ?", (nom, client_id), fetch='one'):
            return False, get_text("client_name_exists")
        execute_query("UPDATE partenaires SET nom = ?, telephone = ? WHERE id = ?", (nom, telephone, client_id))
        return True, get_text("client_updated")

    @staticmethod
    def delete_private_client(client_id):
        """Supprime un client particulier, uniquement si son solde est à zéro."""
        solde = execute_query("SELECT solde_credit FROM partenaires WHERE id = ?", (client_id,), fetch='one')
        if solde and round(solde[0] or 0, 2) != 0:
            return False, get_text("client_has_balance")
        execute_query("DELETE FROM partenaires WHERE id = ?", (client_id,))
        return True, get_text("client_deleted")

    @staticmethod
    def add_credit_sale(partner_id, cart, user_id):
        """
        Enregistre une vente/livraison à crédit en une seule opération :
        lignes de livraison + stock (recettes comprises) + dette du client.
        """
        if not all([partner_id, cart, user_id]):
            return False, get_text("missing_sale_data")

        montant_total = round(sum(item['qte'] * item['prix'] for item in cart), 2)
        date_operation = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        try:
            with transaction() as cur:
                for item in cart:
                    total_ligne = round(item['qte'] * item['prix'], 2)
                    cur.execute(
                        "INSERT INTO livraisons_clients (partenaire_id, produit_id, quantite, prix_vente_unitaire, montant_total, date_livraison) VALUES (?, ?, ?, ?, ?, ?)",
                        (partner_id, item['id'], item['qte'], item['prix'], total_ligne, date_operation)
                    )
                    retirer_stock(cur, item['id'], item['qte'])
                cur.execute("UPDATE partenaires SET solde_credit = solde_credit + ? WHERE id = ?", (montant_total, partner_id))
            return True, get_text("credit_sale_saved")
        except sqlite3.Error:
            traceback.print_exc()
            return False, get_text("save_error")

    @staticmethod
    def get_credit_sales_for_day(date_str):
        """Récupère toutes les ventes à crédit pour une date spécifique."""
        query = """
            SELECT p.nom, pr.nom, l.quantite, l.montant_total
            FROM livraisons_clients l
            JOIN partenaires p ON l.partenaire_id = p.id
            JOIN produits pr ON l.produit_id = pr.id
            WHERE date(l.date_livraison) = ?
            ORDER BY l.date_livraison DESC
        """
        return execute_query(query, (date_str,), fetch='all') or []

    @staticmethod
    def record_payment(partenaire_id, montant, vendeur_id):
        """
        Enregistre un paiement :
          - client      : il nous paie  -> sa dette baisse, l'argent ENTRE dans la caisse (+)
          - fournisseur : on le paie    -> notre dette baisse, l'argent SORT de la caisse (-)
        On refuse un paiement plus grand que la dette.
        """
        partenaire = execute_query("SELECT nom, type_partenaire, solde_credit FROM partenaires WHERE id=?", (partenaire_id,), fetch='one')
        if not partenaire:
            return False, get_text("partner_not_found")

        nom_partenaire, type_partenaire, solde = partenaire
        solde = solde or 0
        try:
            montant_paiement = round(abs(float(montant)), 2)
        except (ValueError, TypeError):
            return False, get_text("invalid_amount_warning")
        if montant_paiement == 0:
            return False, get_text("invalid_amount_warning")

        if type_partenaire in TYPES_CLIENT:
            dette = round(solde, 2)              # ce que le client nous doit
            variation_solde = -montant_paiement
            montant_trans, type_trans = montant_paiement, "Paiement Client"
        else:
            dette = round(-solde, 2)             # ce que nous devons au fournisseur
            variation_solde = montant_paiement
            montant_trans, type_trans = -montant_paiement, "Paiement Fournisseur"

        if montant_paiement > dette:
            return False, get_text("payment_exceeds_debt").format(amount=format_currency(montant_paiement), debt=format_currency(max(dette, 0)))

        try:
            with transaction() as cur:
                cur.execute("UPDATE partenaires SET solde_credit = solde_credit + ? WHERE id = ?", (variation_solde, partenaire_id))
                cur.execute(
                    "INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id, partenaire_id) VALUES (?, ?, datetime('now', 'localtime'), ?, ?, ?)",
                    (f"{libelle_operation(type_trans)}: {nom_partenaire}", montant_trans, type_trans, vendeur_id, partenaire_id)
                )
            return True, get_text("payment_saved")
        except sqlite3.Error:
            traceback.print_exc()
            return False, get_text("save_error")
