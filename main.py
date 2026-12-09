# Fichier: main.py
# Point d'entrée principal de l'application.
# Lance l'application, initialise la base de données et gère les fenêtres principales.

import tkinter as tk
import traceback
import config
from datetime import datetime

# --- Imports depuis notre nouvelle structure ---
from database.init_db import init_db
from services.backup_service import sauvegarde_au_demarrage
from database.db_manager import execute_query
from ui.login_frame import LoginFrame
from ui.admin_frame import AdminFrame
from ui.vendeur_frame import VendeurFrame
from ui.dialogs.notifications_dialog import NotificationsWindow
from ui.components.polices import charger_polices
from ui.components.style import appliquer_style_tableaux
from translations import get_text, droite_a_gauche
from ui.components.sens import activer_gauche_a_droite
from ui.components.ecoute_materiel import EcouteMateriel
from ui.components.messages import avertir
from services import materiel_service, journal_service, site_service
import threading
import time

charger_polices()  # police Cairo livrée avec le programme
if not droite_a_gauche():
    activer_gauche_a_droite()  # français : tout l'écran retourné de gauche à droite

class MainApp(tk.Tk):
    """
    Classe principale de l'application. Hérite de tk.Tk et gère les frames
    et les données globales de la session utilisateur.
    """
    def __init__(self):
        super().__init__()
        journal_service.installer(self)     # toute erreur imprévue est notée dans data/journal_erreurs.txt
        self._derniere_alerte_erreur = 0
        appliquer_style_tableaux(self)  # tableaux lisibles dans tout le programme
        self.title(get_text("app_title") + (get_text("app_demo_suffix") if config.DEMO else ""))
        self.attributes('-fullscreen', True)
        self.bind("<Escape>", self.quitter_plein_ecran)
        self.configure(bg="#cccccc")

        # --- Données de session ---
        self.user_id = None
        self.nom_utilisateur = None
        self.role = None
        self.notifications = []

        # --- Conteneur principal pour les frames ---
        self.container = tk.Frame(self, bg="#ffffff")
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        # Initialisation de toutes les fenêtres principales (Login, Admin, Vendeur)
        for F in (LoginFrame, AdminFrame, VendeurFrame):
            page_name = F.__name__
            frame = F(parent=self.container, controller=self)
            self.frames[page_name] = frame
            # Place chaque frame dans la grille, elles se superposent
            frame.grid(row=0, column=0, sticky="nsew")

        # Affiche l'écran de connexion au démarrage
        self.page_actuelle = None
        self.show_frame("LoginFrame")

        # Lecteur de codes-barres (USB ou COM) et erreurs de l'imprimante / de l'afficheur
        self.ecoute_materiel = EcouteMateriel(self, self.code_barre_lu)

        # Nouvelle version sur patpa.space ? Au démarrage puis toutes les 6 heures (dans un fil à part)
        self.maj_disponible = None
        self.after(5000, self.chercher_mise_a_jour)

    def show_frame(self, page_name, check_notifications=False):
        """
        Affiche un frame spécifique et peut déclencher une vérification des notifications.
        """
        # Si demandé (après une connexion), on vérifie les notifications
        if check_notifications:
            self.verifier_notifications()
        
        frame = self.frames[page_name]
        self.page_actuelle = page_name
        
        # Logique pour rafraîchir les données du frame avant de l'afficher
        # C'est utile pour que les listes soient à jour
        if hasattr(frame, 'charger_donnees_initiales'):
            frame.charger_donnees_initiales()
        elif hasattr(frame, 'charger_donnees_page'):
            frame.charger_donnees_page()
        elif hasattr(frame, 'charger_donnees'):
            frame.charger_donnees()
        elif hasattr(frame, 'charger_employes'):
             frame.charger_employes()

        # Met à jour l'affichage dépendant de l'utilisateur (ex: nom du vendeur en haut)
        if hasattr(frame, 'on_show'):
            frame.on_show()

        # Met le frame demandé au premier plan
        frame.tkraise()

    def logout(self):
        """Ferme la session : on oublie l'utilisateur connecté et on revient à l'écran de connexion."""
        self.user_id = None
        self.nom_utilisateur = None
        self.role = None
        self.show_frame("LoginFrame")

    def page_de_vente_visible(self):
        """La page de vente affichée en ce moment (vendeur, ou admin sur « Vente »), sinon None."""
        if self.page_actuelle == "VendeurFrame":
            vendeur = self.frames["VendeurFrame"]
        elif self.page_actuelle == "AdminFrame" and self.frames["AdminFrame"].panneau_actif == "vendeur":
            vendeur = self.frames["AdminFrame"].frames["vendeur"]
        else:
            return None
        return vendeur if vendeur.page_active == "sales" else None

    def code_barre_lu(self, code):
        """Un code-barres vient d'être scanné : on ajoute le produit au panier."""
        fenetre = self.grab_current()
        if hasattr(fenetre, "code_lu"):      # fenêtre « Matériel » ouverte : on montre le code pour l'essai
            fenetre.code_lu(code)
            return
        vendeur = self.page_de_vente_visible()
        if vendeur is None or fenetre not in (None, self):
            return       # pas sur la page de vente, ou une fenêtre est ouverte par-dessus
        produit = materiel_service.produit_par_code(code)
        if produit:
            vendeur.handle_product_click(produit)
        else:
            self.bell()
            avertir(self, get_text("barcode_unknown").format(code=code))

    def sur_erreur(self):
        """Une erreur imprévue dans un écran : on prévient (au plus une fois par minute)."""
        if time.monotonic() - self._derniere_alerte_erreur > 60:
            self._derniere_alerte_erreur = time.monotonic()
            avertir(self, get_text("error_occurred"))

    def chercher_mise_a_jour(self):
        resultat = []
        threading.Thread(target=lambda: resultat.append(site_service.verifier()), daemon=True, name="maj").start()

        def attendre():
            if not resultat:
                self.after(500, attendre)
                return
            self.maj_disponible = resultat[0]
            if self.maj_disponible:
                self.frames["AdminFrame"].montrer_bandeau_maj(self.maj_disponible)
        self.after(500, attendre)
        self.after(6 * 3600 * 1000, self.chercher_mise_a_jour)

    def quitter_plein_ecran(self, event=None):
        """Permet de sortir du mode plein écran avec la touche 'Echap'."""
        self.attributes("-fullscreen", False)

    def verifier_notifications(self):
        """
        Vérifie les certificats des employés et affiche une fenêtre de notification si nécessaire.
        """
        self.notifications = []
        today = datetime.now()
        
        # Utilise notre fonction centralisée pour interroger la base de données
        query = "SELECT nom, date_certificat FROM employes WHERE date_certificat IS NOT NULL AND date_certificat != ''"
        employes = execute_query(query, fetch='all')
        
        if not employes:
            return

        for nom, date_cert_str in employes:
            try:
                date_cert = datetime.strptime(date_cert_str, "%Y-%m-%d")
                jours_restants = (date_cert - today).days
                
                if jours_restants < 0:
                    self.notifications.append({
                        'titre': get_text("cert_expired_title"), 'nom': nom,
                        'details': get_text("cert_expired_details").format(n=abs(jours_restants)), 'type': 'expiree'
                    })
                elif jours_restants <= 30:
                    self.notifications.append({
                        'titre': get_text("cert_soon_title"), 'nom': nom,
                        'details': get_text("cert_soon_details").format(n=jours_restants), 'type': 'alerte'
                    })
            except (ValueError, TypeError):
                # Ignore les dates mal formatées dans la base de données
                continue

        # Si des notifications ont été trouvées, on affiche la fenêtre
        if self.notifications:
            NotificationsWindow(self, self.notifications)


if __name__ == "__main__":
    if config.DEMO and not __import__("os").path.exists(config.DB_PATH):
        print("La base de démonstration n'existe pas encore. Lancez d'abord : python outils/remplir_demo.py")
        exit()
    try:
        # Étape cruciale : initialise la base de données au tout premier lancement
        init_db()
        sauvegarde_au_demarrage()   # une copie de la base par jour, au lancement
    except Exception:
        # En cas d'échec, affiche l'erreur et arrête l'application
        print("Erreur fatale lors de l'initialisation de la base de données.")
        traceback.print_exc()
        exit()

    # Crée et lance l'application principale
    app = MainApp()
    app.mainloop()
