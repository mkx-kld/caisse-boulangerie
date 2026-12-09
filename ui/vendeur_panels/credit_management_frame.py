# Fichier: ui/vendeur_panels/credit_management_frame.py
# Rôle: Page « الديون » du vendeur.
#   - À droite : la liste des clients à crédit (recherche par nom), avec ce que chacun doit.
#   - À gauche : la fiche du client choisi (dette, tسليم بالدين, دفعة, historique)
#                ou, si aucun client n'est choisi, les ventes à crédit d'un jour.

import tkinter as tk
from tkinter import messagebox
from datetime import date, datetime

from database.db_manager import execute_query
from translations import get_text
from services.partner_service import PartnerService
from utils import format_currency, nombre_simple, libelle_operation
from ..dialogs.credit_dialogs import CreateOrEditPrivateClientDialog, RecordPaymentDialog, AddSaleToCreditDialog
from ..components.input_popups import CalendarPopup
from ..components.style import bouton, bouton_clair, activer, carte, titre, tableau, vider
import theme


class CreditManagementFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=theme.FOND)
        self.controller = controller
        self.main_controller = controller.main_controller
        self.partner_service = PartnerService()
        self.selected_partner_id = None
        self.selected_partner_type = None
        self.jour = date.today().strftime("%Y-%m-%d")
        self.clients = []

        self.types = {'client_pro': get_text("partner_type_pro_client"),
                      'client_particulier': get_text("partner_type_private_client")}

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self._creer_fiche()
        self._creer_liste_clients()
        self.load_clients()

    # ------------------------------------------------------------------ liste des clients (droite)
    def _creer_liste_clients(self):
        zone = carte(self, width=470)
        zone.grid(row=0, column=1, sticky="ns", padx=(0, 16), pady=16)
        zone.grid_propagate(False)
        zone.columnconfigure(0, weight=1)
        zone.rowconfigure(2, weight=1)

        titre(zone, get_text("credit_clients_list")).grid(row=0, column=0, sticky="e", padx=18, pady=(12, 6))

        self.recherche = tk.StringVar()
        self.recherche.trace_add("write", lambda *a: self._afficher_clients())
        champ = tk.Frame(zone, bg=theme.FOND)
        champ.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 10))
        tk.Label(champ, text=get_text("search_client_label"), font=(theme.POLICE, 12), bg=theme.FOND,
                 fg=theme.TEXTE_DISCRET).pack(side="right", padx=(0, 10))
        tk.Entry(champ, textvariable=self.recherche, font=(theme.POLICE, 14), relief="flat", bg=theme.FOND,
                 justify="right").pack(side="right", fill="x", expand=True, ipady=6, padx=10)

        cadre, self.client_tree = tableau(zone, [
            ("balance", get_text("col_owes"), 110),
            ("type", get_text("partner_list_col_type"), 95),
            ("name", get_text("partner_list_col_name"), 165),
        ])
        cadre.grid(row=2, column=0, sticky="nsew", padx=18)
        self.client_tree.bind("<<TreeviewSelect>>", self.on_client_select)

        actions = tk.Frame(zone, bg=theme.BLANC)
        actions.grid(row=3, column=0, sticky="ew", padx=18, pady=14)
        bouton(actions, get_text("create_private_client_button"), theme.VERT, self.create_private_client, taille=13).pack(side="right")
        self.delete_button = bouton_clair(actions, get_text("delete_button"), theme.ROUGE, self.delete_private_client)
        self.delete_button.pack(side="left")
        self.edit_button = bouton_clair(actions, get_text("edit_button"), theme.BLEU, self.edit_private_client)
        self.edit_button.pack(side="left", padx=(0, 8))

    def load_clients(self):
        """Recharge les clients et revient à la vue « ventes à crédit du jour »."""
        self.clients = self.partner_service.get_all_credit_clients()
        self._afficher_clients()
        self.clear_right_panel()

    def _afficher_clients(self):
        filtre = self.recherche.get().strip().lower()
        vider(self.client_tree)
        for client_id, nom, p_type, solde in self.clients:
            if filtre and filtre not in nom.lower():
                continue
            solde = solde or 0
            tag = "rouge" if solde > 0 else ("gris" if solde == 0 else "vert")
            self.client_tree.insert("", "end", iid=client_id, tags=(tag,),
                                    values=(format_currency(solde) if solde else "—", self.types.get(p_type, p_type), nom))

    # ------------------------------------------------------------------ fiche (gauche)
    def _creer_fiche(self):
        self.fiche = carte(self)
        self.fiche.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        self.fiche.columnconfigure(0, weight=1)
        self.fiche.rowconfigure(2, weight=1)

        # En-tête : nom du client (ou titre du jour) + boutons
        entete = tk.Frame(self.fiche, bg=theme.BLANC)
        entete.grid(row=0, column=0, sticky="ew", padx=18, pady=(12, 6))
        self.lbl_titre = titre(entete, "", taille=20)
        self.lbl_titre.pack(side="right")
        self.lbl_sous_titre = tk.Label(entete, font=(theme.POLICE, 12), bg=theme.BLANC, fg=theme.TEXTE_DISCRET)
        self.lbl_sous_titre.pack(side="right", padx=12, pady=(6, 0))
        self.btn_retour_jour = bouton_clair(entete, get_text("back_to_day_button"), theme.BARRE, self._deselectionner)
        self.btn_choisir_jour = bouton_clair(entete, get_text("choose_day_button"), theme.BLEU, self._choisir_jour)
        self.btn_aujourdhui = bouton_clair(entete, get_text("today_button"), theme.BARRE, lambda: self._afficher_jour(date.today().strftime("%Y-%m-%d")))

        # Bandeau : dette du client et actions
        self.bandeau = tk.Frame(self.fiche, bg=theme.FOND)
        self.lbl_dette_titre = tk.Label(self.bandeau, font=(theme.POLICE, 14, "bold"), bg=theme.FOND)
        self.lbl_dette_titre.pack(side="right", padx=16, pady=10)
        self.lbl_dette = tk.Label(self.bandeau, font=(theme.POLICE, 24, "bold"), bg=theme.FOND)
        self.lbl_dette.pack(side="right")
        self.payment_button = bouton(self.bandeau, get_text("process_payment_button"), theme.TURQUOISE, self.record_payment)
        self.payment_button.pack(side="left", padx=(12, 12), pady=10)
        self.add_sale_button = bouton(self.bandeau, get_text("add_delivery_button"), theme.ORANGE_FONCE, self.add_sale_to_client)
        self.add_sale_button.pack(side="left")

        # Tableau : historique du client OU ventes à crédit du jour
        cadre, self.history_tree = tableau(self.fiche, [
            ("amount", get_text("col_amount"), 140),
            ("desc", get_text("col_description"), 360),
            ("op", get_text("col_operation"), 140),
            ("date", get_text("col_date"), 150),
        ])
        cadre.grid(row=2, column=0, sticky="nsew", padx=18, pady=(10, 0))

        self.lbl_pied = tk.Label(self.fiche, font=(theme.POLICE, 14, "bold"), bg=theme.BLANC, fg=theme.FONCE, anchor="e")
        self.lbl_pied.grid(row=3, column=0, sticky="ew", padx=18, pady=12)

    def clear_right_panel(self):
        """Aucun client choisi : on montre les ventes à crédit du jour."""
        self.selected_partner_id = None
        self.selected_partner_type = None
        activer((self.edit_button, self.delete_button), False)
        self._afficher_jour(self.jour)

    def _deselectionner(self):
        self.client_tree.selection_remove(self.client_tree.selection())
        self.clear_right_panel()

    def _choisir_jour(self):
        choix = CalendarPopup(self, initial_value=self.jour).show()
        if choix:
            self._afficher_jour(choix)

    def _afficher_jour(self, jour):
        self.jour = jour
        self.bandeau.grid_remove()
        self.btn_retour_jour.pack_forget()
        self.btn_choisir_jour.pack(side="left")
        self.btn_aujourdhui.pack(side="left", padx=(0, 8))
        self.lbl_titre.config(text=get_text("credit_sales_of_day"))
        self.lbl_sous_titre.config(text=jour)

        vider(self.history_tree)
        total = 0
        for client, prod, qte, montant in self.partner_service.get_credit_sales_for_day(jour):
            total += montant or 0
            self.history_tree.insert("", "end", tags=("rouge",), values=(
                format_currency(montant), get_text("desc_delivery").format(qte=nombre_simple(qte), nom=prod),
                get_text("op_credit_delivery"), client))
        self.history_tree.heading("date", text=get_text("col_client_daily"))
        self.lbl_pied.config(text=get_text("credit_day_total").format(total=format_currency(total)))

    def on_client_select(self, event=None):
        selection = self.client_tree.selection()
        if not selection:
            return
        self.selected_partner_id = selection[0]
        donnees = execute_query("SELECT nom, type_partenaire, solde_credit FROM partenaires WHERE id=?",
                                (self.selected_partner_id,), fetch='one')
        if not donnees:
            return
        nom, self.selected_partner_type, solde = donnees
        solde = solde or 0

        self.btn_choisir_jour.pack_forget()
        self.btn_aujourdhui.pack_forget()
        self.btn_retour_jour.pack(side="left")
        self.lbl_titre.config(text=nom)
        self.lbl_sous_titre.config(text=self.types.get(self.selected_partner_type, ""))

        if solde > 0:
            texte, couleur = get_text("client_owes"), theme.ROUGE
        else:
            texte, couleur = get_text("client_owes_nothing"), theme.VERT
        self.lbl_dette_titre.config(text=texte, fg=couleur)
        self.lbl_dette.config(text=format_currency(solde) if solde > 0 else "", fg=couleur)
        self.bandeau.grid(row=1, column=0, sticky="ew", padx=18, pady=(4, 0))
        activer((self.payment_button,), solde > 0)   # rien à payer si le client ne doit rien

        prive = self.selected_partner_type == 'client_particulier'
        activer((self.edit_button, self.delete_button), prive)
        self.load_history()

    def load_history(self):
        vider(self.history_tree)
        self.history_tree.heading("date", text=get_text("col_date"))
        lignes = []
        for d, desc, montant, type_op in execute_query(
                "SELECT date, description, montant, type_transaction FROM transactions WHERE partenaire_id = ?",
                (self.selected_partner_id,), fetch='all') or []:
            lignes.append((datetime.fromisoformat(d), libelle_operation(type_op), desc, montant, "vert"))
        for d, qte, prix, prod in execute_query(
                "SELECT l.date_livraison, l.quantite, l.prix_vente_unitaire, p.nom FROM livraisons_clients l "
                "JOIN produits p ON l.produit_id = p.id WHERE l.partenaire_id = ?",
                (self.selected_partner_id,), fetch='all') or []:
            lignes.append((datetime.fromisoformat(d), get_text("op_credit_delivery"),
                           get_text("desc_delivery").format(qte=nombre_simple(qte), nom=prod), qte * prix, "rouge"))
        lignes.sort(key=lambda l: l[0], reverse=True)
        for d, op, desc, montant, tag in lignes:
            self.history_tree.insert("", "end", tags=(tag,),
                                     values=(format_currency(montant), desc, op, d.strftime('%Y-%m-%d %H:%M')))
        self.lbl_pied.config(text=get_text("history_count").format(n=len(lignes)))

    # ------------------------------------------------------------------ actions
    def _apres_modification(self):
        """Recharge la liste et garde le même client affiché."""
        pid = self.selected_partner_id
        self.clients = self.partner_service.get_all_credit_clients()
        self._afficher_clients()
        if pid and self.client_tree.exists(pid):
            self.client_tree.selection_set(pid)
            self.client_tree.see(pid)
            self.on_client_select()

    def create_private_client(self):
        if CreateOrEditPrivateClientDialog(self).show():
            self.load_clients()

    def edit_private_client(self):
        if not self.selected_partner_id or self.selected_partner_type != 'client_particulier':
            return
        nom, tel = execute_query("SELECT nom, telephone FROM partenaires WHERE id=?", (self.selected_partner_id,), fetch='one')
        if CreateOrEditPrivateClientDialog(self, client_info={'id': self.selected_partner_id, 'nom': nom, 'tel': tel}).show():
            self._apres_modification()

    def delete_private_client(self):
        if not self.selected_partner_id or self.selected_partner_type != 'client_particulier':
            return
        if messagebox.askyesno(get_text("confirm_delete_title"), get_text("item_delete_confirm"), parent=self):
            ok, message = self.partner_service.delete_private_client(self.selected_partner_id)
            if ok:
                self.load_clients()
            else:
                messagebox.showerror(get_text("error"), message, parent=self)

    def add_sale_to_client(self):
        if not self.selected_partner_id:
            return
        nom = execute_query("SELECT nom FROM partenaires WHERE id=?", (self.selected_partner_id,), fetch='one')[0]
        if AddSaleToCreditDialog(self, self.main_controller, {'id': self.selected_partner_id, 'nom': nom}).show():
            self._apres_modification()

    def record_payment(self):
        if not self.selected_partner_id:
            return
        nom, solde = execute_query("SELECT nom, solde_credit FROM partenaires WHERE id=?", (self.selected_partner_id,), fetch='one')
        if RecordPaymentDialog(self, self.main_controller, self.selected_partner_id, nom, solde).show():
            self._apres_modification()
