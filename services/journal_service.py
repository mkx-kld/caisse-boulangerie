# Fichier: services/journal_service.py
# Rôle: Journal des erreurs du programme (data/journal_erreurs.txt).
#
#   Toute erreur imprévue (dans un écran, dans un fil à part, au démarrage) y est écrite avec
#   l'heure et le détail technique. Ce journal part avec « 🐞 Signaler un problème » (si la
#   boulangerie le veut) pour que l'équipe trouve la cause. Il ne contient jamais la base :
#   ni ventes, ni clients, ni mots de passe.
#   Taille limitée : au-delà de 300 Ko, l'ancien journal est renommé et un nouveau commence.

import logging
import logging.handlers
import os
import platform
import sys
import threading

import config

TAILLE_MAX = 300_000
_journal = logging.getLogger("caisse")


def fichier_journal():
    return os.path.join(os.path.dirname(config.DB_PATH), "journal_erreurs.txt")


def installer(app=None):
    """Branche le journal sur toutes les erreurs imprévues. `app` : la fenêtre Tk principale."""
    chemin = fichier_journal()
    if not any(getattr(h, "baseFilename", None) == os.path.abspath(chemin) for h in _journal.handlers):
        try:
            os.makedirs(os.path.dirname(chemin), exist_ok=True)
            gestion = logging.handlers.RotatingFileHandler(chemin, maxBytes=TAILLE_MAX, backupCount=1, encoding="utf-8")
            gestion.setFormatter(logging.Formatter("%(asctime)s  %(levelname)s  %(message)s", "%Y-%m-%d %H:%M:%S"))
            _journal.addHandler(gestion)
            _journal.setLevel(logging.INFO)
        except OSError:
            pass    # disque plein ou dossier protégé : la caisse marche quand même

    def erreur_python(type_, valeur, trace):
        _journal.error("Erreur imprévue", exc_info=(type_, valeur, trace))
        sys.__excepthook__(type_, valeur, trace)
    sys.excepthook = erreur_python

    def erreur_fil(args):
        _journal.error(f"Erreur dans le fil « {args.thread.name if args.thread else '?'} »",
                       exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
    threading.excepthook = erreur_fil

    if app is not None:
        def erreur_ecran(type_, valeur, trace):
            _journal.error("Erreur dans un écran", exc_info=(type_, valeur, trace))
            sys.__excepthook__(type_, valeur, trace)
            if getattr(app, "sur_erreur", None):
                app.sur_erreur()
        app.report_callback_exception = erreur_ecran


def fermer():
    """Ferme le fichier du journal et remet les erreurs comme avant (tests, changement de base)."""
    for gestion in list(_journal.handlers):
        _journal.removeHandler(gestion)
        gestion.close()
    sys.excepthook = sys.__excepthook__
    threading.excepthook = threading.__excepthook__


def noter(message):
    """Ligne d'information (ex. « mise à jour 1.0.1 installée »)."""
    _journal.info(message)


def noter_erreur(message):
    """Erreur attrapée par le programme, avec son détail technique."""
    _journal.error(message, exc_info=True)


def lire(caracteres_max=40_000):
    """La fin du journal (le plus récent), pour un signalement."""
    morceaux = []
    for chemin in (fichier_journal() + ".1", fichier_journal()):
        try:
            with open(chemin, encoding="utf-8", errors="replace") as f:
                morceaux.append(f.read())
        except OSError:
            pass
    return nettoyer("".join(morceaux)[-caracteres_max:])


def nettoyer(texte):
    """Retire du journal ce qui pourrait être personnel avant de l'envoyer :
    nom de la session Windows (dans les chemins), identifiants ou paramètres dans les adresses,
    adresses e-mail, mots de passe ou clés écrits par une bibliothèque."""
    import re
    dossier_perso = os.path.expanduser("~")
    for forme in {dossier_perso, dossier_perso.replace("\\", "/")}:
        if len(forme) > 3:
            texte = re.sub(re.escape(forme), "%USERPROFILE%", texte, flags=re.IGNORECASE)
    texte = re.sub(r"(?i)\b(users|utilisateurs)([\\/])[^\\/\s\"']+", r"\1\2…", texte)
    texte = re.sub(r"(?i)\b([a-z][a-z0-9+.-]*://)[^/\s@]+@", r"\1…@", texte)       # https://nom:secret@…
    texte = re.sub(r"(?i)\b([a-z][a-z0-9+.-]*://[^\s?\"']+)\?[^\s\"']*", r"\1?…", texte)  # paramètres d'adresse
    texte = re.sub(r"(?i)\b(authorization|cookie|set-cookie|x-[\w-]*key)\s*:\s*[^\n]+", r"\1: …", texte)
    texte = re.sub(r"(?i)\bbearer\s+\S+", "Bearer …", texte)
    texte = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "…@…", texte)                      # e-mails
    texte = re.sub(r"(?i)([\"']?)\b(pass(?:word|wd)?|pwd|mot_de_passe|mdp|token|secret|api[_-]?key|cle|cl[ée]_\w+)\b"
                   r"\1(\s*[=:]\s*)[\"']?[^\s\"',}]+[\"']?", r"\1\2\1\3…", texte)
    return texte


def description_ordinateur():
    """Windows, Python : utile pour comprendre un bug, sans rien de personnel."""
    return f"{platform.platform()} · Python {platform.python_version()}"
