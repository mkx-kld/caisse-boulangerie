# Fichier: security.py
# Rôle: Hachage et vérification des mots de passe utilisateurs.
# Un mot de passe ne doit JAMAIS être stocké ni comparé en clair.
#
# Utilise bcrypt s'il est installé (recommandé). Si bcrypt n'est pas
# disponible, on retombe sur hashlib (PBKDF2-HMAC-SHA256) avec un sel
# aléatoire propre à chaque utilisateur.

import hashlib
import os
import re

try:
    import bcrypt
    _HAS_BCRYPT = True
except ImportError:
    _HAS_BCRYPT = False

_PBKDF2_ITERATIONS = 260_000

# Un hash bcrypt commence toujours par "$2a$", "$2b$" ou "$2y$".
_BCRYPT_RE = re.compile(r"^\$2[aby]\$")
# Format de secours : "sel_hex(32 car.)$hash_hex(64 car.)"
_PBKDF2_RE = re.compile(r"^[0-9a-f]{32}\$[0-9a-f]{64}$")


def hash_password(password):
    """Retourne un hash sûr du mot de passe (bcrypt si disponible, sinon PBKDF2+sel)."""
    if _HAS_BCRYPT:
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    sel = os.urandom(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), sel, _PBKDF2_ITERATIONS)
    return f"{sel.hex()}${digest.hex()}"


def verify_password(password, stored_hash):
    """Vérifie un mot de passe en clair contre un hash stocké (bcrypt ou PBKDF2)."""
    if not stored_hash:
        return False

    if _BCRYPT_RE.match(stored_hash):
        if not _HAS_BCRYPT:
            return False
        try:
            return bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8'))
        except ValueError:
            return False

    if _PBKDF2_RE.match(stored_hash):
        sel_hex, digest_hex = stored_hash.split('$', 1)
        sel = bytes.fromhex(sel_hex)
        digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), sel, _PBKDF2_ITERATIONS)
        return digest.hex() == digest_hex

    return False


def is_hashed(value):
    """Indique si `value` est déjà un hash reconnu (bcrypt ou PBKDF2), pas un mot de passe en clair."""
    if not value:
        return False
    return bool(_BCRYPT_RE.match(value) or _PBKDF2_RE.match(value))
