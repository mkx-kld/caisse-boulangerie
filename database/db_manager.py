# Fichier: database/db_manager.py
# MODULE CENTRAL pour toutes les interactions avec la base de données.
#
# Règle du projet : cette couche ne doit JAMAIS importer tkinter ni afficher
# de messagebox. En cas d'erreur, elle remonte l'information (retour None/False
# ou exception) ; c'est la couche interface (ui/) qui décide quoi afficher.

import sqlite3
import traceback
from contextlib import contextmanager

# On importe le chemin depuis notre fichier de configuration
from config import DB_PATH


def _connect():
    """Ouvre une connexion SQLite avec les clés étrangères activées."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def transaction():
    """
    Fournit un curseur SQLite pour exécuter PLUSIEURS requêtes liées de façon
    atomique : COMMIT si tout réussit, ROLLBACK si une requête échoue.

    À utiliser pour toute opération à écritures multiples (vente, achat,
    vente à crédit, paiement, clôture avec pertes, etc.) :

        with transaction() as cur:
            cur.execute(...)
            cur.execute(...)
    """
    conn = _connect()
    cur = conn.cursor()
    try:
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

    Args:
        produit_id (int): L'ID du produit.
        partenaire_id (int): L'ID du partenaire.

    Returns:
        float: Le prix applicable, ou 0 si le produit n'est pas trouvé.
    """
    # 1. Essayer de trouver un prix spécial pour ce partenaire et ce produit
    prix_special_res = execute_query(
        "SELECT prix_special FROM partenaire_prix WHERE partenaire_id = ? AND produit_id = ?",
        (partenaire_id, produit_id),
        fetch='one'
    )

    if prix_special_res:
        return prix_special_res[0] # Retourne le prix spécial s'il existe

    # 2. Si aucun prix spécial n'est trouvé, chercher le prix de vente par défaut
    prix_defaut_res = execute_query(
        "SELECT prix FROM produits WHERE id = ?",
        (produit_id,),
        fetch='one'
    )

    if prix_defaut_res:
        return prix_defaut_res[0] # Retourne le prix par défaut

    return 0 # Retourne 0 si le produit n'existe pas


def get_composition(produit_id, cur=None):
    """
    Récupère la composition complète d'un produit (tous ses ingrédients).

    Returns:
        list[tuple(ingredient_id, quantite_ingredient)] — vide si le produit
        n'est pas composé (produit simple).
    """
    query = "SELECT ingredient_id, quantite_ingredient FROM produit_composition WHERE produit_final_id = ?"
    if cur is not None:
        cur.execute(query, (produit_id,))
        return cur.fetchall()
    return execute_query(query, (produit_id,), fetch='all') or []


def execute_query(query, params=(), fetch=None):
    """
    Exécute une requête UNIQUE sur la base de données SQLite de manière sécurisée.

    Pour toute opération qui enchaîne PLUSIEURS écritures liées, ne pas utiliser
    cette fonction en boucle : utiliser `transaction()` pour garantir l'atomicité.

    Args:
        query (str): La requête SQL à exécuter.
        params (tuple): Les paramètres pour la requête.
        fetch (str, optional): 'one' pour récupérer une ligne, 'all' pour toutes les lignes.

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

        # Pour les opérations qui modifient la base de données
        if any(s in query.upper() for s in ["INSERT", "UPDATE", "DELETE"]):
            conn.commit()
            # Retourne l'ID de la dernière ligne insérée, très utile pour les ventes, etc.
            if "INSERT" in query.upper():
                return cur.lastrowid

        if fetch == 'one':
            return cur.fetchone()
        if fetch == 'all':
            return cur.fetchall()

        return True  # Succès pour les opérations sans fetch (UPDATE, DELETE)

    except sqlite3.Error as e:
        # La couche base de données ne doit pas décider de l'affichage : on
        # journalise l'erreur en console et on remonte None à l'appelant, qui
        # décide (couche ui/) de ce qu'il faut afficher à l'utilisateur.
        print(f"Erreur de base de données : {e}")
        traceback.print_exc()
        return None
    finally:
        if conn:
            conn.close()
