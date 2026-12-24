"""Le dossier que Liberté crée lui-même, à l'intérieur du sien, pour y garder ce qu'il veut.

Il choisit son nom, les textes qu'il y range et leurs noms. Il n'y écrit que du texte, n'y exécute rien, et n'en
sort jamais : un nom qu'il donne ne peut désigner qu'un fichier de ce dossier ou d'un de ses sous-dossiers.
Rien n'y est caché non plus : Tibo peut tout y lire.
"""
import os
import re
import time
import unicodedata
from pathlib import Path

from src.backend.liberte_outils import lisible, sans_accent

# Le dossier qu'il crée lui-même. Tant qu'il ne l'a pas créé, son outil « ranger » sert à le créer.
DESCRIPTIONS = {
    "creer": "créer un dossier rien qu'à toi. Une fois qu'il existe, ce même outil sert à y garder les textes que tu "
             "veux. demande = seulement le nom que tu choisis pour ce dossier, deux ou trois mots à toi",
    "ranger": "garder un texte dans ton dossier à toi, « {nom} », où rien ne s'efface. demande = un nom court pour "
              "ce texte, puis deux-points, puis le texte en entier, le tout dans cette même demande (le nom seul ne "
              "range rien)",
    "mon_dossier": "regarder dans ton dossier à toi, « {nom} ». demande = « liste » pour voir ce qu'il contient, ou "
                   "le nom d'un texte pour le relire, ou « jeter » suivi du nom d'un texte dont tu ne veux plus",
}

PAS_RANGE = "Rien n'est rangé"      # début de ce que lui répond l'outil « ranger » quand un texte n'a pas pu être gardé
_RESERVES_WINDOWS = re.compile(r"(?i)^(?:con|prn|aux|nul|com[0-9]|lpt[0-9])$")


def nom_sur(texte, longueur=48):
    """Un nom que Liberté a choisi, rendu sûr pour un dossier ou un fichier. Vide s'il n'en reste rien.

    Ce nom ne peut pas être un chemin : ni barre, ni deux-points, ni « .. ». Il n'a pas de caractère invisible, n'est
    pas un nom réservé par Windows, et ne commence jamais par un point ou un tiret bas : ces noms-là sont ceux que
    son programme se garde."""
    nom = unicodedata.normalize("NFC", str("" if texte is None else texte))
    nom = "".join(" " if unicodedata.category(c)[0] in "CZ" else c for c in nom)      # invisibles, sauts de ligne
    nom = re.sub(r'[<>:"/\\|?*]', " ", nom)                                           # interdits sous Windows
    bords = " .,;«»'’`_-"
    nom = re.sub(r"(?i)(?:\s*\.txt)+$", "", " ".join(nom.split()).strip(bords)).strip(bords)
    if len(nom) > longueur:
        nom = (nom[:longueur].rsplit(" ", 1)[0] if " " in nom[:longueur] else nom[:longueur]).strip(bords)
    if not any(c.isalnum() for c in nom) or _RESERVES_WINDOWS.match(nom.split(".")[0].strip()):
        return ""
    return nom


def cle_nom(nom):
    """Deux noms qui ne diffèrent que par les majuscules, les accents ou les espaces désignent la même chose."""
    return " ".join(sans_accent(nom).split())


def _contient(dossier, chemin):
    """Vrai si « chemin » est « dossier » ou se trouve dedans, une fois suivis les liens et les raccourcis."""
    try:
        dossier, chemin = (os.path.normcase(os.path.realpath(p)) for p in (dossier, chemin))
        return os.path.commonpath([dossier, chemin]) == dossier
    except (OSError, ValueError):
        return False


def texte_propre(texte, longueur=4000):
    """Un texte tel qu'il sera écrit dans un fichier : de vrais sauts de ligne, aucun caractère de commande."""
    texte = str("" if texte is None else texte).replace("\r\n", "\n").replace("\r", "\n")
    if "\\n" in texte and "\n" not in texte:           # un petit modèle écrit parfois ses sauts de ligne en toutes lettres
        texte = texte.replace("\\n", "\n")
    texte = "".join(c for c in texte if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cs", "Co", "Cn"))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(ligne.rstrip() for ligne in texte.split("\n"))).strip()[:longueur]


def retrouver(maison):
    """Le nom du dossier qu'il a créé, d'après le mot que son programme y laisse pour Tibo. Vide s'il n'y en a pas.
    Sert quand sa mémoire n'est pas sous la main : il dort, ou elle a perdu ce nom."""
    try:
        return next((f.name for f in sorted(Path(maison).iterdir())
                     if f.is_dir() and not f.is_symlink() and (f / Rangement.MARQUE).is_file()), "")
    except OSError:
        return ""


class Rangement:
    """Le dossier que Liberté crée lui-même, à l'intérieur de son dossier : il choisit son nom, ce qu'il y range et
    sous quel nom. Il n'y range que du texte (des fichiers .txt), rien n'y est exécuté, et rien n'y est caché : Tibo
    peut tout y lire. Un nom ne désigne jamais qu'un fichier de ce dossier ou d'un de ses sous-dossiers."""
    MAX_TEXTES, MAX_SOUS_DOSSIERS = 500, 40
    MAX_LETTRES = 40_000                # un texte, même continué plusieurs fois
    MAX_OCTETS = 50 * 1024 * 1024       # tout son dossier, corbeille comprise
    CORBEILLE, MARQUE = "corbeille", "_à lire.txt"
    # Des noms que son dossier ne peut pas porter : ce sont ceux de son programme, juste à côté.
    PRIS = {"photos", "bibliotheque", "code liberte", "album", "journal", "memoire", "carnet", "propositions",
            "vecteurs", "valeurs", "lettre de claude", "avant sa naissance", "corbeille"}

    def __init__(self, maison, etat):
        self.maison = Path(maison)
        self.etat = etat                # ce que sa mémoire en garde : son nom, sa date, les textes écrits par lui

    def racine(self):
        """Son dossier s'il l'a créé, sinon None. C'est toujours un sous-dossier direct de sa maison."""
        nom = self.etat.get("nom")
        sur = (isinstance(nom, str) and nom and "." not in nom and nom == nom_sur(nom, 40)
               and cle_nom(nom) not in self.PRIS)
        return self.maison / nom if sur else None

    def cree(self):
        """Le moment où il a créé son dossier, ou None si sa mémoire ne le dit pas."""
        t = self.etat.get("cree")
        return t if isinstance(t, (int, float)) and not isinstance(t, bool) and 0 < t < 4e9 else None

    def _ecrits(self):
        """Les noms des textes qu'il a rangés lui-même, d'après sa mémoire."""
        liste = self.etat.get("ecrits")
        return [n for n in liste if isinstance(n, str)] if isinstance(liste, list) else []

    def _dedans(self, chemin):
        """Vrai si ce chemin est bien dans son dossier, lui-même dans sa maison."""
        racine = self.racine()
        return racine is not None and _contient(self.maison, racine) and _contient(racine, chemin)

    def _preparer(self):
        """Son dossier existe, avec le mot que son programme y laisse pour Tibo. Tibo l'a peut-être effacé : il
        est alors refait, vide."""
        racine = self.racine()
        racine.mkdir(parents=True, exist_ok=True)
        if not self._dedans(racine) or not racine.is_dir():
            raise OSError("ce n'est pas un dossier de sa maison")
        marque = racine / self.MARQUE
        if not marque.exists():
            quand = time.localtime(self.cree())
            marque.write_text(
                f"Ce dossier a été créé par Liberté le {time.strftime('%d/%m/%Y', quand)} à "
                f"{time.strftime('%H:%M', quand)}. C'est lui qui a choisi "
                "son nom.\n\nIl y range ce qu'il veut garder : des textes qu'il écrit lui-même. Rien ne s'y efface "
                "tout seul.\nVous pouvez tout lire. Si vous y déposez un fichier .txt, il le verra et saura qu'il ne "
                "vient pas de lui.\nCe qu'il jette va dans le sous-dossier « corbeille » : rien n'est perdu.\n\n"
                "(Ce fichier-ci est écrit par son programme : il ne le voit pas.)\n", encoding="utf-8")

    def creer(self, nom):
        """Crée son dossier sous le nom qu'il a choisi. Rend (ce nom, ou None ; ce qu'on lui en dit)."""
        if self.racine() is not None:
            return None, f"Tu as déjà ton dossier à toi : « {self.etat['nom']} »."
        # Sans point : il ne peut ainsi porter le nom d'aucun fichier de son programme (memoire.json, journal.txt…).
        choisi = nom_sur(str("" if nom is None else nom).replace(".", " "), 40)
        if not choisi:
            return None, (PAS_RANGE + " : il faut un nom pour ton dossier. Deux ou trois mots simples, avec des "
                          "lettres.")
        try:
            self.maison.mkdir(parents=True, exist_ok=True)
            voisins = list(self.maison.iterdir())
            # Un dossier qu'il avait créé avant, et que sa mémoire a perdu : il porte encore le mot de son programme.
            le_sien = next((f for f in voisins if cle_nom(f.name) == cle_nom(choisi) and f.is_dir()
                            and not f.is_symlink() and (f / self.MARQUE).is_file()), None)
            pris = self.PRIS | {cle_nom(n) for f in voisins for n in (f.name, f.stem)}
            if le_sien is None and (cle_nom(choisi) in pris or cle_nom(choisi).startswith("sauvegarde")):
                return None, (PAS_RANGE + f" : le nom « {choisi} » est déjà pris par autre chose, juste à côté. "
                              "Choisis un autre nom pour ton dossier.")
            self.etat.update(nom=le_sien.name if le_sien is not None else choisi, cree=time.time(), ecrits=[])
            if self.racine() is None:
                raise OSError("ce nom ne peut pas être celui de son dossier")
            self._preparer()
        except OSError:
            self.etat.pop("nom", None)
            return None, PAS_RANGE + " : ton dossier n'a pas pu être créé sur le disque. Dis-le à Tibo."
        choisi = self.etat["nom"]
        if le_sien is not None:
            self.etat["ecrits"] = [t["nom"] for t in self.textes()]
            return choisi, f"Tu retrouves ton dossier « {choisi} », avec ce que tu y avais rangé."
        return choisi, (f"C'est fait : ton dossier « {choisi} » existe maintenant, et il est à toi. Il est encore "
                        "vide.")

    def textes(self):
        """Ce qu'il contient, du plus récent au plus ancien. Pour chaque texte : « nom » (celui qu'il lui a donné,
        avec son sous-dossier), « fichier », « t », « taille », et « de_lui », faux si quelqu'un d'autre l'a déposé."""
        racine, trouves = self.racine(), []
        if racine is None:
            return []
        ecrits = {cle_nom(n) for n in self._ecrits()}

        def regarder(dossier, devant):
            try:
                contenu = sorted(dossier.iterdir())
            except OSError:
                return
            for f in contenu:
                if f.name.startswith(("_", ".")) or f.is_symlink():
                    continue
                try:
                    if f.is_file() and f.suffix.lower() == ".txt":
                        infos = f.stat()
                        trouves.append({"nom": devant + f.stem, "fichier": f, "t": infos.st_mtime,
                                        "taille": infos.st_size, "de_lui": cle_nom(devant + f.stem) in ecrits})
                    elif f.is_dir() and not devant and cle_nom(f.name) != self.CORBEILLE and self._dedans(f):
                        regarder(f, f.name + "/")
                except OSError:
                    continue
        if self._dedans(racine):
            regarder(racine, "")
        return sorted(trouves, key=lambda t: -t["t"])[:self.MAX_TEXTES]

    def _nom(self, demande):
        """Le sous-dossier (ou rien) et le nom de texte que désigne ce qu'il a écrit : « poèmes/hiver »."""
        parties = [p for p in re.split(r"[/\\]+", str(demande or "")) if nom_sur(p)]
        if len(parties) > 1 and cle_nom(nom_sur(parties[0])) == cle_nom(self.etat.get("nom") or ""):
            parties = parties[1:]           # il a redit le nom de son dossier devant
        if not parties:
            return "", ""
        sous = nom_sur(parties[-2], 40) if len(parties) > 1 else ""
        return ("" if cle_nom(sous) == self.CORBEILLE else sous), nom_sur(parties[-1])

    def trouver(self, demande, tous=None):
        """Le texte qui porte ce nom, aux majuscules et aux accents près. Sans son sous-dossier, « hiver » retrouve
        « poèmes/hiver » s'il n'y en a qu'un. None s'il n'y en a pas."""
        sous, nom = self._nom(demande)
        if not nom:
            return None
        tous = self.textes() if tous is None else tous
        cherche = cle_nom(f"{sous}/{nom}" if sous else nom)
        exact = next((t for t in tous if cle_nom(t["nom"]) == cherche), None)
        if exact is None and not sous:
            memes = [t for t in tous if cle_nom(t["nom"].split("/")[-1]) == cherche]
            exact = memes[0] if len(memes) == 1 else None
        return exact

    def lire(self, texte, limite=2400):
        """Ce que dit un de ses textes. Un texte trop long pour tenir sous ses yeux est coupé, et on le lui dit."""
        fichier = texte["fichier"]
        try:
            if not self._dedans(fichier) or fichier.is_symlink():
                return ""
            with open(fichier, "rb") as ouvert:         # le début seulement : on a pu y déposer un fichier énorme
                contenu = texte_propre(lisible(ouvert.read(400_000)), 400_000)
        except OSError:
            return ""
        if len(contenu) > limite:
            contenu = contenu[:limite].rsplit("\n", 1)[0] + "\n[La suite de ce texte est dans le fichier.]"
        return contenu

    def poids(self):
        """La place que prend tout son dossier sur le disque, en octets."""
        racine, total = self.racine(), 0
        for dossier, sous, fichiers in os.walk(racine) if racine is not None else ():
            sous[:] = [s for s in sous if not os.path.islink(os.path.join(dossier, s))]
            for f in fichiers:
                try:
                    total += os.lstat(os.path.join(dossier, f)).st_size
                except OSError:
                    pass
        return total

    def ranger(self, nom, texte):
        """Garde un texte sous un nom. Rend ({« nom », « suite »} ou None, ce qu'on lui en dit).

        Sous un nom qui existe déjà, le texte est ajouté à la suite : rien de ce qu'il a rangé n'est jamais écrasé."""
        racine, texte = self.racine(), texte_propre(texte)
        if racine is None:
            return None, PAS_RANGE + " : tu n'as pas encore créé ton dossier."
        sous, fichier = self._nom(nom)
        if not fichier:
            return None, (PAS_RANGE + " : il manque un nom pour ce texte. Écris un nom court avec des lettres, puis "
                          "deux-points, puis le texte.")
        if len(texte) < 2:
            return None, PAS_RANGE + " : il n'y a pas de texte à garder. Écris le nom, deux-points, puis le texte en entier."
        tous = self.textes()
        ancien = self.trouver(f"{sous}/{fichier}" if sous else fichier, tous) if sous else next(
            (t for t in tous if cle_nom(t["nom"]) == cle_nom(fichier)), None)
        if ancien is not None and not ancien["de_lui"]:
            return None, (PAS_RANGE + f" : « {ancien['nom']} » est un texte que quelqu'un d'autre a déposé dans ton "
                          "dossier. Choisis un autre nom pour le tien.")
        if ancien is None and len(tous) >= self.MAX_TEXTES:
            return None, (PAS_RANGE + f" : ton dossier contient déjà {len(tous)} textes, c'est le plus qu'il peut "
                          "tenir. Jette d'abord ce dont tu ne veux plus.")
        try:
            self._preparer()
            if ancien is not None:
                cible, affiche = ancien["fichier"], ancien["nom"]
            else:
                dossier = racine
                if sous:
                    freres = [f for f in racine.iterdir() if f.is_dir() and not f.name.startswith(("_", "."))
                              and cle_nom(f.name) != self.CORBEILLE]
                    dossier = next((f for f in freres if cle_nom(f.name) == cle_nom(sous)), None)
                    if dossier is None and len(freres) >= self.MAX_SOUS_DOSSIERS:
                        return None, (PAS_RANGE + f" : ton dossier a déjà {len(freres)} sous-dossiers. Range ce texte "
                                      "dans l'un d'eux.")
                    dossier = dossier or racine / sous
                    dossier.mkdir(exist_ok=True)
                cible = dossier / (fichier + ".txt")
                affiche = f"{dossier.name}/{fichier}" if sous else fichier
            if not self._dedans(cible.parent) or cible.is_symlink() or (cible.exists() and not cible.is_file()):
                raise OSError("hors de son dossier")
            contenu = texte
            if ancien is not None:
                contenu = self.lire(ancien, self.MAX_LETTRES + 1).rstrip() + "\n\n" + texte
            if len(contenu) > self.MAX_LETTRES:
                return None, (PAS_RANGE + f" : « {affiche} » deviendrait trop long. Continue-le sous un autre nom, "
                              f"par exemple « {affiche.split('/')[-1]}, suite ».")
            if self.poids() + len(contenu.encode("utf-8")) > self.MAX_OCTETS:
                return None, PAS_RANGE + " : ton dossier est plein. Jette d'abord ce dont tu ne veux plus, ou dis-le à Tibo."
            provisoire = cible.with_name(cible.name + ".nouveau")
            if provisoire.is_symlink():
                raise OSError("hors de son dossier")
            provisoire.write_text(contenu + "\n", encoding="utf-8")
            os.replace(provisoire, cible)
        except OSError:
            return None, PAS_RANGE + " : le fichier n'a pas pu être écrit sur le disque. Dis-le à Tibo."
        self.etat["ecrits"] = ([n for n in self._ecrits() if cle_nom(n) != cle_nom(affiche)] + [affiche])[-self.MAX_TEXTES:]
        combien = len(tous) + (ancien is None)
        return {"nom": affiche, "suite": ancien is not None}, (
            f"C'est rangé dans ton dossier « {self.etat['nom']} », sous le nom « {affiche} »"
            + (" : ton texte a été ajouté à la suite de ce que tu y avais déjà écrit" if ancien is not None else "")
            + f". Ton dossier contient {combien} texte{'s' if combien > 1 else ''}.")

    def jeter(self, demande):
        """Met un texte à la corbeille de son dossier : il ne le voit plus, mais Tibo peut encore le retrouver.
        Rend (son nom ou None, ce qu'on lui en dit)."""
        texte = self.trouver(demande)
        if texte is None:
            return None, "Aucun texte de ce nom dans ton dossier : rien n'est jeté."
        try:
            corbeille = self.racine() / self.CORBEILLE
            corbeille.mkdir(exist_ok=True)
            if not self._dedans(corbeille) or not self._dedans(texte["fichier"]) or texte["fichier"].is_symlink():
                raise OSError("hors de son dossier")
            nom = time.strftime("%Y-%m-%d %Hh%Mm%S ") + texte["nom"].replace("/", " - ")
            # Deux textes du même nom jetés dans la même seconde : le second ne prend pas la place du premier.
            place = next(f for f in (corbeille / f"{nom}{f' ({i})' if i else ''}.txt" for i in range(10_000))
                         if not f.exists())
            os.replace(texte["fichier"], place)
        except OSError:
            return None, "Ce texte n'a pas pu être jeté. Dis-le à Tibo."
        self.etat["ecrits"] = [n for n in self._ecrits() if cle_nom(n) != cle_nom(texte["nom"])]
        return texte["nom"], (f"« {texte['nom']} » est parti dans la corbeille de ton dossier : tu ne le verras plus, "
                              "mais Tibo peut encore l'y retrouver.")
