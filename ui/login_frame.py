# Fichier: ui/login_frame.py
# Version finale, entièrement traduite via get_text

import customtkinter as ctk
from PIL import Image
import os

from database.db_manager import execute_query
import translations
from translations import get_text
from security import verify_password
from .theme import BG_PAGE, WHITE, ACCENT, ACCENT_DARK, TEXT_PRIMARY, TEXT_SECONDARY, BORDER, SUCCESS, font, apply_appearance
from .components.message_dialogs import show_info, show_warning, show_error, ask_yes_no

class LoginFrame(ctk.CTkFrame):
    def __init__(self, parent, controller):
        apply_appearance()
        super().__init__(parent, fg_color=BG_PAGE, corner_radius=0)
        self.controller = controller

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        # --- Bouton de changement de langue (coin supérieur) ---
        other_lang = "fr" if translations.current_language == "ar" else "ar"
        ctk.CTkButton(
            self, text=get_text("language_switch_button"), font=font(16, "bold"),
            width=60, height=40, corner_radius=8, fg_color=WHITE, text_color=TEXT_SECONDARY,
            hover_color=BORDER, border_width=1, border_color=BORDER,
            command=lambda: translations.set_language(other_lang),
        ).place(x=20, y=20)

        login_card = ctk.CTkFrame(self, fg_color=WHITE, corner_radius=12, border_width=1, border_color=BORDER)
        login_card.grid(row=0, column=0)

        content = ctk.CTkFrame(login_card, fg_color="transparent")
        content.pack(padx=50, pady=40)

        # --- Titre et Logo ---
        title_frame = ctk.CTkFrame(content, fg_color="transparent")
        title_frame.pack(pady=(0, 40))

        try:
            logo_path = os.path.join("assets", "logo_boulangerie.png")
            if os.path.exists(logo_path):
                self.logo_image = ctk.CTkImage(light_image=Image.open(logo_path), size=(80, 80))
                ctk.CTkLabel(title_frame, image=self.logo_image, text="").pack(side="right", padx=(0, 15))
            else:
                ctk.CTkLabel(title_frame, text="🥐", font=ctk.CTkFont(size=40)).pack(side="right", padx=(0, 15))
        except Exception:
            ctk.CTkLabel(title_frame, text="🥐", font=ctk.CTkFont(size=40)).pack(side="right", padx=(0, 15))

        ctk.CTkLabel(title_frame, text=get_text("login_title"), font=font(32, "bold"), text_color=TEXT_PRIMARY).pack(side="right")

        # --- Champs de saisie ---
        entry_font = font(19)
        label_font = font(17)

        ctk.CTkLabel(content, text=get_text("username_label"), font=label_font, text_color=TEXT_PRIMARY).pack(anchor="e", pady=(10, 0))
        self.entry_user = ctk.CTkEntry(content, font=entry_font, justify="right", width=280, height=44, corner_radius=8, border_color=BORDER, fg_color=WHITE, text_color=TEXT_PRIMARY)
        self.entry_user.pack(ipady=14)

        ctk.CTkLabel(content, text=get_text("password_label"), font=label_font, text_color=TEXT_PRIMARY).pack(anchor="e", pady=(10, 0))
        self.entry_pass = ctk.CTkEntry(content, show="●", font=entry_font, justify="right", width=280, height=44, corner_radius=8, border_color=BORDER, fg_color=WHITE, text_color=TEXT_PRIMARY)
        self.entry_pass.pack(ipady=14)

        self.entry_user.bind("<Return>", lambda event: self.entry_pass.focus_set())
        self.entry_pass.bind("<Return>", self.verifier_connexion)

        # --- Bouton de connexion ---
        self.login_button = ctk.CTkButton(
            content, text=get_text("login_button"), font=font(22, "bold"),
            fg_color=SUCCESS, hover_color=ACCENT_DARK, text_color=WHITE,
            width=280, height=48, corner_radius=8, command=self.verifier_connexion,
        )
        self.login_button.pack(pady=(40, 20), ipady=14)

    def verifier_connexion(self, event=None):
        utilisateur = self.entry_user.get()
        motdepasse = self.entry_pass.get()

        if not utilisateur or not motdepasse:
            show_warning(get_text("empty_field_title"), get_text("fill_all_fields_warning"), parent=self)
            return

        query = "SELECT id, role, password FROM users WHERE username = ?"
        result = execute_query(query, (utilisateur,), fetch='one')

        if result and verify_password(motdepasse, result[2]):
            user_id, role, _ = result

            self.controller.user_id = user_id
            self.controller.role = role
            self.controller.nom_utilisateur = utilisateur

            self.entry_user.delete(0, ctk.END)
            self.entry_pass.delete(0, ctk.END)

            if role == "admin":
                self.controller.show_frame("AdminFrame", check_notifications=True)
            else:
                self.controller.show_frame("VendeurFrame", check_notifications=True)
        else:
            show_error(get_text("login_error_title"), get_text("invalid_credentials_error"), parent=self)
