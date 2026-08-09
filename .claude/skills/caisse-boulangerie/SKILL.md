---
name: caisse-boulangerie
description: >
  Règles obligatoires du projet caisse-boulangerie (application de caisse
  Python / Tkinter / SQLite). À appliquer pour TOUTE modification ou ajout de
  code touchant : les ventes, le stock, le crédit, les dépenses, la clôture de
  caisse, la base de données, ou l'authentification. Ces règles corrigent des
  bugs connus du projet (atomicité, clés étrangères, mots de passe, stock des
  produits composés). Elles priment sur les habitudes par défaut.
---

# Règles du projet caisse-boulangerie

Ce projet est une caisse enregistreuse. Il manipule de l'argent et du stock.
La priorité absolue est l'intégrité des données, pas la vitesse.
Réponds et commente le code en français.

## 1. Base de données — connexion

À CHAQUE connexion SQLite, activer les clés étrangères juste après l'ouverture :

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

Sans cela, les `ON DELETE CASCADE` et `ON DELETE SET NULL` du schéma ne
s'appliquent pas. Ne jamais oublier cette ligne.

## 2. Transactions — atomicité obligatoire

Toute opération qui fait PLUSIEURS écritures liées (enregistrer une vente,
un achat, une vente à crédit, un paiement, une clôture avec pertes) doit se
faire dans UNE SEULE transaction, avec `COMMIT` en cas de succès et
`ROLLBACK` en cas d'erreur.

Interdit : faire un `commit` après chaque requête. Si l'app plante au milieu,
on obtient une vente à moitié enregistrée, impossible à corriger.

Modèle à suivre pour ces opérations :

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        cur = conn.cursor()
        # ... toutes les requêtes liées ici ...
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

La fonction `execute_query` actuelle (une connexion + commit par requête) ne
convient PAS pour ces cas. Écrire une vraie fonction de transaction quand
plusieurs écritures doivent réussir ou échouer ensemble.

## 3. Mots de passe — jamais en clair

Ne jamais stocker ni comparer un mot de passe en clair.
- À la création d'un utilisateur : stocker un HASH (bcrypt de préférence, ou
  à défaut `hashlib` avec un sel aléatoire par utilisateur).
- Au login : récupérer le hash par `username`, puis vérifier le mot de passe
  contre ce hash. Ne jamais faire `WHERE username=? AND password=?`.

## 4. Stock des produits composés

Quand on vend (ou annule) un produit composé, décrémenter (ou restaurer)
CHAQUE ingrédient de sa composition, avec la bonne quantité :

    quantité à retirer de l'ingrédient = quantité vendue × quantite_ingredient

Ne pas se limiter à un seul ingrédient. Ne pas retirer simplement la quantité
vendue en ignorant `quantite_ingredient`.

`record_sale` (enregistrement) et `delete_sale_from_history` (annulation)
doivent utiliser EXACTEMENT la même logique de stock, dans les deux sens.

## 5. Clôture de caisse — ne pas mélanger stock et argent

La perte des invendus est une perte de STOCK, pas une sortie d'argent du
tiroir. Elle ne doit PAS être soustraite du solde de caisse.

Le solde de caisse ne compte que les vrais mouvements d'argent : fonds de
caisse, ventes comptant, paiements reçus des clients, paiements aux
fournisseurs, salaires, dépenses. Exclure « Perte Invendus » de ce calcul.

## 6. Séparation des couches

La couche base de données (`database/`) et services (`services/`) ne doivent
PAS importer `tkinter` ni afficher de `messagebox`. En cas d'erreur, remonter
l'information (retour d'erreur ou exception) ; c'est l'interface (`ui/`) qui
décide quoi afficher à l'utilisateur.

## 7. SQL

- Toujours des requêtes paramétrées avec `?`. Jamais de f-string ni de
  concaténation dans une requête SQL.
- Transporter les identifiants (`id`) plutôt que les noms pour retrouver un
  produit, quand c'est possible.

## Avant de terminer une modification

Vérifier mentalement : les écritures liées sont-elles dans une transaction ?
les clés étrangères sont-elles activées ? aucun mot de passe en clair ? le
stock des composés est-il correct dans les deux sens ? la caisse ne compte-
t-elle que de l'argent réel ?
