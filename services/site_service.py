# Fichier: services/site_service.py
# Rôle: Lien avec le site patpa.space, dans son coin à part « /caisse » (séparé du jeu) :
#   - « 🐞 Signaler un problème » : envoie le message de la boulangerie (et, si elle le veut, le
#     journal des erreurs) à l'équipe, qui le lit sur patpa.space/caisse/problemes ;
#   - mises à jour : patpa.space/static/caisse/version.json annonce la dernière version
#     (numéro, nouveautés, fichier, empreinte SHA-256). Si elle est plus récente, l'admin voit
#     « Mettre à jour » : téléchargement, vérification de l'empreinte, sauvegarde de la base,
#     puis un petit programme attend la fermeture de la caisse, remplace les fichiers du
#     programme et la relance. Le dossier data/ (base, sauvegardes, réglages) n'est jamais touché.
#   - chaque version est SIGNÉE avec une clé secrète qui reste sur l'ordinateur du développeur
#     (jamais sur le site) : même si quelqu'un prenait le contrôle du site, la caisse refuserait
#     d'installer une version qui n'a pas cette signature.
#
# Rien de personnel ne part : ni la base (ventes, clients), ni les mots de passe, ni de nom.

import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile

import config
import translations
from services import journal_service

# CAISSE_SITE : adresse d'essai (le développeur teste sans le vrai site).
SITE = os.environ.get("CAISSE_SITE", "https://www.patpa.space").rstrip("/")
AGENT = "caisse-boulangerie"
RACINE = config.BASE_DIR
ERREURS = (urllib.error.URLError, OSError, ValueError, KeyError, zipfile.BadZipFile)

# Clé publique (Ed25519) qui vérifie la signature des versions. La clé secrète qui va avec est
# chez le développeur : %USERPROFILE%\.caisse-boulangerie\cle_signature_privee.pem (publier.py).
CLE_PUBLIQUE = bytes.fromhex("3b06f967502c0f5a575a8d677829c8c28e3920753c4bfc5f5fabd78aa87593a9")


def signature_valide(contenu, signature_b64, cle_publique=None):
    """True si `contenu` a bien été signé par la clé secrète du développeur."""
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        Ed25519PublicKey.from_public_bytes(cle_publique or CLE_PUBLIQUE).verify(base64.b64decode(signature_b64), contenu)
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def version(racine=RACINE):
    try:
        with open(os.path.join(racine, "VERSION"), encoding="utf-8") as f:
            return f.read().strip() or "0"
    except OSError:
        return "0"


def numero(v):
    """« 1.10.2 » -> (1, 10, 2) pour comparer des versions."""
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0,)


def copie_de_developpement(racine=RACINE):
    """La copie du développeur (avec git) se met à jour avec git, jamais par le site."""
    return os.path.isdir(os.path.join(racine, ".git"))


MAX_INFO = 64 * 1024                 # version.json
MAX_ARCHIVE = 100 * 1024 * 1024      # zip téléchargé
MAX_DECOMPRESSE = 300 * 1024 * 1024  # zip une fois décompressé


def _lire(url, timeout=15, max_octets=MAX_INFO):
    """Lit une adresse, mais jamais plus de max_octets (un site piraté ne peut pas remplir le disque)."""
    requete = urllib.request.Request(url, headers={"User-Agent": AGENT, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(requete, timeout=timeout) as reponse:
        contenu = reponse.read(max_octets + 1)
    if len(contenu) > max_octets:
        raise ValueError(f"réponse trop grande ({url})")
    return contenu


# ---------------------------------------------------------------------------
# Signaler un problème
# ---------------------------------------------------------------------------
def signaler_probleme(message, avec_journal=True):
    """Envoie le signalement. Renvoie (True, "") ou (False, raison à montrer)."""
    message = (message or "").strip()
    if not message:
        return False, translations.get_text("report_empty")
    corps = {"message": message[:2000], "version": version(), "langue": translations.current_language,
             "ordinateur": journal_service.description_ordinateur()[:200]}
    if avec_journal:
        corps["journal"] = journal_service.lire(40_000)
    requete = urllib.request.Request(f"{SITE}/caisse/api/probleme", data=json.dumps(corps).encode("utf-8"),
                                     method="POST", headers={"Content-Type": "application/json", "User-Agent": AGENT})
    try:
        with urllib.request.urlopen(requete, timeout=20) as reponse:
            json.load(reponse)
        return True, ""
    except urllib.error.HTTPError as e:
        if e.code == 429:
            return False, translations.get_text("report_too_many")
        return False, translations.get_text("report_failed").format(raison=e.code)
    except (urllib.error.URLError, OSError, ValueError):
        return False, translations.get_text("site_unreachable")


# ---------------------------------------------------------------------------
# Mises à jour
# ---------------------------------------------------------------------------
def verifier(racine=RACINE):
    """Les infos de la nouvelle version si elle est plus récente que celle-ci, sinon None."""
    if copie_de_developpement(racine):
        return None
    try:
        info = json.loads(_lire(f"{SITE}/static/caisse/version.json"))
    except ERREURS:
        return None
    if not isinstance(info, dict) or not info.get("fichier") or not info.get("sha256"):
        return None
    return info if numero(info.get("version")) > numero(version(racine)) else None


def _python_console():
    exe = sys.executable
    console = os.path.join(os.path.dirname(exe), "python.exe")
    return console if os.path.exists(console) else exe


def preparer(info, racine=RACINE, progres=lambda texte: None):
    """Télécharge, vérifie et décompresse la nouvelle version dans maj/neuf.
    Renvoie None si tout va bien, sinon le message d'erreur à montrer."""
    t = translations.get_text
    dossier_maj = os.path.join(racine, "maj")
    neuf = os.path.join(dossier_maj, "neuf")
    try:
        os.makedirs(dossier_maj, exist_ok=True)
        nom = os.path.basename(str(info["fichier"]))        # jamais de « ../ » venu du site
        progres(t("update_downloading").format(version=info["version"]))
        contenu = _lire(f"{SITE}/static/caisse/{nom}", timeout=120, max_octets=MAX_ARCHIVE)
        if not signature_valide(contenu, info.get("signature")):
            journal_service.noter(f"Mise à jour {info.get('version')} refusée : signature absente ou fausse")
            return t("update_unsigned")
        if hashlib.sha256(contenu).hexdigest() != info["sha256"]:
            return t("update_corrupt")
        archive = os.path.join(dossier_maj, nom)
        with open(archive, "wb") as f:
            f.write(contenu)
        if os.path.exists(neuf):
            shutil.rmtree(neuf)
        progres(t("update_unpacking"))
        with zipfile.ZipFile(archive) as z:
            for membre in z.namelist():
                chemin = os.path.realpath(os.path.join(neuf, membre))
                if not chemin.startswith(os.path.realpath(neuf) + os.sep) or membre.split("/")[0] == "data":
                    return t("update_corrupt")            # rien hors du dossier, jamais data/
            if sum(m.file_size for m in z.infolist()) > MAX_DECOMPRESSE:
                return t("update_corrupt")
            z.extractall(neuf)
        if not os.path.exists(os.path.join(neuf, "main.py")) or not os.path.exists(os.path.join(neuf, "VERSION")):
            return t("update_incomplete")
        avant = _contenu(os.path.join(racine, "requirements.txt"))
        apres = _contenu(os.path.join(neuf, "requirements.txt"))
        if apres and apres != avant:
            progres(t("update_installing_tools"))
            resultat = subprocess.run([_python_console(), "-m", "pip", "install", "-q", "--disable-pip-version-check",
                                       "--no-warn-script-location", "-r", os.path.join(neuf, "requirements.txt")],
                                      capture_output=True, text=True,
                                      creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if resultat.returncode != 0:
                journal_service.noter("pip a échoué pendant la mise à jour : "
                                      + journal_service.nettoyer(resultat.stderr[-2000:]))
                return t("update_tools_failed")
    except ERREURS as e:
        journal_service.noter(f"Mise à jour {info.get('version')} : téléchargement impossible ({e!r})")
        return t("update_download_failed")
    return None


def _contenu(chemin):
    try:
        with open(chemin, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


# Petit programme lancé à part : il attend la fermeture de la caisse, range l'ancienne
# version dans maj/ancien, copie la nouvelle par-dessus (sauf data/) et relance la caisse.
REMPLACER = r'''
import os, shutil, subprocess, sys, time
pid, racine, python = int(sys.argv[1]), sys.argv[2], sys.argv[3]
if os.name == "nt":
    import ctypes
    noyau = ctypes.windll.kernel32
    for _ in range(600):                       # au plus 60 s
        h = noyau.OpenProcess(0x100000, False, pid)   # SYNCHRONIZE
        if not h:
            break
        fini = noyau.WaitForSingleObject(h, 100) == 0
        noyau.CloseHandle(h)
        if fini:
            break
time.sleep(0.5)
neuf, ancien = os.path.join(racine, "maj", "neuf"), os.path.join(racine, "maj", "ancien")
shutil.rmtree(ancien, ignore_errors=True)
copies = []
try:
    for dossier, _, fichiers in os.walk(neuf):
        relatif = os.path.relpath(dossier, neuf)
        if relatif.split(os.sep)[0] in ("data", "maj"):
            continue
        for nom in fichiers:
            cible = os.path.normpath(os.path.join(racine, relatif, nom))
            if os.path.exists(cible):           # l'ancien fichier est gardé dans maj/ancien
                garde = os.path.normpath(os.path.join(ancien, relatif, nom))
                os.makedirs(os.path.dirname(garde), exist_ok=True)
                shutil.copy2(cible, garde)
            copies.append(cible)
            os.makedirs(os.path.dirname(cible), exist_ok=True)
            shutil.copy2(os.path.join(dossier, nom), cible)
    shutil.rmtree(neuf, ignore_errors=True)
except OSError:
    # remise en état : on remet les anciens fichiers
    for cible in copies:
        garde = os.path.join(ancien, os.path.relpath(cible, racine))
        if os.path.exists(garde):
            shutil.copy2(garde, cible)
if "--sans-relance" not in sys.argv:
    subprocess.Popen([python, os.path.join(racine, "main.py")], cwd=racine)
'''


def appliquer(racine=RACINE, relancer=True):
    """Sauvegarde la base, puis lance le remplacement. La caisse doit se fermer juste après."""
    from services.backup_service import sauvegarder
    sauvegarder("avant_mise_a_jour")
    journal_service.noter(f"Mise à jour : la version {version(os.path.join(racine, 'maj', 'neuf'))} remplace {version(racine)}")
    script = os.path.join(racine, "maj", "remplacer.py")
    with open(script, "w", encoding="utf-8") as f:
        f.write(REMPLACER)
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    arguments = [_python_console(), script, str(os.getpid()), racine,
                 pythonw if os.path.exists(pythonw) else sys.executable]
    if not relancer:
        arguments.append("--sans-relance")
    return subprocess.Popen(arguments, cwd=racine, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
