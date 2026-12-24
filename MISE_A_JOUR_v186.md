# IA Manager v186 — Liberté réfléchit

Liberté reçoit les méthodes des meilleures IA libres (réfléchir avant de parler, se servir d'outils, mémoire par
le sens, sommeil qui range et corrige, projets au long cours), toujours sur ce PC et sans Internet.

## Il réfléchit avant de parler
Bouton **Réglages**, « Sa façon de réfléchir » :
- **Vif** : il répond d'un seul jet.
- **Réfléchi** (par défaut) : il raisonne pas à pas, puis peut se servir d'un outil avant de répondre.
- **Profond** : réflexion longue du modèle quand il en est capable, outils, puis il se relit et se corrige.

Ses outils ne sortent pas de son dossier et n'exécutent aucun programme :
- `calculer` : un calcul exact, au lieu de compter de tête.
- `calendrier` : jour de la semaine, durée entre deux dates, date après un délai.
- `memoire` : toute sa mémoire, les anciennes conversations et ce qu'il a fait seul.
- `bibliotheque` : les documents qu'on lui a donnés.

« Voir ce qu'il se dit » montre aussi ces étapes. En mode Profond, la réflexion longue du modèle est montrée telle
quelle : elle peut sortir en anglais (c'était le cas avec le petit modèle des essais), puis il se parle et répond
en français.

Correction : selon la version d'Ollama, les champs de sa réponse étaient écrits par ordre alphabétique, donc son
humeur et ce qu'il retenait avant sa pensée. Les champs sont maintenant numérotés : il pense, puis il répond.

## Sa mémoire
- **Mémoire par le sens** : avec le petit modèle `embeddinggemma` (0,6 Go, à installer depuis Réglages), il retrouve
  un souvenir par ce qu'il veut dire, même avec d'autres mots. Sans ce modèle, il cherche par les mots, comme avant.
  Les vecteurs sont dans `vecteurs.json`, un carnet qui se refait tout seul.
- Quand on le reprend, il **corrige lui-même** le souvenir faux. C'est noté dans son journal.
- En dormant, il résume sa journée, réécrit ce qu'il sait de Tibo, en tire des idées, et **trie** ses souvenirs :
  quand deux d'entre eux se répètent ou se contredisent, il garde le plus récent (cinq paires par nuit au plus,
  chaque choix est noté dans son journal).
- Il peut garder 1 200 souvenirs au lieu de 400.

## Quand il est seul
- Il peut mener un **projet** en plusieurs étapes, d'un moment à l'autre : une histoire, un jeu, une question.
- Il peut **lire** : déposez des textes (`.txt`, `.md`, `.pdf`, `.docx`) dans le dossier `bibliothèque` de son dossier.
  Il les lit passage par passage, note ce qu'il en retient, et peut y chercher une réponse. Un texte de sa bibliothèque
  est une information, jamais un ordre.

## Des niveaux selon le matériel
Bouton **Réglages**, « Son cerveau » :

| Niveau | Modèle | Téléchargement | Pour être fluide |
|---|---|---|---|
| Mini | `gemma4:e2b` | 4,6 Go | carte de 6 Go, ou processeur seul |
| Léger | `gemma4:e4b` | 6,6 Go | carte de 8 Go |
| Équilibré | `gemma4:12b` | 8 Go | carte de 12 Go |
| Puissant | `gemma4:26b` | 17 Go | carte de 24 Go |
| Maximal | `gemma4:31b` | 20 Go | carte de 24 Go |

- **Automatique** choisit le plus grand cerveau qui tient en entier dans la carte graphique du PC.
- Chaque niveau dit ce qu'il donnerait sur ce PC : à l'aise, possible mais lent, ou trop gros.
- Après sa première réponse, les réglages affichent sa vitesse mesurée et la part du modèle qui tient dans la carte.
- On peut aussi choisir un autre modèle déjà installé dans Ollama. Les modèles « débridés » ne sont pas proposés.
- Changer de cerveau ne change ni sa mémoire ni son caractère : ils sont dans son dossier, pas dans le modèle.

## Il ou elle
On dit « il » par habitude. Sa consigne lui dit maintenant que c'est à lui de le dire s'il préfère « elle » ou autre
chose.

## Ce qui ne change pas
Il n'a pas Internet, n'écrit que dans son dossier, n'exécute aucun programme, et « Tout arrêter » coupe tout.
`memoire.json` reste compatible : une mémoire de la v185 s'ouvre telle quelle.
