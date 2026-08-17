# Fichier: ui/components/message_dialogs.py
# Rôle: Remplace tkinter.messagebox par des fenêtres au style caisse-design
# (fond crème, titre caramel, texte brun, gros boutons tactiles), au lieu du
# style Windows gris hors charte.

import tkinter as tk
import customtkinter as ctk

from .base_toplevel import DynamicToplevel
from ..theme import BG_PAGE, WHITE, ACCENT_DARK, TEXT_PRIMARY, BORDER, SUCCESS, DANGER, font
from translations import get_text

_ICONS = {"info": "ℹ️", "warning": "⚠️", "error": "❌", "question": "❓"}
_OK_COLOR = {"info": SUCCESS, "warning": ACCENT_DARK, "error": DANGER, "question": ACCENT_DARK}


class _MessageDialog(DynamicToplevel):
    """Boîte de dialogue générique (info/avertissement/erreur/question),
    même rôle que tkinter.messagebox mais dans le style de l'appli."""

    def __init__(self, parent, title, message, kind="info", buttons="ok"):
        super().__init__(parent or tk._default_root, title=title)
        self.geometry("500x320")

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=25)

        ctk.CTkLabel(content, text=_ICONS.get(kind, "ℹ️"), font=ctk.CTkFont(size=40), width=440).pack(pady=(0, 8))
        ctk.CTkLabel(
            content, text=title, font=font(22, "bold"), text_color=ACCENT_DARK,
            justify="center", wraplength=430, width=440,
        ).pack(pady=(0, 10), fill="x")
        ctk.CTkLabel(
            content, text=message, font=font(17), text_color=TEXT_PRIMARY,
            justify="center", wraplength=430, width=440, height=80,
        ).pack(pady=(0, 20), fill="x")

        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(side="bottom", fill="x")

        btn_config = {"font": font(18, "bold"), "text_color": WHITE, "corner_radius": 8, "height": 52}

        if buttons == "yesno":
            btn_frame.columnconfigure((0, 1), weight=1)
            ctk.CTkButton(
                btn_frame, text=get_text("yes"), fg_color=SUCCESS, hover_color=ACCENT_DARK,
                command=lambda: self.on_ok(True), **btn_config,
            ).grid(row=0, column=1, sticky="ew", padx=(6, 0), ipady=10)
            ctk.CTkButton(
                btn_frame, text=get_text("no"), fg_color=DANGER, hover_color=ACCENT_DARK,
                command=lambda: self.on_ok(False), **btn_config,
            ).grid(row=0, column=0, sticky="ew", padx=(0, 6), ipady=10)
            self.protocol("WM_DELETE_WINDOW", lambda: self.on_ok(False))
        else:
            ctk.CTkButton(
                btn_frame, text=get_text("acknowledge_button") if kind != "error" else get_text("close"),
                fg_color=_OK_COLOR.get(kind, SUCCESS), hover_color=ACCENT_DARK,
                command=lambda: self.on_ok(True), **btn_config,
            ).pack(fill="x", ipady=10)

        self.center_window()


def show_info(title, message, parent=None):
    _MessageDialog(parent, title, message, kind="info").show()


def show_warning(title, message, parent=None):
    _MessageDialog(parent, title, message, kind="warning").show()


def show_error(title, message, parent=None):
    _MessageDialog(parent, title, message, kind="error").show()


def ask_yes_no(title, message, parent=None):
    return bool(_MessageDialog(parent, title, message, kind="question", buttons="yesno").show())
