# Fichier: ui/login_frame.py
# Version finale, entièrement traduite via get_text

import tkinter as tk
from PIL import Image, ImageTk
import os

from translations import get_text
from services.auth_service import connecter, secondes_de_blocage
from .dialogs.user_dialogs import ChangerMotDePasseWindow
import theme
from ui.components.messages import avertir, erreur
from ui.components.langue import bouton_langue

class LoginFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=theme.FOND)
        self.controller = controller

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        
        # Choix de la langue, en haut de l'écran de connexion
        bouton_langue(self).place(relx=0.02, rely=0.03)

        login_card = tk.Frame(self, bg=theme.BLANC, bd=1, relief="solid", highlightbackground="#d0d0d0", highlightthickness=1)
        login_card.grid(row=0, column=0)

        content = tk.Frame(login_card, bg=theme.BLANC, padx=50, pady=40)
        content.pack()

        # --- Titre et Logo ---
        title_frame = tk.Frame(content, bg=theme.BLANC)
        title_frame.pack(pady=(0, 40))
        
        try:
            logo_path = os.path.join("assets", "logo_boulangerie.png")
            if os.path.exists(logo_path):
                self.logo_image = ImageTk.PhotoImage(Image.open(logo_path).resize((80, 80)))
                tk.Label(title_frame, image=self.logo_image, bg=theme.BLANC).pack(side="right", padx=(0, 15))
            else:
                tk.Label(title_frame, text="🥐", font=("Arial", 40), bg=theme.BLANC).pack(side="right", padx=(0, 15))
        except Exception:
            tk.Label(title_frame, text="🥐", font=("Arial", 40), bg=theme.BLANC).pack(side="right", padx=(0, 15))

        tk.Label(title_frame, text=get_text("login_title"), font=("Cairo", 32, "bold"), bg=theme.BLANC, fg=theme.FONCE).pack(side="right")

        # --- Champs de saisie ---
        entry_font = ("Cairo", 16)
        label_font = ("Cairo", 14)
        
        tk.Label(content, text=get_text("username_label"), font=label_font, bg=theme.BLANC, fg=theme.FONCE).pack(anchor="e", pady=(10, 0))
        self.entry_user = tk.Entry(content, font=entry_font, justify="right", width=25, relief="solid", bd=1, bg=theme.FOND)
        self.entry_user.pack(ipady=8)

        tk.Label(content, text=get_text("password_label"), font=label_font, bg=theme.BLANC, fg=theme.FONCE).pack(anchor="e", pady=(10, 0))
        self.entry_pass = tk.Entry(content, show="●", font=entry_font, justify="right", width=25, relief="solid", bd=1, bg=theme.FOND)
        self.entry_pass.pack(ipady=8)
        
        self.entry_user.bind("<Return>", lambda event: self.entry_pass.focus_set())
        self.entry_pass.bind("<Return>", self.verifier_connexion)

        # --- Bouton de connexion ---
        self.login_button = tk.Button(content, text=get_text("login_button"), font=("Cairo", 18, "bold"), 
                                       bg=theme.VERT, fg="white", 
                                       activebackground="#2ecc71", activeforeground="white",
                                       width=20, relief="flat", command=self.verifier_connexion)
        self.login_button.pack(pady=(40, 20), ipady=8)

    def verifier_connexion(self, event=None):
        utilisateur = self.entry_user.get()
        motdepasse = self.entry_pass.get()

        if not utilisateur or not motdepasse:
            avertir(self, get_text("fill_all_fields_warning"), get_text("empty_field_title"))
            return

        attente = secondes_de_blocage(utilisateur)
        if attente:
            self.entry_pass.delete(0, tk.END)
            erreur(self, get_text("login_blocked").format(seconds=attente), get_text("login_error_title"))
            return

        compte = connecter(utilisateur, motdepasse)  # mot de passe vérifié contre l'empreinte chiffrée
        if not compte:
            self.entry_pass.delete(0, tk.END)
            erreur(self, get_text("invalid_credentials_error"), get_text("login_error_title"))
            return

        # Mot de passe provisoire ou par défaut : il faut le changer avant d'entrer
        if compte['doit_changer']:
            if not ChangerMotDePasseWindow(self, compte['id'], ancien=motdepasse).show():
                self.entry_pass.delete(0, tk.END)
                return

        self.controller.user_id = compte['id']
        self.controller.role = compte['role']
        self.controller.nom_utilisateur = compte['username']

        self.entry_user.delete(0, tk.END)
        self.entry_pass.delete(0, tk.END)

        if compte['role'] == "admin":
            self.controller.show_frame("AdminFrame", check_notifications=True)
        else:
            self.controller.show_frame("VendeurFrame", check_notifications=True)