# Fichier: tests/test_calculs.py
# Tests des calculs de la caisse (ventes, stock, recettes, crédits, clôture).
# Lancer depuis la racine du projet :   python -m unittest -v
#
# Chaque test utilise une base de données TEMPORAIRE : la vraie base (data/caisse.db) n'est jamais touchée.

import contextlib
import io
import os
import sqlite3
import tempfile
import unittest
from datetime import datetime

import config
from database.init_db import init_db
from services import auth_service, journal_service
from services.sales_service import SalesService
from services.partner_service import PartnerService
from services.expense_service import ExpenseService
from services.closure_service import (calculer_cloture, calculer_ecart, enregistrer_cloture, enregistrer_invendus,
                                     lister_clotures, resumer_clotures)
from services.settings_service import get_fonds_de_caisse, set_fonds_de_caisse
from services.stock_service import verifier_stock
from utils import format_currency

AUJOURDHUI = datetime.now().strftime('%Y-%m-%d')
ADMIN_ID = 1


class BaseTest(unittest.TestCase):
    def setUp(self):
        # Chiffrement rapide pendant les tests (l'application garde 200 000 itérations)
        self._iterations = auth_service.ITERATIONS
        auth_service.ITERATIONS = 1000
        self._dossier = tempfile.TemporaryDirectory()
        self._ancien_chemin = config.DB_PATH
        config.DB_PATH = os.path.join(self._dossier.name, "test.db")
        with contextlib.redirect_stdout(io.StringIO()):
            init_db()

    def tearDown(self):
        auth_service.ITERATIONS = self._iterations
        config.DB_PATH = self._ancien_chemin
        journal_service.fermer()     # sinon Windows refuse d'effacer le dossier (journal encore ouvert)
        self._dossier.cleanup()

    # --- Petits outils ---
    def sql(self, query, params=()):
        conn = sqlite3.connect(config.DB_PATH)
        try:
            cur = conn.execute(query, params)
            conn.commit()
            return cur.fetchall(), cur.lastrowid
        finally:
            conn.close()

    def produit(self, nom, prix=0, stock=0, type_='vente'):
        _, pid = self.sql("INSERT INTO produits (nom, prix, stock, type) VALUES (?, ?, ?, ?)", (nom, prix, stock, type_))
        return pid

    def recette(self, produit_id, ingredient_id, qte):
        self.sql("INSERT INTO produit_composition (produit_final_id, ingredient_id, quantite_ingredient) VALUES (?, ?, ?)", (produit_id, ingredient_id, qte))

    def stock(self, produit_id):
        return self.sql("SELECT stock FROM produits WHERE id = ?", (produit_id,))[0][0][0]

    def partenaire(self, nom, type_, solde=0):
        _, pid = self.sql("INSERT INTO partenaires (nom, type_partenaire, solde_credit) VALUES (?, ?, ?)", (nom, type_, solde))
        return pid

    def solde(self, partenaire_id):
        return self.sql("SELECT solde_credit FROM partenaires WHERE id = ?", (partenaire_id,))[0][0][0]


class TestAffichageMontants(unittest.TestCase):
    def test_garde_les_centimes(self):
        self.assertTrue(format_currency(12.5).startswith("12.50 "))

    def test_montant_rond_avec_virgules(self):
        self.assertTrue(format_currency(1250).startswith("1,250 "))

    def test_valeur_invalide(self):
        self.assertTrue(format_currency(None).startswith("0 "))

    def test_grand_montant_ne_s_inverse_pas(self):
        # Virgule entre les milliers : sinon l'arabe inverse "1 250" en "250 1"
        self.assertTrue(format_currency(1250000).startswith("1,250,000 "))
        self.assertNotIn(" 250", format_currency(1250))


class TestVentes(BaseTest):
    def test_total_avec_centimes_non_coupe(self):
        croissant = self.produit("Croissant", prix=12.5, stock=100)
        vente_id = SalesService.record_sale([{'id': croissant, 'nom': "Croissant", 'prix': 12.5, 'qte': 3}], ADMIN_ID)
        total = self.sql("SELECT total FROM ventes WHERE id = ?", (vente_id,))[0][0][0]
        self.assertEqual(total, 37.5)
        self.assertEqual(self.stock(croissant), 97)

    def test_recette_retire_la_bonne_quantite_d_ingredient(self):
        pate = self.produit("Pâte", stock=10, type_='consommation')
        baguette = self.produit("Baguette", prix=15)
        self.recette(baguette, pate, 0.25)

        SalesService.record_sale([{'id': baguette, 'nom': "Baguette", 'prix': 15, 'qte': 10}], ADMIN_ID)

        self.assertAlmostEqual(self.stock(pate), 7.5)   # 10 - 10 x 0.25
        self.assertEqual(self.stock(baguette), 0)       # le produit fini n'est pas touché

    def test_recette_a_plusieurs_ingredients(self):
        farine = self.produit("Farine", stock=50, type_='consommation')
        beurre = self.produit("Beurre", stock=20, type_='consommation')
        croissant = self.produit("Croissant", prix=20)
        self.recette(croissant, farine, 0.05)
        self.recette(croissant, beurre, 0.02)

        SalesService.record_sale([{'id': croissant, 'nom': "Croissant", 'prix': 20, 'qte': 100}], ADMIN_ID)

        self.assertAlmostEqual(self.stock(farine), 45)
        self.assertAlmostEqual(self.stock(beurre), 18)

    def test_annulation_remet_le_stock_de_l_ingredient(self):
        pate = self.produit("Pâte", stock=10, type_='consommation')
        baguette = self.produit("Baguette", prix=15)
        self.recette(baguette, pate, 0.25)
        vente_id = SalesService.record_sale([{'id': baguette, 'nom': "Baguette", 'prix': 15, 'qte': 4}], ADMIN_ID)

        self.assertTrue(SalesService.delete_sale_from_history(vente_id))

        self.assertAlmostEqual(self.stock(pate), 10)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM details_vente")[0][0][0], 0)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM ventes")[0][0][0], 0)

    def test_vente_rate_rien_n_est_enregistre(self):
        pain = self.produit("Pain", prix=10, stock=50)
        panier = [
            {'id': pain, 'nom': "Pain", 'prix': 10, 'qte': 2},
            {'nom': "Produit qui n'existe pas", 'prix': 5, 'qte': 1},
        ]
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertIsNone(SalesService.record_sale(panier, ADMIN_ID))

        self.assertEqual(self.sql("SELECT COUNT(*) FROM ventes")[0][0][0], 0)
        self.assertEqual(self.stock(pain), 50)   # le stock du pain n'a pas bougé


class TestCredits(BaseTest):
    def test_paiement_client_ne_plante_plus(self):
        client = self.partenaire("Hôtel", 'client_pro', solde=500)
        ok, _ = PartnerService().record_payment(client, 200, ADMIN_ID)   # appel comme dans l'écran
        self.assertTrue(ok)
        self.assertEqual(self.solde(client), 300)
        montant = self.sql("SELECT montant FROM transactions WHERE partenaire_id = ?", (client,))[0][0][0]
        self.assertEqual(montant, 200)   # l'argent ENTRE dans la caisse

    def test_paiement_plus_grand_que_la_dette_refuse(self):
        client = self.partenaire("Café", 'client_particulier', solde=100)
        ok, _ = PartnerService.record_payment(client, 150, ADMIN_ID)
        self.assertFalse(ok)
        self.assertEqual(self.solde(client), 100)

    def test_paiement_fournisseur(self):
        fournisseur = self.partenaire("Minoterie", 'fournisseur', solde=-1000)
        ok, _ = PartnerService.record_payment(fournisseur, 400, ADMIN_ID)
        self.assertTrue(ok)
        self.assertEqual(self.solde(fournisseur), -600)
        montant = self.sql("SELECT montant FROM transactions WHERE partenaire_id = ?", (fournisseur,))[0][0][0]
        self.assertEqual(montant, -400)  # l'argent SORT de la caisse

    def test_vente_a_credit_utilise_la_recette(self):
        pate = self.produit("Pâte", stock=10, type_='consommation')
        baguette = self.produit("Baguette", prix=15)
        self.recette(baguette, pate, 0.25)
        client = self.partenaire("Restaurant", 'client_pro')

        ok, _ = PartnerService.add_credit_sale(client, [{'id': baguette, 'qte': 20, 'prix': 14, 'total': 280}], ADMIN_ID)

        self.assertTrue(ok)
        self.assertEqual(self.solde(client), 280)
        self.assertAlmostEqual(self.stock(pate), 5)


class TestAchats(BaseTest):
    def test_achat_a_credit_pas_compte_deux_fois(self):
        farine = self.produit("Farine", type_='consommation')
        fournisseur = self.partenaire("Minoterie", 'fournisseur')

        ok, _ = ExpenseService.record_product_purchase(farine, 10, 50, fournisseur, ADMIN_ID)

        self.assertTrue(ok)
        self.assertEqual(self.solde(fournisseur), -500)           # dette envers le fournisseur
        self.assertEqual(self.sql("SELECT COUNT(*) FROM transactions")[0][0][0], 0)  # pas de sortie d'argent
        self.assertEqual(self.stock(farine), 10)

    def test_achat_comptant_sort_de_la_caisse(self):
        sucre = self.produit("Sucre", type_='consommation')
        ExpenseService.record_product_purchase(sucre, 2, 75, None, ADMIN_ID)
        self.assertEqual(self.sql("SELECT SUM(montant) FROM transactions")[0][0][0], -150)


class TestAchatFournisseurPanier(BaseTest):
    def test_achat_a_credit_plusieurs_produits(self):
        self.sql("INSERT INTO produits (id, nom, prix, prix_achat, stock, type) VALUES (1, 'فرينة', 60, 50, 10, 'consommation')")
        self.sql("INSERT INTO produits (id, nom, prix, prix_achat, stock, type) VALUES (2, 'سكر', 100, 90, 0, 'consommation')")
        self.sql("INSERT INTO partenaires (id, nom, type_partenaire, solde_credit) VALUES (1, 'مطاحن', 'fournisseur', 0)")
        ok, _ = ExpenseService.record_supplier_credit_purchase(1, [{'id': 1, 'qte': 100, 'prix': 55}, {'id': 2, 'qte': 10, 'prix': 95}], 1)
        self.assertTrue(ok)
        self.assertEqual(self.sql("SELECT stock, prix_achat FROM produits ORDER BY id")[0], [(110, 55), (10, 95)])
        self.assertEqual(self.sql("SELECT solde_credit FROM partenaires")[0][0][0], -(5500 + 950))   # on lui doit
        self.assertEqual(self.sql("SELECT COUNT(*) FROM transactions")[0][0][0], 0)                 # pas d'argent sorti

    def test_panier_vide_refuse(self):
        ok, _ = ExpenseService.record_supplier_credit_purchase(1, [], 1)
        self.assertFalse(ok)


class TestAchatVendeur(BaseTest):
    def test_achat_comptant_chez_un_fournisseur(self):
        farine = self.produit("Farine", type_='consommation')
        fournisseur = self.partenaire("Minoterie", 'fournisseur', solde=-300)

        ok, _ = ExpenseService.record_product_purchase(farine, 2.5, 80, fournisseur, ADMIN_ID, paye_comptant=True)

        self.assertTrue(ok)
        self.assertAlmostEqual(self.stock(farine), 2.5)
        self.assertEqual(self.solde(fournisseur), -300)        # sa dette ne change pas
        c = calculer_cloture(AUJOURDHUI, fonds_de_caisse=0)
        self.assertEqual(c['total_depenses'], -200)            # 2.5 x 80 sortis de la caisse
        self.assertEqual(c['solde_final'], -200)

    def test_achat_a_credit_ne_sort_pas_d_argent(self):
        farine = self.produit("Farine", type_='consommation')
        fournisseur = self.partenaire("Minoterie", 'fournisseur')

        ExpenseService.record_product_purchase(farine, 10, 50, fournisseur, ADMIN_ID, paye_comptant=False)

        self.assertEqual(self.solde(fournisseur), -500)
        self.assertEqual(calculer_cloture(AUJOURDHUI, fonds_de_caisse=0)['solde_final'], 0)

    def test_achat_a_credit_sans_fournisseur_refuse(self):
        farine = self.produit("Farine", type_='consommation')
        ok, _ = ExpenseService.record_product_purchase(farine, 1, 50, None, ADMIN_ID, paye_comptant=False)
        self.assertFalse(ok)
        self.assertEqual(self.stock(farine), 0)

    def test_quantite_invalide_refusee(self):
        farine = self.produit("Farine", type_='consommation')
        self.assertFalse(ExpenseService.record_product_purchase(farine, 0, 50, None, ADMIN_ID)[0])
        self.assertFalse(ExpenseService.record_product_purchase(farine, 1, -5, None, ADMIN_ID)[0])

    def test_liste_produits_achetables(self):
        self.produit("Farine", type_='consommation')
        self.produit("Baguette", prix=15)                                    # fabriquée : pas achetable
        _, coca = self.sql("INSERT INTO produits (nom, prix, type, origine) VALUES ('Coca', 60, 'vente', 'achete')")
        noms = [p[1] for p in ExpenseService.get_purchasable_products()]
        self.assertEqual(noms, ["Coca", "Farine"])


class TestHistoriqueClotures(BaseTest):
    def test_liste_filtre_et_totaux(self):
        c = calculer_cloture(AUJOURDHUI, fonds_de_caisse=5000)          # attendu 5000
        enregistrer_cloture('service', 2, c, 4950)                        # ali    : -50
        enregistrer_cloture('service', 3, c, 5020)                        # fatima : +20
        enregistrer_cloture('journee', 1, c, 5000)                        # juste

        toutes = lister_clotures(AUJOURDHUI, AUJOURDHUI)
        self.assertEqual(len(toutes), 3)
        self.assertEqual(toutes[0]['type_cloture'], 'journee')           # la plus récente d'abord
        self.assertEqual(resumer_clotures(toutes), {"nombre": 3, "total_ecart": -30, "total_manque": -50, "total_trop": 20})

        ali = lister_clotures(AUJOURDHUI, AUJOURDHUI, vendeur_id=2)
        self.assertEqual([(x['nom_vendeur'], x['ecart']) for x in ali], [("ali", -50)])

        self.assertEqual(lister_clotures("2000-01-01", "2000-01-31"), [])


class TestCloture(BaseTest):
    def test_solde_de_caisse_juste(self):
        pain = self.produit("Pain", prix=10, stock=200)
        croissant = self.produit("Croissant", prix=20, stock=50)
        self.sql("UPDATE produits SET prix_achat = 5, mode_gestion = 'quotidien' WHERE id = ?", (croissant,))
        client = self.partenaire("Hôtel", 'client_pro', solde=500)
        employe_id = self.sql("INSERT INTO employes (nom, poste, salaire) VALUES ('Ali', 'Vendeur', 300)")[1]

        SalesService.record_sale([{'id': pain, 'nom': "Pain", 'prix': 10, 'qte': 100}], ADMIN_ID)  # +1000
        PartnerService.record_payment(client, 300, ADMIN_ID)                                       # +300
        ExpenseService.record_salary_payment(employe_id, 200, ADMIN_ID)                            # -200
        enregistrer_invendus([{'id': croissant, 'nom': "Croissant", 'qte': 10, 'cout_perte': 50}], ADMIN_ID)  # perte, pas d'argent

        c = calculer_cloture(AUJOURDHUI, fonds_de_caisse=5000)

        self.assertEqual(c['total_ventes'], 1000)
        self.assertEqual(c['encaissements'], 300)
        self.assertEqual(c['total_depenses'], -200)
        self.assertEqual(c['pertes'], -50)
        self.assertEqual(c['solde_final'], 6100)   # 5000 + 1000 + 300 - 200  (la perte n'enlève pas d'argent)
        self.assertEqual(self.stock(croissant), 0)

    def test_cloture_de_service_par_vendeur(self):
        pain = self.produit("Pain", prix=10, stock=200)
        SalesService.record_sale([{'id': pain, 'nom': "Pain", 'prix': 10, 'qte': 10}], 2)   # ali   : 100
        SalesService.record_sale([{'id': pain, 'nom': "Pain", 'prix': 10, 'qte': 30}], 3)   # fatima: 300

        self.assertEqual(calculer_cloture(AUJOURDHUI, vendeur_id=2, fonds_de_caisse=0)['total_ventes'], 100)
        self.assertEqual(calculer_cloture(AUJOURDHUI, vendeur_id=3, fonds_de_caisse=0)['total_ventes'], 300)
        self.assertEqual(calculer_cloture(AUJOURDHUI, fonds_de_caisse=0)['total_ventes'], 400)


class TestFondsEtEcart(BaseTest):
    def test_fonds_par_defaut_5000(self):
        self.assertEqual(get_fonds_de_caisse(), 5000)

    def test_admin_change_le_fonds(self):
        ok, _ = set_fonds_de_caisse("7500")
        self.assertTrue(ok)
        self.assertEqual(get_fonds_de_caisse(), 7500)
        self.assertEqual(calculer_cloture(AUJOURDHUI)['solde_final'], 7500)   # utilisé par la clôture

    def test_fonds_invalide_refuse(self):
        self.assertFalse(set_fonds_de_caisse("abc")[0])
        self.assertFalse(set_fonds_de_caisse(-10)[0])
        self.assertFalse(set_fonds_de_caisse("nan")[0])
        self.assertFalse(set_fonds_de_caisse("inf")[0])
        self.assertEqual(get_fonds_de_caisse(), 5000)

    def test_ecart(self):
        self.assertEqual(calculer_ecart(6100, 6100), 0)      # caisse juste
        self.assertEqual(calculer_ecart(6100, 6000), -100)   # il manque 100
        self.assertEqual(calculer_ecart(6100, 6150.5), 50.5) # 50.50 en trop

    def test_cloture_enregistree_dans_l_historique(self):
        pain = self.produit("Pain", prix=10, stock=100)
        SalesService.record_sale([{'id': pain, 'nom': "Pain", 'prix': 10, 'qte': 10}], ADMIN_ID)  # +100
        chiffres = calculer_cloture(AUJOURDHUI)                                                   # 5000 + 100

        ecart = enregistrer_cloture('journee', ADMIN_ID, chiffres, 5080)

        self.assertEqual(ecart, -20)
        ligne = self.sql("SELECT montant_attendu, montant_compte, ecart, fonds_de_caisse FROM clotures")[0][0]
        self.assertEqual(ligne, (5100, 5080, -20, 5000))


class TestAvertissementStock(BaseTest):
    def test_produit_suivi_en_negatif_averti_mais_vente_faite(self):
        croissant = self.produit("Croissant", prix=20, stock=3)
        panier = [{'id': croissant, 'nom': "Croissant", 'prix': 20, 'qte': 5}]

        alertes = verifier_stock(panier)
        self.assertEqual(alertes, [{'nom': "Croissant", 'stock': 3, 'besoin': 5}])

        self.assertIsNotNone(SalesService.record_sale(panier, ADMIN_ID))   # la vente n'est pas bloquée
        self.assertEqual(self.stock(croissant), -2)                        # le stock passe en négatif

    def test_produit_jamais_mis_en_stock_pas_d_alerte(self):
        pain = self.produit("Pain maison", prix=10, stock=0)
        self.assertEqual(verifier_stock([{'id': pain, 'qte': 50}]), [])

    def test_produit_a_zero_mais_deja_approvisionne_alerte(self):
        cafe = self.produit("Café", prix=50, stock=0)
        self.sql("INSERT INTO stock_entries (produit_id, quantite_ajoutee, date_ajout) VALUES (?, 10, datetime('now'))", (cafe,))
        self.assertEqual(len(verifier_stock([{'id': cafe, 'qte': 1}])), 1)

    def test_alerte_sur_l_ingredient_avec_total_du_panier(self):
        pate = self.produit("Pâte", stock=2, type_='consommation')
        baguette = self.produit("Baguette", prix=15)
        self.recette(baguette, pate, 0.25)
        # deux lignes de baguettes : 4 + 6 = 10 baguettes -> 2.5 kg de pâte pour 2 kg en stock
        alertes = verifier_stock([{'id': baguette, 'qte': 4}, {'id': baguette, 'qte': 6}])
        self.assertEqual(alertes, [{'nom': "Pâte", 'stock': 2, 'besoin': 2.5}])

    def test_stock_suffisant_pas_d_alerte(self):
        pain = self.produit("Pain", prix=10, stock=100)
        self.assertEqual(verifier_stock([{'id': pain, 'qte': 100}]), [])


if __name__ == "__main__":
    unittest.main()
