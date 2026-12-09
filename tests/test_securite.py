# Fichier: tests/test_securite.py
# Tests des mots de passe chiffrés, des comptes et des sauvegardes.

import contextlib
import importlib
import io
import os
import sqlite3
import time

from tests.test_calculs import BaseTest
import config
from database.init_db import init_db
from services import auth_service as auth
from services import backup_service as backup


class TestMotsDePasse(BaseTest):
    def test_aucun_mot_de_passe_en_clair_dans_la_base(self):
        for (mdp,) in self.sql("SELECT password FROM users")[0]:
            self.assertTrue(mdp.startswith("pbkdf2_sha256$"))
            self.assertNotIn(mdp, ("admin", "1234"))

    def test_connexion_bonne_et_mauvaise(self):
        compte = auth.connecter("admin", "admin")
        self.assertEqual((compte['username'], compte['role']), ("admin", "admin"))
        self.assertIsNone(auth.connecter("admin", "faux"))
        self.assertIsNone(auth.connecter("inconnu", "admin"))

    def test_mots_de_passe_par_defaut_doivent_etre_changes(self):
        self.assertTrue(auth.connecter("admin", "admin")['doit_changer'])
        self.assertTrue(auth.connecter("ali", "1234")['doit_changer'])

    def test_changement_de_mot_de_passe(self):
        ok, _ = auth.changer_mot_de_passe(1, "admin", "Boulange2026")
        self.assertTrue(ok)
        self.assertIsNone(auth.connecter("admin", "admin"))
        compte = auth.connecter("admin", "Boulange2026")
        self.assertFalse(compte['doit_changer'])

    def test_regles_du_nouveau_mot_de_passe(self):
        self.assertFalse(auth.changer_mot_de_passe(1, "mauvais", "Boulange2026")[0])   # ancien faux
        self.assertFalse(auth.changer_mot_de_passe(1, "admin", "abc12")[0])            # moins de 6
        for simple in ("123456", "111111", "abcdef", "987654", "azerty"):
            self.assertFalse(auth.changer_mot_de_passe(1, "admin", simple)[0], simple)
        self.assertFalse(auth.changer_mot_de_passe(1, "admin", "admin")[0])            # identique
        self.assertFalse(auth.changer_mot_de_passe(2, "1234", "ALI")[0])               # = nom d'utilisateur

    def test_migration_d_une_ancienne_base_en_clair(self):
        self.sql("UPDATE users SET password = 'secret99', doit_changer_mdp = 0 WHERE username = 'fatima'")
        self.sql("UPDATE users SET password = '1234', doit_changer_mdp = 0 WHERE username = 'ali'")
        with contextlib.redirect_stdout(io.StringIO()):
            init_db()   # relancer l'application
        self.assertFalse(auth.connecter("fatima", "secret99")['doit_changer'])   # gardé, chiffré
        self.assertTrue(auth.connecter("ali", "1234")['doit_changer'])           # défaut -> à changer
        self.assertEqual(self.sql("SELECT COUNT(*) FROM users WHERE password NOT LIKE 'pbkdf2_sha256$%'")[0][0][0], 0)


class TestBlocage(BaseTest):
    # Chaque test a son propre dossier temporaire : il repart sans essais ratés.
    def test_bloque_apres_5_essais_rates(self):
        for _ in range(5):
            self.assertIsNone(auth.connecter("admin", "faux"))
        self.assertGreater(auth.secondes_de_blocage("admin"), 0)
        self.assertIsNone(auth.connecter("admin", "admin"))       # même le bon mot de passe est refusé
        self.assertEqual(auth.secondes_de_blocage("ali"), 0)       # les autres comptes ne sont pas bloqués

    def test_debloque_apres_l_attente(self):
        for _ in range(5):
            auth.connecter("admin", "faux")
        echecs = auth._lire_echecs()
        echecs["admin"] = [5, echecs["admin"][1] - auth.BLOCAGE_SECONDES - 1]   # 30 s plus tard
        auth._ecrire_echecs(echecs)
        self.assertEqual(auth.secondes_de_blocage("admin"), 0)
        self.assertIsNotNone(auth.connecter("admin", "admin"))

    def test_blocage_garde_apres_redemarrage(self):
        """Relancer le programme (ou changer de langue) ne débloque pas le compte."""
        for _ in range(5):
            auth.connecter("admin", "faux")
        iterations = auth.ITERATIONS
        importlib.reload(auth)            # comme un redémarrage : plus rien en mémoire
        auth.ITERATIONS = iterations
        self.assertGreater(auth.secondes_de_blocage("admin"), 0)
        self.assertIsNone(auth.connecter("admin", "admin"))

    def test_succes_remet_le_compteur_a_zero(self):
        for _ in range(4):
            auth.connecter("admin", "faux")
        auth.connecter("admin", "admin")
        auth.connecter("admin", "faux")
        self.assertEqual(auth.secondes_de_blocage("admin"), 0)


class TestGestionUtilisateurs(BaseTest):
    def test_creer_un_vendeur(self):
        ok, _ = auth.creer_utilisateur("karim", "pain2026", "vendeur")
        self.assertTrue(ok)
        compte = auth.connecter("karim", "pain2026")
        self.assertEqual(compte['role'], "vendeur")
        self.assertTrue(compte['doit_changer'])   # mot de passe provisoire

    def test_creation_refusee(self):
        self.assertFalse(auth.creer_utilisateur("ali", "pain2026", "vendeur")[0])     # nom déjà pris
        self.assertFalse(auth.creer_utilisateur("", "pain2026", "vendeur")[0])
        self.assertFalse(auth.creer_utilisateur("karim", "pain2026", "patron")[0])    # rôle inconnu

    def test_mot_de_passe_provisoire(self):
        auth.reinitialiser_mot_de_passe(2, "temp5678")
        self.assertTrue(auth.connecter("ali", "temp5678")['doit_changer'])

    def test_suppression_protegee(self):
        self.assertFalse(auth.supprimer_utilisateur(1, 1)[0])                       # soi-même
        auth.creer_utilisateur("chef", "chef2026x", "admin")
        chef = auth.connecter("chef", "chef2026x")['id']
        self.assertTrue(auth.supprimer_utilisateur(chef, 1)[0])
        self.assertFalse(auth.supprimer_utilisateur(1, 2)[0])                       # dernier admin

    def test_ventes_gardees_apres_suppression_du_vendeur(self):
        self.sql("INSERT INTO ventes (total, date_vente, vendeur_id) VALUES (100, datetime('now'), 2)")
        self.assertTrue(auth.supprimer_utilisateur(2, 1)[0])
        self.assertEqual(self.sql("SELECT total, vendeur_id FROM ventes")[0][0], (100, None))


class TestSauvegardes(BaseTest):
    def test_sauvegarde_lisible_et_complete(self):
        self.sql("INSERT INTO categories (nom) VALUES ('Viennoiseries')")
        chemin = backup.sauvegarder("test")
        self.assertTrue(os.path.exists(chemin))
        copie = sqlite3.connect(chemin)
        try:
            self.assertEqual(copie.execute("SELECT nom FROM categories").fetchall(), [("Viennoiseries",)])
        finally:
            copie.close()

    def test_garde_seulement_les_plus_recentes(self):
        for _ in range(4):
            backup.sauvegarder("test", garder=3)
            time.sleep(1.05)   # noms horodatés à la seconde
        self.assertEqual(len(backup.lister_sauvegardes()), 3)

    def test_une_seule_sauvegarde_de_demarrage_par_jour(self):
        self.assertIsNotNone(backup.sauvegarde_au_demarrage())
        self.assertIsNone(backup.sauvegarde_au_demarrage())
        self.assertEqual(len(backup.lister_sauvegardes()), 1)

    def test_echec_ne_bloque_pas(self):
        config.DB_PATH = os.path.join(self._dossier.name, "absente", "x.db")
        self.assertIsNone(backup.sauvegarder("test"))
