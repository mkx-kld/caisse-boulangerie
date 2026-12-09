# Fichier: ui/components/ecoute_materiel.py
# Rôle: Écoute le lecteur de codes-barres et montre les erreurs des appareils, pour tout le programme.
#
#   Lecteur USB : il « tape » le code très vite comme un clavier, puis Entrée. On reconnaît cette
#   frappe ultra-rapide (moins de 80 ms entre deux touches) ; une personne tape beaucoup plus lentement.
#   Si le curseur est dans un champ de saisie, on laisse le code s'écrire dedans (ex. : champ
#   « Code-barres » de la fiche produit).
#   Lecteur sur port COM : les codes arrivent par materiel_service.codes_lus().

import time

from services import materiel_service
from ui.components.messages import avertir

ECART_MAX = 0.08          # secondes entre deux caractères d'un lecteur
LONGUEUR_MIN = 4          # un code-barres a au moins 4 caractères
CHAMPS = ("Entry", "TEntry", "Text", "TCombobox", "Spinbox", "TSpinbox")


class EcouteMateriel:
    def __init__(self, app, sur_code):
        self.app = app
        self.sur_code = sur_code          # fonction appelée avec le code lu
        self.tampon = ""
        self.derniere_touche = 0.0
        self.derniers_messages = {}       # texte -> heure : un même message au plus une fois par minute
        app.bind_all("<Key>", self._touche, add="+")
        materiel_service.demarrer_scanner_com()
        self._surveiller()

    def _dans_un_champ(self, widget):
        try:
            return widget.winfo_class() in CHAMPS
        except Exception:
            return False

    def _touche(self, event):
        maintenant = time.monotonic()
        rapide = maintenant - self.derniere_touche <= ECART_MAX
        self.derniere_touche = maintenant
        if event.keysym in ("Return", "KP_Enter"):
            code, self.tampon = self.tampon, ""
            if rapide and len(code) >= LONGUEUR_MIN and not self._dans_un_champ(event.widget):
                self.sur_code(code)
                return "break"
            return None
        if len(event.char) == 1 and event.char.isprintable():
            self.tampon = (self.tampon if rapide else "") + event.char
        return None

    def _surveiller(self):
        for code in materiel_service.codes_lus():
            self.sur_code(code)
        for _, texte in materiel_service.messages_en_attente():
            if time.monotonic() - self.derniers_messages.get(texte, -999) > 60:
                self.derniers_messages[texte] = time.monotonic()
                avertir(self.app, texte)
        self.app.after(150, self._surveiller)
