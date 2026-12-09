# Fichier: ui/vendeur_panels/expenses_management_frame.py

import tkinter as tk
from tkinter import ttk, messagebox
from translations import get_text
from services.expense_service import ExpenseService
from services.partner_service import PartnerService
from utils import format_currency, lire_nombre, nombre_simple
import theme

class ExpensesManagementFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=theme.FOND)
        self.controller = controller
        self.main_controller = controller.main_controller
        self.expense_service = ExpenseService()
        self.partner_service = PartnerService()

        # Titre de la Page
        title = tk.Label(self, text=get_text("expenses_management_title"), font=("Cairo", 24, "bold"), bg=theme.FOND)
        title.pack(pady=20)

        # Création des onglets
        notebook = ttk.Notebook(self)
        notebook.pack(pady=10, padx=20, expand=True, fill="both")

        # --- Création des cadres pour chaque onglet ---
        # Chaque fonction de création est maintenant indépendante
        self.create_purchase_tab(notebook)
        self.create_supplier_payment_tab(notebook)
        self.create_salary_tab(notebook)
        self.create_other_expense_tab(notebook)
    
    # --- Onglet 1: Achat de Produits ---
    def create_purchase_tab(self, notebook):
        tab = tk.Frame(notebook, bg="white")
        notebook.add(tab, text=get_text("tab_buy_product"))

        tk.Label(tab, text=get_text("product_purchase_title"), font=("Cairo", 18, "bold"), bg="white", fg=theme.FONCE).pack(pady=(15, 10))

        form = tk.Frame(tab, bg="white"); form.pack(pady=5)
        police = ("Cairo", 14)
        self.purchase_products = []
        self.purchase_suppliers = []

        def ligne(row, texte):
            tk.Label(form, text=texte, font=police, bg="white").grid(row=row, column=1, sticky="e", padx=10, pady=6)

        # Produit
        ligne(0, get_text("select_product"))
        self.purchase_product_combo = ttk.Combobox(form, state="readonly", justify="right", font=("Cairo", 13), width=25)
        self.purchase_product_combo.grid(row=0, column=0, pady=6, sticky="ew")
        self.purchase_product_combo.bind("<<ComboboxSelected>>", self.on_purchase_product_select)

        # Quantité et prix
        ligne(1, get_text("quantity"))
        self.purchase_qte_var = tk.StringVar()
        tk.Entry(form, textvariable=self.purchase_qte_var, justify="center", font=("Cairo", 14), width=12, relief="solid", bd=1).grid(row=1, column=0, pady=6, sticky="w")
        ligne(2, get_text("purchase_price"))
        self.purchase_prix_var = tk.StringVar()
        tk.Entry(form, textvariable=self.purchase_prix_var, justify="center", font=("Cairo", 14), width=12, relief="solid", bd=1).grid(row=2, column=0, pady=6, sticky="w")

        # Mode de paiement
        ligne(3, get_text("payment_mode_purchase"))
        self.purchase_mode_var = tk.StringVar(value="comptant")
        modes = tk.Frame(form, bg="white"); modes.grid(row=3, column=0, sticky="w")
        for valeur, cle in (("comptant", "pay_cash"), ("credit", "pay_credit")):
            tk.Radiobutton(modes, text=get_text(cle), variable=self.purchase_mode_var, value=valeur, font=police, bg="white",
                           command=self._maj_infos_achat).pack(side="right", padx=5)

        # Fournisseur (facultatif si payé comptant)
        ligne(4, get_text("select_supplier"))
        self.purchase_supplier_combo = ttk.Combobox(form, state="readonly", justify="right", font=("Cairo", 13), width=25)
        self.purchase_supplier_combo.grid(row=4, column=0, pady=6, sticky="ew")
        self.purchase_supplier_combo.bind("<<ComboboxSelected>>", lambda e: self._maj_infos_achat())
        self.purchase_dette_label = tk.Label(form, text="", font=("Cairo", 12), bg="white", fg=theme.TEXTE_DISCRET)
        self.purchase_dette_label.grid(row=5, column=0, columnspan=2, sticky="e")

        # Total calculé en direct
        self.purchase_total_label = tk.Label(tab, text="", font=("Cairo", 20, "bold"), bg="white", fg=theme.FONCE)
        self.purchase_total_label.pack(pady=10)
        self.purchase_qte_var.trace_add("write", lambda *a: self._maj_infos_achat())
        self.purchase_prix_var.trace_add("write", lambda *a: self._maj_infos_achat())

        tk.Button(tab, text=get_text("confirm_purchase_button"), font=("Cairo", 16, "bold"), bg=theme.VERT, fg="white", relief="flat",
                  command=self.record_product_purchase).pack(pady=10, ipadx=30, ipady=6)

        self._charger_listes_achat()
        self._maj_infos_achat()

    def _charger_listes_achat(self):
        """(Re)charge les produits et fournisseurs (appelé à chaque ouverture de la page)."""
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
            self.purchase_prix_var.set(f"{nombre_simple((produit[2] or 0))}")  # dernier prix d'achat proposé
            self.purchase_qte_var.set("1")

    def _maj_infos_achat(self):
        """Affiche le total (quantité x prix) et la dette actuelle du fournisseur choisi."""
        qte = lire_nombre(self.purchase_qte_var.get(), decimales=3)
        prix = lire_nombre(self.purchase_prix_var.get())
        total = round(qte * prix, 2) if qte is not None and prix is not None else 0
        self.purchase_total_label.config(text=f"{get_text('purchase_total_label')} {format_currency(total)}")

        fournisseur = self._fournisseur_choisi()
        if fournisseur and fournisseur[2] is not None:
            dette = max(-fournisseur[2], 0)
            self.purchase_dette_label.config(text=f"{get_text('current_supplier_debt')} {format_currency(dette)}")
        else:
            self.purchase_dette_label.config(text="")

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
            messagebox.showinfo(get_text("success"), message, parent=self)
            self.purchase_product_combo.set("")
            self.purchase_qte_var.set(""); self.purchase_prix_var.set("")
            self._charger_listes_achat()   # stock et dettes à jour
            self._maj_infos_achat()
        else:
            messagebox.showerror(get_text("error"), message, parent=self)

    # --- Onglet 2: Paiement Fournisseur ---
    def create_supplier_payment_tab(self, notebook):
        tab = ttk.Frame(notebook)
        notebook.add(tab, text=get_text("tab_pay_supplier"))
        
        tk.Label(tab, text=get_text("supplier_payment_title"), font=("Cairo", 16)).pack(pady=10)
        
        self.resale_suppliers = self.expense_service.get_resale_suppliers()
        supplier_names = [s[1] for s in self.resale_suppliers]
        
        tk.Label(tab, text=get_text("select_supplier")).pack(pady=5)
        self.supplier_combo = ttk.Combobox(tab, values=supplier_names, state="readonly", justify="right")
        self.supplier_combo.pack(pady=5)
        
        tk.Label(tab, text=get_text("amount_to_pay")).pack(pady=5)
        self.supplier_amount_entry = tk.Entry(tab, justify="center")
        self.supplier_amount_entry.pack(pady=5)
        
        tk.Button(tab, text=get_text("confirm_expense_button"), command=self.record_supplier_payment).pack(pady=20)

    def record_supplier_payment(self):
        selected_name = self.supplier_combo.get()
        amount_str = self.supplier_amount_entry.get()
        user_id = self.main_controller.user_id

        if not selected_name or not amount_str:
            messagebox.showwarning(get_text("warning"), get_text("fill_all_fields_warning"), parent=self)
            return

        supplier_id = next((s[0] for s in self.resale_suppliers if s[1] == selected_name), None)
        montant = lire_nombre(amount_str)
        if not montant:
            messagebox.showwarning(get_text("warning"), get_text("invalid_amount_warning"), parent=self)
            return

        success, message = self.partner_service.record_payment(supplier_id, montant, user_id)
        if success:
            messagebox.showinfo(get_text("success"), message, parent=self)
            self.supplier_combo.set('')
            self.supplier_amount_entry.delete(0, tk.END)
        else:
            messagebox.showerror(get_text("error"), message, parent=self)

    # --- Onglet 3: Paiement Salaires ---
    def create_salary_tab(self, notebook):
        tab = ttk.Frame(notebook)
        notebook.add(tab, text=get_text("tab_pay_salary"))
        
        tk.Label(tab, text=get_text("salary_payment_title"), font=("Cairo", 16)).pack(pady=10)
        
        self.employees = self.expense_service.get_employees()
        employee_names = [e[1] for e in self.employees]
        
        tk.Label(tab, text=get_text("select_employee")).pack(pady=5)
        self.employee_combo = ttk.Combobox(tab, values=employee_names, state="readonly", justify="right")
        self.employee_combo.pack(pady=5)
        
        tk.Label(tab, text=get_text("salary_amount")).pack(pady=5)
        self.salary_entry = tk.Entry(tab, justify="center")
        self.salary_entry.pack(pady=5)

        self.employee_combo.bind("<<ComboboxSelected>>", self.on_employee_select)
        
        tk.Button(tab, text=get_text("confirm_expense_button"), command=self.record_salary).pack(pady=20)

    def on_employee_select(self, event=None):
        selected_name = self.employee_combo.get()
        for emp in self.employees:
            if emp[1] == selected_name:
                self.salary_entry.delete(0, tk.END)
                # Suggestion du salaire de base, mais le champ reste modifiable
                self.salary_entry.insert(0, str(emp[2] or '')) 
                break

    def record_salary(self):
        selected_name = self.employee_combo.get()
        amount_str = self.salary_entry.get()
        user_id = self.main_controller.user_id
        
        if not selected_name or not amount_str:
            messagebox.showwarning(get_text("warning"), get_text("fill_all_fields_warning"), parent=self)
            return
            
        employee_id = next((e[0] for e in self.employees if e[1] == selected_name), None)
        montant = lire_nombre(amount_str)
        if not montant:
            messagebox.showwarning(get_text("warning"), get_text("invalid_amount_warning"), parent=self)
            return

        success, message = self.expense_service.record_salary_payment(employee_id, montant, user_id)
        if success:
            messagebox.showinfo(get_text("success"), message, parent=self)
            self.employee_combo.set('')
            self.salary_entry.delete(0, tk.END)
        else:
            messagebox.showerror(get_text("error"), message, parent=self)

    # --- Onglet 4: Autre Dépense ---
    def create_other_expense_tab(self, notebook):
        tab = ttk.Frame(notebook)
        notebook.add(tab, text=get_text("tab_other_expense"))
        
        tk.Label(tab, text=get_text("manual_expense_title"), font=("Cairo", 16)).pack(pady=10)

        tk.Label(tab, text=get_text("description_label")).pack(pady=5)
        self.other_desc_entry = tk.Entry(tab, justify="right", width=40)
        self.other_desc_entry.pack(pady=5)
        
        tk.Label(tab, text=get_text("amount_label")).pack(pady=5)
        self.other_amount_entry = tk.Entry(tab, justify="center")
        self.other_amount_entry.pack(pady=5)
        
        tk.Button(tab, text=get_text("confirm_expense_button"), command=self.record_other_expense).pack(pady=20)

    def record_other_expense(self):
        description = self.other_desc_entry.get()
        amount = self.other_amount_entry.get()
        user_id = self.main_controller.user_id

        if not description or not amount:
            messagebox.showwarning(get_text("warning"), get_text("fill_all_fields_warning"), parent=self)
            return

        montant = lire_nombre(amount)
        if not montant:
            messagebox.showwarning(get_text("warning"), get_text("invalid_amount_warning"), parent=self)
            return

        success, message = self.expense_service.record_manual_expense(description, montant, user_id)
        if success:
            messagebox.showinfo(get_text("success"), message, parent=self)
            self.other_desc_entry.delete(0, tk.END)
            self.other_amount_entry.delete(0, tk.END)
        else:
            messagebox.showerror(get_text("error"), message, parent=self)

    def charger_donnees(self):
        """Recharge les listes à chaque ouverture de la page (nouveaux produits, fournisseurs, employés)."""
        self._charger_listes_achat()
        self._maj_infos_achat()
        self.resale_suppliers = self.expense_service.get_resale_suppliers()
        self.supplier_combo['values'] = [s[1] for s in self.resale_suppliers]
        self.employees = self.expense_service.get_employees()
        self.employee_combo['values'] = [e[1] for e in self.employees]