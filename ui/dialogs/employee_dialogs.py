# Fichier: ui/dialogs/employee_dialogs.py
# Rôle: Fenêtres liées aux employés (fiche détaillée).

import tkinter as tk
from tkinter import ttk
from datetime import datetime
from database.db_manager import execute_query
from ..components.base_toplevel import DynamicToplevel
import theme
from translations import get_text, TEXTS
from utils import format_currency
from ui.components.icones import afficher_photo


class EmployeDetailsWindow(DynamicToplevel):
    """Fenêtre affichant les détails et l'historique de paiement d'un employé."""
    def __init__(self, parent, employe_id):
        super().__init__(parent, title=get_text("employee_details_title"))
        self.parent = parent
        self.employe_id = employe_id
        self.creer_widgets()
        self.charger_donnees()
        self.center_window()

    def creer_widgets(self):
        main_frame = tk.Frame(self, bg=theme.FOND); main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        main_frame.columnconfigure(0, weight=1); main_frame.rowconfigure(1, weight=1)
        info_frame = tk.LabelFrame(main_frame, text=get_text("personal_info_title"), font=("Cairo", 16, "bold"), bg="white", fg=theme.BARRE, bd=2, relief="groove")
        info_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        self.photo_label = tk.Label(info_frame, text=get_text("no_photo"), font=("Cairo", 12), bg=theme.FOND, width=15, height=8)
        self.photo_label.grid(row=0, column=2, rowspan=4, padx=20, pady=10)
        self.nom_label = tk.Label(info_frame, text=get_text("detail_name").format(v=""), font=("Cairo", 14), bg="white", anchor="e"); self.nom_label.grid(row=0, column=1, sticky="e", padx=10)
        self.poste_label = tk.Label(info_frame, text=get_text("detail_position").format(v=""), font=("Cairo", 14), bg="white", anchor="e"); self.poste_label.grid(row=1, column=1, sticky="e", padx=10)
        self.salaire_label = tk.Label(info_frame, text=get_text("detail_salary").format(v=""), font=("Cairo", 14), bg="white", anchor="e"); self.salaire_label.grid(row=2, column=1, sticky="e", padx=10)
        self.certificat_label = tk.Label(info_frame, text=get_text("detail_cert").format(v=""), font=("Cairo", 14), bg="white", anchor="e"); self.certificat_label.grid(row=3, column=1, sticky="e", padx=10)
        hist_frame = tk.LabelFrame(main_frame, text=get_text("payments_history_title"), font=("Cairo", 16, "bold"), bg="white", fg=theme.BARRE, bd=2, relief="groove")
        hist_frame.grid(row=1, column=0, sticky="nsew"); hist_frame.rowconfigure(0, weight=1); hist_frame.columnconfigure(0, weight=1)
        tree = ttk.Treeview(hist_frame, columns=("commentaire", "date", "montant"), show="headings")
        tree.heading("montant", text=get_text("col_amount")); tree.column("montant", anchor="center", width=150)
        tree.heading("date", text=get_text("col_date")); tree.column("date", anchor="center", width=200)
        tree.heading("commentaire", text=get_text("col_note")); tree.column("commentaire", anchor="e")
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        nom_employe_res = execute_query("SELECT nom FROM employes WHERE id=?", (self.employe_id,), fetch='one')
        if not nom_employe_res: return
        nom_employe = nom_employe_res[0]
        
        paiements = execute_query("SELECT montant, date, description FROM transactions WHERE type_transaction='Salaire' AND description LIKE ? ORDER BY date DESC", (f"%{nom_employe}%",), fetch='all') or []
        for montant, date, commentaire in paiements:
            date_formattee = datetime.fromisoformat(date).strftime('%Y-%m-%d %H:%M')
            # La description garde la langue du jour du paiement : on enlève « Salaire : nom » dans les deux langues
            commentaire_propre = commentaire
            for langue in TEXTS.values():
                commentaire_propre = commentaire_propre.replace(langue["salary_description"].format(nom=nom_employe), "")
            commentaire_propre = commentaire_propre.strip("- ")
            tree.insert("", tk.END, values=(commentaire_propre, date_formattee, format_currency(abs(montant))))

    def charger_donnees(self):
        employe_data = execute_query("SELECT nom, poste, salaire, photo_path, date_certificat FROM employes WHERE id=?", (self.employe_id,), fetch='one')
        if not employe_data: self.destroy(); return
        
        nom, poste, salaire, photo_path, date_cert = employe_data
        self.nom_label.config(text=get_text("detail_name").format(v=nom))
        self.poste_label.config(text=get_text("detail_position").format(v=poste))
        self.salaire_label.config(text=get_text("detail_salary").format(v=format_currency(salaire or 0)))
        self.certificat_label.config(text=get_text("detail_cert").format(v=date_cert or get_text("cert_date_not_set")))

        afficher_photo(self.photo_label, photo_path, 150)
