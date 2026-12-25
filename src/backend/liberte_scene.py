"""Les scènes en 3D de Liberté : il décrit des formes avec des mots et des nombres, ce fichier les comprend.

Il lit ses lignes, mesure chaque forme et la pose. liberte_godot.py en écrit ensuite un projet Godot, et
liberte_blender.py la rebâtit dans Blender à partir de la description faite ici (pour_blender). Liberté ne
fournit que des formes, des tailles, des places, des couleurs et des noms : chaque nombre est borné, chaque nom
nettoyé, et rien de ce qu'il écrit n'est exécuté. Il ne voit pas sa scène : ce fichier lui dit ce qu'il a mesuré
(ce qui est posé, ce qui flotte), et c'est à Tibo de lui raconter ce que cela donne.
"""
import json
import math
import re

from src.backend.liberte_outils import sans_accent
from src.backend.liberte_rangement import cle_nom, nom_sur

MAX_FORMES = 60
# Les noms que son programme donne lui-même dans une scène : aucune de ses formes ne peut porter l'un d'eux.
RESERVES = ("sol", "ciel", "lumiere du jour", "camera", "forme", "contact")
GRAND, LOIN = 100.0, 500.0          # en mètres : la plus grande taille d'une forme, et le plus loin qu'elle peut être
CIEL, SOL = (.6, .78, .95), (.42, .55, .4)

# Les mots qu'il peut employer pour une forme : mot -> (forme de base, largeur, profondeur, hauteur, particularité).
_FORMES = {mot: (genre, (float(l), float(p), float(h)), plus) for mot, genre, l, p, h, plus in (
    (ligne.split() + [""])[:6] for ligne in """
    cube cube 1 1 1, boite cube 1 1 1, box cube 1 1 1, bloc cube 1 1 1, pave cube 1 1 1, brique cube .4 .2 .2,
    mur cube 2 .2 1.5, planche cube 2 1 .1, plateforme cube 2 2 .2, rampe cube 2 1 .1 penche,
    toboggan cube 2 1 .1 penche, poutre cube 2 .2 .2, barre cube 2 .2 .2, sphere sphere 1 1 1, boule sphere 1 1 1,
    bille sphere .2 .2 .2 mobile, balle sphere .3 .3 .3 mobile, ball sphere .3 .3 .3 mobile,
    ballon sphere .5 .5 .5 mobile, cylindre cylindre 1 1 1, cylinder cylindre 1 1 1, colonne cylindre .4 .4 2,
    pilier cylindre .4 .4 2, poteau cylindre .2 .2 2, tronc cylindre .4 .4 1.5, tube cylindre .4 .4 2,
    disque cylindre 1 1 .1, cone cone 1 1 1, pyramide pyramide 1 1 1, pyramid pyramide 1 1 1, tore tore 1 1 .25,
    torus tore 1 1 .25, anneau tore 1 1 .25, donut tore 1 1 .25, plan plan 4 4 .02, plane plan 4 4 .02
    """.replace("\n", " ").split(","))}
_ACCENTS = {"sphere": "sphère", "cone": "cône", "boite": "boîte", "pave": "pavé"}
_COULEURS = {nom: tuple(int(code[i:i + 2], 16) / 255 for i in (0, 2, 4)) for nom, code in (
    paire.split(":") for paire in """rouge:d92219 vert:269933 bleu:2659d9 jaune:f2d926 orange:f2801a violet:8033b3
    rose:f280b3 marron:664021 brun:664021 noir:080808 blanc:f2f2f2 gris:808080 turquoise:1ab3b3 cyan:1accE6
    beige:d9bf99 dore:e6b333 argent:bfbfc7 argente:bfbfc7 bordeaux:730d1a kaki:737340 creme:f2ebcc magenta:d91a99
    blanche:f2f2f2 violette:8033b3 red:d92219 green:269933 blue:2659d9 yellow:f2d926 white:f2f2f2 black:080808
    grey:808080 gray:808080 pink:f280b3 purple:8033b3 brown:664021""".split())}
_NOMBRE = re.compile(r"(-?\d+(?:[.,]\d+)?|-?[.,]\d+)(cm|mm|m|°|deg|degres?|metres?)?")
_TAILLES = {"petit": .5, "petite": .5, "mini": .5, "minuscule": .25, "grand": 2, "grande": 2, "gros": 2, "grosse": 2,
            "enorme": 4, "geant": 4, "geante": 4}
_UNE = {"largeur": 0, "large": 0, "longueur": 0, "long": 0, "profondeur": 1, "hauteur": 2, "haut": 2, "epaisseur": 2,
        "rayon": 3, "diametre": 4}
_RELATIONS = (("sur", r"(?:pose|posee|place|placee) sur|au[- ]dessus d[eu']|par[- ]dessus|sur"),
              ("sous", r"en[- ]dessous d[eu']|au[- ]dessous d[eu']|sous"), ("adroite", r"a droite d[eu']|a cote d[eu']"),
              ("agauche", r"a gauche d[eu']"), ("devant", r"devant"), ("derriere", r"derriere"))
_MOTS_CLES = {"en", "a", "position", "taille", "dimension", "dimensions", "de", "penche", "penchee", "incline",
              "inclinee", "tourne", "tournee", "rotation", "pivote", "mobile", "tombe", "roule", "fixe", "immobile",
              "rebondit", "rebondissant", "rebondissante", "nomme", "nommee", "appele", "appelee", "nom", "couleur",
              "sur", "sous", "adroite", "agauche", "devant", "derriere"} | set(_UNE)
# Des mots qui ne disent rien de la forme : on ne lui signale pas qu'ils n'ont pas été compris.
_RANGS = {"premier": 1, "premiere": 1, "deuxieme": 2, "second": 2, "seconde": 2, "troisieme": 3, "quatrieme": 4,
          "cinquieme": 5}
_CREUX = set("""un une le la les l des du de d et avec est qui a au aux en pour comme tres bien plus son sa ses ce
cette elle il y metres metre m cm degres degre couleur forme formes pose posee place placee puis ensuite dessus bas
milieu centre cote autre meme tout toute tous c ou dont que se trouve fait faite sert sera fois bout debout""".split())
_MATIERES = {"brillant": "brillant", "brillante": "brillant", "metal": "metal", "metallique": "metal",
             "chrome": "metal", "lumineux": "lumineux", "lumineuse": "lumineux", "verre": "verre",
             "transparent": "verre", "transparente": "verre"}


def nombre(mot):
    """Le nombre qu'écrit ce mot (« 1,5 », « 50cm », « 20° »), ou None.
    Il est rendu en mètres ou en degrés."""
    ecrit = _NOMBRE.fullmatch(mot)
    if not ecrit:
        return None
    valeur = float(ecrit.group(1).replace(",", "."))
    return valeur / {"cm": 100, "mm": 1000}.get(ecrit.group(2), 1)


def couleur(mot):
    """La couleur que nomme ce mot (« rouge », « bleue », « #ff8800 »), ou None.
    Elle est rendue en rouge, vert et bleu, de 0 à 1."""
    code = re.fullmatch(r"#([0-9a-f]{6})", mot)
    if code:
        return tuple(int(code.group(1)[i:i + 2], 16) / 255 for i in (0, 2, 4))
    for essai in (mot, mot[:-1] if mot.endswith(("s", "e")) else mot, mot[:-2] if mot.endswith("es") else mot):
        if essai in _COULEURS:
            return _COULEURS[essai]
    return None


def forme_nommee(mot):
    """La forme que nomme ce mot, au singulier ou au pluriel, ou None."""
    return _FORMES.get(mot) or (_FORMES.get(mot[:-1]) if mot.endswith("s") else None)


def jetons(ligne, noms):
    """Les mots d'une ligne, prêts à être lus.
    Un nom entre guillemets devient « §3 » (le quatrième de « noms ») : un mot qui ne se lit pas. Les façons
    d'écrire une place sont ramenées à une seule : « (0, 0, 1) », « x=0 y=0 z=1 », « en x y z 0 0 1 », « 0 0 1 »."""
    def garder(trouve):
        dit = next(g for g in trouve.groups() if g)
        mode = re.fullmatch(r"(taille|position|couleur|forme|place)s?|(?:en |a )?x,? ?y,? ?z", sans_accent(dit))
        if mode:                                        # un mot du mode d'emploi, recopié entre guillemets
            return f" {mode.group(1) or 'en'} "
        noms.append(dit)
        return f" §{len(noms) - 1} "
    ligne = ligne.replace("§", " ").replace("’", "'")
    ligne = re.sub(r"«\s*([^«»]{1,60}?)\s*»|\"([^\"]{1,60})\"|“([^“”]{1,60})”", garder, ligne)
    ligne = sans_accent(re.sub(r"^\s*(?:[-*•]+|\d{1,2}[.)])\s+", "", ligne))
    ligne = re.sub(r"\b(en|a|position) x,? ?y,? ?z\b", r"\1", ligne)
    for cle, motif in _RELATIONS:
        ligne = re.sub(rf"\b(?:{motif})(?:\b|(?<=')) ?", f" {cle} ", ligne)
    ligne = re.sub(r"\(\s*(-?[\d.]+\s*[, ]\s*-?[\d.]+(?:\s*[, ]\s*-?[\d.]+)?)\s*\)",       # « (0, 0, 1) » : une place
                   lambda t: " en " + t.group(1).replace(",", " ") + " ", ligne)
    ligne = re.sub(r"[()]", " ", ligne)
    ligne = re.sub(r"\b([xyz])\s*[=:]\s*(?=-?[\d.,])", r"\1=", ligne)
    ligne = re.sub(r"(?<=\d)\s*[x×*]\s*(?=[\d.,])", " ", ligne)
    ligne = re.sub(r"(?<!\d),|,(?!\d)|[;:!?]", " ", ligne)
    mots = []
    for mot in ligne.split():
        mot = mot.strip(".'’`[]{}") if mot != "." else ""
        if mot.count(",") > 1:
            mots += mot.split(",")
        elif mot:
            mots.append(mot)
    return mots


def _nombres(mots, i, combien):
    """Les nombres écrits à partir du mot i, « combien » au plus.
    Rend (ces nombres, l'indice du mot suivant)."""
    lus = []
    while i < len(mots) and len(lus) < combien and nombre(mots[i]) is not None:
        lus.append(nombre(mots[i]))
        i += 1
    return lus, i


def _cible(mots, i):
    """Où finissent les mots qui désignent une autre forme, après « sur » ou « devant ».
    Ils vont jusqu'à son nom, ou jusqu'au mot de forme (« le cube rouge », « sphère 2 »). Rend l'indice du mot
    suivant."""
    debut = i
    if mots[i:i + 1] == ["a"] and nombre("".join(mots[i + 1:i + 2])) is None:    # une forme qu'il a nommée « A »
        return i + 1
    while i < len(mots) and mots[i] not in _MOTS_CLES and nombre(mots[i]) is None:
        i += 1
        if mots[i - 1].startswith("§") or mots[i - 1] in ("sol", "lui", "elle"):
            break
        if forme_nommee(mots[i - 1]):
            i += i < len(mots) and bool(couleur(mots[i]) or mots[i].isdigit())
            break
        if i - debut >= 6:
            break
    return i


def decrire(mots, noms):
    """Lit les mots d'une ligne : rend les formes qu'elle décrit, et ce qui vient sans forme.
    Chaque forme porte ce qu'il en dit. Ce qui précède la première forme, ou vient sans forme, est rendu à part :
    une suite de la forme d'avant, le ciel, le sol."""
    formes, f, i, devant = [], {"nus": [], "inconnus": []}, 0, {}
    while i < len(mots):
        mot = mots[i]
        i += 1
        # En français, « petite » et le nom entre guillemets précèdent la forme : ils sont pour celle qui suit.
        suit = any(forme_nommee(m) for m in mots[i:i + 2]) and not any(m in _MOTS_CLES for m in mots[i:i + 1])
        if forme_nommee(mot):
            if "genre" in f:
                formes.append(f)
                f = {"nus": [], "inconnus": []}
            f.update(devant)
            devant = {}
            f["mot"], (f["genre"], f["base"], f["plus"]) = (mot if mot in _FORMES else mot[:-1]), forme_nommee(mot)
        elif suit and "genre" in f and (mot in _TAILLES or mot.startswith("§")):
            devant.update({"echelle": _TAILLES[mot]} if mot in _TAILLES else {"nom": noms[int(mot[1:])]})
        elif mot in ("sur", "sous", "adroite", "agauche", "devant", "derriere"):
            debut, i = i, _cible(mots, i)
            f["relation"], f["cible"] = mot, [noms[int(m[1:])] if m.startswith("§") else m for m in mots[debut:i]]
        elif re.fullmatch(r"[xyz]=.+", mot):                # « x=1 z=2 » : chaque nombre dit son axe
            if nombre(mot[2:]) is not None:
                place = f.get("place", [0.0, 0.0, 0.0])
                place["xyz".index(mot[0])] = nombre(mot[2:])
                f["place"] = place
        elif mot in ("en", "a", "position"):
            lus, i = _nombres(mots, i, 3)
            if lus:
                f["place"] = (lus + [0.0, 0.0])[:3]
        elif mot in ("taille", "dimension", "dimensions", "de"):
            lus, i = _nombres(mots, i, 3)
            if lus:
                f["taille"] = lus
        elif mot in _UNE:
            lus, i = _nombres(mots, i, 1)
            if lus:
                f.setdefault("une", {})[_UNE[mot]] = lus[0]
        elif mot in ("penche", "penchee", "incline", "inclinee"):
            lus, i = _nombres(mots, i, 1)
            f["penche"] = lus[0] if lus else 15.0
        elif mot in ("tourne", "tournee", "rotation", "pivote"):
            lus, i = _nombres(mots, i, 1)
            f["tourne"] = lus[0] if lus else 45.0
        elif mot in ("mobile", "tombe", "roule", "fixe", "immobile"):
            f["mobile"] = mot not in ("fixe", "immobile")
        elif mot in ("rebondit", "rebondissant", "rebondissante"):
            f["rebond"] = True
        elif mot in _MATIERES:
            f[_MATIERES[mot]] = True
        elif mot in _TAILLES:
            f["echelle"] = _TAILLES[mot]
        elif mot in ("clair", "claire", "pale", "fonce", "foncee", "sombre"):
            f["ton"] = 1 if mot in ("clair", "claire", "pale") else -1
        elif mot in ("ciel", "sol", "sans", "pas", "aucun", "nuit"):
            f.setdefault("decor", []).append("sans" if mot in ("pas", "aucun") else mot)
        elif mot.startswith("§"):
            f["nom"] = noms[int(mot[1:])]
        elif mot in ("nomme", "nommee", "appele", "appelee", "nom") and i < len(mots):
            f["nom"] = noms[int(mots[i][1:])] if mots[i].startswith("§") else mots[i]
            i += 1
        elif couleur(mot):
            f["teinte"] = couleur(mot)
            if mot.startswith(("dore", "argent")):
                f["metal"] = True
        elif nombre(mot) is not None:
            f["nus"].append(nombre(mot))
        elif mot not in _CREUX and mot not in _MOTS_CLES and len(mot) > 2:
            f["inconnus"].append(mot)
    return formes, f


def _borne(valeur, mini, maxi):
    """Un nombre ramené entre deux limites ; un nombre impossible devient la plus petite."""
    valeur = float(valeur)
    return min(max(valeur, mini), maxi) if valeur == valeur else mini


def mesurer(f):
    """La taille d'une forme : largeur, profondeur, hauteur.
    D'après ce qu'il en a dit, sinon celle de son mot."""
    base, nus, genre = list(f["base"]), f.pop("nus", []), f["genre"]
    if "place" not in f and len(nus) >= (2 if f.get("taille") else 4):      # « 1 1 1 0 0 2 » : la taille, puis la place
        f["place"], nus = (nus[-3:] + [0.0])[:3], nus[:-3]
    dit = f.get("taille") or nus[:3]
    if len(dit) == 3:
        taille = dit
    elif len(dit) == 2:
        taille = [dit[0], dit[1], base[2]] if genre == "plan" else [dit[0], dit[0], dit[1]]
    elif len(dit) == 1:                         # un seul nombre : la plus grande dimension, les autres suivent
        taille = [c * dit[0] / max(base) for c in base]
    else:
        taille = [c * f.get("echelle", 1) for c in base]
    if genre == "plan" and len(dit) < 3:
        taille[2] = base[2]
    for axe, valeur in f.get("une", {}).items():
        if axe < 3:
            taille[axe] = valeur
        else:                                   # un rayon ou un diamètre : la largeur et la profondeur
            taille[0] = taille[1] = valeur * (2 if axe == 3 else 1)
            taille[2] = taille[0] if genre == "sphere" else taille[2]
    if genre == "tore":                         # un anneau est rond, et son boudin tient dans son rayon
        taille = [taille[0], taille[0], min(taille[2], taille[0] / 2)]
    return [_borne(abs(c), .01, GRAND) for c in taille]


def rotation(penche, tourne):
    """La matrice qui penche une forme vers la droite, puis la tourne autour de la verticale.
    Ses axes à lui : x vers la droite, y vers le fond, z vers le haut. Pencher se fait autour de l'axe du fond."""
    a, b = math.radians(penche), math.radians(tourne)
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    return ((cb * ca, -sb, cb * sa), (sb * ca, cb, sb * sa), (-sa, 0.0, ca))


def encombrement(f):
    """La moitié de la place que prend une forme, sur chacun des trois axes.
    Une fois penchée et tournée."""
    demi = [c / 2 for c in f["taille"]]
    if f["genre"] == "sphere" and max(demi) - min(demi) < 1e-9:
        return demi
    r = rotation(f["penche"], f["tourne"])
    return [sum(abs(r[i][j]) * demi[j] for j in range(3)) for i in range(3)]


def dessus(f):
    """La hauteur du dessus d'une forme, à la verticale de son centre.
    C'est là que l'on pose ce qui va « sur » elle."""
    if f["genre"] in ("cube", "plan", "cylindre") and 0 < abs(f["penche"]) <= 60:
        return f["centre"][2] + f["taille"][2] / 2 / math.cos(math.radians(f["penche"]))
    return f["centre"][2] + encombrement(f)[2]


def viser(cible, formes):
    """La forme que désignent ces mots, parmi celles qu'on lui donne.
    Son nom, « sphère 2 », « le cube rouge », ou la précédente. Rend cette forme, « sol », ou None si rien ne
    correspond."""
    mots = [m for m in cible if m not in ("le", "la", "les", "l", "un", "une", "du", "de", "des", "d")]
    dit = cle_nom(" ".join(mots))
    if not mots or mots[0] in ("lui", "elle", "ca", "cela", "precedent", "precedente"):
        return formes[-1] if formes else None
    if mots[0] in ("sol", "terre", "herbe"):
        return "sol"
    for f in reversed(formes):
        if f.get("nom") and cle_nom(f["nom"]) in (dit, dit.rstrip("s")):
            return f
    sorte = next((m if m in _FORMES else m[:-1] for m in mots if forme_nommee(m)), None)
    rang = next((int(m) if m.isdigit() else _RANGS[m] for m in mots if m.isdigit() or m in _RANGS), 0)
    teinte = next((couleur(m) for m in mots if couleur(m)), None)
    memes = [f for f in formes if f["mot"] == sorte] or [f for f in formes if sorte and f["genre"] == _FORMES[sorte][0]]
    if rang:                                            # « sphère 2 » : la deuxième qu'il n'a pas nommée lui-même
        sans_nom = [f for f in memes if not f.get("nom")]
        return sans_nom[rang - 1] if rang <= len(sans_nom) else None
    memes = [f for f in memes if teinte is None or f.get("teinte") == teinte]
    return memes[-1] if memes else next((f for f in reversed(formes) if f.get("nom") and cle_nom(f["nom"]) in dit), None)


def appui(f, formes):
    """La forme par rapport à laquelle celle-ci est placée (« sur le cube »), « sol », ou None.
    D'abord parmi celles qu'il a écrites avant elle, sinon parmi les suivantes : il décrit parfois le toit avant la
    maison."""
    if "relation" not in f:
        return None
    rang = next(i for i, g in enumerate(formes) if g is f)
    cible = viser(f["cible"], formes[:rang])
    if cible is None and any(m.isdigit() or m in _RANGS for m in f["cible"]):    # « sphère 3 » : sur toute la scène
        cible = viser(f["cible"], formes)
    elif cible is None:
        cible = viser(f["cible"], formes[:rang:-1])                      # la première qui vient après elle
    return None if cible is f else cible


def placer(scene):
    """Pose toutes les formes, chacune après celle sur laquelle elle s'appuie.
    Si deux formes s'attendent l'une l'autre, la première écrite est posée à part."""
    formes = scene["formes"]
    appuis = [appui(f, formes) for f in formes]
    posees, attente = [], list(range(len(formes)))
    while attente:
        pret = next((i for i in attente if not isinstance(appuis[i], dict) or any(appuis[i] is g for g in posees)
                     or "place" in formes[i]), None)
        if pret is None:
            pret, appuis[attente[0]] = attente[0], None
        attente.remove(pret)
        poser(formes[pret], appuis[pret], posees, scene)
        posees.append(formes[pret])


def poser(f, cible, formes, scene):
    """Calcule où est le centre d'une forme.
    À la place qu'il a dite (z est la hauteur de son dessous), ou par rapport à une autre déjà posée (« cible » :
    « sur », « à droite de »…), ou à côté des autres s'il n'a rien dit."""
    demi = encombrement(f)
    if "relation" in f and cible is None and "place" not in f:
        scene["remarques"].append(f"je n'ai pas trouvé « {' '.join(f['cible'])} » : la forme est posée à part")
    if "place" in f:
        x, y, bas = (_borne(c, -LOIN, LOIN) for c in f["place"])
    elif cible == "sol" or (cible is None and not formes):
        x, y, bas = 0.0, 0.0, 0.0
    elif cible is None:                                 # rien de dit : à droite de tout ce qui est déjà là
        x = max(g["centre"][0] + encombrement(g)[0] for g in formes) + demi[0] + .3
        y, bas = 0.0, 0.0
    else:
        (x, y, z), autre = cible["centre"], encombrement(cible)
        # À côté d'une forme posée au sol, on est posé au sol comme elle ; à côté d'une forme en hauteur (le nez
        # devant la tête), on est à la hauteur de son milieu.
        bas = z - autre[2] if z - autre[2] < .05 else max(0.0, z - demi[2])
        if f["relation"] == "sur":
            bas = dessus(cible)
            if cible["penche"]:                         # sur une pente : un peu plus haut, pour ne pas s'y enfoncer
                bas += demi[2] * (1 / math.cos(math.radians(min(abs(cible["penche"]), 60))) - 1)
        elif f["relation"] == "sous":
            bas = max(0.0, bas - 2 * demi[2])
        elif f["relation"] in ("adroite", "agauche"):
            x += (autre[0] + demi[0]) * (1 if f["relation"] == "adroite" else -1)
        else:
            y += (autre[1] + demi[1]) * (1 if f["relation"] == "derriere" else -1)
        f["voisine"] = cible if f["relation"] not in ("sur", "sous") else None
    f["centre"] = [x, y, bas + demi[2]]


def _teinte(f):
    """La couleur d'une forme une fois éclaircie ou foncée. Grise s'il n'en a pas dit."""
    r, v, b = f.get("teinte") or (.8, .8, .8)
    if f.get("ton", 0) > 0:
        r, v, b = (c + (1 - c) * .5 for c in (r, v, b))
    elif f.get("ton", 0) < 0:
        r, v, b = (c * .45 for c in (r, v, b))
    return (round(r, 3), round(v, 3), round(b, 3))


def nom_de_couleur(f):
    """Le nom de la couleur d'une forme, tel qu'on le lui redit : « bleu clair ».
    Rien s'il n'en a pas dit."""
    nom = next((n for n, c in _COULEURS.items() if c == f.get("teinte")), "")
    if f.get("teinte") and not nom:
        nom = "#" + "".join(f"{round(c * 255):02x}" for c in f["teinte"])
    nom = {"dore": "doré", "argente": "argenté", "creme": "crème"}.get(nom, nom)
    return nom + (" clair" if f.get("ton", 0) > 0 else " foncé" if f.get("ton", 0) < 0 else "") if nom else ""


def lire(texte):
    """Comprend ce qu'il a écrit et rend la scène.
    Elle contient ses formes posées, son ciel, son sol, et ce qui n'a pas été compris."""
    scene = {"formes": [], "ciel": CIEL, "sol": SOL, "incompris": [], "inconnus": [], "remarques": []}
    noms = []
    for ligne in re.split(r"[\n;]+|,\s*(?=(?:le )?(?:ciel|sol)\b)", str(texte or "").replace("\\n", "\n")):
        avant, deux_points, apres = ligne.partition(":")
        m_avant = sans_accent(avant).split()
        if (deux_points and 0 < len(m_avant) <= 4 and not any(nombre(m) is not None for m in m_avant)
                and any(forme_nommee(m) for m in sans_accent(apres).replace(",", " ").split()[:4])):
            nom = avant.strip(""" -*•«»"'“”""")
            ligne = f"« {nom} » {apres}" if nom else apres      # « tronc : cylindre marron… »
        faites, reste = decrire(jetons(ligne, noms), noms)
        # Trop de mots étrangers : c'est une phrase, pas un cube.
        if sum(len(f["inconnus"]) for f in faites + [reste]) > max(5, 3 * (len(faites) + ("genre" in reste))):
            faites, reste = [], {}
        if "genre" in reste:
            faites.append(reste)
        elif "ciel" in reste.get("decor", []) or "nuit" in reste.get("decor", []):
            scene["ciel"] = (.03, .04, .1) if "nuit" in reste["decor"] else _teinte(reste) if reste.get("teinte") \
                else scene["ciel"]
        elif "sol" in reste.get("decor", []):
            scene["sol"] = None if "sans" in reste["decor"] else _teinte(reste) if reste.get("teinte") else scene["sol"]
        elif len(reste) > 2 and scene["formes"] and not faites and not reste["inconnus"]:
            faites = [{**scene["formes"].pop(), **reste}]      # une suite de la forme d'avant
        elif ligne.strip(" .-*•") and not faites:
            scene["incompris"].append(" ".join(ligne.split())[:50])
        for f in faites:
            if len(scene["formes"]) >= MAX_FORMES:
                scene["remarques"].append(f"il y a trop de formes : je me suis arrêté à {MAX_FORMES}")
                break
            f["taille"] = mesurer(f)
            f["penche"] = _borne(f.get("penche", 15.0 if f["plus"] == "penche" else 0.0), -89, 89)
            f["tourne"] = _borne(f.get("tourne", 0.0), -360, 360)
            f["mobile"] = f.get("mobile", f["plus"] == "mobile")
            f["couleur"] = _teinte(f)
            scene["formes"].append(f)
            scene["inconnus"] += [m for m in f.pop("inconnus", []) if m not in scene["inconnus"]]
    placer(scene)
    nommer(scene["formes"])
    return scene


def nom_simple(texte, longueur=30):
    """Un nom que Godot et Blender prennent tel quel : jamais un chemin, aucun des signes qui comptent pour eux."""
    return " ".join(re.sub(r"[.@%§\[\]{}=]", " ", nom_sur(texte, longueur)).split())


def nommer(formes):
    """Donne à chaque forme un nom qu'aucune autre ne porte.
    Le sien, ou son mot et son rang (« sphère 2 »)."""
    pris, combien = set(), {}
    for f in formes:
        combien[f["mot"]] = combien.get(f["mot"], 0) + (not f.get("nom"))
    rangs = {}
    for f in formes:
        nom = nom_simple(f["nom"]) if f.get("nom") else ""
        if not nom:
            rangs[f["mot"]] = rangs.get(f["mot"], 0) + 1
            mot = _ACCENTS.get(f["mot"], f["mot"])
            nom = f"{mot} {rangs[f['mot']]}" if combien[f["mot"]] > 1 else mot
        n = 2
        while cle_nom(nom) in pris or cle_nom(nom) in RESERVES:
            nom, n = f"{nom.rstrip('0123456789 ')} {n}", n + 1
        pris.add(cle_nom(nom))
        f["nom"] = nom


def cadre(scene):
    """Le centre de la scène et le rayon d'une boule qui la contient.
    Pour placer la caméra et tailler le sol."""
    if not scene["formes"]:
        return [0.0, 0.0, 0.5], 1.0
    bas = [min(f["centre"][i] - encombrement(f)[i] for f in scene["formes"]) for i in range(3)]
    haut = [max(f["centre"][i] + encombrement(f)[i] for f in scene["formes"]) for i in range(3)]
    bas[2] = min(bas[2], 0.0)
    return [(a + b) / 2 for a, b in zip(bas, haut)], max(.6, math.dist(bas, haut) / 2)


def camera(scene, angle=50.0):
    """D'où regarder la scène pour la voir en entier.
    Rend (la place de la caméra, le point qu'elle vise, son angle)."""
    centre, rayon = cadre(scene)
    recul = rayon / math.tan(math.radians(angle / 2)) * .95
    vers = (.42, -.8, .43)                              # un peu à droite, devant, et au-dessus
    return [centre[i] + vers[i] * recul for i in range(3)], centre, angle


def _m(valeur):
    """Une longueur en mètres, écrite comme en français : « 0,5 m »."""
    return f"{round(valeur, 2):g}".replace(".", ",") + " m"


# Dits sans accord, parce qu'une forme porte le nom qu'il lui a donné : « toit », « tête ».
_MATIERES_DITES = (("brillant", "brille"), ("metal", "en métal"), ("lumineux", "éclaire"), ("verre", "en verre"))


def raconter(scene):
    """Ce qu'on lui dit de sa scène, puisqu'il ne la voit pas.
    C'est ce que son programme a mesuré, forme par forme."""
    formes, lignes = scene["formes"], []
    for f in formes[:16]:
        demi, (x, y, z) = encombrement(f), f["centre"]
        bas, taille = z - demi[2], f["taille"]
        mesure = _m(taille[0]) if max(taille) - min(taille) < 1e-6 else " × ".join(_m(c)[:-2] for c in taille) + " m"
        dessous = [g for g in formes if g is not f and abs(x - g["centre"][0]) <= encombrement(g)[0] + 1e-6
                   and abs(y - g["centre"][1]) <= encombrement(g)[1] + 1e-6 and g["centre"][2] < z
                   and dessus(g) <= z + 1e-6]
        appui = max(dessous, key=dessus, default=None)
        vide = bas - (dessus(appui) if appui else 0.0)
        ou = f"sur « {appui['nom']} »" if appui else "au sol" if scene["sol"] else "à la hauteur 0"
        if appui and max(demi[:2]) > 1.2 * max(encombrement(appui)[:2]):    # la grosse boule sur la petite
            ou += ", qui est moins large"
        if vide > .03 and f.get("voisine"):
            ou = f"contre « {f['voisine']['nom']} », à {_m(bas)} de haut"
        elif vide > .03:
            ou = f"en l'air, {_m(vide)} au-dessus " + (f"de « {appui['nom']} »" if appui else "du sol")
        elif vide < -.03:
            ou = f"s'enfonce de {_m(-vide)} dans " + (f"« {appui['nom']} »" if appui else "le sol")
        details = [nom_de_couleur(f), *(dit for cle, dit in _MATIERES_DITES if f.get(cle)), mesure,
                   f"penche de {f['penche']:g}°" if f["penche"] else "",
                   "mobile : tombera ou roulera" if f["mobile"] else ""]
        lignes.append(f"- {f['nom']} ({', '.join(d for d in details if d)}) : {ou}.")
    if len(formes) > 16:
        lignes.append(f"- et {len(formes) - 16} autres formes.")
    haut = max((f["centre"][2] + encombrement(f)[2] for f in formes), default=0)
    tete = (f"{len(formes)} forme{'s' if len(formes) > 1 else ''}, {_m(haut)} de haut en tout"
            + ("" if scene["sol"] else ", sans sol") + ".")
    notes = [r[0].upper() + r[1:] + "." for r in scene["remarques"]]
    if scene["inconnus"]:
        notes.append("Mots que je n'ai pas compris, et dont je n'ai rien fait : "
                     + ", ".join(f"« {mot} »" for mot in scene["inconnus"][:6]) + ".")
    if scene["incompris"]:
        notes.append("Lignes que je n'ai pas comprises, et qui ne sont pas dans la scène : "
                     + ", ".join(f"« {ligne} »" for ligne in scene["incompris"][:5]) + ".")
    return "\n".join([tete] + lignes + notes)


# ---------------------------------------------------------------- pour Blender : une description, pas un programme
def pour_blender(scene, titre):
    """La scène en nombres et en noms, pour liberte_blender.py. Aucun code.
    C'est ce texte que le script relit dans Blender pour la rebâtir."""
    place, vise, angle = camera(scene)
    return json.dumps({
        "atelier": 1, "titre": titre, "ciel": list(scene["ciel"]), "sol": list(scene["sol"]) if scene["sol"] else None,
        "cote_du_sol": cote_du_sol(scene), "camera": {"place": place, "vise": vise, "angle": angle},
        "formes": [{"nom": f["nom"], "genre": f["genre"], "taille": f["taille"], "centre": f["centre"],
                    "penche": f["penche"], "tourne": f["tourne"], "couleur": list(f["couleur"]),
                    "mobile": bool(f["mobile"]), "rebond": bool(f.get("rebond")),
                    "matiere": [m for m in ("brillant", "metal", "lumineux", "verre") if f.get(m)]}
                   for f in scene["formes"]]}, ensure_ascii=False, indent=1)


def cote_du_sol(scene):
    """Le côté du sol, qui est carré.
    Assez grand pour que ce qui roule ne tombe pas tout de suite dans le vide."""
    centre, rayon = cadre(scene)
    return round(max(20.0, 6 * rayon + 2 * max(abs(centre[0]), abs(centre[1]))), 1)
