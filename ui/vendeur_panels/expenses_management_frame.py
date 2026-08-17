# Fichier: ui/vendeur_panels/expenses_management_frame.py

import customtkinter as ctk
from tkinter import messagebox
from translations import get_text
from services.expense_service import ExpenseService
from services.partner_service import PartnerService
from ..theme import BG_PAGE, BG_CARD, WHITE, ACCENT, ACCENT_DARK, TEXT_PRIMARY, TEXT_SECONDARY, BORDER, SUCCESS, SELECTION_BG, font

ENTRY_WIDTH = 340
ENTRY_HEIGHT = 48
FIELD_FONT_SIZE = 17


class ExpensesManagementFrame(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=BG_PAGE, corner_radius=0)
        self.controller = controller
        self.main_controller = controller.main_controller
        self.expense_service = ExpenseService()
        self.partner_service = PartnerService()

        # Centre la carte au milieu de la page, comme l'écran de connexion.
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        card = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=16, border_width=1, border_color=BORDER)
        card.grid(row=0, column=0)

        ctk.CTkLabel(card, text=get_text("expenses_management_title"), font=font(26, "bold"), text_color=TEXT_PRIMARY).pack(pady=(25, 20), padx=40)

        # --- Barre d'onglets, même style que les catégories de l'écran de vente ---
        tab_bar = ctk.CTkFrame(card, fg_color="transparent")
        tab_bar.pack(pady=(0, 15), padx=30)

        self.tab_definitions = [
            ("purchase", get_text("tab_buy_product")),
            ("supplier", get_text("tab_pay_supplier")),
            ("salary", get_text("tab_pay_salary")),
            ("other", get_text("tab_other_expense")),
        ]
        tab_font = font(16, "bold")
        self.tab_buttons = {}
        for key, label in self.tab_definitions:
            largeur_btn = max(120, tab_font.measure(label) + 40)
            btn = ctk.CTkButton(
                tab_bar, text=label, font=tab_font, height=44, width=largeur_btn,
                corner_radius=8, command=lambda k=key: self.show_tab(k),
                fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER,
                border_width=1, border_color=BORDER,
            )
            btn.pack(side="right", padx=4)
            self.tab_buttons[key] = btn

        # --- Zone de contenu : un panneau par onglet, superposés ---
        content_area = ctk.CTkFrame(card, fg_color="transparent")
        content_area.pack(padx=30, pady=(0, 30))
        content_area.columnconfigure(0, weight=1)
        content_area.rowconfigure(0, weight=1)

        tab_purchase = ctk.CTkFrame(content_area, fg_color="transparent")
        tab_supplier = ctk.CTkFrame(content_area, fg_color="transparent")
        tab_salary = ctk.CTkFrame(content_area, fg_color="transparent")
        tab_other = ctk.CTkFrame(content_area, fg_color="transparent")
        self.tab_frames = {"purchase": tab_purchase, "supplier": tab_supplier, "salary": tab_salary, "other": tab_other}
        for frame in self.tab_frames.values():
            frame.grid(row=0, column=0, sticky="nsew")

        # --- Création du contenu pour chaque onglet ---
        self.create_purchase_tab(tab_purchase)
        self.create_supplier_payment_tab(tab_supplier)
        self.create_salary_tab(tab_salary)
        self.create_other_expense_tab(tab_other)

        self.show_tab("purchase")

    def show_tab(self, key):
        """Affiche l'onglet demandé et met en évidence son bouton (comme les catégories de l'écran de vente)."""
        self.tab_frames[key].tkraise()
        for k, btn in self.tab_buttons.items():
            if k == key:
                btn.configure(fg_color=ACCENT_DARK, text_color=WHITE, hover_color=ACCENT, border_width=0)
            else:
                btn.configure(fg_color=WHITE, text_color=TEXT_SECONDARY, hover_color=BORDER, border_width=1)

    def _field_label(self, parent, text):
        ctk.CTkLabel(parent, text=text, font=font(FIELD_FONT_SIZE), text_color=TEXT_PRIMARY, anchor="e").pack(pady=(10, 4), fill="x")

    # --- Onglet 1: Achat de Produits ---
    def create_purchase_tab(self, tab):
        ctk.CTkLabel(tab, text=get_text("product_purchase_title"), font=font(19, "bold"), text_color=TEXT_PRIMARY).pack(pady=(5, 15))

        # --- Données ---
        self.consumable_products = self.expense_service.get_consumable_products()
        product_names = [p[1] for p in self.consumable_products]

        # --- Widgets ---
        self._field_label(tab, get_text("select_product"))
        self.purchase_product_combo = ctk.CTkComboBox(
            tab, values=product_names, state="readonly", justify="right", width=ENTRY_WIDTH, height=ENTRY_HEIGHT,
            font=font(FIELD_FONT_SIZE), dropdown_font=font(FIELD_FONT_SIZE),
            fg_color=WHITE, border_color=BORDER, button_color=ACCENT, button_hover_color=ACCENT_DARK, text_color=TEXT_PRIMARY,
            dropdown_fg_color=WHITE, dropdown_hover_color=SELECTION_BG, dropdown_text_color=TEXT_PRIMARY,
        )
        self.purchase_product_combo.set('')
        self.purchase_product_combo.pack()

        self._field_label(tab, get_text("purchase_price"))
        self.purchase_price_entry = ctk.CTkEntry(tab, justify="center", width=ENTRY_WIDTH, height=ENTRY_HEIGHT, font=font(FIELD_FONT_SIZE), fg_color=WHITE, border_color=BORDER, text_color=TEXT_PRIMARY)
        self.purchase_price_entry.pack()

        self._field_label(tab, get_text("quantity"))
        self.purchase_quantity_entry = ctk.CTkEntry(tab, justify="center", width=ENTRY_WIDTH, height=ENTRY_HEIGHT, font=font(FIELD_FONT_SIZE), fg_color=WHITE, border_color=BORDER, text_color=TEXT_PRIMARY)
        self.purchase_quantity_entry.pack()

        self.purchase_product_combo.configure(command=self.on_consumable_product_select)

        ctk.CTkButton(
            tab, text=get_text("confirm_purchase_button"), font=font(19, "bold"), corner_radius=8, height=50, width=ENTRY_WIDTH,
            fg_color=SUCCESS, hover_color=ACCENT_DARK, text_color=WHITE, command=self.record_product_purchase,
        ).pack(pady=(24, 5), ipady=6)

    def on_consumable_product_select(self, event=None):
        selected_name = self.purchase_product_combo.get()
        for prod in self.consumable_products:
            if prod[1] == selected_name:
                self.purchase_price_entry.delete(0, ctk.END)
                # Suggestion du dernier prix d'achat
                self.purchase_price_entry.insert(0, str(prod[2] or ''))
                self.purchase_quantity_entry.delete(0, ctk.END)
                self.purchase_quantity_entry.insert(0, "1")
                break

    def record_product_purchase(self):
        selected_name = self.purchase_product_combo.get()
        price_str = self.purchase_price_entry.get()
        quantity_str = self.purchase_quantity_entry.get()
        user_id = self.main_controller.user_id

        if not selected_name or not price_str or not quantity_str:
            messagebox.showwarning(get_text("warning"), get_text("fill_all_fields_warning"), parent=self)
            return

        try:
            price = float(price_str)
            quantity = float(quantity_str)
            if price <= 0 or quantity <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(get_text("error"), get_text("invalid_amount_warning"), parent=self)
            return

        product_id = next((p[0] for p in self.consumable_products if p[1] == selected_name), None)
        if not product_id:
            return

        success, message = self.expense_service.record_product_purchase(product_id, quantity, price, None, user_id)
        if success:
            messagebox.showinfo(get_text("success"), message, parent=self)
            self.purchase_product_combo.set('')
            self.purchase_price_entry.delete(0, ctk.END)
            self.purchase_quantity_entry.delete(0, ctk.END)
            self.consumable_products = self.expense_service.get_consumable_products()
        else:
            messagebox.showerror(get_text("error"), message, parent=self)

    # --- Onglet 2: Paiement Fournisseur ---
    def create_supplier_payment_tab(self, tab):
        ctk.CTkLabel(tab, text=get_text("supplier_payment_title"), font=font(19, "bold"), text_color=TEXT_PRIMARY).pack(pady=(5, 15))

        self.resale_suppliers = self.expense_service.get_resale_suppliers()
        supplier_names = [s[1] for s in self.resale_suppliers]

        self._field_label(tab, get_text("select_supplier"))
        self.supplier_combo = ctk.CTkComboBox(
            tab, values=supplier_names, state="readonly", justify="right", width=ENTRY_WIDTH, height=ENTRY_HEIGHT,
            font=font(FIELD_FONT_SIZE), dropdown_font=font(FIELD_FONT_SIZE),
            fg_color=WHITE, border_color=BORDER, button_color=ACCENT, button_hover_color=ACCENT_DARK, text_color=TEXT_PRIMARY,
            dropdown_fg_color=WHITE, dropdown_hover_color=SELECTION_BG, dropdown_text_color=TEXT_PRIMARY,
        )
        self.supplier_combo.set('')
        self.supplier_combo.pack()

        self._field_label(tab, get_text("amount_to_pay"))
        self.supplier_amount_entry = ctk.CTkEntry(tab, justify="center", width=ENTRY_WIDTH, height=ENTRY_HEIGHT, font=font(FIELD_FONT_SIZE), fg_color=WHITE, border_color=BORDER, text_color=TEXT_PRIMARY)
        self.supplier_amount_entry.pack()

        ctk.CTkButton(
            tab, text=get_text("confirm_expense_button"), font=font(19, "bold"), corner_radius=8, height=50, width=ENTRY_WIDTH,
            fg_color=SUCCESS, hover_color=ACCENT_DARK, text_color=WHITE, command=self.record_supplier_payment,
        ).pack(pady=(24, 5), ipady=6)

    def record_supplier_payment(self):
        selected_name = self.supplier_combo.get()
        amount_str = self.supplier_amount_entry.get()
        user_id = self.main_controller.user_id

        if not selected_name or not amount_str:
            messagebox.showwarning(get_text("warning"), get_text("fill_all_fields_warning"), parent=self)
            return

        supplier_id = next((s[0] for s in self.resale_suppliers if s[1] == selected_name), None)

        success, message = self.partner_service.record_payment(supplier_id, amount_str, user_id)
        if success:
            messagebox.showinfo(get_text("success"), message, parent=self)
            self.supplier_combo.set('')
            self.supplier_amount_entry.delete(0, ctk.END)
        else:
            messagebox.showerror(get_text("error"), message, parent=self)

    # --- Onglet 3: Paiement Salaires ---
    def create_salary_tab(self, tab):
        ctk.CTkLabel(tab, text=get_text("salary_payment_title"), font=font(19, "bold"), text_color=TEXT_PRIMARY).pack(pady=(5, 15))

        self.employees = self.expense_service.get_employees()
        employee_names = [e[1] for e in self.employees]

        self._field_label(tab, get_text("select_employee"))
        self.employee_combo = ctk.CTkComboBox(
            tab, values=employee_names, state="readonly", justify="right", width=ENTRY_WIDTH, height=ENTRY_HEIGHT,
            font=font(FIELD_FONT_SIZE), dropdown_font=font(FIELD_FONT_SIZE),
            fg_color=WHITE, border_color=BORDER, button_color=ACCENT, button_hover_color=ACCENT_DARK, text_color=TEXT_PRIMARY,
            dropdown_fg_color=WHITE, dropdown_hover_color=SELECTION_BG, dropdown_text_color=TEXT_PRIMARY,
        )
        self.employee_combo.set('')
        self.employee_combo.pack()

        self._field_label(tab, get_text("salary_amount"))
        self.salary_entry = ctk.CTkEntry(tab, justify="center", width=ENTRY_WIDTH, height=ENTRY_HEIGHT, font=font(FIELD_FONT_SIZE), fg_color=WHITE, border_color=BORDER, text_color=TEXT_PRIMARY)
        self.salary_entry.pack()

        self.employee_combo.configure(command=self.on_employee_select)

        ctk.CTkButton(
            tab, text=get_text("confirm_expense_button"), font=font(19, "bold"), corner_radius=8, height=50, width=ENTRY_WIDTH,
            fg_color=SUCCESS, hover_color=ACCENT_DARK, text_color=WHITE, command=self.record_salary,
        ).pack(pady=(24, 5), ipady=6)

    def on_employee_select(self, event=None):
        selected_name = self.employee_combo.get()
        for emp in self.employees:
            if emp[1] == selected_name:
                self.salary_entry.delete(0, ctk.END)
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

        success, message = self.expense_service.record_salary_payment(employee_id, amount_str, user_id)
        if success:
            messagebox.showinfo(get_text("success"), message, parent=self)
            self.employee_combo.set('')
            self.salary_entry.delete(0, ctk.END)
        else:
            messagebox.showerror(get_text("error"), message, parent=self)

    # --- Onglet 4: Autre Dépense ---
    def create_other_expense_tab(self, tab):
        ctk.CTkLabel(tab, text=get_text("manual_expense_title"), font=font(19, "bold"), text_color=TEXT_PRIMARY).pack(pady=(5, 15))

        self._field_label(tab, get_text("description_label"))
        self.other_desc_entry = ctk.CTkEntry(tab, justify="right", width=ENTRY_WIDTH, height=ENTRY_HEIGHT, font=font(FIELD_FONT_SIZE), fg_color=WHITE, border_color=BORDER, text_color=TEXT_PRIMARY)
        self.other_desc_entry.pack()

        self._field_label(tab, get_text("amount_label"))
        self.other_amount_entry = ctk.CTkEntry(tab, justify="center", width=ENTRY_WIDTH, height=ENTRY_HEIGHT, font=font(FIELD_FONT_SIZE), fg_color=WHITE, border_color=BORDER, text_color=TEXT_PRIMARY)
        self.other_amount_entry.pack()

        ctk.CTkButton(
            tab, text=get_text("confirm_expense_button"), font=font(19, "bold"), corner_radius=8, height=50, width=ENTRY_WIDTH,
            fg_color=SUCCESS, hover_color=ACCENT_DARK, text_color=WHITE, command=self.record_other_expense,
        ).pack(pady=(24, 5), ipady=6)

    def record_other_expense(self):
        description = self.other_desc_entry.get()
        amount = self.other_amount_entry.get()
        user_id = self.main_controller.user_id

        if not description or not amount:
            messagebox.showwarning(get_text("warning"), get_text("fill_all_fields_warning"), parent=self)
            return

        success, message = self.expense_service.record_manual_expense(description, amount, user_id)
        if success:
            messagebox.showinfo(get_text("success"), message, parent=self)
            self.other_desc_entry.delete(0, ctk.END)
            self.other_amount_entry.delete(0, ctk.END)
        else:
            messagebox.showerror(get_text("error"), message, parent=self)

    def charger_donnees(self):
        """Recharge les données dynamiques si nécessaire (appelée par le parent)."""
        # On pourrait recharger les listes ici si elles peuvent changer pendant que l'app est ouverte
        pass
