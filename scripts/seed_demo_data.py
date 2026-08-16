# Fichier: scripts/seed_demo_data.py
# Rôle: Remplit la base de données avec des données de démonstration
# (catégories, produits, employés, partenaires, crédits) pour pouvoir
# tester l'application avec un jeu de données réaliste.
#
# Usage: python scripts/seed_demo_data.py
#
# Toutes les écritures se font dans UNE SEULE transaction atomique
# (voir database.db_manager.transaction) : soit tout est inséré, soit rien.

import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_manager import transaction

ADMIN_ID = 1  # utilisateur 'admin', créé par database/init_db.py


def _today_minus(days):
    return (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d %H:%M:%S')


def _date_minus(days):
    return (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')


def _date_plus(days):
    return (datetime.now() + timedelta(days=days)).strftime('%Y-%m-%d')


def seed():
    with transaction() as cur:
        # --- 1. Catégories -------------------------------------------------
        categories = ["Pains", "Viennoiseries", "Pâtisserie", "Boissons", "Sandwichs", "Matières Premières"]
        cat_id = {}
        for nom in categories:
            cur.execute("INSERT OR IGNORE INTO categories (nom) VALUES (?)", (nom,))
            cur.execute("SELECT id FROM categories WHERE nom = ?", (nom,))
            cat_id[nom] = cur.fetchone()[0]

        # --- 2. Produits -----------------------------------------------------
        # (nom, prix_achat, prix, stock, categorie, type, origine, gere_en_stock, mode_gestion)
        produits = [
            ("Baguette Traditionnelle", 15, 25, 40, "Pains", "vente", "local", 1, "quotidien"),
            ("Pain Complet", 20, 35, 25, "Pains", "vente", "local", 1, "quotidien"),
            ("Pain de Campagne", 25, 45, 15, "Pains", "vente", "local", 1, "quotidien"),
            ("Khobz Dar", 12, 20, 30, "Pains", "vente", "local", 1, "quotidien"),

            ("Croissant Beurre", 20, 40, 30, "Viennoiseries", "vente", "local", 1, "quotidien"),
            ("Pain au Chocolat", 25, 45, 25, "Viennoiseries", "vente", "local", 1, "quotidien"),
            ("Chausson aux Pommes", 22, 40, 20, "Viennoiseries", "vente", "local", 1, "quotidien"),

            ("Mille-feuille", 60, 120, 12, "Pâtisserie", "vente", "local", 1, "permanent"),
            ("Éclair au Chocolat", 50, 100, 15, "Pâtisserie", "vente", "local", 1, "permanent"),
            ("Tarte aux Fraises", 80, 150, 8, "Pâtisserie", "vente", "local", 1, "permanent"),

            ("Eau Minérale 0.5L", 25, 50, 60, "Boissons", "vente", "achete", 1, "permanent"),
            ("Jus d'Orange", 40, 80, 40, "Boissons", "vente", "achete", 1, "permanent"),
            ("Coca-Cola 33cl", 35, 70, 50, "Boissons", "vente", "achete", 1, "permanent"),

            ("Sandwich Thon", 80, 150, 10, "Sandwichs", "vente", "local", 1, "quotidien"),
            ("Sandwich Poulet", 90, 170, 10, "Sandwichs", "vente", "local", 1, "quotidien"),

            # Matières premières (usage interne, n'apparaissent pas à la vente)
            ("Farine (sac 50kg)", 4000, 4000, 3, "Matières Premières", "consommation", "achete", 1, "permanent"),
            ("Emballages (carton)", 900, 900, 5, "Matières Premières", "consommation", "achete", 1, "permanent"),
        ]
        prod_id = {}
        for nom, p_achat, p_vente, stock, cat, typ, origine, gere_stock, mode in produits:
            cur.execute(
                "INSERT OR IGNORE INTO produits (nom, prix_achat, prix, stock, categorie_id, type, origine, gere_en_stock, mode_gestion) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (nom, p_achat, p_vente, stock, cat_id[cat], typ, origine, gere_stock, mode),
            )
            cur.execute("SELECT id FROM produits WHERE nom = ?", (nom,))
            prod_id[nom] = cur.fetchone()[0]

        # --- 3. Employés (différents postes) ---------------------------------
        # Dates de certificat volontairement variées : la plupart valides
        # (loin dans le futur), UNE expirée et UNE qui expire bientôt (<=30j)
        # — pour tester la fenêtre de notifications sans qu'elle s'affiche à
        # chaque connexion avec 6 alertes.
        employes = [
            ("Ali Mansouri", "Boulanger", 45000, _date_minus(400), _date_plus(300)),      # certificat valide
            ("Fatima Cherif", "Pâtissière", 42000, _date_minus(300), _date_minus(30)),    # certificat expiré
            ("Yacine Belkacem", "Vendeur", 32000, _date_minus(150), _date_plus(14)),      # certificat bientôt expiré
            ("Sara Amrani", "Caissière", 30000, _date_minus(90), _date_plus(200)),
            ("Karim Boudiaf", "Livreur", 28000, _date_minus(60), _date_plus(250)),
            ("Nabil Haddad", "Gérant", 60000, _date_minus(800), _date_plus(180)),
        ]
        for nom, poste, salaire, date_embauche, date_certificat in employes:
            cur.execute(
                "INSERT OR IGNORE INTO employes (nom, poste, salaire, date_embauche, date_certificat) VALUES (?, ?, ?, ?, ?)",
                (nom, poste, salaire, date_embauche, date_certificat),
            )

        # --- 4. Partenaires + historique de crédit ----------------------------
        # Chaque partenaire est créé avec solde_credit = 0, puis son solde est
        # construit via de vrais mouvements (livraison/achat + paiement),
        # exactement comme le ferait PartnerService, pour que l'historique
        # affiché dans l'appli soit cohérent avec le solde final.

        def creer_partenaire(nom, telephone, type_partenaire, mode_paiement):
            cur.execute(
                "INSERT OR IGNORE INTO partenaires (nom, telephone, type_partenaire, mode_paiement, solde_credit) "
                "VALUES (?, ?, ?, ?, 0)",
                (nom, telephone, type_partenaire, mode_paiement),
            )
            cur.execute("SELECT id FROM partenaires WHERE nom = ?", (nom,))
            return cur.fetchone()[0]

        def livraison_client(partenaire_id, produit_nom, qte, prix_unitaire, jours_avant):
            montant = qte * prix_unitaire
            cur.execute(
                "INSERT INTO livraisons_clients (partenaire_id, produit_id, quantite, prix_vente_unitaire, montant_total, date_livraison) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (partenaire_id, prod_id[produit_nom], qte, prix_unitaire, montant, _today_minus(jours_avant)),
            )
            cur.execute("UPDATE partenaires SET solde_credit = solde_credit + ? WHERE id = ?", (montant, partenaire_id))

        def paiement_client(partenaire_id, nom_partenaire, montant, jours_avant):
            cur.execute("UPDATE partenaires SET solde_credit = solde_credit - ? WHERE id = ?", (montant, partenaire_id))
            cur.execute(
                "INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id, partenaire_id) "
                "VALUES (?, ?, ?, 'Paiement Client', ?, ?)",
                (f"Paiement Client: {nom_partenaire}", montant, _today_minus(jours_avant), ADMIN_ID, partenaire_id),
            )

        def achat_fournisseur(partenaire_id, produit_nom, qte, prix_unitaire, jours_avant):
            cout_total = qte * prix_unitaire
            cur.execute(
                "INSERT INTO stock_entries (produit_id, quantite_ajoutee, prix_achat_unitaire, cout_total, date_ajout, user_id, partenaire_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (prod_id[produit_nom], qte, prix_unitaire, cout_total, _today_minus(jours_avant), ADMIN_ID, partenaire_id),
            )
            cur.execute("UPDATE produits SET stock = stock + ? WHERE id = ?", (qte, prod_id[produit_nom]))
            cur.execute("UPDATE partenaires SET solde_credit = solde_credit - ? WHERE id = ?", (cout_total, partenaire_id))
            return cout_total

        def paiement_fournisseur(partenaire_id, nom_partenaire, montant, jours_avant):
            cur.execute("UPDATE partenaires SET solde_credit = solde_credit + ? WHERE id = ?", (montant, partenaire_id))
            cur.execute(
                "INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id, partenaire_id) "
                "VALUES (?, ?, ?, 'Paiement Fournisseur', ?, ?)",
                (f"Paiement Fournisseur: {nom_partenaire}", -montant, _today_minus(jours_avant), ADMIN_ID, partenaire_id),
            )

        # Clients professionnels (leur solde = ce qu'ils NOUS doivent)
        cafe_id = creer_partenaire("Café Central Alger", "0550112233", "client_pro", "mensuel")
        livraison_client(cafe_id, "Croissant Beurre", 40, 40, 5)
        livraison_client(cafe_id, "Jus d'Orange", 20, 80, 2)
        paiement_client(cafe_id, "Café Central Alger", 1500, 1)

        resto_id = creer_partenaire("Restaurant Le Gourmet", "0661223344", "client_pro", "journalier")
        livraison_client(resto_id, "Baguette Traditionnelle", 60, 25, 1)

        # Clients particuliers (crédit du quartier)
        karim_id = creer_partenaire("Karim Benali", "0770556677", "client_particulier", "crédit")
        livraison_client(karim_id, "Sandwich Poulet", 2, 170, 3)
        livraison_client(karim_id, "Pain au Chocolat", 4, 45, 1)

        sara_client_id = creer_partenaire("Sara Amrani (cliente)", "0555998877", "client_particulier", "crédit")
        livraison_client(sara_client_id, "Mille-feuille", 2, 120, 4)
        paiement_client(sara_client_id, "Sara Amrani (cliente)", 100, 1)

        # Fournisseurs (leur solde négatif = ce que NOUS leur devons)
        moulin_id = creer_partenaire("Moulin El Baraka", "0661112222", "fournisseur", None)
        achat_fournisseur(moulin_id, "Farine (sac 50kg)", 1, 4000, 10)
        paiement_fournisseur(moulin_id, "Moulin El Baraka", 2000, 3)

        boissons_id = creer_partenaire("Boissons Frigor", "0770223344", "fournisseur", None)
        achat_fournisseur(boissons_id, "Eau Minérale 0.5L", 60, 25, 7)

        emballages_id = creer_partenaire("Emballages Plus", "0550334455", "fournisseur", None)
        cout = achat_fournisseur(emballages_id, "Emballages (carton)", 1, 900, 15)
        paiement_fournisseur(emballages_id, "Emballages Plus", cout, 14)

    print("Données de démonstration insérées avec succès.")


if __name__ == "__main__":
    seed()
