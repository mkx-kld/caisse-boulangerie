# Fichier: tests/test_site.py
# Rôle: « Signaler un problème », journal des erreurs et mises à jour, avec un FAUX site patpa
#       lancé sur cet ordinateur (rien n'est envoyé au vrai site).
import base64
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import unittest.mock
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import publier
import translations
from services import journal_service, site_service
from tests.test_calculs import BaseTest


CLE_TEST = Ed25519PrivateKey.generate()           # clé secrète des tests (pas celle du développeur)
PUBLIQUE_TEST = CLE_TEST.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


class FauxSite:
    """Sert static/caisse/* et reçoit /caisse/api/probleme."""
    def __init__(self):
        self.fichiers = {}          # chemin -> octets
        self.recus = []             # signalements reçus (dict)
        self.code_reponse = 200
        site = self

        class Gestion(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                contenu = site.fichiers.get(self.path)
                self.send_response(200 if contenu is not None else 404)
                self.end_headers()
                if contenu is not None:
                    self.wfile.write(contenu)

            def do_POST(self):
                corps = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                if self.path == "/caisse/api/probleme" and site.code_reponse == 200:
                    site.recus.append({"corps": json.loads(corps), "agent": self.headers.get("User-Agent")})
                self.send_response(site.code_reponse if self.path == "/caisse/api/probleme" else 404)
                self.end_headers()
                self.wfile.write(b'{"ok": true}')

        self.serveur = ThreadingHTTPServer(("127.0.0.1", 0), Gestion)
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.adresse = f"http://127.0.0.1:{self.serveur.server_port}"

    def publier(self, version, fichiers, sha=None, nom=None, cle=CLE_TEST, signer=True):
        """Met en ligne une version (zip fabriqué à partir de {chemin: texte})."""
        tampon = io.BytesIO()
        with zipfile.ZipFile(tampon, "w") as z:
            for chemin, texte in fichiers.items():
                z.writestr(chemin, texte)
        contenu = tampon.getvalue()
        nom = nom or f"caisse-{version}.zip"
        self.fichiers[f"/static/caisse/{nom}"] = contenu
        info = {"version": version, "notes": ["Nouveauté"], "fichier": nom,
                "sha256": sha or hashlib.sha256(contenu).hexdigest()}
        if signer:
            info["signature"] = base64.b64encode(cle.sign(contenu)).decode()
        self.fichiers["/static/caisse/version.json"] = json.dumps(info).encode()

    def arreter(self):
        self.serveur.shutdown()
        self.serveur.server_close()


class BaseSite(BaseTest):
    def setUp(self):
        super().setUp()
        self.site = FauxSite()
        self._adresse = site_service.SITE
        site_service.SITE = self.site.adresse
        self._cle = site_service.CLE_PUBLIQUE
        site_service.CLE_PUBLIQUE = PUBLIQUE_TEST
        self.racine = tempfile.mkdtemp()            # une « caisse installée » (sans .git)
        self.ecrire("VERSION", "1.0.0\n")
        self.ecrire("main.py", "# ancienne version\n")
        self.ecrire("requirements.txt", "")
        self.ecrire("data/caisse.db", "LA BASE DE LA BOULANGERIE")

    def tearDown(self):
        site_service.SITE = self._adresse
        site_service.CLE_PUBLIQUE = self._cle
        self.site.arreter()
        super().tearDown()

    def ecrire(self, chemin, texte):
        chemin = os.path.join(self.racine, chemin)
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(texte)

    def lire(self, chemin):
        with open(os.path.join(self.racine, chemin), encoding="utf-8") as f:
            return f.read()


class TestSignaler(BaseSite):
    def test_message_et_journal_envoyes(self):
        journal_service.installer()
        journal_service.noter("ligne de test du journal")
        ok, raison = site_service.signaler_probleme("La caisse se ferme toute seule", avec_journal=True)
        self.assertTrue(ok, raison)
        recu = self.site.recus[0]
        self.assertEqual(recu["agent"], "caisse-boulangerie")       # rien de personnel dans l'en-tête
        self.assertEqual(recu["corps"]["message"], "La caisse se ferme toute seule")
        self.assertIn("ligne de test du journal", recu["corps"]["journal"])
        self.assertEqual(recu["corps"]["version"], site_service.version())

    def test_jamais_la_base(self):
        self.sql("INSERT INTO partenaires (nom, type_partenaire, solde_credit) VALUES ('ZZ_CLIENT_SECRET', 'client_pro', 900)")
        site_service.signaler_probleme("bug", avec_journal=True)
        envoye = json.dumps(self.site.recus[0]["corps"], ensure_ascii=False)
        self.assertNotIn("ZZ_CLIENT_SECRET", envoye)
        self.assertNotIn("pbkdf2", envoye)                          # ni les mots de passe

    def test_sans_journal(self):
        site_service.signaler_probleme("bug", avec_journal=False)
        self.assertNotIn("journal", self.site.recus[0]["corps"])

    def test_message_vide_refuse(self):
        ok, raison = site_service.signaler_probleme("   ")
        self.assertFalse(ok)
        self.assertEqual(raison, translations.get_text("report_empty"))
        self.assertEqual(self.site.recus, [])

    def test_trop_d_envois(self):
        self.site.code_reponse = 429
        self.assertEqual(site_service.signaler_probleme("bug"), (False, translations.get_text("report_too_many")))

    def test_site_injoignable(self):
        site_service.SITE = "http://127.0.0.1:9"
        self.assertEqual(site_service.signaler_probleme("bug"), (False, translations.get_text("site_unreachable")))


class TestJournal(BaseTest):
    def test_erreur_imprevue_notee(self):
        journal_service.installer()
        try:
            raise ZeroDivisionError("division par zéro de test")
        except ZeroDivisionError:
            with unittest.mock.patch.object(sys, "__excepthook__"):
                sys.excepthook(*sys.exc_info())
        texte = journal_service.lire()
        self.assertIn("Erreur imprévue", texte)
        self.assertIn("division par zéro de test", texte)
        self.assertTrue(journal_service.fichier_journal().startswith(os.path.dirname(__import__("config").DB_PATH)))


class TestNettoyage(unittest.TestCase):
    def test_rien_de_personnel_dans_le_journal_envoye(self):
        perso = os.path.expanduser("~")
        texte = journal_service.nettoyer(
            f'File "{perso}\\caisse\\main.py"\nC:\\Users\\Fatima\\Bureau\n'
            "https://jean:SECRET1@pypi.exemple.com/simple?token=SECRET2\n"
            "contact boulangerie.test@mail.com password=SECRET3\n"
            "{'api_key': 'SECRET4', \"token\": \"SECRET5\"}\nAuthorization: Bearer SECRET6\n"
            "ftp://serveur/x?code=SECRET7 Cookie: session=SECRET8")
        for interdit in ("SECRET1", "SECRET2", "SECRET3", "SECRET4", "SECRET5", "SECRET6", "SECRET7", "SECRET8",
                         "Fatima", "boulangerie.test@mail.com", perso):
            self.assertNotIn(interdit, texte)
        self.assertIn("main.py", texte)                       # le détail technique reste lisible


class TestMiseAJour(BaseSite):
    def test_nouvelle_version_vue(self):
        self.site.publier("1.0.1", {"main.py": "x", "VERSION": "1.0.1"})
        self.assertEqual(site_service.verifier(self.racine)["version"], "1.0.1")
        self.site.publier("1.0.0", {"main.py": "x", "VERSION": "1.0.0"})
        self.assertIsNone(site_service.verifier(self.racine))        # même version : rien

    def test_jamais_sur_la_copie_du_developpeur(self):
        self.site.publier("9.0.0", {"main.py": "x", "VERSION": "9.0.0"})
        os.makedirs(os.path.join(self.racine, ".git"))
        self.assertIsNone(site_service.verifier(self.racine))

    def test_site_muet_ou_reponse_bizarre(self):
        self.assertIsNone(site_service.verifier(self.racine))         # pas de version.json
        self.site.fichiers["/static/caisse/version.json"] = b"pas du json"
        self.assertIsNone(site_service.verifier(self.racine))

    def test_fichier_abime_refuse(self):
        self.site.publier("1.0.1", {"main.py": "x", "VERSION": "1.0.1"}, sha="0" * 64)
        info = site_service.verifier(self.racine)
        self.assertEqual(site_service.preparer(info, self.racine), translations.get_text("update_corrupt"))

    def test_version_sans_signature_refusee(self):
        self.site.publier("1.0.1", {"main.py": "x", "VERSION": "1.0.1"}, signer=False)
        info = site_service.verifier(self.racine)
        self.assertEqual(site_service.preparer(info, self.racine), translations.get_text("update_unsigned"))
        self.assertFalse(os.path.exists(os.path.join(self.racine, "maj", "neuf")))    # rien n'est décompressé

    def test_version_signee_par_quelqu_un_d_autre_refusee(self):
        # ex. : quelqu'un a pris le contrôle du site et publie sa propre version, avec sa propre clé
        self.site.publier("1.0.1", {"main.py": "x", "VERSION": "1.0.1"}, cle=Ed25519PrivateKey.generate())
        info = site_service.verifier(self.racine)
        self.assertEqual(site_service.preparer(info, self.racine), translations.get_text("update_unsigned"))

    def test_zip_qui_sort_du_dossier_refuse(self):
        self.site.publier("1.0.1", {"main.py": "x", "VERSION": "1.0.1", "../../pirate.py": "x"})
        info = site_service.verifier(self.racine)
        self.assertEqual(site_service.preparer(info, self.racine), translations.get_text("update_corrupt"))

    def test_zip_qui_touche_aux_donnees_refuse(self):
        self.site.publier("1.0.1", {"main.py": "x", "VERSION": "1.0.1", "data/caisse.db": "vide"})
        info = site_service.verifier(self.racine)
        self.assertEqual(site_service.preparer(info, self.racine), translations.get_text("update_corrupt"))

    def test_reponse_trop_grande_refusee(self):
        self.site.fichiers["/static/caisse/version.json"] = b" " * (site_service.MAX_INFO + 10)
        self.assertIsNone(site_service.verifier(self.racine))

    def test_zip_qui_gonfle_refuse(self):
        self.site.publier("1.0.1", {"main.py": "x", "VERSION": "1.0.1", "gros.bin": "0" * 2_000_000})
        info = site_service.verifier(self.racine)
        with unittest.mock.patch.object(site_service, "MAX_DECOMPRESSE", 1_000_000):
            self.assertEqual(site_service.preparer(info, self.racine), translations.get_text("update_corrupt"))

    def test_version_incomplete_refusee(self):
        self.site.publier("1.0.1", {"VERSION": "1.0.1"})
        info = site_service.verifier(self.racine)
        self.assertEqual(site_service.preparer(info, self.racine), translations.get_text("update_incomplete"))

    def test_mise_a_jour_complete(self):
        self.site.publier("1.0.1", {"main.py": "# nouvelle version\n", "VERSION": "1.0.1\n",
                                    "services/nouveau.py": "# nouveau fichier\n", "requirements.txt": ""})
        info = site_service.verifier(self.racine)
        self.assertIsNone(site_service.preparer(info, self.racine))
        # Le remplacement attend la fin de la caisse : ici un processus déjà terminé
        fini = subprocess.Popen([sys.executable, "-c", "pass"])
        fini.wait()
        with unittest.mock.patch.object(os, "getpid", return_value=fini.pid):
            site_service.appliquer(self.racine, relancer=False).wait(timeout=60)
        self.assertEqual(self.lire("VERSION").strip(), "1.0.1")
        self.assertEqual(self.lire("main.py"), "# nouvelle version\n")
        self.assertEqual(self.lire("services/nouveau.py"), "# nouveau fichier\n")
        self.assertEqual(self.lire("data/caisse.db"), "LA BASE DE LA BOULANGERIE")      # jamais touchée
        self.assertEqual(self.lire("maj/ancien/main.py"), "# ancienne version\n")       # ancienne version gardée
        from services.backup_service import lister_sauvegardes
        self.assertTrue(any("avant_mise_a_jour" in c for c in lister_sauvegardes()))      # base sauvegardée avant


class TestPublier(unittest.TestCase):
    @unittest.skipUnless(publier.CLE_SECRETE.exists(), "clé de signature absente (pas l'ordinateur du développeur)")
    def test_cle_du_programme_va_avec_la_cle_secrete(self):
        contenu = b"version d'essai"
        self.assertTrue(site_service.signature_valide(contenu, publier.signer(contenu)))

    def test_seulement_le_programme(self):
        fichiers = publier.fichiers_programme()
        self.assertIn("main.py", fichiers)
        self.assertIn("VERSION", fichiers)
        self.assertIn("services/site_service.py", fichiers)
        for f in fichiers:
            self.assertFalse(f.startswith(("data/", "tests/", "outils/", "maj/")), f)
            self.assertNotEqual(f, "publier.py")


if __name__ == "__main__":
    unittest.main()
