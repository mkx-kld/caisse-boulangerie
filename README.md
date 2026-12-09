# Caisse Boulangerie

Application de caisse pour une boulangerie (Python + Tkinter + SQLite), en **arabe** ou en **français**.
Bouton « 🌐 » sur l'écran de connexion (et dans les Paramètres) : le programme redémarre dans l'autre langue
et garde ce choix. Les noms des produits et des catégories restent tels que la boulangerie les a écrits.

Pour un nouveau texte : l'ajouter dans `translations.py`, en arabe ET en français (un test le vérifie).
Les écrans sont construits de droite à gauche ; en français, `ui/components/sens.py` les retourne tout seul.
Deux rôles : **admin** et **vendeur**.

## Installation

- Python 3.11 ou plus récent (avec Tkinter, inclus par défaut sous Windows)
- Dépendances :

```
pip install -r requirements.txt
```

## Lancement

```
python main.py
```

Au premier lancement, la base `data/caisse.db` est créée avec les comptes `admin` / `admin`,
`ali` / `1234` et `fatima` / `1234`. **Ces mots de passe doivent être changés à la première connexion**
(6 caractères minimum). Touche `Échap` : quitter le plein écran.

## Matériel de caisse (Paramètres → 🖨️ Matériel)

- **Imprimante de tickets** (ESC/POS, 58 ou 80 mm) : imprimante installée dans Windows (USB) ou port COM.
  Ticket après chaque vente (au choix), réimpression depuis « Historique du jour », tiroir-caisse branché
  sur l'imprimante. Le ticket est imprimé comme une image : l'arabe sort correctement sur toutes les imprimantes.
  Sur port COM, choisir la vitesse la plus haute que l'imprimante accepte (115200 si possible) :
  à 9600 un ticket prend une quarantaine de secondes.
- **Afficheur client** (2 lignes de 20 caractères) : port COM (un afficheur USB crée un port COM).
  Il montre le total du panier, puis la monnaie à rendre. Il écrit en lettres latines (TOTAL, DA).
- **Lecteur de codes-barres** : USB (rien à régler, il tape comme un clavier) ou port COM.
  Le code-barres se règle dans la fiche du produit (cliquer dans le champ puis scanner).
  Sur la page de vente, scanner un produit l'ajoute au panier.

Une imprimante ou un afficheur en panne ne bloque jamais la vente : un message prévient le vendeur.

## Fonctions principales

- **Vente** au comptoir (produits par catégorie, panier, calculatrice), historique du jour
- **Crédits** clients (pro et particuliers) : ventes à crédit, paiements, prix spéciaux
- **Dépenses** : achats (comptant ou à crédit fournisseur), paiements fournisseurs, salaires, divers
- **Stock** : entrées, recettes (un produit utilise des ingrédients), transformations,
  avertissement si le stock devient négatif (la vente n'est jamais bloquée)
- **Clôture de caisse** : fin de service ou de journée, invendus, comptage de l'argent et **écart**
- **Admin** : produits, stock, partenaires, employés, activité, **historique des clôtures**,
  **paramètres** (fond de caisse, utilisateurs, sauvegardes)

## Sauvegardes

Une copie de la base est faite automatiquement au démarrage (une fois par jour) et à chaque clôture
de journée, dans `data/sauvegardes/` (30 copies gardées). Copiez ce dossier régulièrement sur une clé USB.

## Organisation du code

| Dossier / fichier | Rôle |
|---|---|
| `main.py` | point d'entrée, session de l'utilisateur |
| `config.py` | chemin de la base |
| `theme.py` | couleurs et polices de toute l'application |
| `assets/fonts/` | police Cairo (licence libre OFL), chargée au démarrage : rien à installer |
| `translations.py` | tous les textes affichés |
| `database/` | création de la base (`init_db.py`) et accès (`db_manager.py`, transactions) |
| `services/` | **logique et calculs** : ventes, stock, crédits, dépenses, clôture, comptes, sauvegardes |
| `ui/` | écrans : `admin_panels/`, `vendeur_panels/`, `sales_page/`, fenêtres dans `dialogs/` |
| `tests/` | tests automatiques des calculs et de la sécurité |

## Tests

```
python -m unittest -v
```

Les tests utilisent une base temporaire : la vraie base n'est jamais modifiée.

Pour vérifier l'affichage (boutons qui se chevauchent ou sortent de l'écran) :

```
python outils/verifier_ecrans.py 1366 768
```

## Démonstration (fausses données)

Pour voir le programme avec 2 ans d'historique (ventes, crédits, fournisseurs, salaires, clôtures) :

```
python outils/remplir_demo.py     # crée data/demo/demo.db (à relancer pour repartir de zéro)
python main.py --demo             # ouvre le programme sur la démo (admin / admin)
```

La vraie base (`data/caisse.db`) et ses sauvegardes ne sont jamais touchées.
