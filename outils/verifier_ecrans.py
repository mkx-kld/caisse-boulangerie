# Fichier: outils/verifier_ecrans.py
# Rôle: Ouvre toutes les pages et fenêtres sur une base de test et signale :
#   CHEVAUCHE (widgets l'un sur l'autre), COUPÉ (texte écrasé), DÉBORDE, HORS ÉCRAN (bouton sans place).
# Usage : python outils/verifier_ecrans.py 1366 768 [fr]  (taille d'écran à tester, langue)
# La vraie base n'est jamais touchée (base temporaire).
import sys, os, tempfile, contextlib, io, sqlite3
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # dossier du programme
import config
L, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1366, 768)
config.DB_PATH = os.path.join(tempfile.mkdtemp(), "t.db")
import translations
if len(sys.argv) > 3: translations.current_language = sys.argv[3]   # ex. « ... 1366 768 fr »
from database.init_db import init_db
with contextlib.redirect_stdout(io.StringIO()): init_db()
from tkinter import messagebox
for f in ("showinfo","showwarning","showerror"): setattr(messagebox, f, lambda *a, **k: None)
messagebox.askyesno = lambda *a, **k: True
c = sqlite3.connect(config.DB_PATH)
c.execute("INSERT INTO categories (nom) VALUES ('خبز')")
c.execute("INSERT INTO produits (nom, prix, stock, type, categorie_id) VALUES ('باقيت', 15, 50, 'vente', 1)")
c.execute("INSERT INTO partenaires (nom, type_partenaire, solde_credit) VALUES ('فندق الأوراس', 'client_pro', 1000)")
c.execute("INSERT INTO partenaires (nom, type_partenaire, solde_credit) VALUES ('السيد كريم', 'client_particulier', 100)")
c.execute("INSERT INTO partenaires (nom, type_partenaire, solde_credit) VALUES ('مطاحن', 'fournisseur', -500)")
c.execute("INSERT INTO employes (nom, poste, salaire, date_certificat) VALUES ('علي', 'خباز', 45000, '2020-01-01')")
c.commit(); c.close()
import tkinter as tk
import main
app = main.MainApp()
app.attributes('-fullscreen', False); app.geometry(f"{L}x{H}+0+0"); app.update()
app.user_id, app.nom_utilisateur, app.role = 1, "admin", "admin"

def nom_widget(w):
    t = ""
    try: t = w.cget("text")
    except Exception: pass
    return f"{w.winfo_class()}[{str(t)[:25]}] {str(w)[-60:]}"

def verifier(racine, ecran):
    problemes = set()
    def visite(w):
        if not w.winfo_ismapped(): return
        # Widgets placés mais invisibles : il n'y avait plus de place pour eux (poussés hors de l'écran)
        for e in w.winfo_children():
            if not isinstance(e, tk.Toplevel) and e.winfo_manager() in ("pack", "grid") and not e.winfo_ismapped():
                problemes.add(f"HORS ÉCRAN {nom_widget(e)} (plus de place dans {nom_widget(w)})")
        enfants = [e for e in w.winfo_children() if e.winfo_ismapped() and e.winfo_manager() in ("pack", "grid") and not isinstance(e, tk.Toplevel)]
        boites = [(e, e.winfo_x(), e.winfo_y(), e.winfo_width(), e.winfo_height()) for e in enfants]
        for i in range(len(boites)):
            a, ax, ay, aw, ah = boites[i]
            if aw <= 1 or ah <= 1: continue
            for b, bx, by, bw, bh in boites[i+1:]:
                if bw <= 1 or bh <= 1: continue
                dx = min(ax+aw, bx+bw) - max(ax, bx); dy = min(ay+ah, by+bh) - max(ay, by)
                if (ax, ay, aw, ah) == (bx, by, bw, bh): continue  # pages empilées (une seule visible)
                if dx > 3 and dy > 3:
                    problemes.add(f"CHEVAUCHE  {nom_widget(a)}  <->  {nom_widget(b)}  (dans {nom_widget(w)})")
            # sort du parent ?
            if ax + aw > w.winfo_width() + 3 or ay + ah > w.winfo_height() + 3 or ax < -3 or ay < -3:
                if w.winfo_class() not in ("Canvas",):
                    problemes.add(f"DÉBORDE    {nom_widget(a)} sort de {nom_widget(w)}")
        for e in w.winfo_children():
            if isinstance(e, tk.Toplevel): continue
            if e.winfo_class() in ("Button", "Label") and e.winfo_ismapped():
                try: txt = e.cget("text")
                except Exception: txt = ""
                if txt and e.winfo_reqwidth() > e.winfo_width() + 4 and e.winfo_width() > 1:
                    problemes.add(f"COUPÉ      {nom_widget(e)} (besoin {e.winfo_reqwidth()} px, a {e.winfo_width()} px)")
            visite(e)
    visite(racine)
    nouveaux = [p for p in sorted(problemes) if p not in DEJA]
    for p in nouveaux: print(f"  [{ecran}] {p}"); DEJA.add(p)
    return len(nouveaux)

total = 0
DEJA = set()
app.show_frame("AdminFrame"); a = app.frames["AdminFrame"]
for n in ("afficher_vendeur","afficher_produits","afficher_stock","afficher_partenaires","afficher_employes","afficher_activites","afficher_stats","afficher_clotures"):
    getattr(a, n)(); app.update(); total += verifier(app, n)
v = a.frames["vendeur"]
v.cart_panel.add_item_to_cart({'id': 1, 'nom': 'باقيت', 'prix': 15, 'qte': 2})
for p in ("show_sales_page","show_history","show_credit_page","show_expenses_page"):
    getattr(v, p)(); app.update(); total += verifier(app, "vendeur." + p)
cr = v.pages["credit"]; cr.client_tree.selection_set("2"); cr.on_client_select(); app.update(); total += verifier(app, "dettes.client")
ex = v.pages["expenses"]
for o in ("fournisseur", "salaire", "autre"):
    ex.montrer(o); app.update(); total += verifier(app, "depenses." + o)
# Fenêtres
from ui.dialogs.stock_dialogs import TransformationStockWindow
from ui.dialogs.product_dialogs import GestionCategoriesWindow
from ui.dialogs.employee_dialogs import EmployeDetailsWindow
from ui.dialogs.partner_dialogs import GererTarifsPartenaireWindow
from ui.dialogs.settings_dialog import ParametresWindow
from ui.dialogs.materiel_dialog import MaterielWindow
from ui.dialogs.site_dialogs import SignalerWindow, MiseAJourWindow
from ui.dialogs.user_dialogs import UtilisateursWindow, ChangerMotDePasseWindow, NouvelUtilisateurWindow
from ui.dialogs.closure_dialogs import ComptageCaisseWindow, InvendusWindow, DemandeClotureWindow, RapportClotureWindow
from ui.dialogs.credit_dialogs import RecordPaymentDialog, PanierPartenaireWindow, CreateOrEditPrivateClientDialog
from ui.dialogs.notifications_dialog import NotificationsWindow
from ui.components.input_popups import CalculatorPopup, KeyboardPopup, CalendarPopup
rapport = {'titre_rapport': 'x', 'nom_vendeur': 'admin', 'date': '2026-12-09', 'heure': '20:00', 'fonds_de_caisse': 5000,
           'total_ventes': 1250000, 'encaissements': 0, 'total_depenses': -2000, 'pertes': 0, 'solde_final': 1253000,
           'montant_compte': 1250000, 'ecart': -3000}
fabriques = {
 "TransformationStock": lambda: TransformationStockWindow(a.frames["stock"]),
 "Categories": lambda: GestionCategoriesWindow(a.frames["produits"]),
 "EmployeDetails": lambda: EmployeDetailsWindow(a.frames["employes"], 1),
 "PanierClient": lambda: PanierPartenaireWindow(a.frames["partenaires"], 1, 1),
 "PanierFournisseur": lambda: PanierPartenaireWindow(a.frames["partenaires"], 1, 3),
 "Tarifs": lambda: GererTarifsPartenaireWindow(a.frames["partenaires"], 1, 'فندق الأوراس', 'client_pro'),
 "Parametres": lambda: ParametresWindow(a),
 "Materiel": lambda: MaterielWindow(a),
 "Signaler": lambda: SignalerWindow(a),
 "MiseAJour": lambda: MiseAJourWindow(a, {"version": "1.0.1", "notes": ["Nouveauté une", "Nouveauté deux"]}),
 "Utilisateurs": lambda: UtilisateursWindow(a, 1),
 "ChangerMdp": lambda: ChangerMotDePasseWindow(a, 1),
 "NouvelUtilisateur": lambda: NouvelUtilisateurWindow(a),
 "Comptage": lambda: ComptageCaisseWindow(v),
 "Invendus": lambda: InvendusWindow(v),
 "DemandeCloture": lambda: DemandeClotureWindow(v),
 "Rapport": lambda: RapportClotureWindow(v, rapport),
 "Paiement": lambda: RecordPaymentDialog(cr, app, 1, 'فندق الأوراس', 1000),
 "PanierVoisin": lambda: PanierPartenaireWindow(cr, 1, 2),
 "ClientPrive": lambda: CreateOrEditPrivateClientDialog(cr),
 "Notifications": lambda: NotificationsWindow(app, [{'type': 'expiree', 'titre': 'شهادة منتهية', 'nom': 'علي', 'details': 'منذ 2020'}]),
 "Calculatrice": lambda: CalculatorPopup(a),
 "Clavier": lambda: KeyboardPopup(a),
 "Calendrier": lambda: CalendarPopup(a),
}
for nom, fab in fabriques.items():
    try:
        w = fab(); app.update(); w.update()
        total += verifier(w, nom)
        w.destroy()
    except Exception as e:
        print(f"  [{nom}] ERREUR à l'ouverture : {e}")
print(f"TOTAL {L}x{H} : {total} problème(s)")
app.destroy()
