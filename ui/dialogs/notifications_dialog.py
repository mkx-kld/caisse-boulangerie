# Fichier: ui/dialogs/notifications_dialog.py
# Rôle: Fenêtre des notifications (certificats de santé des employés).

import tkinter as tk
from ..components.base_toplevel import DynamicToplevel
import theme
from translations import get_text


class NotificationsWindow(DynamicToplevel):
    """Fenêtre affichant les notifications importantes (certificats, etc.)."""
    def __init__(self, parent, notifications):
        super().__init__(parent)
        self.title(get_text("notifications_title"))
        self.configure(bg=theme.FOND)
        self.transient(parent); self.grab_set(); self.resizable(False, False)

        main_frame = tk.Frame(self, bg=theme.FOND, padx=20, pady=10); main_frame.pack(fill="both", expand=True)
        tk.Label(main_frame, text=get_text("notifications_heading"), font=("Cairo", 22, "bold"), bg=theme.FOND, fg=theme.FONCE).pack(pady=(10, 20))

        # Bouton placé en premier, en bas : il reste visible même avec beaucoup de rappels
        tk.Button(main_frame, text=get_text("notifications_ok"), font=("Cairo", 14, "bold"), bg=theme.BLEU, fg="white", relief="flat",
                  command=self.destroy, width=20, pady=8).pack(side="bottom", pady=(10, 16))
        for notif in notifications:
            notif_frame = tk.Frame(main_frame, bg="white", bd=1, relief="solid", highlightbackground="#d0d0d0")
            notif_frame.pack(pady=8, fill="x")
            icon = "⚠️" if notif['type'] == 'expiree' else "🔔"
            icon_color = theme.ROUGE if notif['type'] == 'expiree' else theme.ORANGE
            tk.Label(notif_frame, text=icon, font=("Arial", 24), bg="white", fg=icon_color).pack(side="right", padx=15, pady=10)
            text_frame = tk.Frame(notif_frame, bg="white"); text_frame.pack(side="right", fill="x", expand=True, pady=10)
            tk.Label(text_frame, text=notif['titre'], font=("Cairo", 16, "bold"), bg="white", fg=theme.FONCE, anchor="e").pack(fill="x")
            tk.Label(text_frame, text=get_text("notif_employee").format(nom=notif['nom']), font=("Cairo", 14), bg="white", anchor="e").pack(fill="x")
            tk.Label(text_frame, text=notif['details'], font=("Cairo", 12, "italic"), bg="white", fg=theme.TEXTE_DISCRET, anchor="e").pack(fill="x")
        
        
        self.center_window(notifications)

    def center_window(self, notifications):
        self.update_idletasks()
        width = 600
        # Hauteur = ce dont le contenu a besoin, sans dépasser l'écran
        height = min(self.winfo_reqheight(), self.winfo_screenheight() - 120)
        parent_x = self.master.winfo_x(); parent_y = self.master.winfo_y()
        parent_width = self.master.winfo_width(); parent_height = self.master.winfo_height()
        x = parent_x + (parent_width // 2) - (width // 2)
        y = parent_y + (parent_height // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
