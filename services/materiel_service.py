# Fichier: services/materiel_service.py
# Rôle: Appareils branchés à la caisse, en USB ou sur un port COM :
#   - imprimante de tickets (ESC/POS) : imprimante Windows (USB) ou port COM ; tiroir-caisse branché dessus
#   - afficheur client (2 lignes de 20 caractères) : port COM (un afficheur USB crée un port COM virtuel)
#   - lecteur de codes-barres : USB (il « tape » le code comme un clavier, rien à régler) ou port COM
#
# Les réglages sont dans la table `parametres` (clés « materiel_... »).
# Rien ici ne doit bloquer une vente : l'impression et l'afficheur travaillent dans un fil à part,
# et leurs erreurs sont remontées à l'écran par messages_en_attente().

import os
import queue
import threading
import time
from datetime import datetime

from database.db_manager import execute_query
import translations
from translations import get_text
from utils import format_currency, nombre_simple

# ---------------------------------------------------------------------------
# Réglages
# ---------------------------------------------------------------------------
AUCUN = ""
PREFIXE_WINDOWS = "windows:"      # « windows:Nom de l'imprimante »  /  « COM3 » pour un port COM
VITESSES = (9600, 19200, 38400, 57600, 115200)
LARGEURS_PAPIER = {"58": 384, "80": 576}     # largeur imprimable en points (203 dpi)

DEFAUTS = {
    "imprimante": AUCUN, "imprimante_vitesse": "9600", "papier": "80",
    "ticket_auto": "1", "tiroir_auto": "0",
    "entete_1": "", "entete_2": "", "pied": "",
    "afficheur": AUCUN, "afficheur_vitesse": "9600",
    "scanner": AUCUN, "scanner_vitesse": "9600",      # AUCUN = lecteur USB (clavier) : toujours actif
}


def lire_reglages():
    reglages = dict(DEFAUTS)
    for cle, valeur in execute_query("SELECT cle, valeur FROM parametres WHERE cle LIKE 'materiel_%'", fetch='all') or []:
        reglages[cle[len("materiel_"):]] = valeur
    return reglages


def enregistrer_reglages(reglages):
    """Garde les réglages, puis relance afficheur et lecteur COM avec les nouveaux ports."""
    for cle, valeur in reglages.items():
        if cle in DEFAUTS:
            if execute_query("INSERT OR REPLACE INTO parametres (cle, valeur) VALUES (?, ?)",
                             ("materiel_" + cle, str(valeur))) is None:
                return False
    _fermer_ports()
    demarrer_scanner_com()
    return True


def ports_com():
    """[(« COM3 », « COM3 — USB-SERIAL CH340 »), ...]"""
    try:
        from serial.tools import list_ports
        return [(p.device, f"{p.device} — {p.description}") for p in sorted(list_ports.comports(), key=lambda p: p.device)]
    except Exception:
        return []


def imprimantes_windows():
    try:
        import win32print
        drapeaux = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
        return [p[2] for p in win32print.EnumPrinters(drapeaux)]
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Envoi des octets (port COM ou imprimante Windows)
# ---------------------------------------------------------------------------
_ports_ouverts = {}
_verrou_ports = threading.Lock()


def _port(nom, vitesse):
    """Port COM ouvert une fois et réutilisé (l'ouvrir à chaque fois ralentirait l'afficheur)."""
    import serial
    with _verrou_ports:
        port = _ports_ouverts.get(nom)
        if port is None or not port.is_open:
            # serial_for_url accepte « COM3 », et aussi « loop:// » (port de test qui renvoie ce qu'il reçoit)
            port = serial.serial_for_url(nom, baudrate=int(vitesse), timeout=1, write_timeout=60)
            _ports_ouverts[nom] = port
        return port


def _fermer_ports():
    with _verrou_ports:
        for port in _ports_ouverts.values():
            try:
                port.close()
            except Exception:
                pass
        _ports_ouverts.clear()


def _ecrire_com(nom, vitesse, octets):
    try:
        port = _port(nom, vitesse)
        port.write(octets)
        port.flush()
    except Exception:
        # Câble débranché puis rebranché : on rouvre le port une fois
        with _verrou_ports:
            ancien = _ports_ouverts.pop(nom, None)
        if ancien is not None:
            try:
                ancien.close()
            except Exception:
                pass
        port = _port(nom, vitesse)
        port.write(octets)
        port.flush()


def _ecrire_windows(nom_imprimante, octets):
    """Envoie les octets ESC/POS tels quels (mode RAW) à une imprimante installée dans Windows."""
    import win32print
    h = win32print.OpenPrinter(nom_imprimante)
    try:
        win32print.StartDocPrinter(h, 1, ("Ticket", None, "RAW"))
        try:
            win32print.StartPagePrinter(h)
            win32print.WritePrinter(h, octets)
            win32print.EndPagePrinter(h)
        finally:
            win32print.EndDocPrinter(h)
    finally:
        win32print.ClosePrinter(h)


def _envoyer_imprimante(reglages, octets):
    cible = reglages["imprimante"]
    if cible.startswith(PREFIXE_WINDOWS):
        _ecrire_windows(cible[len(PREFIXE_WINDOWS):], octets)
    else:
        _ecrire_com(cible, reglages["imprimante_vitesse"], octets)


# ---------------------------------------------------------------------------
# Travail en arrière-plan + messages pour l'écran
# ---------------------------------------------------------------------------
_travaux = queue.Queue()
_messages = queue.Queue()        # (« erreur » / « info », texte) à montrer à l'écran
_codes_lus = queue.Queue()       # codes-barres lus sur un port COM
_fil = None


def _travailler():
    while True:
        travail, message_erreur = _travaux.get()
        try:
            travail()
        except Exception as e:
            if message_erreur:
                _messages.put(("erreur", f"{get_text(message_erreur)}\n{e}"))
        finally:
            _travaux.task_done()


def attendre_fin():
    """Attend que l'impression et l'afficheur aient fini (utile pour les tests)."""
    _travaux.join()


def _en_arriere_plan(travail, message_erreur=None):
    global _fil
    if _fil is None or not _fil.is_alive():
        _fil = threading.Thread(target=_travailler, daemon=True, name="materiel")
        _fil.start()
    _travaux.put((travail, message_erreur))


def messages_en_attente():
    """Messages d'erreur des appareils, à afficher par l'écran (appelé régulièrement)."""
    sortie = []
    while not _messages.empty():
        sortie.append(_messages.get_nowait())
    return sortie


def codes_lus():
    sortie = []
    while not _codes_lus.empty():
        sortie.append(_codes_lus.get_nowait())
    return sortie


# ---------------------------------------------------------------------------
# Ticket : dessiné en image (l'arabe s'imprime sur toutes les imprimantes ESC/POS)
# ---------------------------------------------------------------------------
_DOSSIER_POLICES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts")


# Polices Windows d'abord : elles contiennent les formes liées des lettres arabes (« présentation »),
# dont l'image du ticket a besoin. Cairo ne les a pas (elle compte sur Windows pour lier les lettres).
_DOSSIER_WINDOWS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
_POLICES_TICKET = {
    False: [os.path.join(_DOSSIER_WINDOWS, "tahoma.ttf"), os.path.join(_DOSSIER_WINDOWS, "arial.ttf"),
            os.path.join(_DOSSIER_POLICES, "Cairo-Regular.ttf")],
    True: [os.path.join(_DOSSIER_WINDOWS, "tahomabd.ttf"), os.path.join(_DOSSIER_WINDOWS, "arialbd.ttf"),
           os.path.join(_DOSSIER_POLICES, "Cairo-Bold.ttf")],
}


def _police(taille, gras=False):
    from PIL import ImageFont
    for chemin in _POLICES_TICKET[gras]:
        try:
            return ImageFont.truetype(chemin, taille)
        except OSError:
            continue
    return ImageFont.load_default()


def _a_l_endroit(texte):
    """Lettres arabes liées et mises dans le bon ordre (Pillow ne le fait pas tout seul)."""
    texte = str(texte)
    if not any("؀" <= c <= "ۿ" for c in texte):
        return texte
    import arabic_reshaper
    from bidi.algorithm import get_display
    return get_display(arabic_reshaper.reshape(texte))


def donnees_ticket(vente_id, recu=None):
    """Tout ce qu'il faut imprimer pour une vente (lu dans la base)."""
    vente = execute_query(
        "SELECT v.id, v.total, v.date_vente, u.username FROM ventes v LEFT JOIN users u ON u.id = v.vendeur_id WHERE v.id = ?",
        (vente_id,), fetch='one')
    if not vente:
        return None
    lignes = execute_query(
        "SELECT p.nom, dv.quantite, dv.prix_unitaire FROM details_vente dv JOIN produits p ON p.id = dv.produit_id "
        "WHERE dv.vente_id = ? ORDER BY dv.id", (vente_id,), fetch='all') or []
    return {"numero": vente[0], "total": vente[1], "date": str(vente[2]).split(".")[0], "vendeur": vente[3] or "",
            "lignes": [(nom, qte, prix) for nom, qte, prix in lignes], "recu": recu}


def dessiner_ticket(donnees, reglages):
    """Image noir et blanc du ticket, à la largeur du papier."""
    from PIL import Image, ImageDraw
    largeur = LARGEURS_PAPIER.get(str(reglages.get("papier")), 576)
    petit = largeur < 500
    f_titre, f_texte, f_gras, f_total = (_police(34 if not petit else 28, True), _police(24 if not petit else 20),
                                        _police(24 if not petit else 20, True), _police(40 if not petit else 32, True))
    marge = 8
    rtl = translations.droite_a_gauche()
    morceaux = []                              # (texte gauche, texte droite, police, centré ?)
    TRAIT = "\x00trait"                        # ligne de séparation dessinée

    def ligne(a_gauche="", a_droite="", police=f_texte, centre=False):
        morceaux.append((a_gauche, a_droite, police, centre))

    if reglages.get("entete_1"):
        ligne(reglages["entete_1"], police=f_titre, centre=True)
    if reglages.get("entete_2"):
        ligne(reglages["entete_2"], centre=True)
    ligne(get_text("ticket_number").format(n=donnees["numero"]), police=f_texte, centre=True)
    ligne(donnees["date"], police=f_texte, centre=True)
    if donnees["vendeur"]:
        ligne(get_text("ticket_seller").format(name=donnees["vendeur"]), centre=True)
    ligne(TRAIT)
    mesure = ImageDraw.Draw(Image.new("1", (1, 1)))
    for nom, qte, prix in donnees["lignes"]:
        detail = f"{nombre_simple(qte)} × {format_currency(prix)}"
        montant = format_currency(prix * qte)
        place = mesure.textlength(_a_l_endroit(nom), font=f_gras) + mesure.textlength(montant, font=f_gras) + 20
        if place <= largeur - 2 * marge:
            # le nom du côté où l'on commence à lire, le montant de l'autre
            ligne(*((montant, nom) if rtl else (nom, montant)), police=f_gras)
            ligne(*(("", detail) if rtl else (detail, "")))
        else:   # nom trop long pour le papier : seul sur sa ligne, le montant passe à la ligne du détail
            ligne(*(("", nom) if rtl else (nom, "")), police=f_gras)
            ligne(*((montant, detail) if rtl else (detail, montant)), police=f_texte)
    ligne(TRAIT)
    total = (format_currency(donnees["total"]), get_text("ticket_total"))
    ligne(*(total if rtl else total[::-1]), police=f_total)
    recu = donnees.get("recu")
    if recu is not None and recu >= donnees["total"]:
        for cle, valeur in (("ticket_received", recu), ("ticket_change", recu - donnees["total"])):
            paire = (format_currency(valeur), get_text(cle))
            ligne(*(paire if rtl else paire[::-1]))
    ligne(" ")
    ligne(reglages.get("pied") or get_text("ticket_thanks"), centre=True)

    # Hauteur de chaque ligne, puis dessin
    hauteurs = [int(police.size * 1.45) for _, _, police, _ in morceaux]
    image = Image.new("1", (largeur, sum(hauteurs) + 20), 1)
    dessin = ImageDraw.Draw(image)
    y = 10
    for (a_gauche, a_droite, police, centre), h in zip(morceaux, hauteurs):
        if a_gauche == TRAIT:
            dessin.line((marge, y + h // 2, largeur - marge, y + h // 2), fill=0, width=2)
            y += h
            continue
        a_gauche, a_droite = _a_l_endroit(a_gauche), _a_l_endroit(a_droite)
        if centre:
            texte = a_gauche or a_droite
            largeur_texte = mesure.textlength(texte, font=police)
            dessin.text(((largeur - largeur_texte) / 2, y), texte, font=police, fill=0)
        else:
            if a_gauche:
                dessin.text((marge, y), a_gauche, font=police, fill=0)
            if a_droite:
                dessin.text((largeur - marge - mesure.textlength(a_droite, font=police), y), a_droite, font=police, fill=0)
        y += h
    return image


def _image_en_escpos(image):
    """Commande ESC/POS « GS v 0 » (image raster), envoyée par bandes pour les petites mémoires."""
    from PIL import ImageOps
    # Pour Pillow un bit à 1 = blanc ; pour l'imprimante un bit à 1 = point noir : on inverse.
    points = ImageOps.invert(image.convert("L")).convert("1")
    largeur, hauteur = points.size
    octets_ligne = (largeur + 7) // 8
    donnees = points.tobytes()                 # chaque ligne complétée jusqu'à un octet entier
    sortie = bytearray()
    bande = 128
    for haut in range(0, hauteur, bande):
        h = min(bande, hauteur - haut)
        sortie += b"\x1dv0\x00" + bytes((octets_ligne % 256, octets_ligne // 256, h % 256, h // 256))
        sortie += donnees[haut * octets_ligne:(haut + h) * octets_ligne]
    return bytes(sortie)


INIT = b"\x1b@"
COUPE = b"\x1bd\x04" + b"\x1dV\x42\x00"        # avance de 4 lignes, puis coupe le papier
TIROIR = b"\x1bp\x00\x19\xfa"                    # impulsion sur le tiroir-caisse (broche 2)


def octets_ticket(donnees, reglages, tiroir=False):
    return INIT + (TIROIR if tiroir else b"") + _image_en_escpos(dessiner_ticket(donnees, reglages)) + COUPE


# ---------------------------------------------------------------------------
# Ce que les écrans appellent
# ---------------------------------------------------------------------------
def imprimante_configuree():
    return bool(lire_reglages()["imprimante"])


def apres_vente(vente_id, recu=None):
    """Après une vente : ticket (si réglé), tiroir (si réglé), monnaie sur l'afficheur."""
    reglages = lire_reglages()
    donnees = donnees_ticket(vente_id, recu)
    if donnees and reglages["afficheur"]:
        if recu is not None and recu >= donnees["total"]:
            afficher(f"TOTAL {_montant_latin(donnees['total'])}", f"RENDU {_montant_latin(recu - donnees['total'])}")
        else:
            afficher("TOTAL", _montant_latin(donnees["total"]))
    if not (donnees and reglages["imprimante"]):
        return
    ticket = reglages["ticket_auto"] == "1"
    tiroir = reglages["tiroir_auto"] == "1"
    if ticket:   # le ticket est dessiné dans le fil à part : la caisse ne ralentit pas
        _en_arriere_plan(lambda: _envoyer_imprimante(reglages, octets_ticket(donnees, reglages, tiroir)), "printer_error")
    elif tiroir:
        _en_arriere_plan(lambda: _envoyer_imprimante(reglages, INIT + TIROIR), "printer_error")


def reimprimer(vente_id):
    reglages = lire_reglages()
    donnees = donnees_ticket(vente_id)
    if donnees and reglages["imprimante"]:
        _en_arriere_plan(lambda: _envoyer_imprimante(reglages, octets_ticket(donnees, reglages)), "printer_error")


def imprimer_essai(reglages):
    """Ticket d'essai avec les réglages de la fenêtre (pas encore enregistrés)."""
    donnees = {"numero": 0, "total": 1250, "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
               "vendeur": get_text("hardware_test"), "recu": 2000,
               "lignes": [(get_text("hardware_test_item"), 2, 25), ("Baguette", 4, 300)]}
    tiroir = reglages.get("tiroir_auto") == "1"
    _en_arriere_plan(lambda: _envoyer_imprimante(reglages, octets_ticket(donnees, reglages, tiroir)), "printer_error")


def ouvrir_tiroir(reglages=None):
    reglages = reglages or lire_reglages()
    if reglages["imprimante"]:
        _en_arriere_plan(lambda: _envoyer_imprimante(reglages, INIT + TIROIR), "printer_error")


# --- Afficheur client ---
# Les afficheurs de caisse ne savent écrire que les lettres latines : on y écrit toujours « TOTAL », « DA ».
LARGEUR_AFFICHEUR = 20


def _montant_latin(valeur):
    return format_currency(valeur).split(" ")[0] + " DA"


def octets_afficheur(ligne1, ligne2=""):
    def propre(texte):
        texte = str(texte)[:LARGEUR_AFFICHEUR]
        return texte.encode("ascii", "replace")
    l1 = propre(ligne1).ljust(LARGEUR_AFFICHEUR)
    l2 = propre(ligne2).rjust(LARGEUR_AFFICHEUR)    # le montant collé à droite
    return b"\x0c" + l1 + l2                          # 0x0C : effacer l'écran et revenir au début


def afficher(ligne1, ligne2="", reglages=None):
    reglages = reglages or lire_reglages()
    port = reglages["afficheur"]
    if port:
        octets = octets_afficheur(ligne1, ligne2)
        _en_arriere_plan(lambda: _ecrire_com(port, reglages["afficheur_vitesse"], octets), "display_error")


_dernier_total = None


def afficher_total(total):
    """Total du panier sur l'afficheur (seulement s'il a changé)."""
    global _dernier_total
    if total == _dernier_total:
        return
    _dernier_total = total
    reglages = lire_reglages()
    if reglages["afficheur"]:
        if total:
            afficher("TOTAL", _montant_latin(total), reglages)
        else:
            afficher("BIENVENUE", "", reglages)


# --- Lecteur de codes-barres ---
def produit_par_code(code):
    """Produit à vendre qui porte ce code-barres : {'id', 'nom', 'prix'} ou None."""
    code = (code or "").strip()
    if not code:
        return None
    p = execute_query("SELECT id, nom, prix FROM produits WHERE code_barre = ? AND type = 'vente'", (code,), fetch='one')
    return {"id": p[0], "nom": p[1], "prix": p[2]} if p else None


def decouper_codes(tampon):
    """Octets reçus du lecteur -> (codes complets, reste pas encore fini). Un code finit par CR et/ou LF."""
    codes = []
    while b"\r" in tampon or b"\n" in tampon:
        fin = min(i for i in (tampon.find(b"\r"), tampon.find(b"\n")) if i >= 0)
        code, tampon = tampon[:fin].decode("ascii", "ignore").strip(), tampon[fin + 1:]
        if code:
            codes.append(code)
    return codes, tampon


_scanner = {"port": None, "arret": None}


def demarrer_scanner_com():
    """Lit les codes envoyés par un lecteur branché sur un port COM (dans un fil à part)."""
    if _scanner["arret"]:
        _scanner["arret"].set()
    reglages = lire_reglages()
    port = reglages["scanner"]
    _scanner["port"] = port or None
    if not port:
        return
    arret = threading.Event()
    _scanner["arret"] = arret

    def lire():
        import serial
        tampon = b""
        while not arret.is_set():
            try:
                with serial.serial_for_url(port, baudrate=int(reglages["scanner_vitesse"]), timeout=0.3) as liaison:
                    while not arret.is_set():
                        codes, tampon = decouper_codes(tampon + liaison.read(64))
                        for code in codes:
                            _codes_lus.put(code)
            except Exception:
                if not arret.is_set():
                    time.sleep(3)      # lecteur débranché : on réessaie sans faire de bruit
    threading.Thread(target=lire, daemon=True, name="scanner").start()
