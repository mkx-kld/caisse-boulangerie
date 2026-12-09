# Fichier: database/db_manager.py
# MODULE CENTRAL pour toutes les interactions avec la base de données.

import sqlite3
import traceback
from contextlib import contextmanager
from tkinter import messagebox

# On importe le module (et pas la valeur) pour que les tests puissent changer le chemin.
import config


def _connect():
    """Ouvre une connexion avec les clés étrangères activées (nécessaire pour ON DELETE CASCADE)."""
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def transaction():
    """
    Regroupe plusieurs requêtes en une seule opération : soit tout est enregistré,
    soit rien (en cas d'erreur, tout est annulé).

    Utilisation :
        with transaction() as cur:
            cur.execute(...)
            cur.execute(...)
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_prix_pour_partenaire(produit_id, partenaire_id):
    """
    Récupère le prix d'un produit pour un partenaire spécifique.
    Cherche d'abord un prix spécial. Si non trouvé, renvoie le prix de vente par défaut.
    """
    prix_special_res = execute_query(
        "SELECT prix_special FROM partenaire_prix WHERE partenaire_id = ? AND produit_id = ?",
        (partenaire_id, produit_id),
        fetch='one'
    )
    if prix_special_res:
        return prix_special_res[0]

    prix_defaut_res = execute_query("SELECT prix FROM produits WHERE id = ?", (produit_id,), fetch='one')
    if prix_defaut_res:
        return prix_defaut_res[0]

    return 0


def execute_query(query, params=(), fetch=None):
    """
    Exécute une requête sur la base de données SQLite de manière sécurisée.

    Returns:
        Le résultat de la requête si fetch est utilisé,
        l'ID de la dernière ligne insérée pour un INSERT,
        True pour un succès sans fetch,
        ou None en cas d'erreur.
    """
    conn = None
    try:
        conn = _connect()
        cur = conn.cursor()
        cur.execute(query, params)

        commande = query.lstrip().split(None, 1)[0].upper() if query.strip() else ""
        if commande in ("INSERT", "UPDATE", "DELETE", "REPLACE"):
            conn.commit()
            if commande in ("INSERT", "REPLACE"):
                return cur.lastrowid

        if fetch == 'one':
            return cur.fetchone()
        if fetch == 'all':
            return cur.fetchall()

        return True

    except sqlite3.Error as e:
        messagebox.showerror(
            "Erreur de Base de Données",
            f"Une erreur SQL est survenue. Veuillez contacter le support.\n\nErreur: {e}"
        )
        traceback.print_exc()
        return None
    finally:
        if conn:
            conn.close()
