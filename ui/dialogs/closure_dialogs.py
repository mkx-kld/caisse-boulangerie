# Fichier: ui/dialogs/closure_dialogs.py
# Contient les fenêtres de dialogue pour la clôture de service et de journée.

import re
import tkinter as tk
from tkinter import ttk, messagebox
from translations import get_text
from ..components.base_toplevel import DynamicToplevel
from utils import format_currency
from database.db_manager import execute_query
import theme

class DemandeClotureWindow(DynamicToplevel):
    """Fenêtre pour choisir le type de clôture (service ou journée)."""
    def __init__(self, parent):
        super().__init__(parent, title=get_text("closure_type_title"))
        tk.Label(self, text=get_text("closure_type_prompt"), font=("Cairo", 18, "bold"), bg=theme.FOND).pack(pady=30, padx=20)
        btn_frame = tk.Frame(self, bg=theme.FOND)
        btn_frame.pack(pady=20, fill="x", expand=True)
        btn_config = {'font': ("Cairo", 16, "bold"), 'fg': 'white', 'pady': 15, 'relief':'flat'}
        tk.Button(btn_frame, text=get_text("end_of_service_button"), bg=theme.BLEU, **btn_config, command=lambda: self.on_ok('service')).pack(pady=10, fill="x", padx=50)
        tk.Button(btn_frame, text=get_text("end_of_day_button"), bg=theme.ROUGE, **btn_config, command=lambda: self.on_ok('journee')).pack(pady=10, fill="x", padx=50)
        self.center_window()

class InvendusWindow(DynamicToplevel):
    """Fenêtre pour déclarer les produits invendus en fin de journée."""
    def __init__(self, parent):
        super().__init__(parent, title=get_text("unsold_products_title"))
        self.entries = {}
        tk.Label(self, text=get_text("unsold_products_prompt"), font=("Cairo", 20, "bold"), bg=theme.FOND).pack(pady=20, padx=40)
        canvas_frame = tk.Frame(self, bg=theme.FOND); canvas_frame.pack(pady=10, padx=20, fill="both", expand=True)
        canvas = tk.Canvas(canvas_frame, bg="white", highlightthickness=0); scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview); scrollable_frame = tk.Frame(canvas, bg="white")
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all"))); canvas.create_window((0, 0), window=scrollable_frame, anchor="nw"); canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True); scrollbar.pack(side="right", fill="y")
        query = "SELECT id, nom, prix_achat, stock FROM produits WHERE mode_gestion = 'quotidien' ORDER BY nom"
        produits_invendus = execute_query(query, fetch='all') or []
        if not produits_invendus: 
            tk.Label(scrollable_frame, text=get_text("no_daily_products"), font=("Cairo", 16), bg="white").pack(pady=50)
        else:
            for prod_id, nom, prix_achat, stock in produits_invendus:
                row_frame = tk.Frame(scrollable_frame, bg="white"); row_frame.pack(fill="x", pady=5, padx=10)
                tk.Label(row_frame, text=nom, font=("Cairo", 16), bg="white").pack(side="right", padx=10)
                entry = tk.Entry(row_frame, font=("Cairo", 16), width=10, justify="center"); entry.insert(0, str(int(stock or 0))); entry.pack(side="left", padx=10)
                self.entries[prod_id] = {'entry': entry, 'prix_achat': prix_achat, 'nom': nom}
        
        btn_frame = tk.Frame(self, bg=theme.FOND); btn_frame.pack(pady=20, padx=40, fill="x")
        tk.Button(btn_frame, text=get_text("confirm_and_record_losses"), font=("Cairo", 16, "bold"), bg=theme.VERT, fg="white", relief="flat", command=self.valider, height=2).pack(fill="x")
        self.center_window()

    def valider(self):
        resultat = []
        try:
            for prod_id, data in self.entries.items():
                qte_restante = int(data['entry'].get())
                if qte_restante > 0:
                    resultat.append({'id': prod_id, 'nom': data['nom'], 'qte': qte_restante, 'cout_perte': qte_restante * (data['prix_achat'] or 0)})
            self.on_ok(resultat)
        except ValueError: 
            messagebox.showerror(get_text("error"), get_text("invalid_quantity_warning"), parent=self)

class ComptageCaisseWindow(DynamicToplevel):
    """
    Le vendeur saisit l'argent réellement présent dans la caisse.
    Le montant attendu n'est volontairement PAS affiché ici (comptage "à l'aveugle"),
    pour que le comptage soit honnête. L'écart est montré ensuite dans le rapport.
    Renvoie le montant compté (float), ou None si on annule.
    """
    def __init__(self, parent):
        super().__init__(parent, title=get_text("cash_count_title"))
        self.montant_var = tk.StringVar()

        tk.Label(self, text=get_text("cash_count_prompt"), font=("Cairo", 18, "bold"), bg=theme.FOND).pack(pady=(20, 10), padx=30)
        entry = tk.Entry(self, textvariable=self.montant_var, font=("Cairo", 28, "bold"), relief="solid", bd=1, bg="white", justify="center")
        entry.pack(pady=10, padx=30, ipady=12, fill="x")

        pave = tk.Frame(self, bg=theme.FOND); pave.pack(pady=10, padx=30)
        touches = ['7', '8', '9', '4', '5', '6', '1', '2', '3', 'C', '0', '←']
        for i, t in enumerate(touches):
            btn = tk.Button(pave, text=t, font=("Cairo", 20, "bold"), relief="flat", bg=theme.BLANC, width=5, height=1, command=lambda x=t: self._touche(x))
            if t == 'C': btn.config(fg=theme.ROUGE)
            if t == '←': btn.config(fg=theme.BLEU)
            btn.grid(row=i // 3, column=i % 3, padx=4, pady=4)

        tk.Button(self, text=get_text("cash_count_confirm"), font=("Cairo", 18, "bold"), bg=theme.VERT, fg="white", relief="flat", command=self._valider).pack(pady=(10, 20), padx=30, fill="x", ipady=8)
        entry.bind("<Return>", lambda e: self._valider())
        self.center_window()
        entry.focus_set()

    def _touche(self, t):
        actuel = self.montant_var.get()
        if t == 'C': self.montant_var.set("")
        elif t == '←': self.montant_var.set(actuel[:-1])
        else: self.montant_var.set(actuel + t)

    def _valider(self):
        # Seulement des chiffres, avec au plus 2 décimales (refuse "nan", "inf", "1e9", "-5"...)
        texte = "".join(self.montant_var.get().split()).replace(",", ".")
        if not re.fullmatch(r"\d+(\.\d{1,2})?", texte):
            messagebox.showerror(get_text("error"), get_text("invalid_amount_warning"), parent=self)
            return
        self.on_ok(float(texte))


class RapportClotureWindow(DynamicToplevel):
    """Fenêtre affichant le rapport de clôture."""
    def __init__(self, parent, data):
        super().__init__(parent, title=data['titre_rapport'])
        self.geometry("600x650")
        self.configure(bg=theme.BLANC)
        header_font = ("Cairo", 26, "bold"); label_font = ("Cairo", 20); value_font = ("Cairo", 20, "bold"); total_font = ("Cairo", 24, "bold")
        tk.Label(self, text=data['titre_rapport'], font=header_font, bg="white", fg=theme.FONCE).pack(pady=25)
        container = tk.Frame(self, bg="white")
        container.pack(pady=15, padx=40, fill="both", expand=True)
        container.columnconfigure(0, weight=1); container.columnconfigure(1, weight=1)
        
        info = []
        if data['nom_vendeur']: 
            info.append((get_text("final_report_seller_name"), data['nom_vendeur']))
        
        info.extend([
            (get_text("final_report_date"), data['date']), 
            (get_text("final_report_closing_time"), data['heure']), 
            (get_text("final_report_initial_cash"), format_currency(data['fonds_de_caisse'])), 
            (get_text("final_report_total_sales"), f"+ {format_currency(data['total_ventes'])}"),
            (get_text("final_report_client_payments"), f"+ {format_currency(data.get('encaissements', 0))}"),
            (get_text("final_report_total_expenses"), format_currency(data['total_depenses']))
        ])
        
        for i, (label_text, value_text) in enumerate(info):
            tk.Label(container, text=label_text, font=label_font, bg="white", fg=theme.BARRE).grid(row=i, column=1, sticky="e", pady=8, padx=10)
            tk.Label(container, text=value_text, font=value_font, bg="white", fg=theme.FONCE).grid(row=i, column=0, sticky="e", pady=8, padx=10)
        
        ttk.Separator(container, orient='horizontal').grid(row=len(info), column=0, columnspan=2, sticky='ew', pady=20)
        
        tk.Label(container, text=get_text("final_report_final_balance"), font=total_font, bg="white", fg=theme.TURQUOISE).grid(row=len(info)+1, column=1, sticky="e", pady=10)
        tk.Label(container, text=format_currency(data['solde_final']), font=total_font, bg="white", fg=theme.TURQUOISE).grid(row=len(info)+1, column=0, sticky="e", pady=10, padx=10)

        ligne = len(info) + 2

        # Argent compté et écart avec le montant attendu
        if data.get('montant_compte') is not None:
            ecart = data['ecart']
            if ecart == 0:
                couleur, statut = theme.VERT, get_text("difference_ok")
            elif ecart < 0:
                couleur, statut = theme.ROUGE, get_text("difference_missing")
            else:
                couleur, statut = theme.ORANGE_FONCE, get_text("difference_extra")
            signe = "+ " if ecart > 0 else ""

            tk.Label(container, text=get_text("final_report_counted"), font=label_font, bg="white", fg=theme.BARRE).grid(row=ligne, column=1, sticky="e", pady=8, padx=10)
            tk.Label(container, text=format_currency(data['montant_compte']), font=value_font, bg="white", fg=theme.FONCE).grid(row=ligne, column=0, sticky="e", pady=8, padx=10)
            ligne += 1
            tk.Label(container, text=get_text("final_report_difference"), font=total_font, bg="white", fg=couleur).grid(row=ligne, column=1, sticky="e", pady=8, padx=10)
            tk.Label(container, text=f"{signe}{format_currency(ecart)}", font=total_font, bg="white", fg=couleur).grid(row=ligne, column=0, sticky="e", pady=8, padx=10)
            ligne += 1
            tk.Label(container, text=statut, font=("Cairo", 18, "bold"), bg="white", fg=couleur).grid(row=ligne, column=0, columnspan=2, pady=(5, 0))
            ligne += 1

        # Pertes (invendus, consommation) : pas de l'argent, affichées à part pour information.
        if data.get('pertes'):
            tk.Label(container, text=get_text("final_report_losses_info"), font=("Cairo", 14), bg="white", fg=theme.TEXTE_DISCRET).grid(row=ligne, column=1, sticky="e", pady=(15, 0))
            tk.Label(container, text=format_currency(data['pertes']), font=("Cairo", 14), bg="white", fg=theme.TEXTE_DISCRET).grid(row=ligne, column=0, sticky="e", pady=(15, 0), padx=10)

        tk.Button(self, text=get_text("close_button_generic"), font=("Cairo", 18, "bold"), bg=theme.BLEU, fg="white", relief="flat", command=self.destroy).pack(pady=25, ipadx=30)
        self.center_window()