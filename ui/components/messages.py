# Fichier: ui/components/messages.py
# Rôle: Les petites fenêtres de message, écrites une seule fois pour tout le programme.
#       erreur(self, "texte") au lieu de messagebox.showerror(get_text("error"), "texte", parent=self).

from tkinter import messagebox

from translations import get_text


def erreur(parent, texte, titre=None):
    messagebox.showerror(titre or get_text("error"), texte, parent=parent)


def avertir(parent, texte, titre=None):
    messagebox.showwarning(titre or get_text("warning"), texte, parent=parent)


def succes(parent, texte, titre=None):
    messagebox.showinfo(titre or get_text("success"), texte, parent=parent)


def confirmer(parent, texte, titre=None):
    """Question oui / non : renvoie True si l'utilisateur répond oui."""
    return messagebox.askyesno(titre or get_text("confirm"), texte, parent=parent)
