# Fichier: tests/test_langues.py
# Rôle: Chaque texte existe en arabe ET en français, avec les mêmes trous {nom}, {montant}...
import re
import unittest

from translations import TEXTS


class TestLangues(unittest.TestCase):
    def test_memes_textes_dans_les_deux_langues(self):
        self.assertEqual(set(TEXTS["ar"]) - set(TEXTS["fr"]), set(), "textes sans français")
        self.assertEqual(set(TEXTS["fr"]) - set(TEXTS["ar"]), set(), "textes sans arabe")

    def test_memes_trous_a_remplir(self):
        trous = lambda s: sorted(re.findall(r"\{[^}]*\}", s))
        for cle, arabe in TEXTS["ar"].items():
            with self.subTest(cle=cle):
                self.assertEqual(trous(arabe), trous(TEXTS["fr"][cle]))

    def test_aucun_texte_vide(self):
        for langue, textes in TEXTS.items():
            for cle, texte in textes.items():
                with self.subTest(langue=langue, cle=cle):
                    self.assertTrue(texte.strip() or cle == "list_separator")


if __name__ == "__main__":
    unittest.main()
