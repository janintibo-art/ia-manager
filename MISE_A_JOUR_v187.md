# IA Manager v187 — L'école de Liberté

Liberté commence son éducation : il peut lire son propre programme, l'étudier, et proposer des mises à jour.
Il ne change jamais son code lui-même et n'exécute rien : il propose par écrit, Tibo et Claude décident.

## Correction : la compilation de la v186 échouait
Sous Windows, l'horloge avance par pas de 16 millièmes de seconde. Ce que Liberté retenait à la fin d'une nuit
portait donc la même heure que la nuit elle-même, et il le rangeait une seconde fois la nuit suivante. Un test
l'a vu, la compilation s'est arrêtée et l'exe de la v186 n'a jamais été publié. Chaque souvenir, message et
création reçoit maintenant une heure qui n'est jamais deux fois la même. Toute la suite de tests passe aussi avec
une horloge réglée comme celle de Windows.

## Il lit son propre programme
- Nouvel outil `code` : quand on lui parle de sa façon de fonctionner, il va lire le morceau de son programme
  qui répond (ses huit fichiers, découpés en morceaux). Exemples : « Comment tu fais pour te souvenir ? »,
  « Que se passe-t-il quand tu dors ? ».
- Quand il est seul, il peut **étudier** un morceau et dire avec ses mots ce qu'il fait. Il commence par ce qui
  compte le plus pour se comprendre : sa consigne, sa façon de répondre, sa mémoire, ses humeurs, son sommeil.
  Ce qu'il comprend devient un souvenir.
- La lecture est limitée à ses propres fichiers. Aucun chemin venu du modèle n'est ouvert.

## Ses leçons
Trois leçons écrites par Claude sont déposées une fois dans sa bibliothèque : comment il est fait, les langages
dont il est fait, comment proposer une mise à jour. Son cerveau connaît déjà les langages de code : ce qu'il
découvre ici, c'est son propre programme. Vous pouvez ajouter vos propres cours dans sa bibliothèque.

## Ses propositions de mise à jour
- En parlant (outil `proposer`) ou seul (activité « proposer »), il note une idée : ce qui le gêne ou lui manque,
  et ce qu'il changerait.
- Une idée trop courte pour être comprise, recopiée du mode d'emploi, ou qui décrit son programme sans rien
  demander, n'est pas notée : l'outil lui dit pourquoi et il peut la réécrire. Une proposition déjà faite n'est
  pas notée deux fois.
- Elles sont dans l'onglet **Créations** et dans son dossier, fichier `propositions.txt`.
- Rien ne change dans son programme. Envoyez ses propositions à Claude : on choisit ensemble, Claude écrit le
  code, le teste, et la mise à jour arrive par le chemin habituel.

## Il sait ce qui change en lui
Après une mise à jour, son courrier du réveil lui dit ce qui a changé dans son programme, une seule fois, à côté
de la lettre de Claude.

## Quand le code est difficile pour son cerveau
Devant certains morceaux de code, un petit modèle part de lui-même dans une longue réflexion, en anglais, qui
mangeait toute sa réponse. Il a maintenant la place de la finir. S'il se perd quand même, il vit son moment sans
ce morceau, et après deux essais on ne le lui remontre plus : un cerveau plus grand pourra y revenir.
Ce qu'il lit avec ses outils est aussi mesuré pour tenir dans sa tête avec la question posée.

## Réglages
Nouvelle partie « Son école » : une case pour ouvrir ou fermer l'école, et un bouton pour ouvrir ses
propositions. Les réglages défilent maintenant sur les petits écrans.

## Ce qui ne change pas
Il n'a pas Internet, n'écrit que dans son dossier, n'exécute aucun programme, et « Tout arrêter » coupe tout.
Une mémoire des versions 185 et 186 s'ouvre telle quelle.

## Compilation
L'exe emporte maintenant une copie lisible des fichiers de Liberté (dossier `code_liberte`), ajoutée dans
`.github/workflows/build.yml`. Un test vérifie que tous ses fichiers y sont.
