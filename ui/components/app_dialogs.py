# Fichier: ui/components/app_dialogs.py
# Version 2.0 - Ajout de la fenêtre de transformation de stock

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import os
from PIL import Image, ImageTk, ImageOps

from translations import get_text

# Imports depuis nos nouveaux modules
from .base_toplevel import DynamicToplevel
from .input_popups import CalculatorPopup, KeyboardPopup, CalendarPopup
from database.db_manager import execute_query, get_prix_pour_partenaire, transaction
from services.partner_service import PartnerService

from utils import format_currency


# --- NOUVELLE FENÊTRE: Transformation de Stock ---
class TransformationStockWindow(DynamicToplevel):
    """
    Fenêtre pour transformer une quantité d'un produit de stock en un autre.
    Ex: Transformer 20 "Baguette Nature" en 20 "Pain au Sésame".
    """
    def __init__(self, parent):
        super().__init__(parent, title="تحويل المخزون")
        self.parent = parent
        # Récupérer le contrôleur principal pour l'ID utilisateur
        self.main_controller = self.parent.main_controller

        # Charger uniquement les produits marqués comme "produit de stock"
        stock_prods = execute_query("SELECT id, nom FROM produits WHERE gere_en_stock = 1 ORDER BY nom", fetch='all') or []
        self.stock_products_map = {name: prod_id for prod_id, name in stock_prods}
        product_names = list(self.stock_products_map.keys())

        # --- Interface ---
        tk.Label(self, text="تحويل منتج إلى آخر", font=("Cairo", 22, "bold"), bg="#eaf0f6").pack(pady=20, padx=40)

        form_frame = tk.Frame(self, bg="#eaf0f6", padx=20, pady=10)
        form_frame.pack(fill="x")
        form_frame.columnconfigure(1, weight=1)

        # Produit Source
        tk.Label(form_frame, text="من المنتج (المصدر):", font=("Cairo", 16), bg="#eaf0f6").grid(row=0, column=2, padx=10, pady=10, sticky="e")
        self.source_var = tk.StringVar()
        source_combo = ttk.Combobox(form_frame, textvariable=self.source_var, values=product_names, state="readonly", font=("Cairo", 14), justify="right")
        source_combo.grid(row=0, column=1, sticky="ew")

        # Quantité
        tk.Label(form_frame, text="الكمية المراد تحويلها:", font=("Cairo", 16), bg="#eaf0f6").grid(row=1, column=2, padx=10, pady=10, sticky="e")
        qte_frame = tk.Frame(form_frame, bg="#eaf0f6")
        qte_frame.grid(row=1, column=1, sticky="ew")
        qte_frame.columnconfigure(0, weight=1)
        self.qte_var = tk.StringVar()
        qte_entry = tk.Entry(qte_frame, textvariable=self.qte_var, font=("Cairo", 14), justify="center", relief="solid", bd=1)
        qte_entry.grid(row=0, column=0, sticky="ew")
        tk.Button(qte_frame, text="✏️", font=("Cairo", 12), command=lambda: self.open_popup(CalculatorPopup, self.qte_var)).grid(row=0, column=1, padx=(5,0))

        # Produit Destination
        tk.Label(form_frame, text="إلى المنتج (الوجهة):", font=("Cairo", 16), bg="#eaf0f6").grid(row=2, column=2, padx=10, pady=10, sticky="e")
        self.dest_var = tk.StringVar()
        dest_combo = ttk.Combobox(form_frame, textvariable=self.dest_var, values=product_names, state="readonly", font=("Cairo", 14), justify="right")
        dest_combo.grid(row=2, column=1, sticky="ew")

        # Bouton de validation
        tk.Button(self, text="✔️ تأكيد التحويل", font=("Cairo", 16, "bold"), bg="#27ae60", fg="white", relief="flat", height=2, command=self.valider).pack(pady=20, padx=20, fill="x")

        self.center_window()

    def open_popup(self, popup_class, target_var):
        new_value = popup_class(self, initial_value=target_var.get()).show()
        if new_value is not None and new_value.isdigit():
            target_var.set(new_value)

    def valider(self):
        source_name = self.source_var.get()
        dest_name = self.dest_var.get()
        qte_str = self.qte_var.get()

        # --- Validation des entrées ---
        if not all([source_name, dest_name, qte_str]):
            messagebox.showwarning("حقول فارغة", "الرجاء ملء جميع الحقول.", parent=self)
            return

        if source_name == dest_name:
            messagebox.showerror("خطأ", "لا يمكن تحويل المنتج إلى نفسه.", parent=self)
            return

        try:
            quantite = int(qte_str)
            if quantite <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("خطأ", "الرجاء إدخال كمية صحيحة (رقم أكبر من صفر).", parent=self)
            return

        source_id = self.stock_products_map.get(source_name)
        dest_id = self.stock_products_map.get(dest_name)

        # --- Vérification du stock disponible ---
        current_stock_res = execute_query("SELECT stock FROM produits WHERE id = ?", (source_id,), fetch='one')
        if not current_stock_res or current_stock_res[0] < quantite:
            messagebox.showerror("مخزون غير كاف", f"المخزون الحالي لـ '{source_name}' غير كافٍ للتحويل.", parent=self)
            return

        # --- Exécution des requêtes ---
        if messagebox.askyesno("تأكيد التحويل", f"هل أنت متأكد من تحويل {quantite} من '{source_name}' إلى '{dest_name}'؟", parent=self):
            user_id = self.main_controller.user_id
            date_trans = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            try:
                with transaction() as cur:
                    # 1. Soustraire du stock source
                    cur.execute("UPDATE produits SET stock = stock - ? WHERE id = ?", (quantite, source_id))
                    # 2. Ajouter au stock destination
                    cur.execute("UPDATE produits SET stock = stock + ? WHERE id = ?", (quantite, dest_id))
                    # 3. Enregistrer la transformation pour la traçabilité
                    cur.execute(
                        "INSERT INTO stock_transformations (source_produit_id, destination_produit_id, quantite, date_transformation, user_id) VALUES (?, ?, ?, ?, ?)",
                        (source_id, dest_id, quantite, date_trans, user_id)
                    )
            except Exception as e:
                print(f"Erreur lors de la transformation de stock: {e}")
                messagebox.showerror("خطأ", "حدث خطأ أثناء التحويل. لم يتم تعديل أي مخزون.", parent=self)
                return

            messagebox.showinfo("نجاح", "تم التحويل بنجاح.", parent=self)
            self.parent.charger_donnees_page() # Rafraîchir le panneau parent
            self.destroy()


class EmployeDetailsWindow(DynamicToplevel):
    """Fenêtre affichant les détails et l'historique de paiement d'un employé."""
    def __init__(self, parent, employe_id):
        super().__init__(parent, title="تفاصيل الموظف")
        self.parent = parent
        self.employe_id = employe_id
        self.creer_widgets()
        self.charger_donnees()
        self.center_window()

    def creer_widgets(self):
        main_frame = tk.Frame(self, bg="#eaf0f6"); main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        main_frame.columnconfigure(0, weight=1); main_frame.rowconfigure(1, weight=1)
        info_frame = tk.LabelFrame(main_frame, text=" معلومات شخصية ", font=("Cairo", 16, "bold"), bg="white", fg="#34495e", bd=2, relief="groove")
        info_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        self.photo_label = tk.Label(info_frame, text="لا توجد صورة", font=("Cairo", 12), bg="#ecf0f1", width=15, height=8)
        self.photo_label.grid(row=0, column=2, rowspan=4, padx=20, pady=10)
        self.nom_label = tk.Label(info_frame, text="الاسم: ", font=("Cairo", 14), bg="white", anchor="e"); self.nom_label.grid(row=0, column=1, sticky="e", padx=10)
        self.poste_label = tk.Label(info_frame, text="المنصب: ", font=("Cairo", 14), bg="white", anchor="e"); self.poste_label.grid(row=1, column=1, sticky="e", padx=10)
        self.salaire_label = tk.Label(info_frame, text="الراتب: ", font=("Cairo", 14), bg="white", anchor="e"); self.salaire_label.grid(row=2, column=1, sticky="e", padx=10)
        self.certificat_label = tk.Label(info_frame, text="صلاحية الشهادة: ", font=("Cairo", 14), bg="white", anchor="e"); self.certificat_label.grid(row=3, column=1, sticky="e", padx=10)
        hist_frame = tk.LabelFrame(main_frame, text=" سجل المدفوعات ", font=("Cairo", 16, "bold"), bg="white", fg="#34495e", bd=2, relief="groove")
        hist_frame.grid(row=1, column=0, sticky="nsew"); hist_frame.rowconfigure(0, weight=1); hist_frame.columnconfigure(0, weight=1)
        tree = ttk.Treeview(hist_frame, columns=("commentaire", "date", "montant"), show="headings", style="Employes.Treeview")
        tree.heading("montant", text="المبلغ"); tree.column("montant", anchor="center", width=150)
        tree.heading("date", text="التاريخ"); tree.column("date", anchor="center", width=200)
        tree.heading("commentaire", text="ملاحظة"); tree.column("commentaire", anchor="e")
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        nom_employe_res = execute_query("SELECT nom FROM employes WHERE id=?", (self.employe_id,), fetch='one')
        if not nom_employe_res: return
        nom_employe = nom_employe_res[0]

        paiements = execute_query("SELECT montant, date, description FROM transactions WHERE type_transaction='Salaire' AND description LIKE ? ORDER BY date DESC", (f"%{nom_employe}%",), fetch='all') or []
        for montant, date, commentaire in paiements:
            date_formattee = datetime.fromisoformat(date).strftime('%Y-%m-%d %H:%M')
            commentaire_propre = commentaire.replace(f"دفع راتب: {nom_employe}", "").strip("- ")
            tree.insert("", tk.END, values=(commentaire_propre, date_formattee, f"{abs(int(montant))} د.ج"))

    def charger_donnees(self):
        employe_data = execute_query("SELECT nom, poste, salaire, photo_path, date_certificat FROM employes WHERE id=?", (self.employe_id,), fetch='one')
        if not employe_data: self.destroy(); return

        nom, poste, salaire, photo_path, date_cert = employe_data
        self.nom_label.config(text=f"الاسم: {nom}")
        self.poste_label.config(text=f"المنصب: {poste}")
        self.salaire_label.config(text=f"الراتب: {int(salaire or 0)} د.ج")
        self.certificat_label.config(text=f"صلاحية الشهادة: {date_cert or 'غير محدد'}")

        if photo_path and os.path.exists(photo_path):
            try:
                img = Image.open(photo_path); img = ImageOps.exif_transpose(img); img.thumbnail((150, 150))
                photo = ImageTk.PhotoImage(img)
                self.photo_label.config(image=photo, text=""); self.photo_label.image = photo
            except Exception: pass

class GestionCategoriesWindow(DynamicToplevel):
    """Fenêtre pour gérer les catégories de produits."""
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("إدارة الأصناف")
        self.geometry("500x600")
        self.configure(bg="#eaf0f6")
        self.transient(parent)
        self.grab_set()

        tk.Label(self, text="إدارة الأصناف", font=("Cairo", 22, "bold"), bg="#eaf0f6", fg="#2c3e50").pack(pady=20)

        list_frame = tk.Frame(self, bg="#ffffff", relief="solid", bd=1)
        list_frame.pack(pady=10, padx=20, fill="both", expand=True)

        self.listbox = tk.Listbox(list_frame, font=("Cairo", 16), justify="right", height=10, bg="#ffffff", fg="#34495e", relief="flat", selectbackground="#3498db", selectforeground="white")
        self.listbox.pack(side="right", fill="both", expand=True, padx=(0,10))

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="left", fill="y")

        form_frame = tk.Frame(self, bg="#eaf0f6")
        form_frame.pack(pady=10, padx=20, fill="x")

        tk.Label(form_frame, text="اسم الصنف:", font=("Cairo", 16), bg="#eaf0f6", fg="#2c3e50").pack(anchor="e")

        # --- MODIFICATION: Ajout du clavier virtuel ---
        entry_frame = tk.Frame(form_frame, bg="#eaf0f6")
        entry_frame.pack(fill="x", pady=5)
        entry_frame.columnconfigure(0, weight=1)

        self.entry_var = tk.StringVar()
        self.entry_categorie = tk.Entry(entry_frame, textvariable=self.entry_var, font=("Cairo", 16), justify="right", relief="solid", bd=1)
        self.entry_categorie.grid(row=0, column=0, sticky="ew")

        tk.Button(entry_frame, text="✏️", font=("Cairo", 14), command=self.open_keyboard).grid(row=0, column=1, padx=(5,0))
        # --- FIN DE LA MODIFICATION ---

        button_container = tk.Frame(form_frame, bg="#eaf0f6")
        button_container.pack(pady=10)

        btn_config = {'font': ("Cairo", 12, "bold"), 'fg': 'white', 'relief': 'raised', 'bd': 2, 'pady': 5, 'padx': 10}

        tk.Button(button_container, text="➕ إضافة", bg="#27ae60", **btn_config, command=self.ajouter).pack(side="right", padx=5)
        tk.Button(button_container, text="📝 تعديل", bg="#3498db", **btn_config, command=self.renommer).pack(side="right", padx=5)
        tk.Button(button_container, text="🗑️ حذف", bg="#c0392b", **btn_config, command=self.supprimer).pack(side="right", padx=5)

        self.listbox.bind("<<ListboxSelect>>", self.on_select)
        self.charger_categories()
        self.center_window()
        self.protocol("WM_DELETE_WINDOW", self.fermer)

    def open_keyboard(self):
        """Ouvre le clavier virtuel pour l'entrée de catégorie."""
        new_value = KeyboardPopup(self, initial_value=self.entry_var.get()).show()
        if new_value is not None:
            self.entry_var.set(new_value)

    def charger_categories(self):
        self.listbox.delete(0, tk.END)
        categories = execute_query("SELECT nom FROM categories ORDER BY nom ASC", fetch='all')
        if categories:
            for cat in categories: self.listbox.insert(tk.END, cat[0])

    def on_select(self, event=None):
        selection = self.listbox.curselection()
        if selection:
            nom_selectionne = self.listbox.get(selection[0])
            self.entry_var.set(nom_selectionne)

    def ajouter(self):
        nouveau_nom = self.entry_var.get().strip()
        if not nouveau_nom: messagebox.showwarning("تنبيه", "اسم الصنف لا يمكن أن يكون فارغًا.", parent=self); return
        if execute_query("SELECT id FROM categories WHERE nom = ?", (nouveau_nom,), fetch='one'): messagebox.showerror("خطأ", "هذا الصنف موجود بالفعل.", parent=self); return
        execute_query("INSERT INTO categories (nom) VALUES (?)", (nouveau_nom,))
        self.charger_categories()
        self.entry_var.set("")

    def renommer(self):
        selection = self.listbox.curselection()
        if not selection: messagebox.showwarning("تنبيه", "الرجاء اختيار صنف لتعديله.", parent=self); return
        ancien_nom = self.listbox.get(selection[0])
        nouveau_nom = self.entry_var.get().strip()
        if not nouveau_nom: messagebox.showwarning("تنبيه", "اسم الصنف لا يمكن أن يكون فارغًا.", parent=self); return
        if nouveau_nom != ancien_nom and execute_query("SELECT id FROM categories WHERE nom = ?", (nouveau_nom,), fetch='one'): messagebox.showerror("خطأ", "هذا الاسم مستخدم بالفعل لصنف آخر.", parent=self); return
        execute_query("UPDATE categories SET nom = ? WHERE nom = ?", (nouveau_nom, ancien_nom))
        self.charger_categories()
        self.entry_var.set("")

    def supprimer(self):
        selection = self.listbox.curselection()
        if not selection: messagebox.showwarning("تنبيه", "الرجاء اختيار صنف لحذفه.", parent=self); return
        nom_a_supprimer = self.listbox.get(selection[0])
        if messagebox.askyesno("تأكيد الحذف", f"هل أنت متأكد من حذف الصنف '{nom_a_supprimer}'؟\nسيؤدي هذا إلى إزالة الصنف من جميع المنتجات المرتبطة به.", parent=self):
            execute_query("DELETE FROM categories WHERE nom = ?", (nom_a_supprimer,))
            self.charger_categories()
            self.entry_var.set("")

    def fermer(self):
        self.parent.charger_donnees_initiales()
        self.destroy()


# --- FENÊTRE D'ACHAT/VENTE À CRÉDIT ---
# Cette classe est maintenant corrigée pour bien enregistrer les achats
class VenteCreditWindow(DynamicToplevel):
    def __init__(self, parent, partenaire, on_success=None):
        title = get_text("credit_sale_for").format(nom=partenaire['nom']) if partenaire['type'] == 'client_pro' else f"تسجيل شراء من {partenaire['nom']}"
        super().__init__(parent, title=title)

        self.parent = parent
        self.partenaire = partenaire
        self.panier = []
        self.on_success_callback = on_success

        main_frame = tk.Frame(self, bg="#eaf0f6", padx=15, pady=15)
        main_frame.pack(fill="both", expand=True)
        main_frame.columnconfigure(0, weight=1); main_frame.rowconfigure(2, weight=1)

        form_frame_text = get_text("add_product_to_delivery") if partenaire['type'] == 'client_pro' else "إضافة منتج للشراء"
        form_frame = tk.LabelFrame(main_frame, text=f" {form_frame_text} ", font=("Cairo", 14, "bold"), bg="white", padx=10, pady=10)
        form_frame.grid(row=0, column=0, sticky="ew", pady=(0,10))

        if partenaire['type'] == 'client_pro':
            produits_query = "SELECT id, nom, prix FROM produits WHERE type='vente' ORDER BY nom"
        else: # fournisseur
            produits_query = "SELECT id, nom, prix_achat FROM produits WHERE type='consommation' OR origine='achete' ORDER BY nom"

        produits_disponibles = execute_query(produits_query, fetch='all') or []
        produit_names = [p[1] for p in produits_disponibles]
        self.produits_map = {p[1]: {'id': p[0], 'prix': p[2] or 0} for p in produits_disponibles}

        tk.Label(form_frame, text=get_text("product_label"), font=("Cairo", 12), bg="white").pack(side="right", padx=5)
        self.combo_produits = ttk.Combobox(form_frame, values=produit_names, state="readonly", justify="right", font=("Cairo", 12))
        self.combo_produits.pack(side="right", padx=5)
        self.combo_produits.bind("<<ComboboxSelected>>", self.on_produit_select)

        tk.Label(form_frame, text=get_text("quantity_label"), font=("Cairo", 12), bg="white").pack(side="right", padx=5)
        self.qte_entry = tk.Entry(form_frame, font=("Cairo", 12), width=8, justify="center")
        self.qte_entry.pack(side="right", padx=5)

        prix_label_text = get_text("special_price_label") if partenaire['type'] == 'client_pro' else "السعر:"
        tk.Label(form_frame, text=prix_label_text, font=("Cairo", 12), bg="white").pack(side="right", padx=5)
        self.prix_entry = tk.Entry(form_frame, font=("Cairo", 12, "bold"), width=10, justify="center", relief="solid", bd=1)
        self.prix_entry.pack(side="right", padx=5)

        tk.Button(form_frame, text="➕", font=("Cairo", 12, "bold"), bg="#3498db", fg="white", command=self.ajouter_au_panier).pack(side="right", padx=10)

        panier_frame_text = get_text("delivery_list") if partenaire['type'] == 'client_pro' else "قائمة المشتريات"
        panier_frame = tk.LabelFrame(main_frame, text=f" {panier_frame_text} ", font=("Cairo", 14, "bold"), bg="white", padx=10, pady=10)
        panier_frame.grid(row=2, column=0, sticky="nsew", pady=10)
        panier_frame.rowconfigure(0, weight=1); panier_frame.columnconfigure(0, weight=1)

        self.panier_tree = ttk.Treeview(panier_frame, columns=("total", "prix", "qte", "nom"), show="headings")
        self.panier_tree.heading("nom", text="المنتج", anchor="e"); self.panier_tree.column("nom", anchor="e")
        self.panier_tree.heading("qte", text="الكمية", anchor="center"); self.panier_tree.column("qte", anchor="center", width=80)
        self.panier_tree.heading("prix", text="السعر", anchor="center"); self.panier_tree.column("prix", anchor="center", width=100)
        self.panier_tree.heading("total", text="المجموع", anchor="e"); self.panier_tree.column("total", anchor="e", width=120)
        self.panier_tree.grid(row=0, column=0, sticky="nsew")

        confirm_button_text = get_text("confirm_delivery_button") if partenaire['type'] == 'client_pro' else "✔️ تأكيد الشراء وتسجيل الدين"
        tk.Button(main_frame, text=confirm_button_text, font=("Cairo", 16, "bold"), bg="#27ae60", fg="white", command=self.valider_operation).grid(row=3, column=0, pady=10, sticky="ew")
        self.center_window()

    def on_produit_select(self, event):
        nom_produit = self.combo_produits.get(); _=event
        if not nom_produit: return
        produit_id = self.produits_map[nom_produit]['id']
        partenaire_id = self.partenaire['id']
        self.prix_entry.delete(0, tk.END)
        if self.partenaire['type'] == 'client_pro':
            prix_applicable = get_prix_pour_partenaire(produit_id, partenaire_id)
            self.prix_entry.insert(0, str(int(prix_applicable or 0)))
        else:
            prix_achat_defaut = self.produits_map[nom_produit].get('prix', 0)
            self.prix_entry.insert(0, str(int(prix_achat_defaut)))

    def ajouter_au_panier(self):
        nom = self.combo_produits.get(); qte_str = self.qte_entry.get(); prix_str = self.prix_entry.get()
        if not all([nom, qte_str, prix_str]): messagebox.showerror(get_text("error"), get_text("fill_all_fields_warning"), parent=self); return
        try:
            qte = int(qte_str); prix = float(prix_str)
            if qte <= 0 or prix < 0: raise ValueError
        except ValueError: messagebox.showerror(get_text("error"), get_text("invalid_amount_warning"), parent=self); return
        produit_id = self.produits_map[nom]['id']
        total_ligne = qte * prix
        self.panier.append({'id': produit_id, 'nom': nom, 'qte': qte, 'prix': prix, 'total': total_ligne})
        self.panier_tree.insert("", "end", values=(f"{total_ligne:.2f}", f"{prix:.2f}", qte, nom))
        self.combo_produits.set(''); self.qte_entry.delete(0, tk.END); self.prix_entry.delete(0, tk.END)

    def valider_operation(self):
        if not self.panier: messagebox.showwarning(get_text("warning"), "القائمة فارغة.", parent=self); return
        montant_total = sum(item['total'] for item in self.panier)
        date_operation = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        if self.partenaire['type'] == 'client_pro':
            confirm_msg = get_text("confirm_delivery_message").format(amount=montant_total)
            if not messagebox.askyesno(get_text("confirm"), confirm_msg, parent=self): return
            # Réutilise la même logique atomique et compatible produits composés
            # que le reste de l'application (une seule source de vérité pour le stock).
            user_id = self.parent.main_controller.user_id
            success, message = PartnerService.add_credit_sale(self.partenaire['id'], self.panier, user_id)
            if not success:
                messagebox.showerror(get_text("error"), message, parent=self)
                return
            messagebox.showinfo(get_text("success"), get_text("delivery_success_message"), parent=self)
        else: # Achat
            confirm_msg = f"هل أنت متأكد من تسجيل شراء بمبلغ {montant_total:.2f} د.ج؟\nسيتم إضافة هذا المبلغ إلى دين المورد."
            if not messagebox.askyesno("تأكيد الشراء", confirm_msg, parent=self): return
            user_id = self.parent.main_controller.user_id
            try:
                with transaction() as cur:
                    for item in self.panier:
                        cur.execute(
                            "INSERT INTO stock_entries (produit_id, quantite_ajoutee, prix_achat_unitaire, cout_total, date_ajout, user_id, partenaire_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (item['id'], item['qte'], item['prix'], item['total'], date_operation, user_id, self.partenaire['id'])
                        )
                        cur.execute("UPDATE produits SET stock = stock + ? WHERE id = ?", (item['qte'], item['id']))
                    cur.execute("UPDATE partenaires SET solde_credit = solde_credit - ? WHERE id = ?", (montant_total, self.partenaire['id']))
            except Exception as e:
                print(f"Erreur lors de l'enregistrement de l'achat fournisseur: {e}")
                messagebox.showerror("خطأ", "حدث خطأ أثناء تسجيل الشراء. لم يتم حفظ أي تعديل.", parent=self)
                return
            messagebox.showinfo("نجاح", "تم تسجيل عملية الشراء بنجاح.", parent=self)

        if self.on_success_callback:
            self.on_success_callback()
        self.destroy()


class NotificationsWindow(DynamicToplevel):
    """Fenêtre affichant les notifications importantes (certificats, etc.)."""
    def __init__(self, parent, notifications):
        super().__init__(parent)
        self.title("🔔 تذكيرات هامة")
        self.configure(bg="#eaf0f6")
        self.transient(parent); self.grab_set(); self.resizable(False, False)

        main_frame = tk.Frame(self, bg="#eaf0f6", padx=20, pady=10); main_frame.pack(fill="both", expand=True)
        tk.Label(main_frame, text="🔔 تذكيرات هامة !", font=("Cairo", 22, "bold"), bg="#eaf0f6", fg="#2c3e50").pack(pady=(10, 20))

        for notif in notifications:
            notif_frame = tk.Frame(main_frame, bg="white", bd=1, relief="solid", highlightbackground="#d0d0d0")
            notif_frame.pack(pady=8, fill="x")
            icon = "⚠️" if notif['type'] == 'expiree' else "🔔"
            icon_color = "#c0392b" if notif['type'] == 'expiree' else "#f39c12"
            tk.Label(notif_frame, text=icon, font=("Arial", 24), bg="white", fg=icon_color).pack(side="right", padx=15, pady=10)
            text_frame = tk.Frame(notif_frame, bg="white"); text_frame.pack(side="right", fill="x", expand=True, pady=10)
            tk.Label(text_frame, text=notif['titre'], font=("Cairo", 16, "bold"), bg="white", fg="#2c3e50", anchor="e").pack(fill="x")
            tk.Label(text_frame, text=f"الموظف: {notif['nom']}", font=("Cairo", 14), bg="white", anchor="e").pack(fill="x")
            tk.Label(text_frame, text=notif['details'], font=("Cairo", 12, "italic"), bg="white", fg="#7f8c8d", anchor="e").pack(fill="x")

        tk.Button(main_frame, text="حسنا، مفهوم", font=("Cairo", 14, "bold"), bg="#3498db", fg="white", relief="flat", command=self.destroy, width=20, pady=8).pack(pady=20)

        self.center_window(notifications)

    def center_window(self, notifications):
        self.update_idletasks()
        width = 600
        height = 150 + (len(notifications) * 100)
        if height > 700: height = 700
        parent_x = self.master.winfo_x(); parent_y = self.master.winfo_y()
        parent_width = self.master.winfo_width(); parent_height = self.master.winfo_height()
        x = parent_x + (parent_width // 2) - (width // 2)
        y = parent_y + (parent_height // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')


class GererTarifsPartenaireWindow(DynamicToplevel):
    """
    Fenêtre pour définir des prix spéciaux pour un partenaire.
    Affiche les produits pertinents selon que le partenaire
    est un client (produits de vente) ou un fournisseur (tous produits achetables).
    """
    def __init__(self, parent, partenaire_id, partenaire_nom, partenaire_type):
        super().__init__(parent, title=get_text("manage_prices_title"))
        self.partenaire_id = partenaire_id
        self.entries = {}

        # ... (le reste de l'interface graphique ne change pas) ...
        main_frame = tk.Frame(self, bg="#eaf0f6", padx=10, pady=10)
        main_frame.pack(expand=True, fill="both")

        title_text = f"{get_text('special_prices_for')} : {partenaire_nom}"
        tk.Label(main_frame, text=title_text, font=("Cairo", 20, "bold"), bg="#eaf0f6", fg="#2c3e50").pack(pady=15)

        canvas_frame = tk.Frame(main_frame)
        canvas_frame.pack(expand=True, fill="both", padx=10)
        canvas = tk.Canvas(canvas_frame, bg="white", highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="white")
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # --- LOGIQUE DYNAMIQUE ---
        if partenaire_type == 'client_pro':
            # Pour un client, on affiche les produits à vendre.
            query = "SELECT id, nom, prix FROM produits WHERE type='vente' ORDER BY nom"
            default_price_col_key = "col_default_price"

        elif partenaire_type == 'fournisseur':
            # Pour un fournisseur, on affiche les matières premières ET les produits de revente.
            query = "SELECT id, nom, prix_achat FROM produits WHERE type='consommation' OR origine='achete' ORDER BY nom"
            default_price_col_key = "col_default_purchase_price"

        else:
            query = ""
            default_price_col_key = "col_default_price"

        produits_a_afficher = execute_query(query, fetch='all') if query else []
        # --- FIN DE LA LOGIQUE DYNAMIQUE ---

        # ... (le reste de la classe pour afficher les produits et sauvegarder ne change pas) ...
        header_frame = tk.Frame(scrollable_frame, bg="#34495e", pady=5)
        header_frame.pack(fill='x')
        header_frame.columnconfigure((0, 1, 2), weight=1)
        tk.Label(header_frame, text=get_text("col_special_price"), font=("Cairo", 12, "bold"), bg="#34495e", fg="white").grid(row=0, column=0)
        tk.Label(header_frame, text=get_text(default_price_col_key), font=("Cairo", 12, "bold"), bg="#34495e", fg="white").grid(row=0, column=1)
        tk.Label(header_frame, text=get_text("col_product_name"), font=("Cairo", 12, "bold"), bg="#34495e", fg="white").grid(row=0, column=2)

        prix_speciaux_existants = execute_query("SELECT produit_id, prix_special FROM partenaire_prix WHERE partenaire_id = ?", (self.partenaire_id,), fetch='all') or []
        prix_map = {prod_id: prix for prod_id, prix in prix_speciaux_existants}

        for prod_id, nom, prix_defaut in produits_a_afficher:
            row_frame = tk.Frame(scrollable_frame, bg="white", highlightbackground="#dfe6e9", highlightthickness=1)
            row_frame.pack(fill="x", pady=2, padx=2)
            row_frame.columnconfigure((0, 1, 2), weight=1)
            prix_special_var = tk.StringVar()
            prix_special_entry = tk.Entry(row_frame, textvariable=prix_special_var, font=("Cairo", 12, "bold"), width=12, justify="center", relief="solid", bd=1, fg="#e67e22")
            prix_special_entry.grid(row=0, column=0, pady=5)
            if prod_id in prix_map: prix_special_var.set(int(prix_map[prod_id]))

            prix_defaut_affiche = prix_defaut or 0
            tk.Label(row_frame, text=f"{int(prix_defaut_affiche)} د.ج", font=("Cairo", 12), bg="white").grid(row=0, column=1)
            tk.Label(row_frame, text=nom, font=("Cairo", 12), bg="white", anchor="e").grid(row=0, column=2, sticky="ew", padx=(0, 10))
            self.entries[prod_id] = prix_special_var

        save_button = tk.Button(main_frame, text=get_text("save_prices_button"), font=("Cairo", 14, "bold"), bg="#27ae60", fg="white", relief="raised", bd=2, command=self.sauvegarder_prix, pady=8)
        save_button.pack(pady=15, padx=10, fill="x")
        self.geometry("700x600")
        self.center_window()

    def sauvegarder_prix(self):
        for produit_id, prix_var in self.entries.items():
            prix_special_str = prix_var.get().strip()
            if not prix_special_str:
                execute_query("DELETE FROM partenaire_prix WHERE partenaire_id = ? AND produit_id = ?", (self.partenaire_id, produit_id))
                continue
            try:
                prix_special = float(prix_special_str)
                execute_query("INSERT OR REPLACE INTO partenaire_prix (partenaire_id, produit_id, prix_special) VALUES (?, ?, ?)", (self.partenaire_id, produit_id, prix_special))
            except ValueError:
                messagebox.showwarning(get_text("warning"), get_text("invalid_price_warning"), parent=self)
        messagebox.showinfo(get_text("success"), get_text("save_prices_success"), parent=self)
        self.destroy()
