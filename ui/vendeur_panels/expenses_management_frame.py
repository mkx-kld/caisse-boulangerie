# Fichier: ui/vendeur_panels/expenses_management_frame.py
# Rôle: Page « المصاريف » du vendeur.
#   - À droite : 4 onglets (شراء منتجات, دفع لمورد, دفع راتب, مصروف آخر) et le formulaire choisi.
#   - À gauche : l'argent sorti aujourd'hui, avec le total, pour voir ce qui est déjà enregistré.

import tkinter as tk
from tkinter import ttk, messagebox

from translations import get_text
from services.expense_service import ExpenseService
from services.partner_service import PartnerService
from utils import format_currency, lire_nombre, nombre_simple, libelle_operation
from ..components.style import bouton, carte, titre, tableau, vider
import theme

POLICE_CHAMP = (theme.POLICE, 15)
ONGLETS = (("achat", "tab_buy_product"), ("fournisseur", "tab_pay_supplier"),
           ("salaire", "tab_pay_salary"), ("autre", "tab_other_expense"))


class ExpensesManagementFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=theme.FOND)
        self.controller = controller
        self.main_controller = controller.main_controller
        self.expense_service = ExpenseService()
        self.partner_service = PartnerService()
        self.purchase_products, self.purchase_suppliers, self.resale_suppliers, self.employees = [], [], [], []

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self._creer_formulaires()
        self._creer_liste_du_jour()
        self.montrer("achat")

    # ------------------------------------------------------------------ outils de formulaire
    def _formulaire(self, cle):
        cadre = tk.Frame(self.zone_formulaires, bg=theme.BLANC)
        cadre.columnconfigure(0, weight=1)
        self.formulaires[cle] = cadre
        return cadre

    def _ligne(self, cadre, rang, texte, widget):
        tk.Label(cadre, text=texte.strip().rstrip(":"), font=(theme.POLICE, 13, "bold"), bg=theme.BLANC, fg=theme.FONCE,
                 anchor="e").grid(row=rang * 2, column=0, sticky="ew", pady=(6, 2))
        widget.grid(row=rang * 2 + 1, column=0, sticky="ew")

    def _champ(self, cadre, variable, justify="center"):
        return tk.Entry(cadre, textvariable=variable, font=POLICE_CHAMP, justify=justify, relief="flat",
                        bg=theme.FOND, highlightthickness=1, highlightbackground=theme.BORDURE, highlightcolor=theme.BLEU)

    def _liste(self, cadre):
        return ttk.Combobox(cadre, state="readonly", justify="right", font=(theme.POLICE, 14))

    def _bas(self, cadre, rang, texte_bouton, commande):
        """Gros total + bouton vert + message « تم ✓ » en bas du formulaire."""
        total = tk.Label(cadre, font=(theme.POLICE, 18, "bold"), bg=theme.BLANC, fg=theme.FONCE, anchor="e")
        total.grid(row=rang, column=0, sticky="ew", pady=(10, 4))
        bouton(cadre, texte_bouton, theme.VERT, commande, taille=15, pady=2).grid(row=rang + 1, column=0, sticky="ew")
        return total

    # ------------------------------------------------------------------ construction
    def _creer_formulaires(self):
        zone = carte(self, width=560)
        zone.grid(row=0, column=1, sticky="ns", padx=(0, 16), pady=16)
        zone.grid_propagate(False)
        zone.columnconfigure(0, weight=1)

        onglets = tk.Frame(zone, bg=theme.BLANC)
        onglets.grid(row=0, column=0, sticky="ew", padx=18, pady=(12, 2))
        self.boutons_onglets = {}
        for i, (cle, texte) in enumerate(ONGLETS):
            b = tk.Button(onglets, text=get_text(texte), font=(theme.POLICE, 12, "bold"), relief="flat", bd=0,
                          cursor="hand2", pady=6, command=lambda c=cle: self.montrer(c))
            b.grid(row=0, column=len(ONGLETS) - 1 - i, sticky="ew", padx=2)
            self.boutons_onglets[cle] = b
            onglets.columnconfigure(i, weight=1, uniform="o")

        self.zone_formulaires = tk.Frame(zone, bg=theme.BLANC)
        self.zone_formulaires.grid(row=1, column=0, sticky="nsew", padx=24, pady=(6, 10))
        self.zone_formulaires.columnconfigure(0, weight=1)
        self.lbl_message = tk.Label(zone, font=(theme.POLICE, 14, "bold"), bg=theme.BLANC, fg=theme.TURQUOISE)
        self.lbl_message.grid(row=2, column=0, pady=(0, 4))

        self.formulaires = {}
        self._creer_achat()
        self._creer_fournisseur()
        self._creer_salaire()
        self._creer_autre()

    def _creer_achat(self):
        f = self._formulaire("achat")
        self.purchase_product_combo = self._liste(f)
        self.purchase_product_combo.bind("<<ComboboxSelected>>", self.on_purchase_product_select)
        self._ligne(f, 0, get_text("select_product"), self.purchase_product_combo)

        deux = tk.Frame(f, bg=theme.BLANC)
        deux.columnconfigure(0, weight=1, uniform="d")
        deux.columnconfigure(1, weight=1, uniform="d")
        self.purchase_qte_var, self.purchase_prix_var = tk.StringVar(), tk.StringVar()
        for col, (texte, var) in enumerate(((get_text("purchase_price"), self.purchase_prix_var),
                                            (get_text("quantity"), self.purchase_qte_var))):
            bloc = tk.Frame(deux, bg=theme.BLANC)
            bloc.grid(row=0, column=col, sticky="ew", padx=(0 if col else 10, 0))
            bloc.columnconfigure(0, weight=1)
            tk.Label(bloc, text=texte.rstrip(":"), font=(theme.POLICE, 13, "bold"), bg=theme.BLANC, fg=theme.FONCE,
                     anchor="e").grid(row=0, column=0, sticky="ew", pady=(6, 2))
            self._champ(bloc, var).grid(row=1, column=0, sticky="ew", ipady=5)
        deux.grid(row=2, column=0, sticky="ew")

        self.purchase_mode_var = tk.StringVar(value="comptant")
        bas = tk.Frame(f, bg=theme.BLANC)
        bas.columnconfigure(0, weight=1, uniform="b")
        bas.columnconfigure(1, weight=1, uniform="b")
        bas.grid(row=4, column=0, sticky="ew")
        # à droite : طريقة الدفع (deux boutons l'un sous l'autre)
        bloc_mode = tk.Frame(bas, bg=theme.BLANC)
        bloc_mode.grid(row=0, column=1, sticky="new")
        bloc_mode.columnconfigure(0, weight=1)
        tk.Label(bloc_mode, text=get_text("payment_mode_purchase").strip().rstrip(":"), font=(theme.POLICE, 13, "bold"),
                 bg=theme.BLANC, fg=theme.FONCE, anchor="e").grid(row=0, column=0, sticky="ew", pady=(6, 2))
        self.boutons_modes = {}
        for rang, (valeur, cle) in enumerate((("comptant", "pay_cash"), ("credit", "pay_credit")), 1):
            b = tk.Button(bloc_mode, text=get_text(cle), font=(theme.POLICE, 12, "bold"), relief="flat", bd=0, cursor="hand2",
                          pady=0, command=lambda v=valeur: self._choisir_mode(v))
            b.grid(row=rang, column=0, sticky="ew", pady=(0, 3))
            self.boutons_modes[valeur] = b
        # à gauche : المورد
        bloc_f = tk.Frame(bas, bg=theme.BLANC)
        bloc_f.grid(row=0, column=0, sticky="new", padx=(0, 10))
        bloc_f.columnconfigure(0, weight=1)
        tk.Label(bloc_f, text=get_text("select_supplier").strip().rstrip(":").lstrip(":"), font=(theme.POLICE, 13, "bold"),
                 bg=theme.BLANC, fg=theme.FONCE, anchor="e").grid(row=0, column=0, sticky="ew", pady=(6, 2))
        self.purchase_supplier_combo = ttk.Combobox(bloc_f, state="readonly", justify="right", font=(theme.POLICE, 13))
        self.purchase_supplier_combo.grid(row=1, column=0, sticky="ew")
        self.purchase_supplier_combo.bind("<<ComboboxSelected>>", lambda e: self._maj_infos_achat())
        self.purchase_dette_label = tk.Label(f, font=(theme.POLICE, 12), bg=theme.BLANC, fg=theme.TEXTE_DISCRET, anchor="e")
        self.purchase_dette_label.grid(row=8, column=0, sticky="ew")

        self.purchase_total_label = self._bas(f, 9, get_text("confirm_purchase_button"), self.record_product_purchase)
        self.purchase_qte_var.trace_add("write", lambda *a: self._maj_infos_achat())
        self.purchase_prix_var.trace_add("write", lambda *a: self._maj_infos_achat())
        self._choisir_mode("comptant")

    def _creer_fournisseur(self):
        f = self._formulaire("fournisseur")
        self.supplier_combo = self._liste(f)
        self._ligne(f, 0, get_text("select_supplier"), self.supplier_combo)
        self.supplier_amount_var = tk.StringVar()
        self.supplier_amount_entry = self._champ(f, self.supplier_amount_var)
        self._ligne(f, 1, get_text("amount_to_pay"), self.supplier_amount_entry)
        self.supplier_amount_entry.grid_configure(ipady=5)
        self.supplier_total = self._bas(f, 4, get_text("confirm_expense_button"), self.record_supplier_payment)
        self.supplier_amount_var.trace_add("write", lambda *a: self._maj_total(self.supplier_total, self.supplier_amount_var))

    def _creer_salaire(self):
        f = self._formulaire("salaire")
        self.employee_combo = self._liste(f)
        self.employee_combo.bind("<<ComboboxSelected>>", self.on_employee_select)
        self._ligne(f, 0, get_text("select_employee"), self.employee_combo)
        self.salary_var = tk.StringVar()
        self.salary_entry = self._champ(f, self.salary_var)
        self._ligne(f, 1, get_text("salary_amount"), self.salary_entry)
        self.salary_entry.grid_configure(ipady=5)
        self.salary_total = self._bas(f, 4, get_text("confirm_expense_button"), self.record_salary)
        self.salary_var.trace_add("write", lambda *a: self._maj_total(self.salary_total, self.salary_var))

    def _creer_autre(self):
        f = self._formulaire("autre")
        self.other_desc_var, self.other_amount_var = tk.StringVar(), tk.StringVar()
        self.other_desc_entry = self._champ(f, self.other_desc_var, justify="right")
        self._ligne(f, 0, get_text("description_label"), self.other_desc_entry)
        self.other_desc_entry.grid_configure(ipady=5)
        self.other_amount_entry = self._champ(f, self.other_amount_var)
        self._ligne(f, 1, get_text("amount_label"), self.other_amount_entry)
        self.other_amount_entry.grid_configure(ipady=5)
        self.other_total = self._bas(f, 4, get_text("confirm_expense_button"), self.record_other_expense)
        self.other_amount_var.trace_add("write", lambda *a: self._maj_total(self.other_total, self.other_amount_var))

    def _creer_liste_du_jour(self):
        zone = carte(self)
        zone.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        zone.columnconfigure(0, weight=1)
        zone.rowconfigure(1, weight=1)
        titre(zone, get_text("today_expenses_title"), taille=20).grid(row=0, column=0, sticky="e", padx=18, pady=(12, 6))
        cadre, self.jour_tree = tableau(zone, [
            ("montant", get_text("col_amount"), 130),
            ("desc", get_text("col_description"), 300),
            ("type", get_text("col_operation"), 130),
            ("heure", get_text("time_col"), 70),
        ])
        cadre.grid(row=1, column=0, sticky="nsew", padx=18)
        self.lbl_total_jour = tk.Label(zone, font=(theme.POLICE, 16, "bold"), bg=theme.BLANC, fg=theme.ROUGE, anchor="e")
        self.lbl_total_jour.grid(row=2, column=0, sticky="ew", padx=18, pady=12)

    # ------------------------------------------------------------------ affichage
    def montrer(self, cle):
        for c, b in self.boutons_onglets.items():
            actif = c == cle
            b.config(bg=theme.BLEU if actif else theme.FOND, fg=theme.BLANC if actif else theme.FONCE,
                     activebackground=theme.BLEU if actif else theme.BORDURE)
        for c, f in self.formulaires.items():
            if c == cle:
                f.grid(row=0, column=0, sticky="nsew")
            else:
                f.grid_remove()
        self.lbl_message.config(text="")

    def _choisir_mode(self, mode):
        self.purchase_mode_var.set(mode)
        for v, b in self.boutons_modes.items():
            actif = v == mode
            b.config(bg=theme.TURQUOISE if actif else theme.FOND, fg=theme.BLANC if actif else theme.FONCE,
                     activebackground=theme.TURQUOISE if actif else theme.BORDURE)
        self._maj_infos_achat()

    def _maj_total(self, label, variable):
        montant = lire_nombre(variable.get())
        label.config(text=f"{get_text('purchase_total_label')} {format_currency(montant or 0)}")

    def _confirmation(self, message):
        """Message vert sous le formulaire (pas de fenêtre à fermer), puis mise à jour de la liste du jour."""
        self.lbl_message.config(text="✓ " + message)
        self.after(3000, lambda: self.lbl_message.config(text=""))
        self._charger_liste_du_jour()

    def _charger_liste_du_jour(self):
        vider(self.jour_tree)
        # Le vendeur voit ses propres sorties ; l'admin voit toutes celles du jour
        user = None if self._est_admin() else self.main_controller.user_id
        total = 0
        for heure, type_op, desc, montant in self.expense_service.get_today_expenses(user):
            total += montant
            self.jour_tree.insert("", "end", tags=("rouge",),
                                  values=(format_currency(montant), desc, libelle_operation(type_op), heure))
        self.lbl_total_jour.config(text=get_text("today_expenses_total").format(total=format_currency(abs(total))))

    def charger_donnees(self):
        """Recharge les listes à chaque ouverture de la page (nouveaux produits, fournisseurs, employés)."""
        self._charger_listes_achat()
        self._maj_infos_achat()
        self.resale_suppliers = self.expense_service.get_resale_suppliers()
        self.supplier_combo['values'] = [s[1] for s in self.resale_suppliers]
        self.employees = self.expense_service.get_employees()
        self.employee_combo['values'] = [e[1] for e in self.employees]
        self._charger_liste_du_jour()

    # ------------------------------------------------------------------ achat de produits
    def _charger_listes_achat(self):
        self.purchase_products = self.expense_service.get_purchasable_products()
        self.purchase_product_combo['values'] = [p[1] for p in self.purchase_products]
        # Les dettes des fournisseurs ne sont visibles que par l'admin
        self.purchase_suppliers = self.expense_service.get_suppliers(inclure_solde=self._est_admin())
        self.purchase_supplier_combo['values'] = [get_text("no_supplier_option")] + [s[1] for s in self.purchase_suppliers]
        if not self.purchase_supplier_combo.get():
            self.purchase_supplier_combo.set(get_text("no_supplier_option"))

    def _est_admin(self):
        return self.main_controller.role == 'admin'

    def _fournisseur_choisi(self):
        """Renvoie (id, nom, solde) du fournisseur choisi, ou None."""
        nom = self.purchase_supplier_combo.get()
        return next((s for s in self.purchase_suppliers if s[1] == nom), None)

    def on_purchase_product_select(self, event=None):
        produit = next((p for p in self.purchase_products if p[1] == self.purchase_product_combo.get()), None)
        if produit:
            self.purchase_prix_var.set(nombre_simple(produit[2] or 0))  # dernier prix d'achat proposé
            self.purchase_qte_var.set("1")

    def _maj_infos_achat(self):
        """Total (quantité x prix) et dette actuelle du fournisseur choisi (admin seulement)."""
        if not hasattr(self, "purchase_total_label"):
            return
        qte = lire_nombre(self.purchase_qte_var.get(), decimales=3)
        prix = lire_nombre(self.purchase_prix_var.get())
        total = round(qte * prix, 2) if qte is not None and prix is not None else 0
        self.purchase_total_label.config(text=f"{get_text('purchase_total_label')} {format_currency(total)}")
        fournisseur = self._fournisseur_choisi()
        if fournisseur and fournisseur[2] is not None:
            dette = max(-fournisseur[2], 0)
            self.purchase_dette_label.config(text=f"{get_text('current_supplier_debt')} {format_currency(dette)}")
            self.purchase_dette_label.grid()
        else:
            self.purchase_dette_label.config(text="")
            self.purchase_dette_label.grid_remove()

    def record_product_purchase(self):
        produit = next((p for p in self.purchase_products if p[1] == self.purchase_product_combo.get()), None)
        qte = lire_nombre(self.purchase_qte_var.get(), decimales=3)   # ex: 2.5 kg de farine
        prix = lire_nombre(self.purchase_prix_var.get())
        if not produit:
            messagebox.showwarning(get_text("warning"), get_text("fill_all_fields_warning"), parent=self); return
        if not qte or qte <= 0:
            messagebox.showwarning(get_text("warning"), get_text("invalid_quantity_warning"), parent=self); return
        if prix is None:
            messagebox.showwarning(get_text("warning"), get_text("invalid_amount_warning"), parent=self); return

        fournisseur = self._fournisseur_choisi()
        paye_comptant = self.purchase_mode_var.get() == "comptant"
        if not paye_comptant and not fournisseur:
            messagebox.showwarning(get_text("warning"), get_text("purchase_need_supplier"), parent=self); return

        success, message = self.expense_service.record_product_purchase(
            produit[0], qte, prix, fournisseur[0] if fournisseur else None,
            self.main_controller.user_id, paye_comptant=paye_comptant
        )
        if success:
            self.purchase_product_combo.set("")
            self.purchase_qte_var.set(""); self.purchase_prix_var.set("")
            self._charger_listes_achat()   # stock et dettes à jour
            self._maj_infos_achat()
            self._confirmation(message)
        else:
            messagebox.showerror(get_text("error"), message, parent=self)

    # ------------------------------------------------------------------ paiement fournisseur
    def record_supplier_payment(self):
        nom = self.supplier_combo.get()
        montant = lire_nombre(self.supplier_amount_var.get())
        if not nom:
            messagebox.showwarning(get_text("warning"), get_text("fill_all_fields_warning"), parent=self); return
        if not montant:
            messagebox.showwarning(get_text("warning"), get_text("invalid_amount_warning"), parent=self); return
        supplier_id = next((s[0] for s in self.resale_suppliers if s[1] == nom), None)
        success, message = self.partner_service.record_payment(supplier_id, montant, self.main_controller.user_id)
        if success:
            self.supplier_combo.set("")
            self.supplier_amount_var.set("")
            self._confirmation(message)
        else:
            messagebox.showerror(get_text("error"), message, parent=self)

    # ------------------------------------------------------------------ salaires
    def on_employee_select(self, event=None):
        emp = next((e for e in self.employees if e[1] == self.employee_combo.get()), None)
        if emp:
            # Suggestion du salaire de base, mais le champ reste modifiable
            self.salary_var.set(nombre_simple(emp[2]) if emp[2] else "")

    def record_salary(self):
        nom = self.employee_combo.get()
        montant = lire_nombre(self.salary_var.get())
        if not nom:
            messagebox.showwarning(get_text("warning"), get_text("fill_all_fields_warning"), parent=self); return
        if not montant:
            messagebox.showwarning(get_text("warning"), get_text("invalid_amount_warning"), parent=self); return
        employee_id = next((e[0] for e in self.employees if e[1] == nom), None)
        success, message = self.expense_service.record_salary_payment(employee_id, montant, self.main_controller.user_id)
        if success:
            self.employee_combo.set("")
            self.salary_var.set("")
            self._confirmation(message)
        else:
            messagebox.showerror(get_text("error"), message, parent=self)

    # ------------------------------------------------------------------ autre dépense
    def record_other_expense(self):
        description = self.other_desc_var.get().strip()
        montant = lire_nombre(self.other_amount_var.get())
        if not description:
            messagebox.showwarning(get_text("warning"), get_text("fill_all_fields_warning"), parent=self); return
        if not montant:
            messagebox.showwarning(get_text("warning"), get_text("invalid_amount_warning"), parent=self); return
        success, message = self.expense_service.record_manual_expense(description, montant, self.main_controller.user_id)
        if success:
            self.other_desc_var.set("")
            self.other_amount_var.set("")
            self._confirmation(message)
        else:
            messagebox.showerror(get_text("error"), message, parent=self)
