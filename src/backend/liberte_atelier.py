"""Son atelier : ce que Liberté écrit en notes ou en formes devient un vrai fichier pour les logiciels de Tibo.

Il ne pilote aucun logiciel, et une œuvre n'est pas un programme. Il décrit une mélodie (liberte_musique.py) ou une
scène en 3D (liberte_scene.py). Ce fichier range l'œuvre dans le sous-dossier « atelier » de son dossier, et prépare
ce qu'il faut donner au logiciel prêté par Tibo pour l'ouvrir : le fichier de notes pour un logiciel de musique, le
projet pour Godot, et pour Blender le script liberte_blender.py, écrit par Claude. De ce que Liberté écrit, rien
n'est jamais exécuté par l'ordinateur, et un logiciel ne s'ouvre que si Tibo dit oui. Les programmes de son cours
de code (liberte_cours.py) sont gardés ici comme des textes, à part : ce ne sont pas des œuvres, aucun logiciel ne
les reçoit, et ils ne tournent que dans son espace d'essai (liberte_essai.py).
"""
import os
import re
import sys
import time
from pathlib import Path

from src.backend import liberte_godot as godot, liberte_musique as musique, liberte_scene as scene, settings
from src.backend.liberte_ecole import DOSSIER as COPIE_DU_CODE
from src.backend.liberte_outils import lisible, sans_accent
from src.backend.liberte_rangement import Rangement, _contient, cle_nom, nom_sur, texte_propre

DOSSIER = "atelier"
PAS_CREE = "Rien n'est créé"            # début de ce qu'on lui répond quand une œuvre n'a pas pu être faite
MAX_OEUVRES = 300                       # mélodies, et autant de scènes
LONGUEUR = 1200                         # lettres d'une demande à l'atelier : une mélodie ou une scène entière
# Des logiciels de musique connus, d'après leur nom : pour lui dire dans lequel une mélodie peut s'ouvrir.
_MUSICIENS = re.compile(r"^fl(?:64|32)?(?![a-z])|fl ?studio|lmms|reaper|ableton|cubase|musescore|bitwig|cakewalk"
                        r"|ardour|vlc|wmplayer|midi|musique|music")
MARQUE = "_lisez-moi.txt"               # le mot pour Tibo ; un autre nom que celui du dossier que Liberté crée lui-même

# Ce qu'il peut écrire, outil par outil : ce que c'est, tout ce qu'il peut y mettre, et l'essentiel en bref.
_QUOI = {"composer": "une mélodie : ton programme en fait un fichier de notes, que Tibo peut écouter dans son "
                     "logiciel de musique",
         "construire": "une scène en 3D : ton programme en fait un projet, que Tibo peut ouvrir dans Blender ou Godot"}
_ECRIRE = {
    "composer": "tes notes séparées par des espaces : do ré mi fa sol la si, avec si tu veux un dièse (fa#), un "
                "chiffre d'octave collé (do4 est au milieu du piano, do5 plus aigu), une durée en temps après "
                "deux-points (sol4:2 dure deux temps) et « - » pour un silence. Tu peux ajouter d'autres voix, chacune "
                "après son nom et deux-points : « basse: », « accords: » (Do, Lam, Sol7…), « batterie: » (boum, clac, "
                "tss) ou un instrument (« flûte: »), et « tempo 90 »",
    "construire": "une forme par ligne : cube, sphère, cylindre, cône, pyramide, tore ou plan ; sa couleur ; "
                  "« taille » en mètres (un nombre, ou largeur profondeur hauteur) ; sa place : « en x y z » (x vers "
                  "la droite, y vers le fond, z la hauteur de son dessous, 0 au sol), ou bien « sur », « devant », "
                  "« derrière », « à droite de », « à gauche de » une autre forme. Si tu veux : un nom devant la "
                  "forme (toit : pyramide…), « penché 20 » (en degrés), « mobile » (elle tombera et roulera), et des "
                  "lignes « ciel » ou « sol » suivies d'une couleur"}
_EN_BREF = {"composer": "tes notes séparées par des espaces (do ré mi fa sol la si)",
            "construire": "une forme par ligne (cube, sphère, cylindre, cône, pyramide ou tore, avec sa couleur, sa "
                          "taille et sa place)"}
_LES_SIENNES = {"composer": "tes mélodies", "construire": "tes scènes"}
# De quoi parle-t-on ? Son mode d'emploi entier n'est donné que lorsqu'il est question de musique, ou de 3D.
_SUJETS = {
    "composer": re.compile(r"\b(?:compos|melodi|musi|chanson|chant|berceuse|comptine|rythm|refrain|partition|tempo"
                           r"|instrument|piano|guitare|batterie|fl ?studio|midi\b)"),
    "construire": re.compile(r"\b(?:constru|bati|scene|3d\b|trois dimensions|forme|cube|sphere|pyramide|cylindre"
                             r"|maquette|modelis|sculpt|decor|blender|godot)")}
_AIDE = ("aide", "mode d'emploi", "le mode d'emploi", "comment", "comment faire", "help")


def description(outil, entier=True):
    """Le mode d'emploi d'un outil de son atelier, en entier ou en bref.
    En entier quand on parle de musique ou de 3D ; sinon l'essentiel, parce que sa place de travail est comptée
    et que ses autres outils en ont besoin aussi."""
    if entier:
        return (f"{outil} {_QUOI[outil]}. demande = un titre, deux-points, puis {_ECRIRE[outil]}. Avec le titre "
                f"seul, tu relis ce que tu avais écrit ; avec « liste », tu vois {_LES_SIENNES[outil]}")
    return (f"{outil} {_QUOI[outil]}. demande = un titre, deux-points, puis {_EN_BREF[outil]} ; ou le seul mot "
            "« aide », pour revoir tout ce que tu peux y écrire")


def en_solitaire(outil):
    """Le même mode d'emploi pour un moment où il est seul : le titre et l'œuvre s'écrivent alors à part."""
    return f"{outil} ({_QUOI[outil]} ; titre = son titre, resultat = {_ECRIRE[outil]})"


def en_vue(texte):
    """Les outils de son atelier dont il est question dans ce qu'on vient de se dire."""
    plat = sans_accent(texte)
    return {outil for outil, mots in _SUJETS.items() if mots.search(plat)}


DESCRIPTIONS = {outil: description(outil) for outil in _QUOI}
# Ce qui change d'un genre d'œuvre à l'autre : son sous-dossier, ses mots, et ce qu'on lui rappelle s'il se trompe.
GENRES = {
    "melodie": {"outil": "composer", "dossier": "musique", "nom": "mélodie", "une": "ta mélodie", "fait": "composé", "titre": "Mélodie",
                "rappel": "Écris un titre, deux-points, puis tes notes à toi par leurs noms (do ré mi fa sol la si), "
                          "séparées par des espaces.",
                "sens": "Tu ne l'entends pas : demande à Tibo de l'écouter, et de te dire ce que cela donne."},
    "scene": {"outil": "construire", "dossier": "scenes", "nom": "scène", "une": "ta scène", "fait": "construit", "titre": "Scène",
              "rappel": "Écris un titre, deux-points, puis une forme par ligne : son nom de forme (cube, sphère, "
                        "cylindre, cône, pyramide, tore, plan), sa couleur, sa taille et sa place.",
              "sens": "Tu ne la vois pas : demande à Tibo de la regarder, et de te dire ce que cela donne."},
}
A_LIRE = """Ce dossier est l'atelier de Liberté.

Liberté ne fabrique ici aucun fichier lui-même : il décrit une mélodie avec des notes, ou une scène avec des
formes, et c'est son programme qui fabrique les fichiers. Vous pouvez tout ouvrir, copier, retoucher ou effacer.

musique : chaque mélodie est un fichier MIDI (.mid), avec à côté les notes telles qu'il les a écrites (.txt).
Pour l'écouter dans FL Studio : glissez le .mid dans la fenêtre, ou menu File > Import > MIDI file.

scenes : chaque scène a son dossier. « formes.txt » est ce qu'il a écrit.
Godot : dans la liste des projets, Importer, puis choisissez le fichier « project.godot » de la scène.
Blender : prêtez Blender à Liberté (Réglages, Internet et logiciels) et demandez-lui d'y ouvrir sa scène : son
programme la rebâtit dans Blender et l'enregistre ici, en .blend.

programmes : les petits programmes qu'il écrit pour son cours de code, gardés comme des textes (.txt). Votre
ordinateur ne les lance jamais et aucun logiciel prêté ne les reçoit : le mot rangé dans ce dossier l'explique.

(Ce fichier-ci est écrit par son programme : il ne le voit pas.)
"""


def ouvert():
    """Vrai tant que Tibo n'a pas fermé l'atelier dans les réglages."""
    return settings.get("liberte_atelier") != "non"


def titre_et_corps(demande, genre):
    """Sépare le titre qu'il donne à son œuvre de ce qu'il écrit ensuite : (titre, notes ou formes).
    Le titre est vide s'il n'en a pas mis : ce qui précède les deux-points était déjà une note, une voix ou une
    forme."""
    # « resultat : » recopié de sa consigne n'est ni un titre, ni une note, ni une forme.
    texte = re.sub(r"(?im)^[ \t]*[\"«]?r[ée]sultat[\"»]?[ \t]*[:=][ \t]*", "", texte_propre(demande, 4000)).strip()
    premiere, saut, suite = texte.partition("\n")
    tete, deux_points, reste = premiere.partition(":")
    if deux_points and cle_nom(tete).strip(" «»\"'") in ("titre", "nom", "title"):       # « Titre : Noël »
        tete, deux_points, reste = (reste.partition(":") if ":" in reste else (reste, ":", ""))
    if deux_points:
        titre, corps = tete, reste + saut + suite
    elif saut:
        titre, corps = premiere, suite
    else:
        return "", texte
    mots = sans_accent(titre).split()
    if genre == "melodie":
        du_corps = not musique.lire(titre)["incompris"]
    else:
        du_corps = bool(mots) and (scene.forme_nommee(mots[0]) is not None or any(c.isdigit() for c in titre))
    return ("", texte) if du_corps or not nom_sur(titre) else (nom_sur(titre.strip(" «»\"'"), 40), corps)


def sorte_de_logiciel(fiche):
    """Ce qu'un logiciel prêté sait ouvrir, d'après son nom : « godot », « blender », « musique » ou « autre ».
    Son nom : celui de son fichier, et celui que Tibo lui a donné. « autre » : on ne le connaît pas."""
    fichier, nom = sans_accent(Path(str(fiche.get("chemin") or "")).stem), sans_accent(fiche.get("nom") or "")
    if "godot" in fichier or "godot" in nom:
        return "godot"
    if fichier.startswith("blender") or nom.startswith("blender"):
        return "blender"
    return "musique" if _MUSICIENS.search(fichier) or _MUSICIENS.search(nom) else "autre"


def script_blender():
    """Le script que Blender exécute pour rebâtir une scène : celui de ce programme, écrit par Claude.
    Jamais un fichier du dossier de Liberté."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", "")) / COPIE_DU_CODE / "liberte_blender.py"
    return Path(__file__).with_name("liberte_blender.py")


class Atelier:
    """Le sous-dossier « atelier » de sa maison : ses mélodies et ses scènes.
    Seul son programme y écrit, à partir de ce que Liberté décrit ; un titre qu'il donne ne désigne jamais qu'une
    œuvre de ce dossier."""

    def __init__(self, maison, rangement=None):
        self.maison = Path(maison)
        self.rangement = rangement      # le dossier qu'il a créé lui-même : l'atelier ne prend pas son nom

    def racine(self):
        """Le dossier de l'atelier. Il s'appelle « son atelier » si Liberté a déjà nommé « atelier » son dossier à lui."""
        a_lui = cle_nom((self.rangement.etat.get("nom") if self.rangement else "") or "")
        # Même si sa mémoire a perdu ce dossier : il porte encore le mot que son programme y a laissé pour Tibo.
        le_sien = a_lui == DOSSIER or (self.maison / DOSSIER / Rangement.MARQUE).is_file()
        return self.maison / ("son " + DOSSIER if le_sien else DOSSIER)

    def existe(self):
        """Vrai s'il y a déjà créé quelque chose : son établi apparaît alors dans le jardin."""
        return any((self.racine() / mots["dossier"]).is_dir() for mots in GENRES.values())

    def _dedans(self, chemin):
        """Vrai si ce chemin est bien dans l'atelier, lui-même dans sa maison, une fois suivis les liens."""
        return _contient(self.maison, self.racine()) and _contient(self.racine(), chemin)

    def _rayon(self, genre, creer=False):
        """Le sous-dossier d'un genre d'œuvre (« musique », « scenes »). Créé à la demande, avec le mot pour Tibo."""
        racine = self.racine()
        rayon = racine / GENRES[genre]["dossier"]
        # Avant de rien créer : si un lien a pris la place de l'atelier, rien ne doit s'écrire de l'autre côté.
        if rayon.is_symlink() or racine.is_symlink() or not self._dedans(rayon):
            raise OSError("ce n'est pas un dossier de son atelier")
        if creer:
            rayon.mkdir(parents=True, exist_ok=True)
            marque = racine / MARQUE
            if not marque.exists() and not marque.is_symlink():
                marque.write_text(A_LIRE, encoding="utf-8")
        return rayon

    def oeuvres(self, genre=None):
        """Ses œuvres, de la plus récente à la plus ancienne.
        Pour chacune : « genre », « titre », « t », « chemin » (le fichier de notes ou le dossier de la scène) et
        « source » (ce qu'il avait écrit)."""
        trouvees = []
        for g in (genre,) if genre else GENRES:
            try:
                contenu = sorted(self._rayon(g).iterdir())
            except OSError:
                continue
            for f in contenu:
                try:
                    if f.is_symlink() or f.name.startswith(("_", ".")):
                        continue
                    if g == "melodie" and f.is_file() and f.suffix.lower() == ".mid":
                        trouvees.append({"genre": g, "titre": f.stem, "t": f.stat().st_mtime, "chemin": f,
                                         "source": f.with_suffix(".txt")})
                    elif g == "scene" and f.is_dir() and (f / "scene.json").is_file():
                        trouvees.append({"genre": g, "titre": f.name, "t": (f / "scene.json").stat().st_mtime,
                                         "chemin": f, "source": f / "formes.txt"})
                except OSError:
                    continue
        return sorted(trouvees, key=lambda o: -o["t"])

    def trouver(self, nom, genres=tuple(GENRES)):
        """L'œuvre que désignent ces mots, ou None.
        Son titre, aux majuscules et aux accents près, ou une phrase qui le contient ; et pour « ma dernière
        mélodie » ou « ma scène », la plus récente."""
        dit = cle_nom(str(nom or "").strip(" .«»\"'"))
        siennes = [o for o in self.oeuvres() if o["genre"] in genres]
        exacte = next((o for o in siennes if cle_nom(o["titre"]) == dit), None)
        if exacte or not dit:
            return exacte
        # « ma dernière scène » ne désigne pas celle qui s'appelle « Scène », faute d'avoir reçu un titre.
        dedans = [o for o in siennes if f" {cle_nom(o['titre'])} " in f" {dit} "
                  and cle_nom(o["titre"]) not in ("scene", "melodie", "musique", "morceau", "oeuvre")]
        if dedans:
            return max(dedans, key=lambda o: len(o["titre"]))
        vague = re.search(r"\b(?:dern|vien|melodie|musique|morceau|scene|oeuvre|creation)", dit)
        return siennes[0] if vague and siennes else None

    def relire(self, oeuvre, limite=1500):
        """Ce qu'il avait écrit pour cette œuvre, tel quel : pour la reprendre, il doit l'avoir sous les yeux."""
        try:
            if not self._dedans(oeuvre["source"]) or oeuvre["source"].is_symlink():
                return ""
            with open(oeuvre["source"], "rb") as fichier:
                return texte_propre(lisible(fichier.read(40_000)), limite)
        except OSError:
            return ""

    def liste(self, genre):
        """La liste de ses mélodies ou de ses scènes, telle qu'on la lui montre."""
        siennes, mots = self.oeuvres(genre), GENRES[genre]
        if not siennes:
            return f"Tu n'as encore {mots['fait']} aucune {mots['nom']}."
        return (f"Tes {mots['nom']}s, de la plus récente à la plus ancienne : " + ", ".join(
            f"« {o['titre']} » ({time.strftime('%d/%m/%Y', time.localtime(o['t']))})" for o in siennes[:30])
            + (f", et {len(siennes) - 30} autres" if len(siennes) > 30 else "") + ".")

    def _titre_libre(self, genre, titre):
        """Ce titre s'il est libre, sinon le même avec un numéro.
        Une œuvre n'en écrase jamais une autre : Tibo a peut-être retouché l'ancienne."""
        pris = {cle_nom(nom) for f in self._rayon(genre).iterdir() for nom in (f.name, f.stem)}
        base, n = titre, 2
        while cle_nom(titre) in pris:
            titre, n = f"{base} {n}", n + 1
        return titre

    def _ecrire(self, fichier, contenu):
        """Écrit un fichier de l'atelier, et seulement là. Les fichiers de Godot gardent leurs fins de ligne."""
        if fichier.is_symlink() or not self._dedans(fichier.parent):
            raise OSError("hors de son atelier")
        if isinstance(contenu, bytes):
            fichier.write_bytes(contenu)
        else:
            with open(fichier, "w", encoding="utf-8", newline="\n") as ouvert:
                ouvert.write(contenu)

    def creer(self, genre, demande, titre=""):
        """Son outil « composer » ou « construire ». Rend ({« genre », « titre »} ou None, ce qu'on lui en dit).
        Avec un titre seul il relit une œuvre, avec « liste » il les voit toutes : rien n'est alors créé.
        « titre » : celui qu'il a donné à part, quand il crée seul ; celui de sa demande passe devant."""
        mots = GENRES[genre]
        dit, corps = titre_et_corps(demande, genre)
        titre = dit or nom_sur(titre, 40)
        lue = (musique if genre == "melodie" else scene).lire(corps)
        compris = lue["compris"] if genre == "melodie" else len(lue["formes"])
        seul = " ".join(texte_propre(demande, 200).split()).strip(" .:«»\"'")
        # Le titre d'une de ses œuvres, tout seul : il veut la relire. (« La mare » se lirait aussi comme une note.)
        ancienne = next((o for o in self.oeuvres(genre) if cle_nom(o["titre"]) == cle_nom(seul)), None)
        if not compris or ancienne:
            if cle_nom(seul) in ("liste", "la liste", "ma liste", "tout", "toutes"):
                return None, self.liste(genre)
            if cle_nom(seul) in _AIDE:
                return None, f"{PAS_CREE} pour l'instant. Voici tout ce que tu peux écrire : {description(mots['outil'])}."
            ancienne = ancienne or (self.trouver(seul, (genre,)) if seul and len(seul) <= 60 else None)
            if ancienne:
                return None, (f"Voici ce que tu avais écrit pour {mots['une']} « {ancienne['titre']} » :\n"
                              f"{self.relire(ancienne) or '(le texte n’est plus là)'}\n"
                              "Pour la reprendre, redonne un titre, deux-points, puis tout ce qu'elle doit contenir.")
            quoi = "aucune note" if genre == "melodie" else "aucune forme"
            return None, f"{PAS_CREE} : je n'ai trouvé {quoi} dans ta demande. {mots['rappel']}"
        if compris < len(lue["incompris"]):
            pas_compris = ", ".join(f"« {mot} »" for mot in lue["incompris"][:5])
            return None, (f"{PAS_CREE} : je n'ai pas compris la plus grande partie de ce que tu as écrit ({pas_compris}"
                          f"…). {mots['rappel']}")
        try:
            rayon = self._rayon(genre, creer=True)
            if len(self.oeuvres(genre)) >= MAX_OEUVRES:
                return None, (f"{PAS_CREE} : ton atelier contient déjà {MAX_OEUVRES} {mots['nom']}s, c'est le plus "
                              "qu'il peut tenir. Demande à Tibo d'y faire de la place.")
            titre = self._titre_libre(genre, titre or mots["titre"])
            if genre == "melodie":
                self._ecrire(rayon / f"{titre}.txt", texte_propre(corps, 4000) + "\n")
                self._ecrire(rayon / f"{titre}.mid", musique.midi(lue, titre))
                recit = musique.raconter(lue)
            else:
                dossier = rayon / titre
                dossier.mkdir()
                projet, fichier = godot.projet(lue, titre)
                for nom, contenu in (("formes.txt", texte_propre(corps, 4000) + "\n"), ("project.godot", projet),
                                     ("scene.tscn", fichier), ("scene.json", scene.pour_blender(lue, titre))):
                    self._ecrire(dossier / nom, contenu)
                recit = scene.raconter(lue)
        except OSError:
            return None, f"{PAS_CREE} : {mots['une']} n'a pas pu être écrite sur le disque. Dis-le à Tibo."
        return {"genre": genre, "titre": titre}, (
            f"C'est {mots['fait']} : {mots['une']} « {titre} » est dans ton atelier. Voici ce que ton programme en a "
            f"compris et mesuré.\n{recit}\n{mots['sens']}")

    def pour_ce_logiciel(self, fiche, mots):
        """L'œuvre que désignent ces mots, pour l'ouvrir dans ce logiciel.
        D'abord parmi celles qu'il sait ouvrir (« ma dernière scène » dans Blender n'est pas une mélodie), sinon
        par son titre exact."""
        sorte = sorte_de_logiciel(fiche)
        genres = ("scene",) if sorte in ("godot", "blender") else ("melodie",)
        exacte = next((o for o in self.oeuvres() if cle_nom(o["titre"]) == cle_nom(str(mots).strip(" .«»\"'"))), None)
        return self.trouver(mots, genres) or exacte

    def pour(self, fiche, oeuvre, sur=False):
        """Ce qu'il faut donner à un logiciel prêté pour qu'il ouvre cette œuvre.
        Rend (la liste, ce que l'écran en dira à Tibo), ou (None, pourquoi ce n'est pas possible). Tout vient de ce
        programme : aucun mot de Liberté ne devient une option du logiciel. « sur » : seulement si l'on sait que ce
        logiciel ouvre ce genre d'œuvre."""
        # Des chemins entiers : le logiciel démarre dans son propre dossier, et aucun ne peut passer pour une option.
        sorte, chemin = sorte_de_logiciel(fiche), Path(os.path.abspath(oeuvre["chemin"]))
        if not self._dedans(chemin) or chemin.is_symlink() or not chemin.exists():
            return None, "cette œuvre n'est plus dans ton atelier"
        if oeuvre["genre"] == "melodie":
            if sorte in ("godot", "blender") or (sur and sorte != "musique"):
                return None, "une mélodie s'ouvre dans un logiciel de musique, pas dans Blender ni dans Godot"
            return [str(chemin)], f"le fichier « {chemin.name} » de son atelier"
        if sorte == "godot":
            return ["--editor", "--path", str(chemin)], "le projet Godot de cette scène, dans son atelier"
        if sorte == "blender":
            script, batie = Path(os.path.abspath(script_blender())), chemin / f"{oeuvre['titre']}.blend"
            # Déjà bâtie une première fois : c'est ce fichier-là qui s'ouvre, avec ce que Tibo y a peut-être
            # retouché. Blender n'y exécute alors aucun script.
            if batie.is_file() and not batie.is_symlink():
                return ["--disable-autoexec", str(batie)], f"le fichier « {batie.name} », déjà bâti dans son atelier"
            if batie.exists() or batie.is_symlink():
                return None, f"un fichier « {batie.name} » qui n'est pas une scène occupe sa place dans ton atelier"
            if not script.is_file() or not (chemin / "scene.json").is_file():
                return None, "cette installation n'a pas le script qui rebâtit une scène dans Blender"
            return (["--python", str(script), "--", str(chemin / "scene.json"), str(batie)],
                    "Blender la rebâtira avec le script de son programme, écrit par Claude, et l'enregistrera dans "
                    "son atelier")
        return None, "une scène s'ouvre dans Blender ou dans Godot"
