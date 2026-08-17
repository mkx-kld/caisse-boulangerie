# Fichier: ui/admin_panels/activites_panel.py (Version avec logique financière corrigée)

import tkinter as tk
import customtkinter as ctk
from tkinter import ttk, messagebox
from datetime import datetime, date

from database.db_manager import execute_query
from ui.components.input_popups import CalendarPopup
from translations import get_text
from utils import format_currency
from ..theme import BG_PAGE, WHITE, ACCENT, ACCENT_DARK, TEXT_PRIMARY, TEXT_SECONDARY, BORDER, SUCCESS, DANGER, TOTAL_BANNER, CREAM_TEXT, SELECTION_BG, font

class ActivitesPanel(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=BG_PAGE, corner_radius=0)
        self.controller = controller
        self.main_controller = self.controller.controller

        self.start_date_var = tk.StringVar(value=date.today().strftime('%Y-%m-%d'))
        self.end_date_var = tk.StringVar(value=date.today().strftime('%Y-%m-%d'))
        self.type_filter_var = tk.StringVar(value=get_text("filter_all"))
        self.search_var = tk.StringVar()

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        ctk.CTkLabel(self, text=get_text("activity_page_title"), font=font(32, "bold"), text_color=TEXT_PRIMARY).grid(row=0, column=0, pady=20)
        self.creer_filtres()
        self.creer_rapport_et_totaux()

    def creer_filtres(self):
        filter_frame = tk.LabelFrame(self, text=f" {get_text('filters_title')} ", font=("Cairo", 19, "bold"), bg=WHITE, fg=ACCENT_DARK, bd=1, relief="solid", labelanchor="ne", padx=15, pady=15)
        filter_frame.grid(row=1, column=0, padx=25, pady=10, sticky="ew")
        font_label = ("Cairo", 17); font_entry = ("Cairo", 16)

        # --- Ligne 1 : chaque étiquette juste à côté de son champ, dans
        # l'ordre de lecture arabe (droite à gauche : Du, Au, Type, Recherche). ---
        fields_row = tk.Frame(filter_frame, bg=WHITE)
        fields_row.pack(fill="x", pady=(0, 12))

        tk.Label(fields_row, text=get_text("filter_from_date"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).pack(side="right", padx=(10, 5))
        tk.Entry(fields_row, textvariable=self.start_date_var, font=font_entry, width=12, state="readonly").pack(side="right")
        ctk.CTkButton(fields_row, text="📅", width=32, height=44, corner_radius=8, fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER, command=lambda: self.open_calendar(self.start_date_var)).pack(side="right", padx=(4, 20))

        tk.Label(fields_row, text=get_text("filter_to_date"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).pack(side="right", padx=(10, 5))
        tk.Entry(fields_row, textvariable=self.end_date_var, font=font_entry, width=12, state="readonly").pack(side="right")
        ctk.CTkButton(fields_row, text="📅", width=32, height=44, corner_radius=8, fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1, border_color=BORDER, command=lambda: self.open_calendar(self.end_date_var)).pack(side="right", padx=(4, 20))

        tk.Label(fields_row, text=get_text("filter_type"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).pack(side="right", padx=(10, 5))
        type_options = [get_text("filter_all"), get_text("filter_income"), get_text("filter_expenses")]
        ttk.Combobox(fields_row, textvariable=self.type_filter_var, values=type_options, state="readonly", font=font_entry, width=14).pack(side="right", padx=(0, 20))

        tk.Label(fields_row, text=get_text("filter_search"), font=font_label, bg=WHITE, fg=TEXT_PRIMARY).pack(side="right", padx=(10, 5))
        tk.Entry(fields_row, textvariable=self.search_var, font=font_entry).pack(side="right", fill="x", expand=True)

        # --- Ligne 2 : les boutons d'action, sur leur propre ligne avec une
        # largeur calée sur leur texte — avant, ils partageaient la ligne des
        # champs et se faisaient écraser (voire disparaître complètement)
        # par le champ de recherche extensible ("Actualiser" coupé en "ctua"). ---
        actions_row = tk.Frame(filter_frame, bg=WHITE)
        actions_row.pack(fill="x")
        btn_font = font(17, "bold")
        for text, color, hover, cmd in [
            (get_text("filter_button"), ACCENT_DARK, ACCENT, self.charger_donnees),
            (get_text("reset_button"), TEXT_SECONDARY, ACCENT_DARK, self.reinitialiser_filtres),
        ]:
            largeur = max(140, btn_font.measure(text) + 50)
            ctk.CTkButton(
                actions_row, text=text, font=btn_font, height=44, width=largeur, corner_radius=8,
                fg_color=color, hover_color=hover, text_color=WHITE, command=cmd,
            ).pack(side="left", padx=5, ipady=12)

    def creer_rapport_et_totaux(self):
        report_frame = tk.LabelFrame(self, text=f" {get_text('activity_report_title')} ", font=("Cairo", 22, "bold"), bg=WHITE, fg=ACCENT_DARK, bd=1, relief="solid", labelanchor="ne", padx=10, pady=10)
        report_frame.grid(row=2, column=0, sticky="nsew", padx=25, pady=(5, 15))
        report_frame.rowconfigure(0, weight=1); report_frame.columnconfigure(0, weight=1)
        style = ttk.Style(self)
        style.configure("Activity.Treeview", font=("Cairo", 17), rowheight=42, background=WHITE, fieldbackground=WHITE, foreground=TEXT_PRIMARY, borderwidth=0)
        style.configure("Activity.Treeview.Heading", font=("Cairo", 19, "bold"), background=ACCENT_DARK, foreground=WHITE, borderwidth=0)
        style.map('Activity.Treeview', background=[('selected', SELECTION_BG)], foreground=[('selected', TEXT_PRIMARY)])
        style.map('Activity.Treeview.Heading', background=[('active', ACCENT_DARK)])
        self.tree_activites = ttk.Treeview(report_frame, columns=("partner", "user", "type", "amount", "date", "description"), show="headings", style="Activity.Treeview")
        self.tree_activites.heading("description", text=get_text("col_description"), anchor="e"); self.tree_activites.column("description", anchor="e", width=400)
        self.tree_activites.heading("date", text=get_text("col_date"), anchor="center"); self.tree_activites.column("date", anchor="center", width=180)
        self.tree_activites.heading("amount", text=get_text("col_amount"), anchor="e"); self.tree_activites.column("amount", anchor="e", width=150)
        self.tree_activites.heading("type", text=get_text("col_type"), anchor="center"); self.tree_activites.column("type", anchor="center", width=200)
        self.tree_activites.heading("user", text=get_text("user_col"), anchor="center"); self.tree_activites.column("user", anchor="center", width=120)
        self.tree_activites.heading("partner", text=get_text("partner_col"), anchor="center"); self.tree_activites.column("partner", anchor="center", width=150)
        self.tree_activites.grid(row=0, column=0, sticky="nsew")
        self.tree_activites.tag_configure('income', foreground=SUCCESS)
        self.tree_activites.tag_configure('expense', foreground=DANGER)
        scrollbar = ttk.Scrollbar(report_frame, orient="vertical", command=self.tree_activites.yview)
        scrollbar.grid(row=0, column=1, sticky="ns"); self.tree_activites.configure(yscrollcommand=scrollbar.set)
        totals_frame = ctk.CTkFrame(self, fg_color=TOTAL_BANNER, corner_radius=12)
        totals_frame.grid(row=3, column=0, sticky="ew", padx=25, pady=(0, 20))
        totals_frame.columnconfigure((0, 1, 2), weight=1)
        self.total_income_var = tk.StringVar(); self.total_expense_var = tk.StringVar(); self.net_balance_var = tk.StringVar()
        font_total = font(22, "bold")
        ctk.CTkLabel(totals_frame, textvariable=self.net_balance_var, font=font_total, text_color=CREAM_TEXT).grid(row=0, column=2, pady=12)
        ctk.CTkLabel(totals_frame, textvariable=self.total_expense_var, font=font_total, text_color=DANGER).grid(row=0, column=1, pady=12)
        ctk.CTkLabel(totals_frame, textvariable=self.total_income_var, font=font_total, text_color=SUCCESS).grid(row=0, column=0, pady=12)

    def charger_donnees(self):
        for i in self.tree_activites.get_children(): self.tree_activites.delete(i)
        start_date = self.start_date_var.get(); end_date = self.end_date_var.get()
        type_filter = self.type_filter_var.get(); search_term = self.search_var.get().strip()

        all_activities = []
        total_income, total_expenses = 0, 0

        # --- CORRECTION DE LA LOGIQUE ---
        # On ne sépare plus les requêtes, on traite chaque transaction individuellement.

        # 1. Récupérer TOUTES les transactions (paiements clients, salaires, consommations...)
        trans_where_clauses = ["date(t.date) BETWEEN ? AND ?"]
        trans_params = [start_date, end_date]
        if search_term:
            trans_where_clauses.append("(t.description LIKE ? OR p.nom LIKE ?)")
            trans_params.extend([f"%{search_term}%", f"%{search_term}%"])

        query_transactions = f"""
            SELECT t.description, t.montant, t.type_transaction, t.date, u.username, p.nom
            FROM transactions t
            LEFT JOIN users u ON t.vendeur_id = u.id
            LEFT JOIN partenaires p ON t.partenaire_id = p.id
            WHERE {' AND '.join(trans_where_clauses)}
        """
        transactions = execute_query(query_transactions, tuple(trans_params), fetch='all') or []

        for desc, montant, type_trans, date_str, user, partner in transactions:
            # Si le montant est positif, c'est un REVENU
            if montant > 0:
                if type_filter in [get_text("filter_all"), get_text("filter_income")]:
                    all_activities.append({"date": datetime.fromisoformat(date_str), "description": desc, "amount": montant, "type": type_trans, "user": user or "N/A", "partner": partner or ""})
                total_income += montant
            # Si le montant est négatif, c'est une DÉPENSE
            else:
                if type_filter in [get_text("filter_all"), get_text("filter_expenses")]:
                    all_activities.append({"date": datetime.fromisoformat(date_str), "description": desc, "amount": montant, "type": type_trans, "user": user or "N/A", "partner": partner or ""})
                total_expenses += montant

        # 2. Récupérer les revenus des ventes directes (si le filtre le permet)
        if type_filter in [get_text("filter_all"), get_text("filter_income")]:
            sales_where_clauses = ["date(v.date_vente) BETWEEN ? AND ?"]
            sales_params = [start_date, end_date]
            if search_term:
                sales_where_clauses.append("u.username LIKE ?") # Recherche par nom d'utilisateur pour les ventes
                sales_params.append(f"%{search_term}%")

            query_sales = f"""
                SELECT v.id, v.total, v.date_vente, u.username
                FROM ventes v
                LEFT JOIN users u ON v.vendeur_id = u.id
                WHERE {' AND '.join(sales_where_clauses)}
            """
            sales = execute_query(query_sales, tuple(sales_params), fetch='all') or []
            for sale_id, total, date_str, user in sales:
                all_activities.append({"date": datetime.fromisoformat(date_str), "description": f"{get_text('sale_type')} #{sale_id}", "amount": total, "type": get_text('sale_type'), "user": user or "N/A", "partner": ""})
                total_income += total

        all_activities.sort(key=lambda x: x['date'], reverse=True)

        for activity in all_activities:
            tag = 'income' if activity['amount'] > 0 else 'expense'
            formatted_date = activity['date'].strftime('%Y-%m-%d %H:%M')
            self.tree_activites.insert("", "end", values=(activity['partner'], activity['user'], activity['type'], format_currency(activity['amount']), formatted_date, activity['description']), tags=(tag,))

        self.total_income_var.set(f"{get_text('total_income_label')}: {format_currency(total_income)}")
        self.total_expense_var.set(f"{get_text('total_expenses_label')}: {format_currency(total_expenses)}")
        self.net_balance_var.set(f"{get_text('net_balance_label')}: {format_currency(total_income + total_expenses)}")

    def open_calendar(self, date_var):
        new_date = CalendarPopup(self, initial_value=date_var.get()).show()
        if new_date:
            date_var.set(new_date)
            self.charger_donnees()

    def reinitialiser_filtres(self):
        self.start_date_var.set(date.today().strftime('%Y-%m-%d'))
        self.end_date_var.set(date.today().strftime('%Y-%m-%d'))
        self.type_filter_var.set(get_text("filter_all"))
        self.search_var.set("")
        self.charger_donnees()
