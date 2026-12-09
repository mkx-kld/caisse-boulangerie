# Fichier: services/auth_service.py
# Rôle: Mots de passe (chiffrés) et gestion des utilisateurs.
#
# Les mots de passe ne sont JAMAIS stockés en clair : on garde seulement une "empreinte"
# (PBKDF2-SHA256 + sel aléatoire). Même en lisant la base, on ne peut pas retrouver le mot de passe.

import hashlib
import hmac
import secrets
import time

from database.db_manager import execute_query

PREFIXE = "pbkdf2_sha256"
ITERATIONS = 200_000
LONGUEUR_MIN = 6
ESSAIS_MAX = 5          # après 5 mauvais mots de passe...
BLOCAGE_SECONDES = 30   # ...le compte est bloqué 30 secondes

# Mots de passe refusés car trop faciles à deviner
TROP_SIMPLES = {"admin", "password", "motdepasse", "azerty", "qwerty", "boulangerie", "123456", "654321", "123123"}

# Essais ratés en mémoire : {nom_utilisateur: (nombre, heure du dernier échec)}
_echecs = {}
ROLES = ("admin", "vendeur")


# --- Empreintes de mots de passe ---
def hacher(mot_de_passe):
    """Calcule l'empreinte d'un mot de passe (format : pbkdf2_sha256$iterations$sel$empreinte)."""
    sel = secrets.token_hex(16)
    empreinte = hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode("utf-8"), bytes.fromhex(sel), ITERATIONS).hex()
    return f"{PREFIXE}${ITERATIONS}${sel}${empreinte}"


def est_hache(valeur):
    return isinstance(valeur, str) and valeur.startswith(PREFIXE + "$")


def verifier_mot_de_passe(mot_de_passe, stocke):
    """Compare un mot de passe tapé avec l'empreinte stockée."""
    if not est_hache(stocke):
        return False
    try:
        _, iterations, sel, empreinte = stocke.split("$")
        calcul = hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode("utf-8"), bytes.fromhex(sel), int(iterations)).hex()
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(calcul, empreinte)


# --- Connexion ---
def secondes_de_blocage(username):
    """Secondes restantes avant de pouvoir réessayer (0 = pas bloqué)."""
    nombre, dernier = _echecs.get((username or "").lower(), (0, 0))
    if nombre < ESSAIS_MAX:
        return 0
    return max(0, int(round(BLOCAGE_SECONDES - (time.monotonic() - dernier))))


def _noter_echec(username):
    cle = (username or "").lower()
    nombre, _ = _echecs.get(cle, (0, 0))
    if nombre >= ESSAIS_MAX:   # blocage terminé : on repart pour une nouvelle série d'essais
        nombre = 0
    _echecs[cle] = (nombre + 1, time.monotonic())


def connecter(username, mot_de_passe):
    """
    Vérifie l'identifiant et le mot de passe.
    Renvoie {'id', 'username', 'role', 'doit_changer'} ou None si c'est faux ou si le compte est bloqué.
    """
    if secondes_de_blocage(username) > 0:
        return None
    row = execute_query(
        "SELECT id, username, password, role, doit_changer_mdp FROM users WHERE username = ?",
        (username,), fetch='one'
    )
    if not row:
        hacher(mot_de_passe)  # même temps de calcul, que l'utilisateur existe ou non
        _noter_echec(username)
        return None
    uid, nom, stocke, role, doit_changer = row
    if not verifier_mot_de_passe(mot_de_passe, stocke):
        _noter_echec(username)
        return None
    _echecs.pop((username or "").lower(), None)
    return {'id': uid, 'username': nom, 'role': role, 'doit_changer': bool(doit_changer)}


# --- Règles d'un nouveau mot de passe ---
def valider_nouveau_mot_de_passe(username, nouveau, ancien=None):
    """Renvoie un message d'erreur, ou None si le mot de passe est acceptable."""
    if len(nouveau) < LONGUEUR_MIN:
        return f"Le mot de passe doit contenir au moins {LONGUEUR_MIN} caractères."
    if nouveau.lower() == username.lower():
        return "Le mot de passe ne doit pas être identique au nom d'utilisateur."
    if ancien is not None and nouveau == ancien:
        return "Le nouveau mot de passe doit être différent de l'ancien."
    if _trop_simple(nouveau):
        return "Ce mot de passe est trop simple."
    return None


def _trop_simple(mdp):
    """Refuse : liste connue, un seul caractère répété (111111), suite (123456, abcdef, 987654)."""
    m = mdp.lower()
    if m in TROP_SIMPLES or len(set(m)) == 1:
        return True
    ecarts = {ord(b) - ord(a) for a, b in zip(m, m[1:])}
    return ecarts in ({1}, {-1})


def changer_mot_de_passe(user_id, ancien, nouveau):
    """L'utilisateur change son propre mot de passe (il doit connaître l'ancien)."""
    row = execute_query("SELECT username, password FROM users WHERE id = ?", (user_id,), fetch='one')
    if not row:
        return False, "Utilisateur introuvable."
    username, stocke = row
    if not verifier_mot_de_passe(ancien, stocke):
        return False, "L'ancien mot de passe est incorrect."
    erreur = valider_nouveau_mot_de_passe(username, nouveau, ancien)
    if erreur:
        return False, erreur
    if execute_query("UPDATE users SET password = ?, doit_changer_mdp = 0 WHERE id = ?", (hacher(nouveau), user_id)) is None:
        return False, "Erreur lors de l'enregistrement."
    return True, "Mot de passe changé."


# --- Gestion des utilisateurs (admin) ---
def lister_utilisateurs():
    return execute_query("SELECT id, username, role, doit_changer_mdp FROM users ORDER BY role, username", fetch='all') or []


def creer_utilisateur(username, mot_de_passe, role):
    """Crée un utilisateur. Il devra changer son mot de passe à la première connexion."""
    username = (username or "").strip()
    if not username:
        return False, "Le nom d'utilisateur est obligatoire."
    if role not in ROLES:
        return False, "Rôle invalide."
    erreur = valider_nouveau_mot_de_passe(username, mot_de_passe)
    if erreur:
        return False, erreur
    if execute_query("SELECT id FROM users WHERE username = ?", (username,), fetch='one'):
        return False, "Ce nom d'utilisateur existe déjà."
    ok = execute_query(
        "INSERT INTO users (username, password, role, doit_changer_mdp) VALUES (?, ?, ?, 1)",
        (username, hacher(mot_de_passe), role)
    )
    return (True, "Utilisateur créé.") if ok else (False, "Erreur lors de la création.")


def reinitialiser_mot_de_passe(user_id, nouveau):
    """L'admin donne un mot de passe provisoire ; l'utilisateur devra le changer à sa connexion."""
    row = execute_query("SELECT username FROM users WHERE id = ?", (user_id,), fetch='one')
    if not row:
        return False, "Utilisateur introuvable."
    erreur = valider_nouveau_mot_de_passe(row[0], nouveau)
    if erreur:
        return False, erreur
    if execute_query("UPDATE users SET password = ?, doit_changer_mdp = 1 WHERE id = ?", (hacher(nouveau), user_id)) is None:
        return False, "Erreur lors de l'enregistrement."
    return True, "Mot de passe réinitialisé."


def supprimer_utilisateur(user_id, utilisateur_connecte_id):
    """Supprime un utilisateur (ses ventes sont gardées). Interdit : soi-même, ou le dernier admin."""
    if str(user_id) == str(utilisateur_connecte_id):
        return False, "Vous ne pouvez pas supprimer votre propre compte."
    row = execute_query("SELECT role FROM users WHERE id = ?", (user_id,), fetch='one')
    if not row:
        return False, "Utilisateur introuvable."
    if row[0] == 'admin':
        nb_admins = execute_query("SELECT COUNT(*) FROM users WHERE role = 'admin'", fetch='one')[0]
        if nb_admins <= 1:
            return False, "Impossible de supprimer le dernier administrateur."
    if execute_query("DELETE FROM users WHERE id = ?", (user_id,)) is None:
        return False, "Erreur lors de la suppression."
    return True, "Utilisateur supprimé."


# --- Migration des anciennes bases (mots de passe en clair) ---
MOTS_DE_PASSE_PAR_DEFAUT = ("admin", "1234")


def migrer_mots_de_passe(cur):
    """
    Appelé au démarrage : chiffre les mots de passe encore stockés en clair.
    Ceux qui étaient des mots de passe par défaut devront être changés à la prochaine connexion.
    """
    cur.execute("SELECT id, password FROM users")
    for uid, mdp in cur.fetchall():
        if est_hache(mdp):
            continue
        doit_changer = 1 if mdp in MOTS_DE_PASSE_PAR_DEFAUT else 0
        cur.execute(
            "UPDATE users SET password = ?, doit_changer_mdp = MAX(doit_changer_mdp, ?) WHERE id = ?",
            (hacher(mdp), doit_changer, uid)
        )
