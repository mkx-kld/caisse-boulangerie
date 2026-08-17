# Fichier: ui/dialogs/closure_dialogs.py
# Contient les fenêtres de dialogue pour la clôture de service et de journée.

import tkinter as tk
import customtkinter as ctk
from tkinter import ttk
from translations import get_text, get_display_name
from ..components.base_toplevel import DynamicToplevel
from utils import format_currency
from database.db_manager import execute_query
from ..theme import (
    BG_PAGE, WHITE, ACCENT, ACCENT_DARK, TEXT_PRIMARY, TEXT_SECONDARY,
    BORDER, SUCCESS, DANGER, TOTAL_BANNER, font,
)
from ..components.message_dialogs import show_info, show_warning, show_error, ask_yes_no

class DemandeClotureWindow(DynamicToplevel):
    """Fenêtre pour choisir le type de clôture (service ou journée)."""
    def __init__(self, parent):
        super().__init__(parent, title=get_text("closure_type_title"))
        ctk.CTkLabel(self, text=get_text("closure_type_prompt"), font=font(22, "bold"), text_color=TEXT_PRIMARY).pack(pady=30, padx=20)
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=20, fill="x", expand=True)
        btn_config = {'font': font(19, "bold"), 'text_color': WHITE, 'corner_radius': 8, 'height': 48}
        ctk.CTkButton(btn_frame, text=get_text("end_of_service_button"), fg_color=ACCENT_DARK, hover_color=ACCENT, **btn_config, command=lambda: self.on_ok('service')).pack(pady=10, fill="x", padx=50, ipady=18)
        ctk.CTkButton(btn_frame, text=get_text("end_of_day_button"), fg_color=DANGER, hover_color=ACCENT_DARK, **btn_config, command=lambda: self.on_ok('journee')).pack(pady=10, fill="x", padx=50, ipady=18)
        self.center_window()

class InvendusWindow(DynamicToplevel):
    """Fenêtre pour déclarer les produits invendus en fin de journée."""
    def __init__(self, parent):
        super().__init__(parent, title=get_text("unsold_products_title"))
        self.entries = {}
        ctk.CTkLabel(self, text=get_text("unsold_products_prompt"), font=font(24, "bold"), text_color=TEXT_PRIMARY).pack(pady=20, padx=40)

        scrollable_frame = ctk.CTkScrollableFrame(self, fg_color=WHITE, corner_radius=12, border_width=1, border_color=BORDER)
        scrollable_frame.pack(pady=10, padx=20, fill="both", expand=True)

        query = "SELECT id, nom, nom_ar, prix_achat, stock FROM produits WHERE mode_gestion = 'quotidien' ORDER BY nom"
        produits_invendus = execute_query(query, fetch='all') or []
        if not produits_invendus:
            ctk.CTkLabel(scrollable_frame, text=get_text("no_daily_products"), font=font(19), text_color=TEXT_SECONDARY).pack(pady=50)
        else:
            for prod_id, nom, nom_ar, prix_achat, stock in produits_invendus:
                nom_affiche = get_display_name(nom, nom_ar)
                row_frame = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
                row_frame.pack(fill="x", pady=5, padx=10)
                ctk.CTkLabel(row_frame, text=nom_affiche, font=font(19), text_color=TEXT_PRIMARY).pack(side="right", padx=10)
                entry = ctk.CTkEntry(row_frame, font=font(19), height=40, width=100, justify="center", corner_radius=8, border_color=BORDER, fg_color=WHITE, text_color=TEXT_PRIMARY)
                entry.insert(0, str(int(stock or 0)))
                entry.pack(side="left", padx=10)
                self.entries[prod_id] = {'entry': entry, 'prix_achat': prix_achat, 'nom': nom_affiche}

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=20, padx=40, fill="x")
        ctk.CTkButton(
            btn_frame, text=get_text("confirm_and_record_losses"), font=font(19, "bold"), corner_radius=8, height=48,
            fg_color=SUCCESS, hover_color=ACCENT_DARK, text_color=WHITE, command=self.valider,
        ).pack(fill="x", ipady=18)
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
            show_error(get_text("error"), get_text("invalid_quantity_warning"), parent=self)

class RapportClotureWindow(DynamicToplevel):
    """Fenêtre affichant le rapport de clôture."""
    def __init__(self, parent, data):
        super().__init__(parent, title=data['titre_rapport'])
        self.geometry("600x650")
        self.configure(fg_color=WHITE)
        header_font = font(30, "bold"); label_font = font(24); value_font = font(24, "bold"); total_font = font(28, "bold")
        ctk.CTkLabel(self, text=data['titre_rapport'], font=header_font, text_color=TEXT_PRIMARY).pack(pady=25)
        container = ctk.CTkFrame(self, fg_color="transparent")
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
            (get_text("final_report_total_expenses"), format_currency(data['total_depenses']))
        ])

        for i, (label_text, value_text) in enumerate(info):
            ctk.CTkLabel(container, text=label_text, font=label_font, text_color=TEXT_SECONDARY).grid(row=i, column=1, sticky="e", pady=8, padx=10)
            ctk.CTkLabel(container, text=value_text, font=value_font, text_color=TEXT_PRIMARY).grid(row=i, column=0, sticky="e", pady=8, padx=10)

        ttk.Separator(container, orient='horizontal').grid(row=len(info), column=0, columnspan=2, sticky='ew', pady=20)

        ctk.CTkLabel(container, text=get_text("final_report_final_balance"), font=total_font, text_color=SUCCESS).grid(row=len(info)+1, column=1, sticky="e", pady=10)
        ctk.CTkLabel(container, text=format_currency(data['solde_final']), font=total_font, text_color=SUCCESS).grid(row=len(info)+1, column=0, sticky="e", pady=10, padx=10)

        ctk.CTkButton(
            self, text=get_text("close_button_generic"), font=font(22, "bold"), corner_radius=8, height=48,
            fg_color=ACCENT_DARK, hover_color=ACCENT, text_color=WHITE, command=self.destroy,
        ).pack(pady=25, ipadx=30, ipady=16)
        self.center_window()
