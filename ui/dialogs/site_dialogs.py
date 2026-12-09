# Fichier: ui/dialogs/site_dialogs.py
# Rôle: Fenêtres liées au site patpa.space (coin « caisse », séparé du jeu) :
#   - SignalerWindow  : « 🐞 Signaler un problème » à l'équipe
#   - MiseAJourWindow : version installée, nouvelle version, « Mettre à jour maintenant »
# Les échanges avec le site se font dans un fil à part : la fenêtre ne gèle jamais.

import queue
import sys
import threading
import tkinter as tk

from translations import get_text
from services import journal_service, site_service
from ..components.base_toplevel import DynamicToplevel
import theme
from ui.components.messages import confirmer, erreur, succes


def en_arriere_plan(fenetre, travail, quand_fini):
    """Lance travail() dans un fil à part, puis quand_fini(résultat) dans la fenêtre."""
    resultat = queue.Queue()
    threading.Thread(target=lambda: resultat.put(travail()), daemon=True, name="site").start()

    def attendre():
        if not fenetre.winfo_exists():
            return
        if resultat.empty():
            fenetre.after(150, attendre)
        else:
            quand_fini(resultat.get())
    fenetre.after(150, attendre)


def _bouton(parent, texte, couleur, commande):
    return tk.Button(parent, text=texte, font=(theme.POLICE, 14, "bold"), bg=couleur, fg="white",
                     activebackground=couleur, activeforeground="white", relief="flat", cursor="hand2",
                     padx=14, pady=4, command=commande)


class SignalerWindow(DynamicToplevel):
    def __init__(self, parent):
        super().__init__(parent, title=get_text("report_title"))
        cadre = tk.Frame(self, bg=theme.BLANC, padx=24, pady=18)
        cadre.pack(padx=16, pady=16, fill="both", expand=True)
        tk.Label(cadre, text=get_text("report_title"), font=(theme.POLICE, 20, "bold"), bg=theme.BLANC,
                 fg=theme.FONCE).pack(pady=(0, 8))
        tk.Label(cadre, text=get_text("report_prompt"), font=(theme.POLICE, 13), bg=theme.BLANC,
                 wraplength=520, justify="right").pack(anchor="e")
        self.texte = tk.Text(cadre, font=(theme.POLICE, 13), width=52, height=7, relief="solid", bd=1, wrap="word")
        self.texte.pack(fill="both", expand=True, pady=8)
        self.texte.tag_configure("sens", justify="right")
        self.texte.bind("<KeyRelease>", lambda e: self.texte.tag_add("sens", "1.0", "end"))
        self.avec_journal = tk.BooleanVar(value=True)
        ligne = tk.Frame(cadre, bg=theme.BLANC)
        ligne.pack(fill="x")
        tk.Checkbutton(ligne, text=get_text("report_with_log"), variable=self.avec_journal, font=(theme.POLICE, 13),
                       bg=theme.BLANC, activebackground=theme.BLANC).pack(side="right")
        tk.Button(ligne, text=get_text("report_preview"), font=(theme.POLICE, 11, "underline"), bg=theme.BLANC,
                  fg=theme.BLEU, activebackground=theme.BLANC, relief="flat", bd=0, cursor="hand2",
                  command=self._apercu).pack(side="left")
        tk.Label(cadre, text=get_text("report_privacy"), font=(theme.POLICE, 11), bg=theme.BLANC,
                 fg=theme.TEXTE_DISCRET).pack(anchor="e")
        self.etat = tk.Label(cadre, text="", font=(theme.POLICE, 12, "bold"), bg=theme.BLANC, fg=theme.BLEU)
        self.etat.pack(anchor="e", pady=(6, 0))
        self.bouton = _bouton(cadre, get_text("report_send"), theme.VERT, self._envoyer)
        self.bouton.pack(fill="x", pady=(8, 0))
        self.center_window()
        self.texte.focus_set()

    def _apercu(self):
        """Montre mot pour mot le journal (déjà nettoyé) qui partirait avec le message."""
        fenetre = DynamicToplevel(self, title=get_text("report_preview_title"))
        tk.Label(fenetre, text=get_text("report_preview_title"), font=(theme.POLICE, 14, "bold"),
                 bg=theme.BLANC).pack(fill="x", padx=12, pady=(10, 4))
        zone = tk.Text(fenetre, font=("Consolas", 10), width=96, height=24, wrap="none")
        zone.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        zone.insert("1.0", journal_service.lire(40_000) or get_text("report_preview_empty"))
        zone.config(state="disabled")
        fenetre.center_window()

    def _envoyer(self):
        message = self.texte.get("1.0", "end").strip()
        if not message:
            erreur(self, get_text("report_empty"))
            return
        self.bouton.config(state="disabled")
        self.etat.config(text=get_text("report_sending"))
        avec_journal = self.avec_journal.get()
        en_arriere_plan(self, lambda: site_service.signaler_probleme(message, avec_journal), self._fini)

    def _fini(self, resultat):
        ok, raison = resultat
        self.etat.config(text="")
        if ok:
            succes(self, get_text("report_sent"))
            self.destroy()
        else:
            self.bouton.config(state="normal")
            erreur(self, raison)

    def show(self):
        self.wait_window()


class MiseAJourWindow(DynamicToplevel):
    def __init__(self, parent, info=None):
        super().__init__(parent, title=get_text("updates_title"))
        self.info = info
        cadre = tk.Frame(self, bg=theme.BLANC, padx=24, pady=18)
        cadre.pack(padx=16, pady=16, fill="both", expand=True)
        tk.Label(cadre, text=get_text("updates_title"), font=(theme.POLICE, 20, "bold"), bg=theme.BLANC,
                 fg=theme.FONCE).pack(pady=(0, 6))
        tk.Label(cadre, text=get_text("update_current").format(version=site_service.version()), font=(theme.POLICE, 13),
                 bg=theme.BLANC, fg=theme.TEXTE_DISCRET).pack()
        self.etat = tk.Label(cadre, text="", font=(theme.POLICE, 15, "bold"), bg=theme.BLANC, fg=theme.FONCE,
                             wraplength=480, justify="center")
        self.etat.pack(pady=(14, 6))
        self.notes = tk.Label(cadre, text="", font=(theme.POLICE, 13), bg=theme.BLANC, fg=theme.FONCE,
                              wraplength=480, justify="right")
        self.notes.pack(anchor="e")
        self.bouton = _bouton(cadre, get_text("update_now"), theme.VERT, self._mettre_a_jour)
        self.verifier_encore = _bouton(cadre, get_text("update_check_again"), theme.BLEU, self._verifier)
        self.minsize(520, 0)
        if site_service.copie_de_developpement():
            self.etat.config(text=get_text("update_dev_copy"))
        elif info:
            self._montrer(info)
        else:
            self._verifier()
        self.center_window()

    def _verifier(self):
        self.verifier_encore.pack_forget()
        self.etat.config(text=get_text("update_checking"), fg=theme.TEXTE_DISCRET)
        en_arriere_plan(self, site_service.verifier, self._montrer)

    def _montrer(self, info):
        self.info = info
        if not info:
            self.etat.config(text=get_text("update_none"), fg=theme.VERT)
            self.notes.config(text="")
            self.bouton.pack_forget()
            self.verifier_encore.pack(fill="x", pady=(12, 0))
        else:
            self.etat.config(text=get_text("update_available").format(version=info["version"]), fg=theme.TURQUOISE)
            nouveautes = [f"• {n}" for n in info.get("notes") or [] if str(n).strip()]
            self.notes.config(text="\n".join([get_text("update_news")] + nouveautes) if nouveautes else "")
            self.verifier_encore.pack_forget()
            self.bouton.pack(fill="x", pady=(12, 0))
        self.center_window()

    def _mettre_a_jour(self):
        if not self.info or not confirmer(self, get_text("update_confirm")):
            return
        self.bouton.config(state="disabled")
        messages = queue.Queue()

        def montrer_progres():
            while not messages.empty():
                self.etat.config(text=messages.get(), fg=theme.BLEU)
            if self.winfo_exists() and str(self.bouton["state"]) == "disabled":
                self.after(150, montrer_progres)
        montrer_progres()
        info = self.info
        en_arriere_plan(self, lambda: site_service.preparer(info, progres=messages.put), self._pret)

    def _pret(self, probleme):
        if probleme:
            self.bouton.config(state="normal")
            self.etat.config(text="")
            erreur(self, probleme)
            return
        site_service.appliquer()
        racine = self.winfo_toplevel()._root()
        racine.destroy()           # la caisse se ferme ; le petit programme la relance mise à jour
        sys.exit(0)

    def show(self):
        self.wait_window()
