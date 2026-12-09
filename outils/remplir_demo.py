# Fichier: outils/remplir_demo.py
# Rôle: Crée une base de DÉMONSTRATION remplie de fausses données réalistes, pour voir
#       comment le programme se comporte avec beaucoup d'historique (statistiques, crédits...).
#
#   python outils/remplir_demo.py      -> crée (ou recrée) data/demo/demo.db
#   python main.py --demo              -> ouvre le programme sur cette base
#
# La VRAIE base (data/caisse.db) et ses sauvegardes ne sont jamais touchées :
# la démo a son propre dossier (data/demo/) et ses propres sauvegardes.
#
# Contenu : 45 produits (pain, viennoiserie, pâtisserie, gâteaux traditionnels, boissons),
# matières premières, ventes jour par jour depuis le 1er janvier de l'année dernière
# (heures de pointe, vendredi, Ramadan, Aïd, été, croissance d'une année sur l'autre),
# clients à crédit (restaurants, café, cantine, voisins) avec leurs paiements, fournisseurs,
# salaires, loyer, factures, invendus et une clôture de caisse par jour.

import contextlib
import io
import os
import random
import sqlite3
import sys
from datetime import date, datetime, timedelta

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
sys.argv.append("--demo")          # config.DB_PATH pointe alors sur la base de démo
import config  # noqa: E402
from database.init_db import init_db  # noqa: E402

assert config.DEMO and config.DB_PATH.endswith("demo.db"), "sécurité : on ne remplit jamais la vraie base"

random.seed(2026)
MAINTENANT = datetime.now().replace(microsecond=0)
DEBUT = date(MAINTENANT.year - 1, 1, 1)
FONDS = 5000
ADMIN, ALI, FATIMA = 1, 2, 3

# --------------------------------------------------------------------------- catalogue
# (nom, catégorie, prix de vente, prix d'achat, origine, popularité)
PRODUITS = [
    ("باقيت", "خبز", 15, 9, "local", 100), ("باقيت كبيرة", "خبز", 25, 15, "local", 25),
    ("خبز الدار", "خبز", 40, 22, "local", 22), ("خبز كامل", "خبز", 30, 18, "local", 12),
    ("خبز الشعير", "خبز", 35, 20, "local", 8), ("كسرة", "خبز", 50, 25, "local", 10),
    ("خبز صغير", "خبز", 10, 6, "local", 18), ("خبز بالزيتون", "خبز", 45, 25, "local", 6),
    ("كرواسون", "معجنات", 40, 20, "local", 40), ("كرواسون باللوز", "معجنات", 70, 38, "local", 10),
    ("خبز بالشوكولاطة", "معجنات", 50, 26, "local", 28), ("بريوش", "معجنات", 60, 30, "local", 15),
    ("مسمن", "معجنات", 35, 15, "local", 20), ("بغرير", "معجنات", 30, 12, "local", 8),
    ("حلزون بالزبيب", "معجنات", 55, 28, "local", 9), ("كرواسون بالجبن", "معجنات", 60, 32, "local", 7),
    ("حلوى الشوكولاطة", "حلويات", 80, 40, "local", 12), ("ترانش فريز", "حلويات", 90, 45, "local", 7),
    ("ميلفاي", "حلويات", 70, 35, "local", 9), ("إكلير", "حلويات", 60, 30, "local", 9),
    ("تارت الليمون", "حلويات", 80, 40, "local", 6), ("تيراميسو", "حلويات", 120, 60, "local", 5),
    ("مادلين", "حلويات", 20, 9, "local", 12), ("كوكيز", "حلويات", 30, 13, "local", 10),
    ("كعكة عيد ميلاد", "حلويات", 1800, 850, "local", 1), ("قاطو بالفواكه", "حلويات", 2200, 1000, "local", 1),
    ("باسبوسة", "حلويات", 50, 22, "local", 6),
    ("مقروط", "حلويات تقليدية", 40, 18, "local", 6), ("بقلاوة", "حلويات تقليدية", 120, 60, "local", 3),
    ("قلب اللوز", "حلويات تقليدية", 60, 25, "local", 3), ("زلابية", "حلويات تقليدية", 50, 20, "local", 2),
    ("صامصة", "حلويات تقليدية", 45, 20, "local", 3), ("دزيريات", "حلويات تقليدية", 80, 40, "local", 2),
    ("تشاراك", "حلويات تقليدية", 70, 35, "local", 2), ("غريبية", "حلويات تقليدية", 30, 12, "local", 4),
    ("مشوك", "حلويات تقليدية", 60, 30, "local", 2),
    ("قهوة", "مشروبات", 50, 15, "local", 30), ("شاي بالنعناع", "مشروبات", 40, 10, "local", 10),
    ("حليب (لتر)", "مشروبات", 70, 55, "achete", 14), ("عصير برتقال", "مشروبات", 120, 80, "achete", 6),
    ("مشروب غازي", "مشروبات", 100, 70, "achete", 9), ("ماء معدني", "مشروبات", 40, 25, "achete", 10),
    ("لبن (لتر)", "مشروبات", 80, 60, "achete", 5),
]
# Matières premières (type « consommation » : achetées, jamais vendues au comptoir)
MATIERES = [("فرينة (كغ)", 60), ("سميد (كغ)", 70), ("سكر (كغ)", 100), ("زبدة (كغ)", 900), ("خميرة (كغ)", 300),
            ("شوكولاطة (كغ)", 1200), ("بيض (30 حبة)", 600), ("لوز (كغ)", 2400), ("عسل (كغ)", 1500)]
# Quantité achetée chaque semaine (min, max)
ACHAT_SEMAINE = {"فرينة (كغ)": (250, 400), "سميد (كغ)": (30, 60), "سكر (كغ)": (40, 80), "زبدة (كغ)": (8, 18),
                 "خميرة (كغ)": (2, 5), "شوكولاطة (كغ)": (2, 6), "بيض (30 حبة)": (5, 12), "لوز (كغ)": (1, 4),
                 "عسل (كغ)": (1, 3)}
CATEGORIES = ["خبز", "معجنات", "حلويات", "حلويات تقليدية", "مشروبات", "مواد أولية"]

EMPLOYES = [("محمد بن علي", "خباز رئيسي", 55000, "2019-03-01", "+300"), ("يوسف قاسمي", "خباز", 42000, "2021-09-15", "+120"),
            ("سليمة براهيمي", "حلوانية", 48000, "2020-02-01", "-40"),   # certificat périmé -> rappel au démarrage
            ("أمينة سعيدي", "بائعة", 32000, "2023-06-01", "+12"),       # bientôt à renouveler
            ("رشيد مزيان", "عامل نظافة", 25000, "2022-01-10", "+200")]

# Clients à crédit : (nom, téléphone, type, prix spéciaux {produit: prix})
CLIENTS_PRO = [("مطعم الأمل", "0550 12 34 56", {"باقيت": 13, "خبز الدار": 35}),
               ("مقهى النخيل", "0661 22 33 44", {"كرواسون": 34, "خبز بالشوكولاطة": 42, "باقيت": 14}),
               ("فندق الواحة", "0770 98 76 54", {"باقيت": 13, "كرواسون": 35, "بريوش": 52}),
               ("مطعم مدرسة النور", "0555 47 47 10", {"بريوش": 45, "خبز صغير": 8})]
VOISINS = [("عمي الطاهر", "0662 10 20 30"), ("خالتي زهرة", "0551 44 55 66"), ("السيد كريم", "0770 11 22 33"),
           ("نادية (الطابق 2)", "0560 33 22 11"), ("الحاج مصطفى", "0661 77 88 99"), ("سمير الميكانيكي", "0552 90 80 70")]
FOURNISSEURS = [("مطاحن الجنوب", "0550 00 11 22", ["فرينة (كغ)", "سميد (كغ)"]),
                ("ملبنة الصفاء", "0661 00 33 44", ["زبدة (كغ)", "بيض (30 حبة)"]),
                ("موزع المواد الغذائية", "0770 00 55 66", ["سكر (كغ)", "خميرة (كغ)", "شوكولاطة (كغ)", "لوز (كغ)", "عسل (كغ)"])]

# --------------------------------------------------------------------------- calendrier
RAMADAN = [(date(2025, 3, 1), date(2025, 3, 29)), (date(2026, 2, 18), date(2026, 3, 19))]
FERME = {date(2025, 3, 30), date(2025, 3, 31), date(2025, 6, 6), date(2025, 6, 7),
         date(2026, 3, 20), date(2026, 3, 21), date(2026, 5, 27), date(2026, 5, 28)}   # Aïd : boutique fermée
HEURES = {6: 6, 7: 14, 8: 13, 9: 8, 10: 5, 11: 6, 12: 9, 13: 6, 14: 3, 15: 3, 16: 5, 17: 10, 18: 11, 19: 7, 20: 3}
HEURES_RAMADAN = {9: 2, 10: 3, 11: 4, 12: 5, 13: 6, 14: 8, 15: 11, 16: 15, 17: 17, 18: 12, 21: 6, 22: 4}
TRADITIONNELS = {"مقروط", "بقلاوة", "قلب اللوز", "زلابية", "صامصة", "دزيريات", "تشاراك", "غريبية", "مشوك"}
GATEAUX_AID = {"مقروط", "بقلاوة", "دزيريات", "تشاراك", "غريبية", "مشوك"}


def en_ramadan(j):
    return next(((d, f) for d, f in RAMADAN if d <= j <= f), None)


def vacances_scolaires(j):
    return j.month in (7, 8) or (j.month == 6 and j.day > 20) or (j.month == 12 and j.day > 20) or \
        (j.month == 1 and j.day < 3) or (j.month == 3 and 20 <= j.day <= 31) or (j.month == 4 and j.day < 5)


def poids_produits(j):
    """Popularité de chaque produit ce jour-là (saisons, Ramadan, Aïd, été)."""
    ram = en_ramadan(j)
    poids = []
    for nom, cat, prix, _, _, pop in PRODUITS:
        p = pop
        if ram:
            if nom in TRADITIONNELS:
                p *= 6
            if nom in ("خبز الدار", "كسرة", "حليب (لتر)", "لبن (لتر)"):
                p *= 2.5
            if nom in ("قهوة", "شاي بالنعناع"):
                p *= 0.3
            if (ram[1] - j).days < 10 and nom in GATEAUX_AID:     # derniers jours : gâteaux de l'Aïd
                p *= 4
        if j.month in (6, 7, 8):
            if cat == "مشروبات" and nom not in ("قهوة", "شاي بالنعناع"):
                p *= 2.2
            if nom in ("كعكة عيد ميلاد", "قاطو بالفواكه", "ترانش فريز"):     # saison des mariages
                p *= 1.8
        if j.month in (12, 1, 2) and nom in ("قهوة", "شاي بالنعناع"):
            p *= 1.4
        poids.append(p)
    return poids


def nombre_de_ventes(j):
    annees = (j - DEBUT).days / 365
    n = 85 * (1 + 0.17 * annees)                       # la boutique grandit
    n *= {4: 1.2, 5: 1.08, 3: 1.05}.get(j.weekday(), 1)  # vendredi, samedi, jeudi
    if en_ramadan(j):
        n *= 1.35
    if j.month == 8:
        n *= 0.82
    return max(10, int(n * random.uniform(0.85, 1.15)))


def quantite(nom, cat):
    if nom in ("كعكة عيد ميلاد", "قاطو بالفواكه"):
        return 1
    if cat == "خبز":
        return random.choices([1, 2, 3, 4, 5, 6, 10], [30, 30, 15, 10, 6, 6, 3])[0]
    if cat in ("حلويات", "حلويات تقليدية"):
        return random.choices([1, 2, 3, 4, 6, 10, 12], [30, 25, 12, 12, 10, 6, 5])[0]
    return random.choices([1, 2, 3, 4], [55, 25, 12, 8])[0]


# --------------------------------------------------------------------------- remplissage
def main():
    os.makedirs(config.DOSSIER_DEMO, exist_ok=True)
    if os.path.exists(config.DB_PATH):
        os.remove(config.DB_PATH)
    with contextlib.redirect_stdout(io.StringIO()):
        init_db()
    c = sqlite3.connect(config.DB_PATH)
    c.execute("UPDATE users SET doit_changer_mdp = 0")     # démo : pas de changement de mot de passe imposé

    for nom in CATEGORIES:
        c.execute("INSERT INTO categories (nom) VALUES (?)", (nom,))
    cat_id = {n: i for i, n in c.execute("SELECT id, nom FROM categories")}
    prod_id, prix_de = {}, {}
    for nom, cat, prix, achat, origine, _ in PRODUITS:
        stock = random.choice([random.randint(25, 160), random.randint(25, 160), random.randint(0, 6)])
        prod_id[nom] = c.execute(
            "INSERT INTO produits (nom, prix_achat, prix, stock, categorie_id, type, origine, gere_en_stock, mode_gestion) "
            "VALUES (?, ?, ?, ?, ?, 'vente', ?, 1, ?)",
            (nom, achat, prix, stock, cat_id[cat], origine, "permanent" if origine == "achete" else "quotidien")).lastrowid
        prix_de[nom] = prix
    for nom, achat in MATIERES:
        prod_id[nom] = c.execute(
            "INSERT INTO produits (nom, prix_achat, prix, stock, categorie_id, type, origine, gere_en_stock, mode_gestion) "
            "VALUES (?, ?, ?, ?, ?, 'consommation', 'achete', 1, 'permanent')",
            (nom, achat, achat, random.randint(3, 80), cat_id["مواد أولية"])).lastrowid

    for nom, poste, salaire, embauche, certif in EMPLOYES:
        c.execute("INSERT INTO employes (nom, poste, salaire, date_embauche, date_certificat) VALUES (?, ?, ?, ?, ?)",
                  (nom, poste, salaire, embauche, (MAINTENANT.date() + timedelta(days=int(certif))).isoformat()))

    partenaires = {}
    for nom, tel, prix in CLIENTS_PRO:
        pid = c.execute("INSERT INTO partenaires (nom, telephone, type_partenaire, mode_paiement, solde_credit) "
                        "VALUES (?, ?, 'client_pro', 'crédit', 0)", (nom, tel)).lastrowid
        partenaires[nom] = pid
        for produit, p in prix.items():
            c.execute("INSERT INTO partenaire_prix (partenaire_id, produit_id, prix_special) VALUES (?, ?, ?)",
                      (pid, prod_id[produit], p))
    for nom, tel in VOISINS:
        partenaires[nom] = c.execute("INSERT INTO partenaires (nom, telephone, type_partenaire, mode_paiement, solde_credit) "
                                     "VALUES (?, ?, 'client_particulier', 'crédit', 0)", (nom, tel)).lastrowid
    for nom, tel, _ in FOURNISSEURS:
        partenaires[nom] = c.execute("INSERT INTO partenaires (nom, telephone, type_partenaire, mode_paiement, solde_credit) "
                                     "VALUES (?, ?, 'fournisseur', 'crédit', 0)", (nom, tel)).lastrowid

    PRIX_SPECIAUX = {nom: prix for nom, _, prix in CLIENTS_PRO}
    solde = {pid: 0.0 for pid in partenaires.values()}      # client : ce qu'il doit ; fournisseur : négatif = on lui doit
    ventes, details, livraisons, transactions, entrees, clotures = [], [], [], [], [], []
    vente_id = 0
    noms = [p[0] for p in PRODUITS]
    cats = {p[0]: p[1] for p in PRODUITS}

    caisse = {"dispo": 0.0}      # argent dans la caisse aujourd'hui (fond + ventes + paiements reçus - sorties)
    a_payer = []                 # sorties d'argent prévues : payées seulement quand la caisse le permet

    def trans(desc, montant, quand, type_t, vendeur, partenaire=None):
        transactions.append((desc, round(montant, 2), quand, type_t, vendeur, partenaire))
        if type_t not in ("Perte Invendus", "Consommation"):
            caisse["dispo"] += montant

    def prevoir(desc, montant, type_t, partenaire=None, partiel=False):
        """Une dépense à payer dès que la caisse le permet (partiel : un acompte est possible)."""
        a_payer.append([desc, montant, type_t, partenaire, partiel])

    def livrer(client, quand, lignes):
        pid = partenaires[client]
        prix_speciaux = PRIX_SPECIAUX.get(client, {})
        total = 0
        for produit, q in lignes:
            p = prix_speciaux.get(produit, prix_de[produit])
            livraisons.append((pid, prod_id[produit], q, p, round(q * p, 2), quand))
            total += q * p
        solde[pid] += total

    def payer_client(client, montant, quand, vendeur):
        pid = partenaires[client]
        montant = round(min(montant, solde[pid]), -1)
        if montant <= 0:
            return
        solde[pid] -= montant
        trans(f"دفعة زبون: {client}", montant, quand, "Paiement Client", vendeur, pid)

    j = DEBUT
    while j <= MAINTENANT.date():
        aujourdhui = j == MAINTENANT.date()
        jour_iso = j.isoformat()

        def quand(h, m=None):
            return f"{jour_iso} {h:02d}:{random.randint(0, 59) if m is None else m:02d}:{random.randint(0, 59):02d}"

        def avant_maintenant(h):
            return not aujourdhui or h < MAINTENANT.hour

        caisse["dispo"] = FONDS
        if j not in FERME:
            # ---- ventes au comptoir
            heures = HEURES_RAMADAN if en_ramadan(j) else HEURES
            poids = poids_produits(j)
            for _ in range(nombre_de_ventes(j)):
                h = random.choices(list(heures), list(heures.values()))[0]
                if not avant_maintenant(h):
                    continue
                vente_id += 1
                total = 0
                for nom in set(random.choices(noms, poids, k=random.choices([1, 2, 3, 4], [45, 32, 15, 8])[0])):
                    q = quantite(nom, cats[nom])
                    details.append((vente_id, prod_id[nom], q, prix_de[nom]))
                    total += q * prix_de[nom]
                vendeur = ALI if h < 14 else FATIMA
                ventes.append((vente_id, total, quand(h), vendeur))
                caisse["dispo"] += total

            # ---- livraisons à crédit (le matin)
            if avant_maintenant(8):
                if j.weekday() != 4:
                    livrer("مطعم الأمل", quand(7), [("باقيت", random.randint(80, 150)), ("خبز الدار", random.randint(5, 15))])
                livrer("مقهى النخيل", quand(6), [("كرواسون", random.randint(20, 40)), ("خبز بالشوكولاطة", random.randint(10, 25)),
                                                 ("باقيت", random.randint(20, 40))])
                if j.weekday() in (0, 2, 5):
                    livrer("فندق الواحة", quand(7), [("باقيت", random.randint(60, 120)), ("كرواسون", random.randint(30, 60)),
                                                     ("بريوش", random.randint(10, 30))])
                if j.weekday() in (6, 0, 1, 2, 3) and not vacances_scolaires(j):
                    livrer("مطعم مدرسة النور", quand(7), [("بريوش", random.randint(120, 180)), ("خبز صغير", random.randint(100, 200))])
            for voisin in VOISINS:
                if random.random() < 0.12:
                    h = random.choice([8, 12, 17, 18])
                    if avant_maintenant(h):
                        livrer(voisin[0], quand(h), [(random.choice(["باقيت", "خبز الدار", "حليب (لتر)", "كرواسون"]),
                                                      random.randint(1, 6))])

            # ---- paiements des clients pros : chacun son jour en début de mois, parfois une partie seulement
            jours_paie = {"مطعم الأمل": 2, "مقهى النخيل": 3, "فندق الواحة": 4, "مطعم مدرسة النور": 5}
            for client, jour_paie in jours_paie.items():
                if j.day == jour_paie and avant_maintenant(10):
                    part = 1.0 if random.random() < 0.6 else random.uniform(0.6, 0.9)
                    payer_client(client, solde[partenaires[client]] * part, quand(9), ALI)
            for voisin, _ in VOISINS:
                pid = partenaires[voisin]
                if solde[pid] > 300 and random.random() < 0.08 and avant_maintenant(18):
                    payer_client(voisin, solde[pid] * random.choice([0.5, 1.0]), quand(18), FATIMA)

            # ---- achats chez les fournisseurs (à crédit) et paiements
            if j.weekday() == 6 and avant_maintenant(9):
                for fournisseur, _, matieres in FOURNISSEURS:
                    pid = partenaires[fournisseur]
                    for matiere in matieres:
                        q = random.randint(*ACHAT_SEMAINE[matiere])
                        if en_ramadan(j) and matiere in ("سميد (كغ)", "عسل (كغ)", "لوز (كغ)", "زبدة (كغ)"):
                            q *= 2          # gâteaux traditionnels
                        pu = dict(MATIERES)[matiere]
                        entrees.append((prod_id[matiere], q, pu, q * pu, quand(8), ADMIN, pid))
                        solde[pid] -= q * pu
            # acompte à chaque fournisseur, chacun son jour (lundi, mercredi, jeudi)
            for jour_semaine, (fournisseur, _, _) in zip((0, 2, 3), FOURNISSEURS):
                pid = partenaires[fournisseur]
                deja_prevu = any(a[3] == pid for a in a_payer)
                if j.weekday() == jour_semaine and -solde[pid] > 0 and not deja_prevu:
                    prevoir(f"دفع لمورد: {fournisseur}", round(-solde[pid] * random.uniform(0.6, 0.85), -2),
                            "Paiement Fournisseur", pid, partiel=True)
            # boissons achetées au marché, payées comptant
            if j.weekday() == 1 and avant_maintenant(9):
                for boisson in ("مشروب غازي", "ماء معدني", "عصير برتقال", "حليب (لتر)", "لبن (لتر)"):
                    q = random.randint(12, 36)
                    pu = next(p[3] for p in PRODUITS if p[0] == boisson)
                    entrees.append((prod_id[boisson], q, pu, q * pu, quand(8), ADMIN, None))
                    trans(f"شراء: {q} × {boisson}", -q * pu, quand(8), "Achat Produit", ADMIN)

            # ---- salaires, loyer, factures : prévus, puis payés quand il y a assez d'argent en caisse
            if j.day == 1:
                for nom, _, salaire, _, _ in EMPLOYES:
                    prevoir(f"دفع راتب: {nom}", salaire, "Salaire")
            if j.day == 7:
                prevoir("كراء المحل", 45000, "Dépense Manuelle")
            if j.day == 15 and j.month % 2 == 0:
                prevoir("فاتورة الكهرباء والغاز", random.randint(18000, 32000), "Dépense Manuelle")
            if j.day == 20:
                prevoir("مواد التنظيف", random.randint(2000, 4500), "Dépense Manuelle")
            if random.random() < 0.01:
                prevoir("صيانة الفرن", random.randint(5000, 15000), "Dépense Manuelle")

            # Le soir, on paie ce qu'on peut sans vider la caisse (on garde le fond de caisse)
            if avant_maintenant(20):
                for dette in list(a_payer):
                    desc, montant, type_t, pid, partiel = dette
                    libre = caisse["dispo"] - FONDS
                    if montant > libre:
                        if not partiel or libre < 5000:
                            continue
                        montant = (libre // 1000) * 1000          # acompte avec ce qu'il y a
                    trans(desc, -montant, quand(20, random.randint(0, 25)), type_t, ADMIN, pid)
                    if pid:
                        solde[pid] += montant
                    dette[1] -= montant
                    if dette[1] <= 0:
                        a_payer.remove(dette)

            # ---- fin de journée : invendus et clôture (pas aujourd'hui : la journée n'est pas finie)
            if not aujourdhui:
                for nom in ("باقيت", "خبز الدار", "كرواسون"):
                    if random.random() < 0.6:
                        q = random.randint(2, 15)
                        trans(f"خسارة غير المباع: {q} × {nom}", -q * prix_de[nom], quand(20, 30), "Perte Invendus", FATIMA)

        j += timedelta(days=1)

    # ---- écriture
    c.executemany("INSERT INTO ventes (id, total, date_vente, vendeur_id) VALUES (?, ?, ?, ?)", ventes)
    c.executemany("INSERT INTO details_vente (vente_id, produit_id, quantite, prix_unitaire) VALUES (?, ?, ?, ?)", details)
    c.executemany("INSERT INTO livraisons_clients (partenaire_id, produit_id, quantite, prix_vente_unitaire, montant_total, "
                  "date_livraison) VALUES (?, ?, ?, ?, ?, ?)", livraisons)
    c.executemany("INSERT INTO transactions (description, montant, date, type_transaction, vendeur_id, partenaire_id) "
                  "VALUES (?, ?, ?, ?, ?, ?)", transactions)
    c.executemany("INSERT INTO stock_entries (produit_id, quantite_ajoutee, prix_achat_unitaire, cout_total, date_ajout, "
                  "user_id, partenaire_id) VALUES (?, ?, ?, ?, ?, ?, ?)", entrees)
    for pid, s in solde.items():
        c.execute("UPDATE partenaires SET solde_credit = ? WHERE id = ?", (round(s, 2), pid))

    # ---- une clôture de caisse par jour ouvert (calculée comme le fait le programme)
    lignes = c.execute("""
        SELECT d, SUM(v), SUM(e), SUM(s), SUM(p) FROM (
            SELECT date(date_vente) d, total v, 0 e, 0 s, 0 p FROM ventes
            UNION ALL SELECT date(date), 0, CASE WHEN montant > 0 AND type_transaction NOT IN ('Perte Invendus','Consommation') THEN montant ELSE 0 END,
                   CASE WHEN montant < 0 AND type_transaction NOT IN ('Perte Invendus','Consommation') THEN montant ELSE 0 END,
                   CASE WHEN type_transaction IN ('Perte Invendus','Consommation') THEN montant ELSE 0 END FROM transactions
        ) WHERE d < ? GROUP BY d ORDER BY d""", (MAINTENANT.date().isoformat(),)).fetchall()
    for jour, v, e, s, p in lignes:
        if not v:
            continue
        attendu = round(FONDS + v + e + s, 2)
        ecart = random.choices([0, -200, -100, -50, -20, 20, 50, 100], [80, 2, 4, 5, 3, 3, 2, 1])[0]
        clotures.append((f"{jour} 20:{random.randint(40, 59)}:00", "journee", FATIMA, FONDS, round(v, 2), round(e, 2),
                         round(s, 2), round(p, 2), attendu, attendu + ecart, ecart))
    c.executemany("INSERT INTO clotures (date_cloture, type_cloture, vendeur_id, fonds_de_caisse, total_ventes, encaissements, "
                  "total_depenses, pertes, montant_attendu, montant_compte, ecart) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                  clotures)
    c.commit()

    ca = c.execute("SELECT SUM(total) FROM ventes").fetchone()[0] + c.execute("SELECT SUM(montant_total) FROM livraisons_clients").fetchone()[0]
    print(f"Base de démo créée : {config.DB_PATH}")
    print(f"  {len(PRODUITS)} produits + {len(MATIERES)} matières premières, du {DEBUT} à aujourd'hui")
    print(f"  {len(ventes):,} ventes ({len(details):,} lignes), {len(livraisons):,} livraisons à crédit, "
          f"{len(transactions):,} opérations, {len(clotures):,} clôtures")
    print(f"  chiffre d'affaires total : {ca:,.0f} DA")
    print("Pour l'ouvrir : python main.py --demo   (admin / admin, ali / 1234, fatima / 1234)")
    c.close()


if __name__ == "__main__":
    main()
