# Fichier: database/init_db.py
# Version 5.1 - Ajout du type 'client_particulier'

import os
import sqlite3
from config import DB_PATH
from security import hash_password, is_hashed


def _migrate_plaintext_passwords(cur):
    """
    Convertit en hash tout mot de passe encore stocké en clair dans `users`.
    Idempotent : ne touche pas aux mots de passe déjà hashés. Ne casse aucun
    compte existant (admin, ali, fatima, ...) puisque seule la représentation
    stockée change, pas le mot de passe attendu au login.
    """
    cur.execute("SELECT id, password FROM users")
    rows = cur.fetchall()
    migres = 0
    for user_id, password in rows:
        if not is_hashed(password):
            cur.execute("UPDATE users SET password = ? WHERE id = ?", (hash_password(password), user_id))
            migres += 1
    if migres:
        print(f"Migration mots de passe : {migres} compte(s) converti(s) en hash sécurisé.")


def _migrate_bilingual_names(cur):
    """
    Ajoute la colonne `nom_ar` (nom arabe, saisi manuellement) aux tables
    `categories` et `produits` si elle n'existe pas encore. Idempotent : ne
    touche à rien si la colonne est déjà là. Ne modifie aucune donnée
    existante — `nom` reste le nom français, `nom_ar` démarre vide (repli
    sur le français tant qu'il n'est pas renseigné).
    """
    for table in ("categories", "produits"):
        colonnes = {row[1] for row in cur.execute(f"PRAGMA table_info({table})").fetchall()}
        if "nom_ar" not in colonnes:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN nom_ar TEXT")


def _migrate_change_tracking(cur):
    """
    Ajoute `montant_recu` et `monnaie_rendue` à la table `ventes` si elles
    n'existent pas encore (traçabilité de la monnaie rendue au client).
    Idempotent, ne touche à rien d'existant : les ventes déjà enregistrées
    gardent ces deux champs à NULL (montant reçu/monnaie inconnus).
    """
    colonnes = {row[1] for row in cur.execute("PRAGMA table_info(ventes)").fetchall()}
    if "montant_recu" not in colonnes:
        cur.execute("ALTER TABLE ventes ADD COLUMN montant_recu REAL")
    if "monnaie_rendue" not in colonnes:
        cur.execute("ALTER TABLE ventes ADD COLUMN monnaie_rendue REAL")


def init_db():
    """
    Initialise la base de données et crée toutes les tables si elles n'existent pas.
    """
    data_dir = os.path.dirname(DB_PATH)
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS partenaire_prix (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            partenaire_id INTEGER NOT NULL,
            produit_id INTEGER NOT NULL,
            prix_special REAL NOT NULL,
            FOREIGN KEY (partenaire_id) REFERENCES partenaires(id) ON DELETE CASCADE,
            FOREIGN KEY (produit_id) REFERENCES produits(id) ON DELETE CASCADE,
            UNIQUE (partenaire_id, produit_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS produits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL UNIQUE,
            prix_achat REAL,
            prix REAL NOT NULL,
            stock REAL DEFAULT 0,
            categorie_id INTEGER,
            type TEXT CHECK(type IN ('vente', 'consommation')),
            origine TEXT CHECK(origine IN ('local', 'achete')),
            photo_path TEXT,
            gere_en_stock INTEGER DEFAULT 0,
            mode_gestion TEXT DEFAULT 'permanent' NOT NULL CHECK(mode_gestion IN ('permanent', 'quotidien')),
            FOREIGN KEY (categorie_id) REFERENCES categories(id) ON DELETE SET NULL
        )
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS produit_composition (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            produit_final_id INTEGER NOT NULL,
            ingredient_id INTEGER NOT NULL,
            quantite_ingredient REAL NOT NULL,
            FOREIGN KEY (produit_final_id) REFERENCES produits(id) ON DELETE CASCADE,
            FOREIGN KEY (ingredient_id) REFERENCES produits(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'vendeur'))
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL UNIQUE
        )
    """)

    # --- MODIFICATION ---
    # Ajout de 'client_particulier' aux types de partenaires autorisés.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS partenaires (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL UNIQUE,
            telephone TEXT,
            type_partenaire TEXT NOT NULL CHECK(type_partenaire IN ('fournisseur', 'client_pro', 'client_particulier')),
            mode_paiement TEXT,
            solde_credit REAL DEFAULT 0.0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS stock_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            produit_id INTEGER NOT NULL,
            quantite_ajoutee REAL NOT NULL,
            prix_achat_unitaire REAL,
            cout_total REAL,
            date_ajout TEXT NOT NULL,
            user_id INTEGER,
            partenaire_id INTEGER,
            FOREIGN KEY (produit_id) REFERENCES produits(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
            FOREIGN KEY (partenaire_id) REFERENCES partenaires(id) ON DELETE SET NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS livraisons_clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            partenaire_id INTEGER NOT NULL,
            produit_id INTEGER NOT NULL,
            quantite INTEGER NOT NULL,
            prix_vente_unitaire REAL NOT NULL,
            montant_total REAL NOT NULL,
            date_livraison TEXT NOT NULL,
            FOREIGN KEY (partenaire_id) REFERENCES partenaires(id) ON DELETE CASCADE,
            FOREIGN KEY (produit_id) REFERENCES produits(id) ON DELETE SET NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS employes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            poste TEXT NOT NULL,
            salaire REAL,
            photo_path TEXT,
            date_embauche TEXT,
            date_certificat TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ventes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            total REAL NOT NULL,
            date_vente TEXT NOT NULL,
            vendeur_id INTEGER,
            FOREIGN KEY (vendeur_id) REFERENCES users(id) ON DELETE SET NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS details_vente (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vente_id INTEGER NOT NULL,
            produit_id INTEGER NOT NULL,
            quantite INTEGER NOT NULL,
            prix_unitaire REAL NOT NULL,
            FOREIGN KEY (vente_id) REFERENCES ventes(id) ON DELETE CASCADE,
            FOREIGN KEY (produit_id) REFERENCES produits(id) ON DELETE SET NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            montant REAL NOT NULL,
            date TEXT NOT NULL,
            type_transaction TEXT NOT NULL,
            vendeur_id INTEGER,
            partenaire_id INTEGER,
            FOREIGN KEY (vendeur_id) REFERENCES users(id) ON DELETE SET NULL,
            FOREIGN KEY (partenaire_id) REFERENCES partenaires(id) ON DELETE SET NULL
        )
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS stock_transformations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_produit_id INTEGER NOT NULL,
            destination_produit_id INTEGER NOT NULL,
            quantite REAL NOT NULL,
            date_transformation TEXT NOT NULL,
            user_id INTEGER,
            FOREIGN KEY (source_produit_id) REFERENCES produits(id) ON DELETE CASCADE,
            FOREIGN KEY (destination_produit_id) REFERENCES produits(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        )
    """)


    _migrate_bilingual_names(cur)
    _migrate_change_tracking(cur)

    cur.execute("SELECT COUNT(id) FROM users")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ("admin", hash_password("admin"), "admin"))
        cur.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ("ali", hash_password("1234"), "vendeur"))
        cur.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ("fatima", hash_password("1234"), "vendeur"))
    else:
        # Base déjà existante (créée avant l'ajout du hachage) : on migre les
        # mots de passe encore en clair sans changer les identifiants.
        _migrate_plaintext_passwords(cur)

    conn.commit()
    conn.close()
    print("Base de données initialisée avec succès.")