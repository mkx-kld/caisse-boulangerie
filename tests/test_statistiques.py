# Fichier: tests/test_statistiques.py
# Rôle: Vérifie les chiffres de la page « الإحصائيات » sur une base de test.
import unittest
from datetime import date

from services import stats_service as st
from tests.test_calculs import BaseTest


class TestStatistiques(BaseTest):
    def setUp(self):
        super().setUp()
        self.sql("INSERT INTO produits (id, nom, prix, stock, type) VALUES (1, 'باقيت', 15, 100, 'vente')")
        self.sql("INSERT INTO produits (id, nom, prix, stock, type) VALUES (2, 'كرواسون', 40, 100, 'vente')")
        self.sql("INSERT INTO partenaires (id, nom, type_partenaire) VALUES (1, 'مطعم', 'client_pro')")
        # 10 déc. : 2 ventes au comptoir (8h et 17h)
        self.vente("2026-12-10 08:15:00", [(1, 10, 15)])          # 150
        self.vente("2026-12-10 17:40:00", [(2, 5, 40)])           # 200
        # 12 déc. : 1 vente + livraison à crédit + paiement client + dépenses
        self.vente("2026-12-12 08:30:00", [(1, 4, 15), (2, 1, 40)])  # 100
        self.sql("INSERT INTO livraisons_clients (partenaire_id, produit_id, quantite, prix_vente_unitaire, montant_total, date_livraison) "
                 "VALUES (1, 1, 20, 15, 300, '2026-12-12 09:00:00')")
        self.trans("Paiement Client", 120, "2026-12-12 10:00:00")
        self.trans("Paiement Salaire", -500, "2026-12-12 11:00:00")
        self.trans("Achat Marchandise", -80, "2026-12-12 12:00:00")
        self.trans("Perte Invendus", -30, "2026-12-12 20:00:00")   # pas de l'argent sorti
        # Hors période
        self.vente("2026-11-30 09:00:00", [(1, 100, 15)])

    def vente(self, quand, lignes):
        total = sum(q * p for _, q, p in lignes)
        _, vid = self.sql("INSERT INTO ventes (total, date_vente, vendeur_id) VALUES (?, ?, 1)", (total, quand))
        for pid, q, p in lignes:
            self.sql("INSERT INTO details_vente (vente_id, produit_id, quantite, prix_unitaire) VALUES (?, ?, ?, ?)", (vid, pid, q, p))

    def trans(self, type_t, montant, quand):
        self.sql("INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id) VALUES ('x', ?, ?, ?, 1)",
                 (montant, quand, type_t))

    def test_resume(self):
        r = st.resume("2026-12-01", "2026-12-31")
        self.assertEqual(r['comptoir'], 450)
        self.assertEqual(r['nb_ventes'], 3)
        self.assertEqual(r['panier_moyen'], 150)
        self.assertEqual(r['credit'], 300)
        self.assertEqual(r['chiffre_affaires'], 750)
        self.assertEqual(r['encaissements'], 120)
        self.assertEqual(r['depenses'], 580)           # salaire + achat, sans la perte
        self.assertEqual(r['pertes'], 30)
        self.assertEqual(r['solde_caisse'], 450 + 120 - 580)

    def test_periode_vide(self):
        r = st.resume("2027-01-01", "2027-01-31")
        self.assertEqual((r['comptoir'], r['nb_ventes'], r['panier_moyen']), (0, 0, 0))

    def test_par_jour_tous_les_jours(self):
        jours = st.ventes_par_jour("2026-12-10", "2026-12-12")
        self.assertEqual(jours, [("2026-12-10", 350, 0), ("2026-12-11", 0, 0), ("2026-12-12", 100, 300)])

    def test_par_heure(self):
        h = st.ventes_par_heure("2026-12-01", "2026-12-31")
        self.assertEqual(h[8], (250, 2))
        self.assertEqual(h[17], (200, 1))

    def test_meilleurs_produits(self):
        top = st.meilleurs_produits("2026-12-01", "2026-12-31")
        self.assertEqual(top[0], ("باقيت", 34, 510))   # 150 + 60 + 300 (crédit)
        self.assertEqual(top[1], ("كرواسون", 6, 240))

    def test_bornes_et_decalage(self):
        j = date(2026, 3, 31)
        self.assertEqual(st.bornes("mois", j), (date(2026, 3, 1), date(2026, 3, 31)))
        self.assertEqual(st.bornes("annee", j), (date(2026, 1, 1), date(2026, 12, 31)))
        self.assertEqual(st.decaler("mois", j, -1), date(2026, 2, 28))        # pas de 31 février
        self.assertEqual(st.decaler("mois", date(2026, 1, 15), -1), date(2025, 12, 15))
        self.assertEqual(st.decaler("annee", date(2024, 2, 29), -1), date(2023, 2, 28))
        self.assertEqual(st.bornes("tout", j, aujourdhui=date(2026, 12, 20)), (date(2026, 11, 30), date(2026, 12, 20)))

    def test_comparaison(self):
        auj = date(2026, 12, 9)
        # mois en cours : même longueur l'an dernier (1er au 9)
        self.assertEqual(st.periode_comparaison("mois", date(2026, 12, 1), date(2026, 12, 31), auj),
                         (date(2025, 12, 1), date(2025, 12, 9)))
        self.assertEqual(st.periode_comparaison("annee", date(2025, 1, 1), date(2025, 12, 31), auj),
                         (date(2024, 1, 1), date(2024, 12, 31)))
        self.assertEqual(st.periode_comparaison("jour", auj, auj, auj), (date(2026, 12, 2), date(2026, 12, 2)))
        self.assertIsNone(st.periode_comparaison("tout", auj, auj, auj))
        self.assertEqual(st.variation(120, 100), 20)
        self.assertEqual(st.variation(50, 100), -50)
        self.assertIsNone(st.variation(50, 0))

    def test_par_mois_et_par_annee(self):
        mois = st.ventes_par_mois(2026)
        self.assertEqual(len(mois), 12)
        self.assertEqual(mois[10], (11, 1500, 0))           # novembre : la vente du 30
        self.assertEqual(mois[11], (12, 450, 300))
        self.assertEqual(st.ventes_par_annee(date(2027, 2, 1)), [(2026, 1950, 300), (2027, 0, 0)])
        self.assertEqual(st.premiere_date(), date(2026, 11, 30))


if __name__ == "__main__":
    unittest.main()
