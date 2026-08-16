# Fichier: ui/components/base_toplevel.py
# CORRECTION : La méthode center_window est maintenant plus robuste.

import customtkinter as ctk

from ..theme import BG_PAGE


class DynamicToplevel(ctk.CTkToplevel):
    def __init__(self, parent, title="", modal=True):
        super().__init__(parent)
        self.title(title)
        self.transient(parent)
        # modal=False : fenêtre informative (ex: notifications) qui ne doit
        # jamais pouvoir bloquer le reste de l'appli si elle s'affiche
        # derrière une fenêtre plein écran (grab_set() sans fenêtre visible
        # au premier plan = plus aucun clic ne répond nulle part).
        if modal:
            self.grab_set()
        # Force le focus visible de la popup au premier plan. Décalé via
        # after() : CTkToplevel cache puis réaffiche la fenêtre juste après
        # sa création (astuce interne pour la couleur de la barre de titre
        # Windows) — appeler lift() immédiatement entre en course avec ce
        # mécanisme et peut laisser la fenêtre cachée.
        self.after(60, self._force_visible)
        self.configure(fg_color=BG_PAGE)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        self.result = None

    def _force_visible(self):
        """
        Garantit que la fenêtre reste affichée au premier plan. Se
        re-vérifie en boucle tant que la fenêtre existe : sur certaines
        machines, un mécanisme interne (redessin lié au DPI/thème, ou une
        autre fenêtre qui reprend la main) peut recacher la fenêtre («
        withdrawn ») quelques centaines de ms après sa création, sans
        aucune action de l'utilisateur. On la rétablit automatiquement au
        lieu de deviner la cause exacte, spécifique à chaque machine.
        """
        try:
            if self.state() == "withdrawn":
                self.deiconify()
                self.lift()
            self.after(200, self._force_visible)
        except Exception:
            pass  # fenêtre détruite : on arrête la surveillance

    def center_window(self):
        """Centre la fenêtre au milieu de l'écran."""
        self.update_idletasks()
        width = self.winfo_reqwidth()
        height = self.winfo_reqheight()
        
        # Obtenir les dimensions de l'écran
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        
        # Calculer la position x et y pour centrer la fenêtre
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        
        self.geometry(f'{width}x{height}+{x}+{y}')

    def on_ok(self, value):
        self.result = value
        self.destroy()

    def on_cancel(self):
        self.result = None
        self.destroy()

    def show(self):
        self.wait_window(self)
        return self.result