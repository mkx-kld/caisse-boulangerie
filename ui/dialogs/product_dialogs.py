# Fichier: ui/dialogs/product_dialogs.py
# Rôle: Fenêtres liées aux produits (gestion des catégories).

import tkinter as tk
from tkinter import ttk
from database.db_manager import execute_query
from ..components.base_toplevel import DynamicToplevel
from ..components.input_popups import KeyboardPopup, demander
import theme
from translations import get_text
from ui.components.messages import avertir, confirmer, erreur


class GestionCategoriesWindow(DynamicToplevel):
    """Fenêtre pour gérer les catégories de produits."""
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title(get_text("categories_title"))
        self.geometry("500x600")
        self.configure(bg=theme.FOND)
        self.transient(parent)
        self.grab_set()

        tk.Label(self, text=get_text("categories_title"), font=("Cairo", 22, "bold"), bg=theme.FOND, fg=theme.FONCE).pack(pady=20)
        
        list_frame = tk.Frame(self, bg=theme.BLANC, relief="solid", bd=1)
        list_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        self.listbox = tk.Listbox(list_frame, font=("Cairo", 16), justify="right", height=10, bg=theme.BLANC, fg=theme.BARRE, relief="flat", selectbackground=theme.BLEU, selectforeground="white")
        self.listbox.pack(side="right", fill="both", expand=True, padx=(0,10))
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="left", fill="y")
        
        form_frame = tk.Frame(self, bg=theme.FOND)
        form_frame.pack(pady=10, padx=20, fill="x")
        
        tk.Label(form_frame, text=get_text("category_name_label"), font=("Cairo", 16), bg=theme.FOND, fg=theme.FONCE).pack(anchor="e")
        
        # --- MODIFICATION: Ajout du clavier virtuel ---
        entry_frame = tk.Frame(form_frame, bg=theme.FOND)
        entry_frame.pack(fill="x", pady=5)
        entry_frame.columnconfigure(0, weight=1)

        self.entry_var = tk.StringVar()
        self.entry_categorie = tk.Entry(entry_frame, textvariable=self.entry_var, font=("Cairo", 16), justify="right", relief="solid", bd=1)
        self.entry_categorie.grid(row=0, column=0, sticky="ew")
        
        tk.Button(entry_frame, text="✏️", font=("Cairo", 14), command=self.open_keyboard).grid(row=0, column=1, padx=(5,0))
        # --- FIN DE LA MODIFICATION ---
        
        button_container = tk.Frame(form_frame, bg=theme.FOND)
        button_container.pack(pady=10)
        
        btn_config = {'font': ("Cairo", 12, "bold"), 'fg': 'white', 'relief': 'raised', 'bd': 2, 'pady': 5, 'padx': 10}
        
        tk.Button(button_container, text=get_text("add_button"), bg=theme.VERT, **btn_config, command=self.ajouter).pack(side="right", padx=5)
        tk.Button(button_container, text=get_text("rename_button"), bg=theme.BLEU, **btn_config, command=self.renommer).pack(side="right", padx=5)
        tk.Button(button_container, text=get_text("delete_button"), bg=theme.ROUGE, **btn_config, command=self.supprimer).pack(side="right", padx=5)
        
        self.listbox.bind("<<ListboxSelect>>", self.on_select)
        self.charger_categories()
        self.center_window()
        self.protocol("WM_DELETE_WINDOW", self.fermer)

    def open_keyboard(self):
        """Ouvre le clavier virtuel pour l'entrée de catégorie."""
        demander(self, KeyboardPopup, self.entry_var)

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
        if not nouveau_nom: avertir(self, get_text("category_name_empty")); return
        if execute_query("SELECT id FROM categories WHERE nom = ?", (nouveau_nom,), fetch='one'): erreur(self, get_text("category_exists")); return
        execute_query("INSERT INTO categories (nom) VALUES (?)", (nouveau_nom,))
        self.charger_categories()
        self.entry_var.set("")

    def renommer(self):
        selection = self.listbox.curselection()
        if not selection: avertir(self, get_text("select_category_to_edit")); return
        ancien_nom = self.listbox.get(selection[0])
        nouveau_nom = self.entry_var.get().strip()
        if not nouveau_nom: avertir(self, get_text("category_name_empty")); return
        if nouveau_nom != ancien_nom and execute_query("SELECT id FROM categories WHERE nom = ?", (nouveau_nom,), fetch='one'): erreur(self, get_text("category_name_used")); return
        execute_query("UPDATE categories SET nom = ? WHERE nom = ?", (nouveau_nom, ancien_nom))
        self.charger_categories()
        self.entry_var.set("")

    def supprimer(self):
        selection = self.listbox.curselection()
        if not selection: avertir(self, get_text("select_category_to_delete")); return
        nom_a_supprimer = self.listbox.get(selection[0])
        if confirmer(self, get_text("category_delete_confirm").format(name=nom_a_supprimer), get_text("confirm_delete_title")):
            execute_query("DELETE FROM categories WHERE nom = ?", (nom_a_supprimer,))
            self.charger_categories()
            self.entry_var.set("")

    def fermer(self):
        self.parent.charger_donnees_initiales()
        self.destroy()


# --- FENÊTRE D'ACHAT/VENTE À CRÉDIT ---
# Cette classe est maintenant corrigée pour bien enregistrer les achats
