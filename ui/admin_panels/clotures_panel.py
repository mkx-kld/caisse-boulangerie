# Fichier: ui/admin_panels/clotures_panel.py
# Rôle: Historique des clôtures de caisse pour l'admin (écarts par vendeur et par jour).

import tkinter as tk
from tkinter import ttk
from datetime import date

from translations import get_text
from utils import format_currency
from services.closure_service import lister_clotures, resumer_clotures, lister_vendeurs
from ui.components.input_popups import CalendarPopup
from ui.dialogs.closure_dialogs import RapportClotureWindow
import theme

FOND = theme.FOND


class CloturesPanel(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=FOND)
        self.controller = controller
        self.clotures = {}  # id de ligne du tableau -> données de la clôture

        aujourdhui = date.today()
        self.debut_var = tk.StringVar(value=aujourdhui.replace(day=1).strftime('%Y-%m-%d'))  # début du mois
        self.fin_var = tk.StringVar(value=aujourdhui.strftime('%Y-%m-%d'))
        self.vendeur_var = tk.StringVar(value=get_text("all_sellers"))
        self.vendeurs_map = {}

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        tk.Label(self, text=get_text("closures_history_title"), font=("Cairo", 28, "bold"), bg=FOND, fg=theme.FONCE).grid(row=0, column=0, pady=(20, 10))
        self._creer_filtres()
        self._creer_tableau()
        self._creer_totaux()

    # --- Construction de l'écran ---
    def _creer_filtres(self):
        cadre = tk.LabelFrame(self, text=f" {get_text('filters_title')} ", font=("Cairo", 16, "bold"), bg="white", fg=theme.BARRE, padx=15, pady=10)
        cadre.grid(row=1, column=0, padx=25, pady=10, sticky="ew")
        police = ("Cairo", 14)

        tk.Label(cadre, text=get_text("filter_from_date"), font=police, bg="white").pack(side="right", padx=(10, 5))
        tk.Entry(cadre, textvariable=self.debut_var, font=("Cairo", 12), width=12, state="readonly").pack(side="right")
        tk.Button(cadre, text="📅", relief="flat", command=lambda: self._calendrier(self.debut_var)).pack(side="right", padx=(0, 15))

        tk.Label(cadre, text=get_text("filter_to_date"), font=police, bg="white").pack(side="right", padx=(10, 5))
        tk.Entry(cadre, textvariable=self.fin_var, font=("Cairo", 12), width=12, state="readonly").pack(side="right")
        tk.Button(cadre, text="📅", relief="flat", command=lambda: self._calendrier(self.fin_var)).pack(side="right", padx=(0, 15))

        tk.Label(cadre, text=get_text("filter_seller"), font=police, bg="white").pack(side="right", padx=(10, 5))
        self.vendeur_combo = ttk.Combobox(cadre, textvariable=self.vendeur_var, state="readonly", font=("Cairo", 12), width=15)
        self.vendeur_combo.pack(side="right")
        self.vendeur_combo.bind("<<ComboboxSelected>>", lambda e: self.charger_donnees(recharger_vendeurs=False))

        tk.Button(cadre, text=get_text("filter_button"), font=("Cairo", 14, "bold"), bg=theme.BLEU, fg="white", relief="flat",
                  command=lambda: self.charger_donnees(recharger_vendeurs=False)).pack(side="left", padx=5)

    def _creer_tableau(self):
        cadre = tk.Frame(self, bg="white", bd=1, relief="solid")
        cadre.grid(row=2, column=0, sticky="nsew", padx=25, pady=5)
        cadre.rowconfigure(0, weight=1); cadre.columnconfigure(0, weight=1)

        style = ttk.Style(self)
        style.configure("Clotures.Treeview", font=("Cairo", 14), rowheight=36)
        style.configure("Clotures.Treeview.Heading", font=("Cairo", 15, "bold"))

        colonnes = ("ecart", "compte", "attendu", "vendeur", "type", "date")
        self.tree = ttk.Treeview(cadre, columns=colonnes, show="headings", style="Clotures.Treeview")
        entetes = {
            "date": (get_text("col_date"), 170), "type": (get_text("col_type"), 150),
            "vendeur": (get_text("user_col"), 140), "attendu": (get_text("col_expected"), 160),
            "compte": (get_text("col_counted"), 160), "ecart": (get_text("col_difference"), 150),
        }
        for col, (texte, largeur) in entetes.items():
            self.tree.heading(col, text=texte, anchor="center")
            self.tree.column(col, width=largeur, anchor="center")
        self.tree.tag_configure("juste", foreground=theme.VERT)
        self.tree.tag_configure("manque", foreground=theme.ROUGE, font=("Cairo", 14, "bold"))
        self.tree.tag_configure("trop", foreground=theme.ORANGE_FONCE, font=("Cairo", 14, "bold"))
        self.tree.grid(row=0, column=0, sticky="nsew")

        barre = ttk.Scrollbar(cadre, orient="vertical", command=self.tree.yview)
        barre.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=barre.set)
        self.tree.bind("<Double-1>", self._ouvrir_detail)

        tk.Label(self, text=get_text("closures_hint"), font=("Cairo", 12), bg=FOND, fg=theme.TEXTE_DISCRET).grid(row=3, column=0, sticky="e", padx=30)

    def _creer_totaux(self):
        barre = tk.Frame(self, bg=theme.FONCE, pady=10)
        barre.grid(row=4, column=0, sticky="ew", padx=25, pady=(5, 20))
        barre.columnconfigure((0, 1, 2), weight=1)
        police = ("Cairo", 17, "bold")
        self.nombre_var = tk.StringVar(); self.manque_var = tk.StringVar(); self.trop_var = tk.StringVar()
        tk.Label(barre, textvariable=self.nombre_var, font=police, bg=theme.FONCE, fg="white").grid(row=0, column=2)
        tk.Label(barre, textvariable=self.manque_var, font=police, bg=theme.FONCE, fg=theme.ROUGE_CLAIR).grid(row=0, column=1)
        tk.Label(barre, textvariable=self.trop_var, font=police, bg=theme.FONCE, fg=theme.ORANGE).grid(row=0, column=0)

    # --- Données ---
    def charger_donnees(self, recharger_vendeurs=True):
        if recharger_vendeurs:
            self.vendeurs_map = {nom: uid for uid, nom in lister_vendeurs()}
            self.vendeur_combo['values'] = [get_text("all_sellers")] + list(self.vendeurs_map.keys())
            if self.vendeur_var.get() not in self.vendeur_combo['values']:
                self.vendeur_var.set(get_text("all_sellers"))

        vendeur_id = self.vendeurs_map.get(self.vendeur_var.get())  # None = tous
        clotures = lister_clotures(self.debut_var.get(), self.fin_var.get(), vendeur_id)

        for i in self.tree.get_children():
            self.tree.delete(i)
        self.clotures = {}
        for c in clotures:
            ecart = c['ecart'] or 0
            tag = "juste" if ecart == 0 else ("manque" if ecart < 0 else "trop")
            signe = "+ " if ecart > 0 else ""
            type_txt = get_text("closure_type_service") if c['type_cloture'] == 'service' else get_text("closure_type_day")
            iid = str(c['id'])
            self.clotures[iid] = c
            self.tree.insert("", "end", iid=iid, tags=(tag,), values=(
                f"{signe}{format_currency(ecart)}", format_currency(c['montant_compte']),
                format_currency(c['solde_final']), c['nom_vendeur'] or "—", type_txt, c['date_cloture'][:16],
            ))

        resume = resumer_clotures(clotures)
        self.nombre_var.set(f"{get_text('closures_count')}: {resume['nombre']}")
        self.manque_var.set(f"{get_text('total_missing')}: {format_currency(resume['total_manque'])}")
        self.trop_var.set(f"{get_text('total_extra')}: + {format_currency(resume['total_trop'])}")

    def _calendrier(self, var):
        nouvelle = CalendarPopup(self, initial_value=var.get()).show()
        if nouvelle:
            var.set(nouvelle)
            self.charger_donnees(recharger_vendeurs=False)

    def _ouvrir_detail(self, event=None):
        selection = self.tree.selection()
        if not selection:
            return
        c = self.clotures[selection[0]]
        titre = get_text("service_end_report_title") if c['type_cloture'] == 'service' else get_text("final_daily_report_title")
        date_txt, _, heure_txt = c['date_cloture'].partition(" ")
        RapportClotureWindow(self, {
            **c,
            "titre_rapport": titre,
            "nom_vendeur": c['nom_vendeur'] if c['type_cloture'] == 'service' else None,
            "date": date_txt, "heure": heure_txt,
        })
