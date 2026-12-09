# Fichier: database/init_db.py
# Version 5.1 - Ajout du type 'client_particulier'

import os
import sqlite3
import config
from services.auth_service import migrer_mots_de_passe

def init_db():
    """
    Initialise la base de données et crée toutes les tables si elles n'existent pas.
    """
    data_dir = os.path.dirname(config.DB_PATH)
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)

    conn = sqlite3.connect(config.DB_PATH)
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
            role TEXT NOT NULL CHECK(role IN ('admin', 'vendeur')),
            doit_changer_mdp INTEGER NOT NULL DEFAULT 0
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


    # Réglages modifiables par l'admin (ex: fond de caisse)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS parametres (
            cle TEXT PRIMARY KEY,
            valeur TEXT NOT NULL
        )
    """)
    cur.execute("INSERT OR IGNORE INTO parametres (cle, valeur) VALUES ('fonds_de_caisse', '5000')")

    # Historique des clôtures de caisse (fin de service / fin de journée)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS clotures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_cloture TEXT NOT NULL,
            type_cloture TEXT NOT NULL CHECK(type_cloture IN ('service', 'journee')),
            vendeur_id INTEGER,
            fonds_de_caisse REAL NOT NULL,
            total_ventes REAL NOT NULL,
            encaissements REAL NOT NULL,
            total_depenses REAL NOT NULL,
            pertes REAL NOT NULL,
            montant_attendu REAL NOT NULL,
            montant_compte REAL NOT NULL,
            ecart REAL NOT NULL,
            FOREIGN KEY (vendeur_id) REFERENCES users(id) ON DELETE SET NULL
        )
    """)

    # Anciennes bases : ajouter la colonne "doit changer son mot de passe" si elle manque
    cur.execute("PRAGMA table_info(users)")
    if "doit_changer_mdp" not in [col[1] for col in cur.fetchall()]:
        cur.execute("ALTER TABLE users ADD COLUMN doit_changer_mdp INTEGER NOT NULL DEFAULT 0")

    # Code-barres des produits (lecteur de codes-barres) : vide = pas de code ; deux produits ne
    # peuvent pas avoir le même code
    cur.execute("PRAGMA table_info(produits)")
    if "code_barre" not in [col[1] for col in cur.fetchall()]:
        cur.execute("ALTER TABLE produits ADD COLUMN code_barre TEXT")
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_produits_code_barre ON produits(code_barre) "
                "WHERE code_barre IS NOT NULL AND code_barre != ''")

    # Premier lancement : comptes de départ. Ils devront changer leur mot de passe à la 1re connexion.
    cur.execute("SELECT COUNT(id) FROM users")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ("admin", "admin", "admin"))
        cur.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ("ali", "1234", "vendeur"))
        cur.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ("fatima", "1234", "vendeur"))

    # Chiffre tout mot de passe encore stocké en clair (nouveaux comptes ci-dessus et anciennes bases)
    migrer_mots_de_passe(cur)

    conn.commit()
    conn.close()
    print("Base de données initialisée avec succès.")