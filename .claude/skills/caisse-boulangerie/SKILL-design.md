---
name: caisse-design
description: >
  Charte graphique du projet caisse-boulangerie. À appliquer OBLIGATOIREMENT
  pour toute création ou modification d'écran, de fenêtre, de bouton, de
  formulaire ou de composant visuel (fichiers ui/). Fixe les couleurs, les
  polices, la forme des boutons et l'espacement pour que TOUTES les pages —
  actuelles et futures — aient le même style chaleureux « boulangerie ».
  L'interface utilise CustomTkinter. Toute nouvelle page doit reprendre cette
  charte sans exception.
---

# Charte graphique — caisse-boulangerie

Style : moderne, chaleureux, tons boulangerie. Interface en arabe (droite à
gauche). Bibliothèque : CustomTkinter. Chaque nouvelle page doit ressembler
aux autres. Ne jamais inventer de nouvelles couleurs hors de cette liste.

## Palette (codes exacts — à ne pas changer)

Fond de page ................. #FBF3E7  (crème)
Carte / panneau .............. #FFF9F0  (crème clair)
Blanc pur (listes, champs) ... #FFFFFF
Accent principal ............. #C17A3F  (caramel)
Accent foncé (barres, titres)  #A0642E  (caramel foncé)
Texte principal .............. #4A3529  (brun espresso)
Texte secondaire ............. #8A5A2B  (brun clair)
Bordure ...................... #EAD8BC  (beige)
Bandeau du total ............. #4A3529  (brun espresso, texte crème dessus)

Boutons d'action :
  Valider / confirmer / succès . #6B8E4E  (vert), texte blanc
  Annuler / supprimer / danger . #C0503C  (rouge brique), texte blanc
  Bouton neutre / secondaire ... fond #FFFFFF, bordure #EAD8BC, texte #8A5A2B

## Règles de style

- Police : Cairo partout (elle gère bien l'arabe). Titres en gras (bold).
- Coins arrondis : `corner_radius=12` pour les cartes et panneaux,
  `corner_radius=8` pour les boutons et les champs.
- Sens de lecture : arabe = droite à gauche. Les libellés s'alignent à droite,
  les boutons principaux à droite.
- Espacement : de l'air entre les éléments (padx/pady d'au moins 8 à 12).
  Ne pas coller les widgets les uns aux autres.
- Pas de dégradés, pas d'effets criards. Surfaces plates et propres.

## Boutons — toujours pareils

- Un bouton « valider / confirmer » est TOUJOURS vert (#6B8E4E), texte blanc.
- Un bouton « annuler / supprimer » est TOUJOURS rouge (#C0503C), texte blanc.
- Les deux ne doivent jamais se ressembler ni être côte à côte sans distinction
  claire de couleur. Le vendeur doit les différencier d'un coup d'œil.
- Les autres boutons (navigation, secondaires) : fond blanc, bordure beige,
  texte brun. Discrets.

## Structure type d'un écran

1. En haut : une barre foncée (#A0642E) avec le titre ou le nom de la
   boulangerie, en texte crème.
2. Au centre : le contenu dans des cartes (#FFF9F0) à coins arrondis.
3. Les montants / totaux importants : sur un bandeau foncé (#4A3529) avec un
   grand chiffre en texte crème, pour une lecture immédiate.

## Lisibilité tactile (écran de caisse)

L'application est utilisée sur un écran tactile de caisse enregistreur. Toute
police et tout bouton doivent rester lisibles/touchables sans effort.

- Tailles de police minimales : texte courant 16-17px, boutons standards
  18-19px, boutons d'action importants (valider, ajouter, confirmer) 22px+,
  titres/bandeaux de total 28-32px. Ne jamais descendre sous 16px, même pour
  du texte secondaire.
- Boutons : hauteur tactile minimale de 44px (48px pour les actions
  principales). Si un `CTkButton` n'a pas de `height=` explicite, en ajouter
  un. Les zones de saisie (`CTkEntry`) doivent aussi avoir `height=40` ou
  plus.
- Treeview (ttk) : `rowheight` d'au moins 40-44px, police de contenu ≥16px,
  police des en-têtes ≥18px.
- Contraste : ne jamais mettre du texte blanc/crème directement sur fond
  `ACCENT` (#C17A3F) — le contraste est insuffisant (~3.4:1). Utiliser
  `ACCENT_DARK` (#A0642E, ~4.8:1) comme fond quand le bouton porte du texte
  blanc, et réserver `ACCENT` au survol (`hover_color`) ou aux usages sans
  texte blanc dessus (bordure, texte sur fond clair). Les couleurs `SUCCESS`
  et `DANGER` restent inchangées telles quelles (imposées ci-dessus).

## Cohérence

Avant de terminer une nouvelle page, vérifier : mêmes couleurs que la liste
ci-dessus ? mêmes coins arrondis ? bouton valider vert et annuler rouge ?
police Cairo ? tailles et hauteurs de bouton conformes à la section
« Lisibilité tactile » ? Si un écran existant sert déjà de modèle (l'écran de
vente), s'en inspirer pour rester identique.
