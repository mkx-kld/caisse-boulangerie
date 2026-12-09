# Fichier: tests/test_materiel.py
# Rôle: Imprimante de tickets, afficheur client et lecteur de codes-barres, sans vrai appareil :
#       le port « loop:// » de pyserial renvoie tout ce qu'on lui écrit, comme un câble bouclé.
import sqlite3
import threading
import unittest
from unittest import mock

import translations
from services import materiel_service as mat
from tests.test_calculs import BaseTest
from ui.components import ecoute_materiel


def vendre(test, lignes, vendeur_id=1):
    from services.sales_service import SalesService
    return SalesService.record_sale(lignes, vendeur_id)


def imprimante_bouclee():
    """Ouvre le port « loop:// » et lit en continu ce qui y est écrit, comme le ferait l'imprimante."""
    port = mat._port("loop://", 115200)
    recu = bytearray()
    arret = threading.Event()

    def lire():
        while not arret.is_set():
            recu.extend(port.read(4096))
    fil = threading.Thread(target=lire, daemon=True)
    fil.start()

    def fin():
        mat.attendre_fin()
        port.timeout = 0.2
        while True:              # vider ce qui reste
            avant = len(recu)
            fil.join(0.3)
            if len(recu) == avant:
                break
        arret.set()
        fil.join()
        return bytes(recu)
    return fin


class TestTicket(BaseTest):
    def setUp(self):
        super().setUp()
        mat._fermer_ports()
        self.sql("INSERT INTO produits (nom, prix, stock, type) VALUES ('باقيت', 15, 100, 'vente')")
        self.sql("INSERT INTO produits (nom, prix, stock, type) VALUES ('Croissant', 40, 100, 'vente')")
        self.vente = vendre(self, [{'id': 1, 'nom': 'باقيت', 'qte': 10, 'prix': 15},
                                   {'id': 2, 'nom': 'Croissant', 'qte': 2, 'prix': 40}])

    def tearDown(self):
        mat.attendre_fin()
        mat._fermer_ports()
        translations.current_language = "ar"
        super().tearDown()

    def test_donnees_du_ticket(self):
        d = mat.donnees_ticket(self.vente, recu=500)
        self.assertEqual(d["total"], 230)
        self.assertEqual(d["lignes"], [("باقيت", 10, 15), ("Croissant", 2, 40)])
        self.assertEqual(d["vendeur"], "admin")
        self.assertIsNone(mat.donnees_ticket(9999))

    def test_largeur_du_papier(self):
        d = mat.donnees_ticket(self.vente)
        for langue in ("ar", "fr"):
            translations.current_language = langue
            self.assertEqual(mat.dessiner_ticket(d, dict(mat.DEFAUTS, papier="80")).size[0], 576)
            self.assertEqual(mat.dessiner_ticket(d, dict(mat.DEFAUTS, papier="58")).size[0], 384)

    def test_nom_tres_long_sur_petit_papier(self):
        d = mat.donnees_ticket(self.vente)
        d["lignes"] = [("Pain complet aux céréales et graines de tournesol", 1, 120)]
        image = mat.dessiner_ticket(d, dict(mat.DEFAUTS, papier="58"))
        self.assertEqual(image.size[0], 384)

    def test_commandes_escpos(self):
        octets = mat.octets_ticket(mat.donnees_ticket(self.vente), mat.DEFAUTS, tiroir=True)
        self.assertTrue(octets.startswith(mat.INIT + mat.TIROIR))
        self.assertIn(b"\x1dv0\x00", octets)                 # image raster
        self.assertTrue(octets.endswith(mat.COUPE))
        sans_tiroir = mat.octets_ticket(mat.donnees_ticket(self.vente), mat.DEFAUTS)
        self.assertNotIn(mat.TIROIR, sans_tiroir)

    def test_image_raster_bien_codee(self):
        from PIL import Image
        image = Image.new("1", (16, 2), 1)
        image.putpixel((0, 0), 0)                             # un seul point noir, en haut à gauche
        octets = mat._image_en_escpos(image)
        self.assertEqual(octets[:8], b"\x1dv0\x00" + bytes((2, 0, 2, 0)))
        self.assertEqual(octets[8:], bytes((0x80, 0, 0, 0)))

    def test_ticket_envoye_sur_port_com_apres_la_vente(self):
        mat.enregistrer_reglages(dict(mat.DEFAUTS, imprimante="loop://", imprimante_vitesse="115200", tiroir_auto="1"))
        fin = imprimante_bouclee()
        mat.apres_vente(self.vente, recu=500)
        recu = fin()
        self.assertTrue(recu.startswith(mat.INIT + mat.TIROIR))
        self.assertTrue(recu.endswith(mat.COUPE))
        self.assertEqual(mat.messages_en_attente(), [])

    def test_pas_de_ticket_si_desactive(self):
        mat.enregistrer_reglages(dict(mat.DEFAUTS, imprimante="loop://", imprimante_vitesse="115200", ticket_auto="0", tiroir_auto="1"))
        fin = imprimante_bouclee()
        mat.apres_vente(self.vente)
        self.assertEqual(fin(), mat.INIT + mat.TIROIR)   # tiroir seul

    def test_rien_sans_imprimante(self):
        with mock.patch.object(mat, "_envoyer_imprimante") as envoyer:
            mat.apres_vente(self.vente)
            mat.attendre_fin()
        envoyer.assert_not_called()

    def test_imprimante_en_panne_ne_bloque_pas(self):
        mat.enregistrer_reglages(dict(mat.DEFAUTS, imprimante="COM_QUI_N_EXISTE_PAS"))
        mat.apres_vente(self.vente)
        mat.attendre_fin()
        messages = mat.messages_en_attente()
        self.assertEqual(len(messages), 1)
        self.assertIn(translations.get_text("printer_error"), messages[0][1])


class TestAfficheur(BaseTest):
    def tearDown(self):
        mat.attendre_fin()
        mat._fermer_ports()
        mat._dernier_total = None
        super().tearDown()

    def test_deux_lignes_de_20_caracteres(self):
        octets = mat.octets_afficheur("TOTAL", "1,250 DA")
        self.assertEqual(octets[:1], b"\x0c")
        self.assertEqual(octets[1:21], b"TOTAL".ljust(20))
        self.assertEqual(octets[21:], b"1,250 DA".rjust(20))
        self.assertEqual(len(mat.octets_afficheur("x" * 50, "y" * 50)), 41)   # coupé, jamais plus long
        self.assertEqual(len(mat.octets_afficheur("باقيت")), 41)              # lettres non latines remplacées

    def test_total_du_panier_sur_le_port(self):
        mat.enregistrer_reglages(dict(mat.DEFAUTS, afficheur="loop://", afficheur_vitesse="115200"))
        mat.afficher_total(1250)
        mat.afficher_total(1250)          # même total : rien n'est renvoyé
        mat.attendre_fin()
        self.assertEqual(mat._ports_ouverts["loop://"].read(1000), mat.octets_afficheur("TOTAL", "1,250 DA"))


class TestCodesBarres(BaseTest):
    def setUp(self):
        super().setUp()
        self.sql("INSERT INTO produits (nom, prix, type, code_barre) VALUES ('Eau 1.5L', 40, 'vente', '6130000000017')")
        self.sql("INSERT INTO produits (nom, prix, type, code_barre) VALUES ('Farine', 30, 'consommation', '6130000000024')")

    def test_produit_trouve_par_son_code(self):
        self.assertEqual(mat.produit_par_code(" 6130000000017 "), {"id": 1, "nom": "Eau 1.5L", "prix": 40})
        self.assertIsNone(mat.produit_par_code("0000"))
        self.assertIsNone(mat.produit_par_code("6130000000024"))   # pas un produit à vendre
        self.assertIsNone(mat.produit_par_code(""))

    def test_deux_produits_ne_partagent_pas_un_code(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.sql("INSERT INTO produits (nom, prix, type, code_barre) VALUES ('Autre', 10, 'vente', '6130000000017')")
        # plusieurs produits sans code : permis
        self.sql("INSERT INTO produits (nom, prix, type) VALUES ('A', 10, 'vente')")
        self.sql("INSERT INTO produits (nom, prix, type, code_barre) VALUES ('B', 10, 'vente', '')")

    def test_lecteur_com_decoupe_les_codes(self):
        self.assertEqual(mat.decouper_codes(b"123456\r\n789"), (["123456"], b"789"))
        self.assertEqual(mat.decouper_codes(b"11111\n22222\r"), (["11111", "22222"], b""))
        self.assertEqual(mat.decouper_codes(b"\r\n\r\n"), ([], b""))


class FausseApp:
    def bind_all(self, *a, **k): pass
    def after(self, *a, **k): pass


class Touche:
    def __init__(self, caractere, classe="Frame"):
        self.char = caractere if len(caractere) == 1 else ""
        self.keysym = caractere if len(caractere) > 1 else caractere
        self.widget = mock.Mock(winfo_class=mock.Mock(return_value=classe))


class TestLecteurUSB(unittest.TestCase):
    """Le lecteur USB tape comme un clavier, mais beaucoup plus vite qu'une personne."""
    def taper(self, texte, ecart, classe="Frame"):
        lus = []
        with mock.patch.object(mat, "demarrer_scanner_com"):
            ecoute = ecoute_materiel.EcouteMateriel(FausseApp(), lus.append)
        heure = [100.0]
        with mock.patch.object(ecoute_materiel.time, "monotonic", side_effect=lambda: heure[0]):
            for c in list(texte) + ["Return"]:
                heure[0] += ecart
                ecoute._touche(Touche(c, classe))
        return lus

    def test_frappe_rapide_reconnue(self):
        self.assertEqual(self.taper("6130000000017", 0.01), ["6130000000017"])

    def test_frappe_humaine_ignoree(self):
        self.assertEqual(self.taper("1234", 0.25), [])

    def test_code_trop_court_ignore(self):
        self.assertEqual(self.taper("12", 0.01), [])

    def test_dans_un_champ_de_saisie_le_code_s_ecrit_dedans(self):
        self.assertEqual(self.taper("6130000000017", 0.01, classe="Entry"), [])


if __name__ == "__main__":
    unittest.main()
