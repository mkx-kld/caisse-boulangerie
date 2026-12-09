# Fichier: theme.py
# Rôle: Couleurs et polices de toute l'application, au même endroit.
# Pour changer l'apparence, on modifie ICI, pas dans chaque écran.

# --- Fonds ---
FOND = "#f0f2f5"          # fond des pages et des fenêtres
BLANC = "#ffffff"         # cartes, formulaires, tableaux
BORDURE = "#dfe6e9"       # contours des cartes et des boutons clairs
VERT_PALE = "#e8f8f5"     # fond "monnaie à rendre"
ROUGE_PALE = "#fdedec"    # fond "il manque de l'argent"
GRIS_CLAIR = "#bdc3c7"    # texte secondaire sur fond foncé

# --- Boutons d'action ---
VERT = "#27ae60"          # ajouter, confirmer, valider
BLEU = "#3498db"          # modifier, enregistrer, actions secondaires
ROUGE = "#c0392b"         # supprimer, annuler
ROUGE_CLAIR = "#e74c3c"   # montants négatifs sur fond foncé
GRIS = "#95a5a6"          # effacer, neutre
TURQUOISE = "#16a085"     # paiements, solde final

# --- Navigation (couleurs réservées aux boutons de menu) ---
ORANGE = "#f39c12"        # dépenses
ORANGE_FONCE = "#e67e22"  # fermer la caisse
VIOLET_NAV = "#8e44ad"    # menu Stock uniquement (jamais pour un bouton d'action)
INDIGO_NAV = "#3f51b5"    # menu Statistiques uniquement

# --- Textes et barres ---
FONCE = "#2c3e50"         # titres, barres de totaux
BARRE = "#34495e"         # barre du haut, sous-titres
TEXTE_DISCRET = "#7f8c8d" # textes secondaires, indications

# --- Polices ---
POLICE = "Cairo"
TITRE_PAGE = (POLICE, 28, "bold")
TITRE_CADRE = (POLICE, 18, "bold")
BOUTON = (POLICE, 14, "bold")
TEXTE = (POLICE, 14)
