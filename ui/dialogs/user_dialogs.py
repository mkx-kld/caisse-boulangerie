# Fichier: ui/dialogs/user_dialogs.py
# Rôle: Fenêtres liées aux comptes : changer son mot de passe, gérer les utilisateurs (admin).

import tkinter as tk
from tkinter import ttk, messagebox

from translations import get_text
from services import auth_service
from ..components.base_toplevel import DynamicToplevel
import theme

FOND = theme.FOND
POLICE = ("Cairo", 14)


def _champ_mdp(parent, texte, row):
    tk.Label(parent, text=texte, font=POLICE, bg="white").grid(row=row, column=1, sticky="e", padx=10, pady=6)
    var = tk.StringVar()
    entry = tk.Entry(parent, textvariable=var, show="●", font=("Cairo", 14), justify="center", relief="solid", bd=1, width=22)
    entry.grid(row=row, column=0, pady=6, ipady=4)
    return var, entry


class ChangerMotDePasseWindow(DynamicToplevel):
    """
    Changer son mot de passe.
    obligatoire=True : à la connexion, quand le mot de passe est provisoire (l'ancien est déjà connu).
    Renvoie True si le mot de passe a été changé.
    """
    def __init__(self, parent, user_id, ancien=None):
        super().__init__(parent, title=get_text("change_password_title"))
        self.user_id = user_id
        self.ancien_connu = ancien

        cadre = tk.Frame(self, bg="white", padx=25, pady=20)
        cadre.pack(padx=15, pady=15)
        tk.Label(cadre, text=get_text("change_password_title"), font=("Cairo", 20, "bold"), bg="white", fg=theme.FONCE).grid(row=0, column=0, columnspan=2, pady=(0, 10))
        if ancien is not None:
            tk.Label(cadre, text=get_text("change_password_required"), font=("Cairo", 13), bg="white", fg=theme.ROUGE, wraplength=420).grid(row=1, column=0, columnspan=2, pady=(0, 10))

        row = 2
        self.ancien_var = None
        if ancien is None:
            self.ancien_var, premier = _champ_mdp(cadre, get_text("old_password_label"), row); row += 1
        self.nouveau_var, entry_nouveau = _champ_mdp(cadre, get_text("new_password_label"), row); row += 1
        self.confirm_var, entry_confirm = _champ_mdp(cadre, get_text("confirm_password_label"), row); row += 1
        entry_confirm.bind("<Return>", lambda e: self._valider())

        tk.Button(cadre, text=get_text("save_button"), font=("Cairo", 16, "bold"), bg=theme.VERT, fg="white", relief="flat",
                  command=self._valider).grid(row=row, column=0, columnspan=2, sticky="ew", pady=(15, 0), ipady=6)
        self.center_window()
        (premier if ancien is None else entry_nouveau).focus_set()

    def _valider(self):
        nouveau, confirmation = self.nouveau_var.get(), self.confirm_var.get()
        if nouveau != confirmation:
            messagebox.showerror(get_text("error"), get_text("passwords_dont_match"), parent=self); return
        ancien = self.ancien_connu if self.ancien_connu is not None else self.ancien_var.get()
        ok, message = auth_service.changer_mot_de_passe(self.user_id, ancien, nouveau)
        if not ok:
            messagebox.showerror(get_text("error"), message, parent=self); return
        messagebox.showinfo(get_text("success"), get_text("password_changed"), parent=self)
        self.on_ok(True)


class NouvelUtilisateurWindow(DynamicToplevel):
    """Création d'un utilisateur par l'admin (mot de passe provisoire)."""
    def __init__(self, parent):
        super().__init__(parent, title=get_text("add_user_button"))
        cadre = tk.Frame(self, bg="white", padx=25, pady=20); cadre.pack(padx=15, pady=15)

        tk.Label(cadre, text=get_text("username_label"), font=POLICE, bg="white").grid(row=0, column=1, sticky="e", padx=10, pady=6)
        self.nom_var = tk.StringVar()
        nom_entry = tk.Entry(cadre, textvariable=self.nom_var, font=("Cairo", 14), justify="right", relief="solid", bd=1, width=22)
        nom_entry.grid(row=0, column=0, pady=6, ipady=4)

        self.mdp_var, _ = _champ_mdp(cadre, get_text("temporary_password_label"), 1)

        tk.Label(cadre, text=get_text("role_label"), font=POLICE, bg="white").grid(row=2, column=1, sticky="e", padx=10, pady=6)
        self.roles = {get_text("role_seller"): "vendeur", get_text("role_admin"): "admin"}
        self.role_var = tk.StringVar(value=get_text("role_seller"))
        ttk.Combobox(cadre, textvariable=self.role_var, values=list(self.roles), state="readonly", font=("Cairo", 13), width=20).grid(row=2, column=0, pady=6)

        tk.Button(cadre, text=get_text("add_user_button"), font=("Cairo", 16, "bold"), bg=theme.VERT, fg="white", relief="flat",
                  command=self._valider).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(15, 0), ipady=6)
        self.center_window(); nom_entry.focus_set()

    def _valider(self):
        ok, message = auth_service.creer_utilisateur(self.nom_var.get(), self.mdp_var.get(), self.roles[self.role_var.get()])
        if not ok:
            messagebox.showerror(get_text("error"), message, parent=self); return
        self.on_ok(True)


class MotDePasseProvisoireWindow(DynamicToplevel):
    """L'admin donne un nouveau mot de passe provisoire à un utilisateur."""
    def __init__(self, parent, user_id, username):
        super().__init__(parent, title=f"{get_text('reset_password_button')} - {username}")
        self.user_id = user_id
        cadre = tk.Frame(self, bg="white", padx=25, pady=20); cadre.pack(padx=15, pady=15)
        tk.Label(cadre, text=username, font=("Cairo", 18, "bold"), bg="white", fg=theme.FONCE).grid(row=0, column=0, columnspan=2, pady=(0, 10))
        self.mdp_var, entry = _champ_mdp(cadre, get_text("temporary_password_label"), 1)
        tk.Button(cadre, text=get_text("save_button"), font=("Cairo", 16, "bold"), bg=theme.BLEU, fg="white", relief="flat",
                  command=self._valider).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(15, 0), ipady=6)
        self.center_window(); entry.focus_set()

    def _valider(self):
        ok, message = auth_service.reinitialiser_mot_de_passe(self.user_id, self.mdp_var.get())
        if not ok:
            messagebox.showerror(get_text("error"), message, parent=self); return
        self.on_ok(True)


class UtilisateursWindow(DynamicToplevel):
    """Liste des utilisateurs : ajouter, donner un mot de passe provisoire, supprimer."""
    def __init__(self, parent, utilisateur_connecte_id):
        super().__init__(parent, title=get_text("users_title"))
        self.connecte_id = utilisateur_connecte_id

        tk.Label(self, text=get_text("users_title"), font=("Cairo", 22, "bold"), bg=FOND, fg=theme.FONCE).pack(pady=(15, 5))
        cadre = tk.Frame(self, bg="white", bd=1, relief="solid"); cadre.pack(padx=20, pady=10, fill="both", expand=True)

        style = ttk.Style(self)
        style.configure("Users.Treeview", font=("Cairo", 14), rowheight=34)
        style.configure("Users.Treeview.Heading", font=("Cairo", 14, "bold"))
        self.tree = ttk.Treeview(cadre, columns=("changer", "role", "nom"), show="headings", style="Users.Treeview", height=8)
        for col, texte, largeur in (("nom", get_text("username_col"), 200), ("role", get_text("role_col"), 120), ("changer", get_text("must_change_col"), 200)):
            self.tree.heading(col, text=texte, anchor="center"); self.tree.column(col, width=largeur, anchor="center")
        self.tree.tag_configure("provisoire", foreground=theme.ORANGE_FONCE)
        self.tree.pack(fill="both", expand=True)

        boutons = tk.Frame(self, bg=FOND); boutons.pack(pady=(5, 15), padx=20, fill="x")
        cfg = {'font': ("Cairo", 14, "bold"), 'fg': 'white', 'relief': 'flat', 'pady': 6}
        tk.Button(boutons, text=get_text("add_user_button"), bg=theme.VERT, command=self._ajouter, **cfg).pack(side="right", expand=True, fill="x", padx=3)
        tk.Button(boutons, text=get_text("reset_password_button"), bg=theme.BLEU, command=self._reinitialiser, **cfg).pack(side="right", expand=True, fill="x", padx=3)
        tk.Button(boutons, text=get_text("delete_user_button"), bg=theme.ROUGE, command=self._supprimer, **cfg).pack(side="right", expand=True, fill="x", padx=3)

        self._charger()
        self.center_window()

    def _charger(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        for uid, nom, role, doit_changer in auth_service.lister_utilisateurs():
            role_txt = get_text("role_admin") if role == "admin" else get_text("role_seller")
            self.tree.insert("", "end", iid=str(uid), values=("⚠️" if doit_changer else "—", role_txt, nom),
                             tags=("provisoire",) if doit_changer else ())

    def _selection(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning(get_text("warning"), get_text("select_user_warning"), parent=self); return None
        return sel[0], self.tree.item(sel[0])["values"][2]

    def _ajouter(self):
        if NouvelUtilisateurWindow(self).show(): self._charger()

    def _reinitialiser(self):
        choix = self._selection()
        if choix and MotDePasseProvisoireWindow(self, int(choix[0]), choix[1]).show():
            messagebox.showinfo(get_text("success"), get_text("password_changed"), parent=self)
            self._charger()

    def _supprimer(self):
        choix = self._selection()
        if not choix: return
        if not messagebox.askyesno(get_text("confirm_delete_title"), get_text("delete_user_confirm").format(name=choix[1]), parent=self): return
        ok, message = auth_service.supprimer_utilisateur(int(choix[0]), self.connecte_id)
        if not ok:
            messagebox.showerror(get_text("error"), message, parent=self)
        self._charger()
