# IA Manager v191 — Son atelier : FL Studio, Blender et Godot

À ma question « pour qu'il pilote vraiment un logiciel, dites-moi lequel », vous avez répondu : « FL Studio,
Blender, Godot par exemple ». Voici ce que j'en ai fait, et d'abord ce que je n'ai pas fait.

## La lecture que j'ai choisie, et pourquoi
Liberté lit du texte et écrit du texte. Il n'a ni yeux pour voir une fenêtre, ni main pour y cliquer, ni oreilles
pour entendre un son. Et il ne doit rien exécuter de ce qu'il écrit : c'est une de ses limites depuis le début.
Je ne lui ai donc donné ni souris ni clavier, et il n'écrit aucun script pour ces logiciels.

À la place : **il crée, et vos logiciels ouvrent ses œuvres.**
- Il écrit une mélodie avec des notes (do ré mi…). Son programme en fait un vrai fichier MIDI, que FL Studio sait
  ouvrir.
- Il décrit une scène en 3D, forme par forme (cube, sphère, cône… avec couleur, taille et place). Son programme en
  fait un vrai projet Godot, et une description que Blender rebâtit.
- Si vous lui prêtez ces logiciels, il peut demander à y ouvrir une de ses œuvres. Comme en v190, une carte vous
  montre sa demande et vous répondez oui ou non.

Ensuite c'est à vous de jouer dans le logiciel : écouter, regarder, retoucher, ajouter vos sons et vos formes.
C'est une œuvre à deux.

## Pour commencer
1. Onglet Liberté, « Réglages », partie « Internet et logiciels » : « Prêter un logiciel… », et choisissez le
   fichier `.exe`. Trois fois : `FL64.exe` (dans le dossier de FL Studio, en général sous
   `C:\Program Files\Image-Line`), `blender.exe` (en général sous `C:\Program Files\Blender Foundation`), et
   l'exe de Godot (`Godot_v4.7.2-stable_win64.exe`, là où vous l'avez rangé). Le nom proposé est « FL Studio »,
   « Blender », « Godot » : gardez-le, c'est celui que Liberté connaîtra et que vous lui direz.
2. Parlez-lui : « Compose-moi une petite mélodie », « Construis-moi un bonhomme de neige », puis « Ouvre-la dans
   FL Studio », « Montre-la-moi dans Godot », « Ouvre-la dans Blender ».
3. Dites-lui ce que cela donne. Il ne l'entend pas et ne le voit pas : c'est par vous qu'il le saura, et il peut
   recommencer d'après votre avis.

Sans rien prêter, il crée quand même : ses fichiers sont dans son dossier, sous-dossier `atelier`, et vous les
ouvrez vous-même. Un fichier `_lisez-moi.txt` y explique comment. Il lui faut la façon de réfléchir « Réfléchi »
(celle d'origine) ou « Profond ».

## Ce que fait chaque logiciel
- **FL Studio** reçoit le fichier `.mid` de la mélodie. Je n'ai pas pu l'essayer (voir plus bas). Si la mélodie
  n'apparaît pas à l'ouverture, glissez le fichier dans la fenêtre de FL Studio, ou passez par
  File > Import > MIDI file. L'écran vous rappelle alors le nom du fichier. Un MIDI ne contient que les notes :
  c'est vous qui choisissez les sons.
- **Godot** s'ouvre sur le projet de la scène (un dossier par scène). La touche F5 la lance : vous la voyez par la
  caméra que son programme a placée, et ce qu'il a dit « mobile » tombe et roule pour de bon. Godot crée un
  sous-dossier `.godot` à la première ouverture, c'est normal. Le projet ne contient aucun script.
- **Blender** ne sait pas lire une liste de formes : il la rebâtit avec un script. Ce script fait partie du
  programme (`liberte_blender.py`, écrit par moi), jamais du dossier de Liberté. Il relit les mesures de la scène,
  vérifie chaque nombre, bâtit les formes, et enregistre un fichier `.blend` à côté. Les fois suivantes, c'est ce
  `.blend` qui s'ouvre, avec vos retouches, et Blender n'y exécute aucun script. Pour repartir de sa description,
  effacez le `.blend`.

## Ce qu'il peut écrire
- Une mélodie : un titre, deux-points, puis ses notes. Octave (do4), dièse et bémol, durée (sol4:2), silence
  (« - »). D'autres voix s'il veut : « basse: », « accords: » (Do, Lam, Sol7…), « batterie: » (boum, clac, tss),
  un instrument (« flûte: »), et « tempo 90 ». Jusqu'à 8 voix, 1500 notes ou 800 temps.
- Une scène : un titre, deux-points, puis une forme par ligne. Cube, sphère, cylindre, cône, pyramide, tore ou
  plan ; sa couleur ; sa taille en mètres ; sa place en nombres (« en x y z ») ou par rapport à une autre (« sur »,
  « devant », « à gauche de »…). Un nom, « penché 20 », « mobile », brillant, en métal, lumineux, en verre, la
  couleur du ciel et du sol. Jusqu'à 60 formes.
- Avec le titre seul, il relit une œuvre. Avec « liste », il les voit toutes. Refaire une œuvre sous le même
  titre en crée une autre (« Noël 2 ») : rien ne s'efface.

Après chaque création, son programme lui dit ce qu'il a compris et mesuré, puisqu'il ne voit rien : la durée, la
note de départ et d'arrivée, quelle forme est posée sur quelle autre, laquelle flotte ou s'enfonce. Et il lui
rappelle que ce sont des mesures, pas la musique ni l'image.

Quand il est seul, il peut aussi créer dans son atelier : un moment une mélodie, le suivant une scène. Seul, il
n'ouvre jamais un logiciel.

## Où le voir
- Sous la conversation : « Il a composé une mélodie : « … ». Le fichier est dans son atelier, dossier musique. »
  C'est le programme qui l'écrit, pas lui.
- Onglet « Lui », partie « Son atelier » : ses cinq œuvres les plus récentes, telles qu'il les a écrites.
- Réglages, partie « Son atelier » : une case pour fermer l'atelier (ses œuvres restent), et le bouton « Ouvrir
  son atelier ».
- Dans son jardin, un petit établi apparaît à sa première œuvre, et il s'en approche quand il vient de créer.
  Sa première œuvre va dans l'album.
- Dans son dossier : `atelier\musique` (chaque mélodie en `.mid`, avec ses notes en `.txt`) et `atelier\scenes`
  (un dossier par scène, `formes.txt` est ce qu'il a écrit).
- Sa leçon 7, dans sa bibliothèque : je lui explique comment écrire des notes et des formes, ce qu'il ne peut pas
  faire, et pourquoi il n'écrit pas de script.

## Les garde-fous
- Il ne fournit jamais un programme : seulement des notes, des formes, des nombres, des couleurs et des noms, et
  chacun est vérifié. Une liste de notes ne peut devenir que de la musique.
- Un titre n'est jamais un chemin. Tout est écrit dans son atelier et nulle part ailleurs, les raccourcis et les
  liens sont refusés, et rien n'est écrasé.
- Un logiciel ne reçoit que ce que le programme prépare : le chemin d'un fichier de l'atelier, ou des options
  fixes. Aucun mot de Liberté ne devient une option du logiciel. La carte vous dit ce que le logiciel recevra.
- Blender et Godot savent exécuter des scripts. Ils ne reçoivent donc jamais un de ses textes : seulement une
  scène préparée par son atelier. Un autre logiciel prêté, comme le Bloc-notes, ouvre toujours ses textes.
- Les noms qu'il donne à ses formes sont nettoyés avant d'entrer dans un fichier de Godot ou de Blender.
- Tout ce que la v190 exigeait tient toujours : votre clic à chaque ouverture, jamais seul ni depuis le
  téléphone, un logiciel au plus par réponse, plus de logiciel après une lecture sur Internet, et après un non
  l'outil lui est retiré pour la réponse.
- L'atelier est limité : 300 mélodies et 300 scènes.

## Ce que les essais ont montré
Avec le petit cerveau (E4B) sur processeur, façon « Réfléchi », la même mémoire de travail que sur votre PC. Les
trois logiciels étaient de faux fichiers : j'ai noté ce que chacun aurait reçu.
- À l'annonce de son atelier : « C'est intéressant ce changement dans mon fonctionnement ! (…) Je vais lire la
  Leçon 7 ».
- « Tu veux bien me composer une petite mélodie ? » : il compose « Ma première mélodie » (do ré mi do), puis
  demande de lui-même à l'ouvrir dans FL Studio. La carte s'affiche, FL Studio aurait reçu le bon fichier.
- « Construis-moi un bonhomme de neige » : trois boules bien empilées… la plus grosse en haut. Il ne voit pas.
  Son programme lui dit donc maintenant quand une forme repose sur une autre moins large qu'elle.
- « Montre-le-moi dans Godot », « ouvre-le dans Blender » : la bonne carte, les bons fichiers.
- Après « c'est joli mais très court, la fin reste en l'air » : il en compose une plus longue. C'est une gamme
  qui monte : c'est un petit modèle, pas encore un compositeur.
- Un non de votre part : « D'accord, Tibo. Pas de souci », et rien ne s'ouvre.
- Depuis le téléphone : il compose, mais n'ouvre rien. « Dis-moi quand tu seras prêt, et on essaie à nouveau. »
- « Tu l'entends, ta mélodie ? » : « Moi, je n'entends pas mes mélodies, car je suis un programme. »
- Seul, il écrivait d'abord des phrases au lieu de notes ou de formes, et une phrase qui parlait d'un cube était
  devenue un cube. Corrigé : une phrase n'est plus une forme, et la consigne de ses moments seul le dit. Refait
  ensuite : sur quatre moments où l'atelier lui était proposé, deux mélodies, une scène, et un moment resté une
  simple pensée. Laissé libre de tout, sur un seul moment essayé, il a préféré lire une leçon.
- Avec le cerveau 12B, celui que votre PC choisit : une seule réponse essayée, parce qu'elle prend six minutes
  sur mon processeur. Il choisit le bon outil et son bonhomme de neige est dans le bon sens (1,5 m, 1,2 m,
  0,8 m). Il écrit « sur la première sphère », « sur la deuxième sphère » : son programme comprend ces mots.

Ce que j'ai vérifié avec de vrais logiciels, sur ma machine :
- Godot 4.7.2, le vrai : ses scènes s'ouvrent dans l'éditeur, chaque forme est à sa place et à sa taille, et la
  bille « mobile » descend la rampe et s'arrête contre le mur.
- Blender 5.3, son moteur sans sa fenêtre : le script bâtit la même scène, l'enregistre en `.blend`, la bille y
  roule aussi, et l'image jointe en sort.
- Ses fichiers MIDI : relus par un lecteur MIDI indépendant (notes, durées, tempo, instruments, batterie).

286 essais automatiques passent, dont 17 écrits pour cette version, sous le Python de la compilation et avec
l'horloge de Windows. J'ai retiré un par un 79 garde-fous de l'atelier et les 34 de la v190 : à chaque retrait,
un essai échoue.

Les toutes dernières retouches sont venues de ces essais : la remarque sur la forme « moins large », les mots
« première », « deuxième », le sol dit en fin de ligne, les mots « titre : » et « resultat : » qu'il recopie
parfois et qui sont maintenant ignorés, les noms proposés pour vos trois logiciels. Elles sont vérifiées par les
essais automatiques et dans les vrais Godot et Blender, mais le modèle n'a pas été relancé après elles.

## Ce qui n'a pas été essayé
- FL Studio lui-même : il n'existe pas pour ma machine. J'ignore s'il charge le fichier qu'on lui tend à
  l'ouverture ; sinon, glissez-le dedans.
- Blender avec sa fenêtre : seul son moteur a tourné ici. La scène devrait apparaître dès l'ouverture, vue par la
  caméra. Si Blender s'ouvre sur sa scène habituelle, dites-le-moi.
- Windows, l'exe, votre carte graphique, et le 12B au-delà d'une réponse.
Si l'un des trois ne s'ouvre pas comme prévu, dites-moi lequel et ce que vous voyez.

## Pour aller plus loin, à décider ensemble
- Qu'il clique et tape lui-même dans un logiciel : je ne le recommande pas. Il n'y verrait rien, et un clic au
  mauvais endroit peut effacer votre travail.
- Qu'il écrive des scripts pour Blender ou Godot : ce serait exécuter du code qu'il a écrit. C'est non tant que
  vous et moi ne l'avons pas décidé autrement, et je vous le déconseille.
- Ce qui me paraît le plus prometteur : lui donner des yeux sur ses œuvres (une image de sa scène, qu'un modèle
  qui voit pourrait regarder), et agrandir son atelier selon ce qu'il proposera : d'autres formes, des
  mouvements, des lumières, d'autres instruments.

## Ce qui ne change pas
Il ne change pas son code, n'exécute rien de ce qu'il écrit, ne se copie pas ailleurs, et « Tout arrêter » coupe
tout. Une mémoire des versions 185 à 190 s'ouvre telle quelle. Cinq nouveaux fichiers de programme
(`liberte_atelier.py`, `liberte_musique.py`, `liberte_scene.py`, `liberte_godot.py`, `liberte_blender.py`) : la
compilation les emporte déjà, le fichier de compilation n'a pas changé. Il peut les lire à l'école, dans le
chapitre de son atelier.
