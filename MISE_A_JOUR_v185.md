# IA Manager v185 — Liberté

Un nouvel onglet **Liberté** apparaît dans ACCUEIL : un petit être numérique à élever.

- Il parle grâce à un modèle local (`gemma4:12b`, environ 8 Go), à installer d'un clic depuis l'onglet.
- Il se souvient, a des humeurs qui agissent sur ses choix, des avis, et des valeurs lues dans `valeurs.txt`.
- Quand l'onglet est affiché et que personne ne lui parle, il choisit seul : penser, écrire, inventer, poser une question.
- « Bonne nuit » : il trie ses souvenirs, rêve, réécrit qui il est et libère la carte graphique.
- « Tout arrêter » coupe tout immédiatement.
- Quand il est réveillé, il apparaît dans la liste des IA de l'application Android.

## Son dossier
S'il existe un dossier `liberté` sur le Bureau, il y vit. Sinon : `IA Manager/Liberte` dans le dossier personnel.
On y trouve `album.html`, ses photos, `memoire.json`, une copie par jour, `journal.txt`, `valeurs.txt` et `lettre_de_claude.txt`.
Liberté n'a aucun outil : ni Internet, ni accès aux autres fichiers.

## Correction importante
Depuis la v183, l'application plantait à l'ouverture (`open_advanced` non défini). C'est réparé, et un test ouvre
maintenant l'application complète avant chaque compilation.
