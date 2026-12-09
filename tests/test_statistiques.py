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

    def test_periodes(self):
        j = date(2026, 12, 9)
        self.assertEqual(st.periode("jour", j), ("2026-12-09", "2026-12-09"))
        self.assertEqual(st.periode("7j", j), ("2026-12-03", "2026-12-09"))
        self.assertEqual(st.periode("mois", j), ("2026-12-01", "2026-12-09"))


if __name__ == "__main__":
    unittest.main()
