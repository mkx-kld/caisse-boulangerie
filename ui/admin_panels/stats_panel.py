# Fichier: ui/admin_panels/stats_panel.py
# Rôle: Page « الإحصائيات » (admin), en forme de calendrier :
#       on choisit une vue (jour, mois, année, toutes les années), on recule ou avance avec ← →
#       (aussi loin qu'il y a des ventes), et on clique sur une barre pour l'ouvrir
#       (une année -> ses mois -> ses jours -> ses heures).
#       Chaque chiffre est comparé à la même période de l'année d'avant
#       (au même jour de la semaine précédente pour la vue « jour »).
#       Les calculs sont dans services/stats_service.py (testés) ; ici, seulement l'affichage.

import math
import tkinter as tk
from datetime import date, timedelta

import theme
from services import stats_service as st
from translations import get_text, droite_a_gauche
from ui.components.style import carte, tableau, titre, vider
from utils import format_currency, nombre_simple

# Deux séries au maximum : cette période (bleu du programme) et l'an dernier (orange).
# Couleurs vérifiées : lisibles sur fond blanc et distinctes pour les daltoniens.
COULEUR_ACTUELLE = theme.BLEU
COULEUR_PASSEE = "#d9731a"
SURVOL = {COULEUR_ACTUELLE: "#2176bd", COULEUR_PASSEE: "#b35c10"}
GRILLE = theme.BORDURE


def _mois(n):
    return get_text("stats_months").split(",")[n - 1]


def _jour_semaine(d):
    return get_text("stats_weekdays").split(",")[d.weekday()]


def _jj_mm(d):
    return f"{d.day:02d}/{d.month:02d}"


def _compte(n):
    """Quantité avec la virgule des milliers (1,397), décimales seulement si besoin (2.5)."""
    return f"{int(n):,}" if float(n).is_integer() else nombre_simple(n)


def _evolution(v, hausse_bonne=True):
    """(« ▲ 12% », couleur) ; vert quand c'est une bonne nouvelle (pour les dépenses : quand elles baissent)."""
    if v is None:
        return "", theme.TEXTE_DISCRET
    if v == 0:
        return "= 0%", theme.TEXTE_DISCRET
    bon = (v > 0) == hausse_bonne
    return f"{'▲' if v > 0 else '▼'} {abs(v)}%", theme.VERT if bon else theme.ROUGE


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
    Histogramme sur un Canvas, une ou deux séries côte à côte.
    points  : liste de (étiquette sous les barres, [valeur par série], [lignes de l'infobulle]).
    couleurs: une couleur par série ; la DERNIÈRE série est la principale (sa plus haute valeur est écrite).
    clic    : fonction(index) appelée quand on clique sur une colonne (ou None).
    """
    MARGE_G, MARGE_D, MARGE_H, MARGE_B = 82, 16, 30, 34

    def __init__(self, parent):
        super().__init__(parent, bg=theme.BLANC, highlightthickness=0)
        self.points, self.couleurs, self.message_vide, self.clic, self.survol = [], [COULEUR_ACTUELLE], "", None, None
        self.bind("<Configure>", lambda e: self.redessiner())
        self.bind("<Motion>", self._mouvement)
        self.bind("<Leave>", lambda e: self._survoler(None))
        self.bind("<Button-1>", self._clic)

    def afficher(self, points, couleurs, message_vide, clic=None):
        self.points, self.couleurs, self.message_vide, self.clic, self.survol = points, couleurs, message_vide, clic, None
        self.config(cursor="hand2" if clic else "crosshair")
        self.redessiner()

    def _zone(self):
        return self.MARGE_G, self.MARGE_H, self.winfo_width() - self.MARGE_D, self.winfo_height() - self.MARGE_B

    def _bande(self):
        x0, _, x1, _ = self._zone()
        return (x1 - x0) / max(len(self.points), 1)

    def redessiner(self):
        self.delete("all")
        x0, y0, x1, y1 = self._zone()
        if x1 - x0 < 50 or y1 - y0 < 50:
            return
        maximum = max((v for _, valeurs, _ in self.points for v in valeurs), default=0)
        if maximum <= 0:
            self.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=self.message_vide,
                             font=(theme.POLICE, 14), fill=theme.TEXTE_DISCRET)
            return

        # Graduations : lignes fines et discrètes, chiffres ronds
        pas = _pas_rond(maximum)
        echelle = (y1 - y0) / (pas * math.ceil(maximum / pas))
        for k in range(math.ceil(maximum / pas) + 1):
            y = y1 - k * pas * echelle
            self.create_line(x0, y, x1, y, fill=GRILLE, width=1)
            self.create_text(x0 - 8, y, text=_compte(k * pas),
                             anchor="e", font=(theme.POLICE, 10), fill=theme.TEXTE_DISCRET)

        # Barres : fines (24 px max), séparées de 2 px, bout arrondi, posées sur la ligne de base
        n = len(self.couleurs)
        bande = self._bande()
        largeur = max(2, min(24, (bande * 0.7 - 2 * (n - 1)) / n))
        groupe = n * largeur + 2 * (n - 1)
        tous_les = max(1, math.ceil(50 / bande))        # étiquettes du bas sans chevauchement
        for i, (etiquette, valeurs, _) in enumerate(self.points):
            cx = x0 + bande * (i + 0.5)
            for s, valeur in enumerate(valeurs):
                if valeur > 0:
                    xa = cx - groupe / 2 + s * (largeur + 2)
                    self._barre(xa, y1 - valeur * echelle, xa + largeur, y1, self.couleurs[s], (f"b{i}", f"s{s}"))
            if i % tous_les == 0:
                self.create_text(cx, y1 + 16, text=etiquette, font=(theme.POLICE, 10), fill=theme.TEXTE_DISCRET)

        # Une seule valeur écrite : la plus haute de la série principale
        p = n - 1
        i_max = max(range(len(self.points)), key=lambda i: self.points[i][1][p])
        v_max = self.points[i_max][1][p]
        if v_max > 0:
            cx = x0 + bande * (i_max + 0.5) - groupe / 2 + p * (largeur + 2) + largeur / 2
            self.create_text(cx, y1 - v_max * echelle - 12, text=format_currency(v_max),
                             font=(theme.POLICE, 10, "bold"), fill=theme.FONCE, tags="max")
        self._survoler(self.survol, force=True)

    def _barre(self, xa, ya, xb, yb, couleur, tags):
        r = min(4, (xb - xa) / 2, (yb - ya) / 2)
        opts = dict(fill=couleur, outline="", tags=tags)
        if r < 1:
            self.create_rectangle(xa, ya, xb, yb, **opts)
            return
        self.create_rectangle(xa, ya + r, xb, yb, **opts)                 # corps, carré en bas
        self.create_rectangle(xa + r, ya, xb - r, ya + r, **opts)
        self.create_oval(xa, ya, xa + 2 * r, ya + 2 * r, **opts)            # coins arrondis en haut
        self.create_oval(xb - 2 * r, ya, xb, ya + 2 * r, **opts)

    def _index(self, e):
        x0, y0, x1, y1 = self._zone()
        if not self.points or not (x0 <= e.x <= x1 and y0 - 20 <= e.y <= y1 + 30):
            return None
        return min(len(self.points) - 1, int((e.x - x0) / self._bande()))

    def _mouvement(self, e):
        self._survoler(self._index(e))

    def _clic(self, e):
        i = self._index(e)
        if i is not None and self.clic:
            self.clic(i)

    def _survoler(self, i, force=False):
        if i == self.survol and not force:
            return
        self.delete("survol")
        for s, c in enumerate(self.couleurs):
            self.itemconfigure(f"s{s}", fill=c)
        self.survol = i
        if i is None or i >= len(self.points) or not self.find_withtag("all"):
            return
        x0, y0, x1, y1 = self._zone()
        bande = self._bande()
        fond = self.create_rectangle(x0 + bande * i, y0 - 10, x0 + bande * (i + 1), y1, fill=theme.FOND, outline="",
                                     tags="survol")
        self.tag_lower(fond)
        for s, c in enumerate(self.couleurs):
            for item in self.find_withtag(f"b{i}"):
                if f"s{s}" in self.gettags(item):
                    self.itemconfigure(item, fill=SURVOL.get(c, c))

        # Infobulle : à côté de la colonne, toujours dans le cadre
        texte = self.create_text(0, 0, text="\n".join(self.points[i][2]), font=(theme.POLICE, 11), fill=theme.FONCE,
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
        self.mode = "mois"
        self.ref = date.today()
        self.affichage = "graphique"      # ou "tableau"
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._entete()
        self._tuiles()
        self._bas()

    # ------------------------------------------------------------------ construction
    def _entete(self):
        haut = tk.Frame(self, bg=theme.FOND)
        haut.grid(row=0, column=0, sticky="ew", padx=20, pady=(10, 4))
        titre(haut, get_text("stats_title"), 22, fond=theme.FOND).pack(side="right")

        # Choix de la vue : يوم / شهر / سنة / كل السنوات
        vues = tk.Frame(haut, bg=theme.BLANC, highlightthickness=1, highlightbackground=theme.BORDURE)
        vues.pack(side="right", padx=(0, 18))
        self.boutons_mode = {}
        for mode in st.MODES:                       # « يوم » le plus à droite
            b = tk.Button(vues, text=get_text(f"stats_mode_{mode}"), font=(theme.POLICE, 12, "bold"), relief="flat",
                          bd=0, padx=14, pady=2, cursor="hand2", command=lambda m=mode: self.choisir_mode(m))
            b.pack(side="right")
            self.boutons_mode[mode] = b

        # Revenir à aujourd'hui, tout à gauche
        tk.Button(haut, text=get_text("stats_today"), font=(theme.POLICE, 12, "bold"), relief="flat", bd=0,
                  bg=theme.BLANC, fg=theme.BLEU, activebackground=theme.FOND, highlightthickness=1,
                  highlightbackground=theme.BORDURE, padx=14, pady=2, cursor="hand2",
                  command=self.aller_aujourdhui).pack(side="left")

        # ← période → : le temps va de gauche (passé) à droite (futur), comme sur le graphique.
        # Flèches ← →, pas ◀ ▶ (affichés en emoji) ni < > (inversés par Windows dans un texte arabe).
        nav = tk.Frame(haut, bg=theme.FOND)
        nav.pack(side="left", padx=12)
        style_fleche = dict(font=("Arial", 15, "bold"), relief="flat", bd=0, bg=theme.BLANC, fg=theme.FONCE,
                            activebackground=theme.FOND, disabledforeground=theme.BORDURE, width=3, cursor="hand2",
                            highlightthickness=1, highlightbackground=theme.BORDURE)
        self.btn_avant = tk.Button(nav, text="←", command=lambda: self.deplacer(-1), **style_fleche)
        self.lbl_periode = tk.Label(nav, font=(theme.POLICE, 15, "bold"), bg=theme.FOND, fg=theme.FONCE, width=20)
        self.btn_apres = tk.Button(nav, text="→", command=lambda: self.deplacer(1), **style_fleche)
        # Dans les deux langues : ← (passé) à gauche, → (futur) à droite.
        # En français l'écran est retourné (ui/components/sens.py) : on les range dans l'autre ordre.
        ordre = [self.btn_avant, self.lbl_periode, self.btn_apres]
        for w in (ordre if droite_a_gauche() else reversed(ordre)):
            w.pack(side="left", padx=6 if w is self.lbl_periode else 0)

    def _tuiles(self):
        rang = tk.Frame(self, bg=theme.FOND)
        rang.grid(row=1, column=0, sticky="ew", padx=14)
        self.tuiles = {}
        noms = {"ca": "stats_revenue", "ventes": "stats_sales_count", "depenses": "stats_expenses",
                "solde": "stats_cash_balance"}
        for i, cle in enumerate(noms):
            col = 3 - i
            rang.columnconfigure(col, weight=1, uniform="t")
            c = carte(rang)
            c.grid(row=0, column=col, sticky="nsew", padx=6, pady=5)
            tk.Label(c, text=get_text(noms[cle]), font=(theme.POLICE, 12, "bold"), bg=theme.BLANC,
                     fg=theme.TEXTE_DISCRET, anchor="e").pack(fill="x", padx=16, pady=(8, 0))
            valeur = tk.Label(c, font=(theme.POLICE, 21, "bold"), bg=theme.BLANC, fg=theme.FONCE, anchor="e")
            valeur.pack(fill="x", padx=16)
            ligne = tk.Frame(c, bg=theme.BLANC)
            ligne.pack(fill="x", padx=16)
            evolution = tk.Label(ligne, font=(theme.POLICE, 12, "bold"), bg=theme.BLANC)
            evolution.pack(side="right")
            comparaison = tk.Label(ligne, font=(theme.POLICE, 10), bg=theme.BLANC, fg=theme.TEXTE_DISCRET)
            comparaison.pack(side="right", padx=(0, 6))
            detail = tk.Label(c, font=(theme.POLICE, 10), bg=theme.BLANC, fg=theme.TEXTE_DISCRET, anchor="e")
            detail.pack(fill="x", padx=16, pady=(0, 8))
            self.tuiles[cle] = dict(valeur=valeur, evolution=evolution, comparaison=comparaison, detail=detail)
        self.tuiles["solde"]["detail"].config(text=get_text("stats_cash_balance_detail"))

    def _bas(self):
        bas = tk.Frame(self, bg=theme.FOND)
        bas.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 12))
        bas.rowconfigure(0, weight=1)
        bas.columnconfigure(0, weight=3)
        bas.columnconfigure(1, weight=2)

        # À droite : produits les plus vendus sur la période
        droite = carte(bas)
        droite.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)
        droite.rowconfigure(1, weight=1)
        droite.columnconfigure(0, weight=1)
        titre(droite, get_text("stats_top_products"), 16, anchor="e").grid(row=0, column=0, sticky="ew", padx=16, pady=(8, 4))
        cadre, self.arbre = tableau(droite, [("montant", get_text("stats_col_amount"), 120),
                                             ("qte", get_text("stats_col_qty"), 70),
                                             ("nom", get_text("stats_col_product"), 170),
                                             ("rang", get_text("stats_col_rank"), 36)], hauteur=6)
        self.arbre.column("rang", anchor="center", stretch=False)
        self.arbre.heading("rang", anchor="center")
        cadre.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        # À gauche : graphique (ou tableau des mêmes chiffres)
        gauche = carte(bas)
        gauche.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        gauche.rowconfigure(1, weight=1)
        gauche.columnconfigure(0, weight=1)
        ligne = tk.Frame(gauche, bg=theme.BLANC)
        ligne.grid(row=0, column=0, sticky="ew", padx=16, pady=(8, 0))
        self.titre_graphique = titre(ligne, "", 15)
        self.titre_graphique.pack(side="right")
        self.legende = tk.Frame(ligne, bg=theme.BLANC)
        self.legende.pack(side="right", padx=(0, 14))
        self.boutons_affichage = {}
        for cle, texte in (("tableau", "stats_tab_table"), ("graphique", "stats_tab_chart")):
            b = tk.Button(ligne, text=get_text(texte), font=(theme.POLICE, 11, "bold"),
                          relief="flat", bd=0, padx=12, pady=0, cursor="hand2",
                          command=lambda c=cle: self.choisir_affichage(c))
            b.pack(side="left", padx=(0, 4))
            self.boutons_affichage[cle] = b
        self.lbl_astuce = tk.Label(ligne, font=(theme.POLICE, 10), bg=theme.BLANC, fg=theme.TEXTE_DISCRET)
        self.lbl_astuce.pack(side="left", padx=8)

        self.graphique = GraphiqueBarres(gauche)
        self.graphique.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)
        self.cadre_tableau, self.arbre_periodes = tableau(gauche, [("evol", get_text("stats_col_change"), 80),
                                                                   ("avant", "", 130), ("actuel", "", 130),
                                                                   ("periode", get_text("stats_col_period"), 150)])
        self.arbre_periodes.tag_configure("hausse", foreground=theme.VERT)
        self.arbre_periodes.tag_configure("baisse", foreground=theme.ROUGE)
        self.arbre_periodes.bind("<Double-1>", self._ouvrir_ligne)

    # ------------------------------------------------------------------ navigation
    def charger_donnees(self):
        self._rafraichir()

    def choisir_mode(self, mode):
        self.mode = mode
        self._rafraichir()

    def aller_aujourdhui(self):
        self.ref = date.today()
        self._rafraichir()

    def deplacer(self, pas):
        self.ref = st.decaler(self.mode, self.ref, pas)
        self._rafraichir()

    def ouvrir(self, mode, ref):
        """Clic sur une barre : on descend d'un niveau (année -> mois -> jour)."""
        self.mode, self.ref = mode, ref
        self._rafraichir()

    def choisir_affichage(self, cle):
        self.affichage = cle
        for c, b in self.boutons_affichage.items():
            actif = c == cle
            b.config(bg=theme.FONCE if actif else theme.FOND, fg=theme.BLANC if actif else theme.FONCE,
                     activebackground=theme.FONCE if actif else theme.BORDURE)
        if cle == "graphique":
            self.cadre_tableau.grid_remove()
            self.graphique.grid()
        else:
            self.graphique.grid_remove()
            self.cadre_tableau.grid(row=1, column=0, sticky="nsew", padx=12, pady=(4, 12))

    def _nom_periode(self, mode, debut):
        if mode == "jour":
            return f"{_jour_semaine(debut)} {debut.day} {_mois(debut.month)} {debut.year}"
        if mode == "mois":
            return f"{_mois(debut.month)} {debut.year}"
        if mode == "annee":
            return get_text("stats_year").format(annee=debut.year)
        return get_text("stats_all_years")

    def _rafraichir(self):
        aujourdhui = date.today()
        self.debut, self.fin = st.bornes(self.mode, self.ref)
        d, f = self.debut.isoformat(), self.fin.isoformat()

        for m, b in self.boutons_mode.items():
            actif = m == self.mode
            b.config(bg=theme.BLEU if actif else theme.BLANC, fg=theme.BLANC if actif else theme.FONCE,
                     activebackground=theme.BLEU if actif else theme.FOND)
        self.lbl_periode.config(text=self._nom_periode(self.mode, self.debut))

        # Flèches : pas avant la première vente, pas après aujourd'hui
        premiere = st.premiere_date() or aujourdhui
        avant_ok = self.mode != "tout" and st.bornes(self.mode, st.decaler(self.mode, self.ref, -1))[1] >= premiere
        apres_ok = self.mode != "tout" and st.bornes(self.mode, st.decaler(self.mode, self.ref, 1))[0] <= aujourdhui
        for b, ok in ((self.btn_avant, avant_ok), (self.btn_apres, apres_ok)):
            b.config(state="normal" if ok else "disabled", cursor="hand2" if ok else "arrow")

        self._maj_tuiles(d, f)
        self._maj_produits(d, f)
        self._maj_graphique()
        self.choisir_affichage(self.affichage)

    # ------------------------------------------------------------------ contenus
    def _maj_tuiles(self, d, f):
        r = st.resume(d, f)
        comp = st.periode_comparaison(self.mode, self.debut, self.fin)
        avant = st.resume(comp[0].isoformat(), comp[1].isoformat()) if comp else None
        if comp is None:
            texte_comp = ""
        elif self.mode == "jour":
            texte_comp = get_text("stats_compare_week")
        elif self.fin > date.today():       # période en cours : comparée à la même période de l'an dernier
            texte_comp = get_text("stats_compare_same").format(annee=comp[0].year)
        else:
            texte_comp = get_text("stats_compare_with").format(periode=self._nom_periode(self.mode, comp[0]))

        def remplir(cle, valeur, champ, hausse_bonne=True, couleur=theme.FONCE):
            t = self.tuiles[cle]
            t["valeur"].config(text=valeur, fg=couleur)
            if avant is None:
                t["evolution"].config(text="")
                t["comparaison"].config(text="")
                return
            v = st.variation(r[champ], avant[champ])
            texte, c = _evolution(v, hausse_bonne)
            t["evolution"].config(text=texte, fg=c)
            t["comparaison"].config(text=texte_comp if v is not None else get_text("stats_no_compare"))

        remplir("ca", format_currency(r['chiffre_affaires']), 'chiffre_affaires')
        remplir("ventes", _compte(r['nb_ventes']), 'nb_ventes')
        remplir("depenses", format_currency(r['depenses']), 'depenses', hausse_bonne=False)
        s = r['solde_caisse']
        # signe collé au nombre (sinon il part de l'autre côté en arabe)
        remplir("solde", ("+" if s > 0 else "") + format_currency(s), 'solde_caisse',
                couleur=theme.VERT if s >= 0 else theme.ROUGE)
        self.tuiles["ca"]["detail"].config(text=get_text("stats_revenue_detail").format(credit=format_currency(r['credit'])))
        self.tuiles["ventes"]["detail"].config(
            text=get_text("stats_average_basket").format(montant=format_currency(r['panier_moyen'])))
        self.tuiles["depenses"]["detail"].config(
            text=get_text("stats_losses_detail").format(montant=format_currency(r['pertes'])))

    def _maj_produits(self, d, f):
        vider(self.arbre)
        for i, (nom, qte, montant) in enumerate(st.meilleurs_produits(d, f), 1):
            self.arbre.insert("", "end", values=(format_currency(montant), _compte(qte), nom, i))

    def _maj_graphique(self):
        """Prépare les points du graphique et les lignes du tableau selon la vue."""
        lignes_tableau = []          # (période, actuel, avant ou None, cible du double-clic ou None)
        couleurs = [COULEUR_ACTUELLE]
        clic = None
        for w in self.legende.winfo_children():
            w.destroy()

        if self.mode == "jour":
            self.titre_graphique.config(text=get_text("stats_chart_by_hour"))
            d = self.debut.isoformat()
            heures = st.ventes_par_heure(d, d)
            points = []
            for h in range(min([6, *heures]), max([21, *heures]) + 1):
                montant, n = heures.get(h, (0, 0))
                periode = f"{h:02d}:00 - {(h + 1) % 24:02d}:00"
                points.append((f"{h:02d}", [montant], [periode, format_currency(montant),
                                                       get_text("stats_tip_sales").format(n=n)]))
                lignes_tableau.append((periode, montant, None, None))

        elif self.mode == "mois":
            self.titre_graphique.config(text=get_text("stats_chart_by_day"))
            points = []
            for jour, comptoir, credit in st.ventes_par_jour(self.debut.isoformat(), self.fin.isoformat()):
                j = date.fromisoformat(jour)
                info = [f"{_jour_semaine(j)} {_jj_mm(j)}", format_currency(comptoir + credit),
                        f"{get_text('stats_tip_counter')}: {format_currency(comptoir)}"]
                if credit:
                    info.append(f"{get_text('stats_tip_credit')}: {format_currency(credit)}")
                points.append((str(j.day), [comptoir + credit], info))
                lignes_tableau.append((f"{_jour_semaine(j)} {_jj_mm(j)}", comptoir + credit, None, ("jour", j)))
            clic = lambda i: self.ouvrir("jour", self.debut + timedelta(days=i))

        elif self.mode == "annee":
            # Chaque mois à côté du même mois de l'année d'avant
            self.titre_graphique.config(text=get_text("stats_chart_by_month"))
            annee = self.debut.year
            cette = st.ventes_par_mois(annee)
            passee = st.ventes_par_mois(annee - 1)
            couleurs = [COULEUR_PASSEE, COULEUR_ACTUELLE]
            points = []
            for (m, c1, k1), (_, c0, k0) in zip(cette, passee):
                actuel, avant = c1 + k1, c0 + k0
                texte, _ = _evolution(st.variation(actuel, avant))
                info = [_mois(m), f"{annee}: {format_currency(actuel)}", f"{annee - 1}: {format_currency(avant)}"]
                if texte:
                    info.append(texte)
                points.append((_mois(m), [avant, actuel], info))
                lignes_tableau.append((_mois(m), actuel, avant, ("mois", date(annee, m, 1))))
            clic = lambda i: self.ouvrir("mois", date(annee, i + 1, 1))
            for couleur, texte in ((COULEUR_ACTUELLE, str(annee)), (COULEUR_PASSEE, str(annee - 1))):
                tk.Frame(self.legende, bg=couleur, width=12, height=12).pack(side="right", padx=(8, 4))
                tk.Label(self.legende, text=texte, font=(theme.POLICE, 11), bg=theme.BLANC,
                         fg=theme.FONCE).pack(side="right")

        else:  # toutes les années
            self.titre_graphique.config(text=get_text("stats_chart_by_year"))
            annees = st.ventes_par_annee()
            points = []
            precedent = None
            for a, comptoir, credit in annees:
                total = comptoir + credit
                points.append((str(a), [total], [str(a), format_currency(total)]))
                lignes_tableau.append((str(a), total, precedent, ("annee", date(a, 1, 1))))
                precedent = total
            clic = lambda i: self.ouvrir("annee", date(annees[i][0], 1, 1))

        self.lbl_astuce.config(text=get_text("stats_click_hint") if clic else "")
        self.graphique.afficher(points, couleurs, get_text("stats_no_data"), clic)

        # Tableau : mêmes chiffres, avec l'évolution quand il y a une comparaison
        vider(self.arbre_periodes)
        self._cibles = {}
        avec_avant = self.mode in ("annee", "tout")
        self.arbre_periodes.heading("actuel", text=str(self.debut.year) if self.mode == "annee" else get_text("stats_col_amount"))
        self.arbre_periodes.heading("avant", text=str(self.debut.year - 1) if self.mode == "annee" else "")
        self.arbre_periodes["displaycolumns"] = ("evol", "avant", "actuel", "periode") if self.mode == "annee" else \
            (("evol", "actuel", "periode") if avec_avant else ("actuel", "periode"))
        for periode, actuel, avant, cible in lignes_tableau:
            v = st.variation(actuel, avant) if avant is not None else None
            texte, _ = _evolution(v)
            tag = ("hausse",) if v and v > 0 else ("baisse",) if v and v < 0 else ()
            iid = self.arbre_periodes.insert("", "end", values=(texte, format_currency(avant or 0) if avant is not None else "",
                                                                 format_currency(actuel), periode), tags=tag)
            self._cibles[iid] = cible

    def _ouvrir_ligne(self, _e):
        sel = self.arbre_periodes.selection()
        cible = self._cibles.get(sel[0]) if sel else None
        if cible:
            self.ouvrir(*cible)
