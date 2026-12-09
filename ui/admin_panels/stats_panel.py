# Fichier: ui/admin_panels/stats_panel.py
# Rôle: Page « الإحصائيات » (admin) : chiffres clés d'une période, graphique des ventes
#       (par jour ou par heure) et produits les plus vendus.
#       Les calculs sont dans services/stats_service.py (testés) ; ici, seulement l'affichage.

import math
import tkinter as tk
from datetime import date

import theme
from services import stats_service
from translations import get_text
from ui.components.style import carte, tableau, titre, vider
from utils import format_currency, nombre_simple

BARRE = theme.BLEU          # une seule série : la couleur du programme (vérifiée lisible sur fond blanc)
BARRE_SURVOL = "#2176bd"
GRILLE = theme.BORDURE


def _jj_mm(jour_iso):
    d = date.fromisoformat(jour_iso)
    return f"{d.day:02d}/{d.month:02d}"


def _compte(n):
    """Quantité avec la virgule des milliers (1,397), décimales seulement si besoin (2.5)."""
    return f"{int(n):,}" if float(n).is_integer() else nombre_simple(n)


def _pas_rond(maximum, traits=4):
    """Pas de graduation « rond » (1, 2, 2.5, 5 × 10^n) pour environ `traits` lignes."""
    if maximum <= 0:
        return 1
    brut = maximum / traits
    puissance = 10 ** math.floor(math.log10(brut))
    for m in (1, 2, 2.5, 5, 10):
        if brut <= m * puissance:
            return m * puissance
    return 10 * puissance


class GraphiqueBarres(tk.Canvas):
    """
    Histogramme simple sur un Canvas.
    points : liste de (étiquette sous la barre, valeur, [lignes de l'infobulle]).
    Survol : la colonne s'éclaire et une infobulle donne le détail.
    """
    MARGE_G, MARGE_D, MARGE_H, MARGE_B = 78, 16, 30, 34

    def __init__(self, parent):
        super().__init__(parent, bg=theme.BLANC, highlightthickness=0, cursor="crosshair")
        self.points = []
        self.message_vide = ""
        self.survol = None
        self.bind("<Configure>", lambda e: self.redessiner())
        self.bind("<Motion>", self._mouvement)
        self.bind("<Leave>", lambda e: self._survoler(None))

    def afficher(self, points, message_vide):
        self.points, self.message_vide, self.survol = points, message_vide, None
        self.redessiner()

    # --- géométrie ---
    def _zone(self):
        L, H = self.winfo_width(), self.winfo_height()
        return self.MARGE_G, self.MARGE_H, L - self.MARGE_D, H - self.MARGE_B

    def _bande(self):
        x0, _, x1, _ = self._zone()
        return (x1 - x0) / max(len(self.points), 1)

    def redessiner(self):
        self.delete("all")
        x0, y0, x1, y1 = self._zone()
        if x1 - x0 < 50 or y1 - y0 < 50:
            return
        maximum = max((v for _, v, _ in self.points), default=0)
        if maximum <= 0:
            self.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=self.message_vide,
                             font=(theme.POLICE, 14), fill=theme.TEXTE_DISCRET)
            return

        # Graduations : lignes fines et discrètes, chiffres ronds
        pas = _pas_rond(maximum)
        haut = pas * math.ceil(maximum / pas)
        echelle = (y1 - y0) / haut
        v = 0
        while v <= haut + pas / 2:
            y = y1 - v * echelle
            self.create_line(x0, y, x1, y, fill=GRILLE, width=1)
            self.create_text(x0 - 8, y, text=format_currency(v).split(" ")[0], anchor="e",
                             font=(theme.POLICE, 10), fill=theme.TEXTE_DISCRET)
            v += pas

        # Barres : fines (24 px max), bout arrondi, posées sur la ligne de base
        bande = self._bande()
        largeur = max(2, min(24, bande * 0.62))
        tous_les = max(1, math.ceil(46 / bande))        # étiquettes du bas sans chevauchement
        i_max = max(range(len(self.points)), key=lambda i: self.points[i][1])
        for i, (etiquette, valeur, _) in enumerate(self.points):
            cx = x0 + bande * (i + 0.5)
            if valeur > 0:
                self._barre(cx - largeur / 2, y1 - valeur * echelle, cx + largeur / 2, y1, f"b{i}")
            if i % tous_les == 0:
                self.create_text(cx, y1 + 16, text=etiquette, font=(theme.POLICE, 10), fill=theme.TEXTE_DISCRET)
        # Une seule valeur écrite sur le graphique : la plus haute
        cx = x0 + bande * (i_max + 0.5)
        self.create_text(cx, y1 - self.points[i_max][1] * echelle - 12, text=format_currency(self.points[i_max][1]),
                         font=(theme.POLICE, 10, "bold"), fill=theme.FONCE)
        self._survoler(self.survol, force=True)

    def _barre(self, xa, ya, xb, yb, tag):
        r = min(4, (xb - xa) / 2, (yb - ya))
        opts = dict(fill=BARRE, outline="", tags=("barre", tag))
        if r < 1:
            self.create_rectangle(xa, ya, xb, yb, **opts)
            return
        self.create_rectangle(xa, ya + r, xb, yb, **opts)                 # corps, carré en bas
        self.create_rectangle(xa + r, ya, xb - r, ya + r, **opts)
        self.create_oval(xa, ya, xa + 2 * r, ya + 2 * r, **opts)            # deux coins arrondis en haut
        self.create_oval(xb - 2 * r, ya, xb, ya + 2 * r, **opts)

    # --- survol ---
    def _mouvement(self, e):
        x0, y0, x1, y1 = self._zone()
        if not self.points or not (x0 <= e.x <= x1 and y0 - 20 <= e.y <= y1 + 30):
            self._survoler(None)
            return
        self._survoler(min(len(self.points) - 1, int((e.x - x0) / self._bande())))

    def _survoler(self, i, force=False):
        if i == self.survol and not force:
            return
        self.delete("survol")
        self.itemconfigure("barre", fill=BARRE)
        self.survol = i
        if i is None or i >= len(self.points):
            return
        x0, y0, x1, y1 = self._zone()
        bande = self._bande()
        fond = self.create_rectangle(x0 + bande * i, y0 - 10, x0 + bande * (i + 1), y1, fill=theme.FOND, outline="",
                                     tags="survol")
        self.tag_lower(fond)
        self.itemconfigure(f"b{i}", fill=BARRE_SURVOL)

        # Infobulle : à côté de la colonne, toujours dans le cadre
        lignes = self.points[i][2]
        texte = self.create_text(0, 0, text="\n".join(lignes), font=(theme.POLICE, 11), fill=theme.FONCE,
                                 justify="right", anchor="nw", tags="survol")
        bx0, by0, bx1, by1 = self.bbox(texte)
        lt, ht = bx1 - bx0 + 24, by1 - by0 + 16
        cx = x0 + bande * (i + 0.5)
        x = cx + bande / 2 + 8
        if x + lt > self.winfo_width() - 4:
            x = cx - bande / 2 - 8 - lt
        x = max(4, x)
        y = max(4, min(y0, self.winfo_height() - ht - 4))
        self.coords(texte, x + 12, y + 8)
        cadre = self.create_rectangle(x, y, x + lt, y + ht, fill=theme.BLANC, outline=theme.BORDURE, tags="survol")
        self.tag_raise(cadre)
        self.tag_raise(texte)


class StatsPanel(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=theme.FOND)
        self.controller = controller
        self.periode = "7j"
        self.vue = "jour"
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._entete()
        self._tuiles()
        self._bas()

    # --- construction ---
    def _entete(self):
        haut = tk.Frame(self, bg=theme.FOND)
        haut.grid(row=0, column=0, sticky="ew", padx=20, pady=(12, 6))
        titre(haut, get_text("stats_title"), 22, fond=theme.FOND).pack(side="right")
        self.lbl_dates = tk.Label(haut, font=(theme.POLICE, 12), bg=theme.FOND, fg=theme.TEXTE_DISCRET)
        self.lbl_dates.pack(side="right", padx=16)
        self.boutons_periode = {}
        # À gauche ; « اليوم » le plus à droite du groupe (lecture de droite à gauche)
        for code in reversed(stats_service.PERIODES):
            b = tk.Button(haut, text=get_text(f"stats_period_{code}"), font=(theme.POLICE, 12, "bold"), relief="flat",
                          bd=0, padx=14, pady=3, cursor="hand2", command=lambda c=code: self.choisir_periode(c))
            b.pack(side="left", padx=(0, 6))
            self.boutons_periode[code] = b

    def _tuiles(self):
        rang = tk.Frame(self, bg=theme.FOND)
        rang.grid(row=1, column=0, sticky="ew", padx=14)
        self.tuiles = {}
        for i, cle in enumerate(("ca", "ventes", "depenses", "solde")):
            col = 3 - i
            rang.columnconfigure(col, weight=1, uniform="t")
            c = carte(rang)
            c.grid(row=0, column=col, sticky="nsew", padx=6, pady=6)
            nom = tk.Label(c, font=(theme.POLICE, 12, "bold"), bg=theme.BLANC, fg=theme.TEXTE_DISCRET, anchor="e")
            valeur = tk.Label(c, font=(theme.POLICE, 22, "bold"), bg=theme.BLANC, fg=theme.FONCE, anchor="e")
            detail = tk.Label(c, font=(theme.POLICE, 11), bg=theme.BLANC, fg=theme.TEXTE_DISCRET, anchor="e")
            nom.pack(fill="x", padx=16, pady=(10, 0))
            valeur.pack(fill="x", padx=16)
            detail.pack(fill="x", padx=16, pady=(0, 10))
            self.tuiles[cle] = (nom, valeur, detail)
        self.tuiles["ca"][0].config(text=get_text("stats_revenue"))
        self.tuiles["ventes"][0].config(text=get_text("stats_sales_count"))
        self.tuiles["depenses"][0].config(text=get_text("stats_expenses"))
        self.tuiles["solde"][0].config(text=get_text("stats_cash_balance"))
        self.tuiles["solde"][2].config(text=get_text("stats_cash_balance_detail"))

    def _bas(self):
        bas = tk.Frame(self, bg=theme.FOND)
        bas.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))
        bas.rowconfigure(0, weight=1)
        bas.columnconfigure(0, weight=3)
        bas.columnconfigure(1, weight=2)

        # À droite : produits les plus vendus
        droite = carte(bas)
        droite.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)
        droite.rowconfigure(1, weight=1)
        droite.columnconfigure(0, weight=1)
        titre(droite, get_text("stats_top_products"), 16, anchor="e").grid(row=0, column=0, sticky="ew", padx=16, pady=(10, 6))
        cadre, self.arbre = tableau(droite, [("montant", get_text("stats_col_amount"), 120),
                                             ("qte", get_text("stats_col_qty"), 70),
                                             ("nom", get_text("stats_col_product"), 170),
                                             ("rang", get_text("stats_col_rank"), 36)], hauteur=8)
        self.arbre.column("rang", anchor="center", stretch=False)
        self.arbre.heading("rang", anchor="center")
        cadre.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        # À gauche : le graphique, avec deux onglets (par jour / par heure)
        gauche = carte(bas)
        gauche.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        gauche.rowconfigure(1, weight=1)
        gauche.columnconfigure(0, weight=1)
        ligne = tk.Frame(gauche, bg=theme.BLANC)
        ligne.grid(row=0, column=0, sticky="ew", padx=16, pady=(10, 0))
        self.titre_graphique = titre(ligne, "", 16)
        self.titre_graphique.pack(side="right")
        self.boutons_vue = {}
        for vue, cle in (("heure", "stats_tab_hour"), ("jour", "stats_tab_day")):
            b = tk.Button(ligne, text=get_text(cle),
                          font=(theme.POLICE, 11, "bold"), relief="flat", bd=0, padx=12, pady=1, cursor="hand2",
                          command=lambda v=vue: self.choisir_vue(v))
            b.pack(side="left", padx=(0, 6))
            self.boutons_vue[vue] = b
        self.graphique = GraphiqueBarres(gauche)
        self.graphique.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)

    # --- actions ---
    def charger_donnees(self):
        self.choisir_periode(self.periode)

    def choisir_periode(self, code):
        self.periode = code
        for c, b in self.boutons_periode.items():
            actif = c == code
            b.config(bg=theme.BLEU if actif else theme.BLANC, fg=theme.BLANC if actif else theme.FONCE,
                     activebackground=theme.BLEU if actif else theme.FOND)
        self.debut, self.fin = stats_service.periode(code)
        self.lbl_dates.config(text="" if code == "jour" else
                              get_text("stats_from_to").format(debut=_jj_mm(self.debut), fin=_jj_mm(self.fin)))
        # Un seul jour : le graphique par jour n'aurait qu'une barre -> on montre les heures
        self.vue = "heure" if code == "jour" else self.vue
        self._maj_tuiles()
        self._maj_produits()
        self.choisir_vue(self.vue)

    def choisir_vue(self, vue):
        if vue == "jour" and self.periode == "jour":
            vue = "heure"
        self.vue = vue
        for v, b in self.boutons_vue.items():
            actif = v == vue
            b.config(bg=theme.FONCE if actif else theme.FOND, fg=theme.BLANC if actif else theme.FONCE,
                     activebackground=theme.FONCE if actif else theme.BORDURE,
                     state="disabled" if (v == "jour" and self.periode == "jour") else "normal")
        if vue == "jour":
            self.titre_graphique.config(text=get_text("stats_chart_by_day"))
            points = []
            for jour, comptoir, credit in stats_service.ventes_par_jour(self.debut, self.fin):
                lignes = [_jj_mm(jour), format_currency(comptoir + credit),
                          f"{get_text('stats_tip_counter')}: {format_currency(comptoir)}"]
                if credit:
                    lignes.append(f"{get_text('stats_tip_credit')}: {format_currency(credit)}")
                points.append((_jj_mm(jour), comptoir + credit, lignes))
        else:
            self.titre_graphique.config(text=get_text("stats_chart_by_hour"))
            heures = stats_service.ventes_par_heure(self.debut, self.fin)
            debut, fin = min([6, *heures]), max([21, *heures])
            points = []
            for h in range(debut, fin + 1):
                montant, n = heures.get(h, (0, 0))
                lignes = [f"{h:02d}:00 - {(h + 1) % 24:02d}:00", format_currency(montant),
                          get_text("stats_tip_sales").format(n=n)]
                points.append((f"{h:02d}", montant, lignes))
        self.graphique.afficher(points, get_text("stats_no_data"))

    def _maj_tuiles(self):
        r = stats_service.resume(self.debut, self.fin)
        ca, ventes, depenses, solde = (self.tuiles[k] for k in ("ca", "ventes", "depenses", "solde"))
        ca[1].config(text=format_currency(r['chiffre_affaires']))
        ca[2].config(text=get_text("stats_revenue_detail").format(credit=format_currency(r['credit'])))
        ventes[1].config(text=_compte(r['nb_ventes']))
        ventes[2].config(text=get_text("stats_average_basket").format(montant=format_currency(r['panier_moyen'])))
        depenses[1].config(text=format_currency(r['depenses']))
        depenses[2].config(text=get_text("stats_losses_detail").format(montant=format_currency(r['pertes'])))
        s = r['solde_caisse']
        # signe collé au nombre (sinon il part de l'autre côté en arabe)
        solde[1].config(text=("+" if s > 0 else "") + format_currency(s), fg=theme.VERT if s >= 0 else theme.ROUGE)

    def _maj_produits(self):
        vider(self.arbre)
        for i, (nom, qte, montant) in enumerate(stats_service.meilleurs_produits(self.debut, self.fin), 1):
            self.arbre.insert("", "end", values=(format_currency(montant), _compte(qte), nom, i))
