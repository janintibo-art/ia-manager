"""La musique de Liberté : il écrit des notes en toutes lettres, et ce fichier en fait un vrai fichier MIDI.

Un fichier MIDI ne contient aucun son : il dit quelles notes jouer, quand, combien de temps, avec quel instrument.
C'est le logiciel de Tibo (FL Studio, par exemple) qui les joue. Liberté n'entend donc pas ce qu'il compose : ce
fichier lui dit ce qu'il a compris et mesuré, et c'est à Tibo de lui raconter ce que cela donne. Rien de ce qu'il
écrit n'est exécuté : chaque mot est une note, un silence, un accord, un coup de batterie, ou n'est pas compris.
"""
import re
import struct
import unicodedata

from src.backend.liberte_outils import sans_accent

PAS = 480                   # divisions d'un temps dans le fichier : un triolet (160) et une double croche (120) tombent juste
TEMPO = 100                 # battements par minute, s'il n'en dit rien
MAX_NOTES, MAX_VOIX, MAX_TEMPS = 1500, 8, 800
BATTERIE = 9                # le canal que tous les logiciels de musique réservent à la batterie (le dixième)

_DEGRES = {"do": 0, "ut": 0, "re": 2, "mi": 4, "fa": 5, "sol": 7, "la": 9, "si": 11,
           "c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
_NOMS = ("do", "do#", "ré", "ré#", "mi", "fa", "fa#", "sol", "sol#", "la", "la#", "si")
_NOTE = re.compile(r"(do|ut|re|mi|fa|sol|la|si|[a-g])(#|diese|b|bemol)?(\d)?")
_ACCORD = re.compile(r"(do|ut|re|mi|fa|sol|la|si|[a-g])(#|diese|b|bemol)?(maj7|m7|m6|maj|min|dim|aug|sus2|sus4|m|7|6)?")
_FORMULES = {"": (0, 4, 7), "maj": (0, 4, 7), "m": (0, 3, 7), "min": (0, 3, 7), "7": (0, 4, 7, 10),
             "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "dim": (0, 3, 6),
             "aug": (0, 4, 8), "sus2": (0, 2, 7), "sus4": (0, 5, 7)}
_FIGURES = {"ronde": 4, "blanche": 2, "noire": 1, "croche": .5, "double": .25}
_SILENCES = {"-", "–", "—", "_", "silence", "pause", "soupir", "repos"}
_REPRISE = re.compile(r"[x×*](\d{1,2})|(\d{1,2})[x×]|bis")

# Les voix qu'il peut nommer : nom -> (numéro de l'instrument dans la liste commune à tous les logiciels,
# octave de sa première note s'il n'en dit rien).
_VOIX = {nom: (int(instrument), int(octave)) for nom, instrument, octave in (ligne.split() for ligne in """
melodie 0 4, piano 0 4, theme 0 4, accords 4 3, clavecin 6 4, celesta 8 5, clochettes 9 5, vibraphone 11 4,
marimba 12 4, xylophone 13 5, cloches 14 4, carillon 14 4, orgue 19 4, accordeon 21 4, harmonica 22 4,
guitare 24 3, contrebasse 32 2, basse 33 2, violon 40 4, violoncelle 42 2, harpe 46 4, cordes 48 4, choeur 52 4,
chant 52 4, trompette 56 4, trombone 57 3, tuba 58 2, saxophone 65 4, saxo 65 4, hautbois 68 4, clarinette 71 4,
flute 73 5, synthe 80 4""".replace("\n", " ").split(","))}
_BATTERIES = {"batterie", "percussions", "percussion", "percu", "percus", "rythme", "tambour", "tambours", "drums"}
_QUI_TOURNENT = {"basse", "contrebasse", "accords"} | _BATTERIES     # un accompagnement se rejoue sous la mélodie
# Les coups de batterie, écrits comme on les dit : mot -> numéro du tambour ou de la cymbale.
_COUPS = {mot: int(numero) for numero, mots in (ligne.split(":") for ligne in """
36:boum boom bum poum kick, 38:clac tac tchak pan snare, 39:clap, 42:tss ts tsss tic tchi chh hihat charleston,
46:tsch pshh ouvert, 49:crash cymbale, 45:tom toum, 51:ding ride, 56:cloche, 70:shh maracas, 54:tambourin, 37:toc
""".replace("\n", " ").split(",")) for mot in mots.split()}
_FORCES = {36: 110, 38: 100, 42: 70, 46: 80}
_ACCENTS = {"melodie": "mélodie", "theme": "thème", "flute": "flûte", "accordeon": "accordéon", "synthe": "synthé",
            "choeur": "chœur", "celesta": "célesta"}


def mots(texte):
    """Ce qu'il a écrit, ligne par ligne et mot par mot : « sol4 : 2 » et « sol4:2 » sont le même mot."""
    texte = sans_accent(str(texte or "").replace("\\n", "\n")).replace("♯", "#").replace("♭", "b")
    for long, bref in (("main droite", "melodie"), ("main gauche", "basse"), ("grosse caisse", "boum"),
                       ("caisse claire", "clac"), ("double croche", "double"), ("double-croche", "double")):
        texte = texte.replace(long, bref)
    texte = re.sub(r"\s*[:=]\s*(?=[.,]?\d)", ":", texte)                # une durée se colle à sa note
    texte = re.sub(r"\s*:\s*(?=(?:%s)\b)" % "|".join(_FIGURES), ":", texte)
    texte = re.sub(r"(?<!\d),|,(?!\d)", " ", texte)                     # une virgule entre deux chiffres est un nombre
    return [[m for m in (brut.strip("|()[]{}«»\"'`!?;") for brut in ligne.split()) if m and m != "."]
            for ligne in re.split(r"[\n;]+", texte)]


def duree(texte, defaut=PAS):
    """Une durée en temps (« 2 », « 0,5 », « 1/2 », « blanche »), comptée en pas. None si ce n'en est pas une."""
    if not texte:
        return defaut
    if texte in _FIGURES:
        return round(_FIGURES[texte] * PAS)
    ecrit = re.fullmatch(r"(\d*[.,]?\d+)(?:/(\d{1,2}))?(?:t|temps)?", texte)
    valeur = float(ecrit.group(1).replace(",", ".")) / max(1, int(ecrit.group(2) or 1)) if ecrit else 0
    return min(max(round(valeur * PAS), PAS // 8), 16 * PAS) if valeur > 0 else None


def _degre(nom, alteration):
    """Le rang d'une note dans la gamme, de 0 (do) à 11 (si), une fois montée par un dièse ou baissée par un bémol."""
    return _DEGRES[nom] + {"#": 1, "diese": 1, "b": -1, "bemol": -1}.get(alteration, 0)


def hauteur(mot, voix):
    """Le numéro MIDI d'une note écrite « do », « fa#4 », « sib3 » ou « c4 » (do4 = 60, le milieu du piano).
    Sans chiffre d'octave, c'est la note de ce nom la plus proche de la précédente. None si ce n'est pas une note."""
    ecrit = _NOTE.fullmatch(mot)
    if not ecrit:
        return None
    degre, avant = _degre(ecrit.group(1), ecrit.group(2)), voix["derniere"]
    if ecrit.group(3):
        h = 12 * (int(ecrit.group(3)) + 1) + degre
    elif avant is None:
        h = 12 * (voix["octave"] + 1) + degre
    else:
        h = avant + (degre - avant) % 12
        h -= 12 if h - avant > 6 else 0
    while h > 108:
        h -= 12
    while h < 21:
        h += 12
    return h


def accord(mot):
    """Les notes d'un accord écrit par son nom : « Do », « Lam », « Sol7 », « C », « Am »… None si ce n'en est pas un."""
    ecrit = _ACCORD.fullmatch(mot)
    if not ecrit:
        return None
    base = _degre(ecrit.group(1), ecrit.group(2)) % 12
    base += 48 if base < 7 else 36                      # autour du do grave de la main gauche
    return [base + ecart for ecart in _FORMULES[ecrit.group(3) or ""]]


def _voix(melodie, nom):
    """La voix de ce nom, créée si elle n'existe pas encore. S'il y en a déjà trop, elle ne sera pas jouée."""
    for voix in melodie["voix"]:
        if voix["nom"] == nom:
            return voix
    base = re.sub(r"\d+$", "", nom)
    instrument, octave = _VOIX.get(base, (0, 4))
    voix = {"nom": nom, "instrument": instrument, "octave": octave, "batterie": base in _BATTERIES,
            "accords": base == "accords", "tourne": base in _QUI_TOURNENT, "notes": [], "t": 0, "phrase": (0, 0),
            "derniere": None, "boucle": False}
    if len(melodie["voix"]) < MAX_VOIX:
        melodie["voix"].append(voix)
    else:
        melodie["incompris"].append(f"{nom} (une voix de trop : {MAX_VOIX} au plus)")
    return voix


def _jouer(voix, mot):
    """Ajoute à une voix ce que dit un mot : une note, plusieurs notes ensemble, un accord, un coup, un silence.
    Rend faux si le mot n'est rien de tout cela."""
    tete, _, queue = mot.partition(":")
    combien = duree(queue, 4 * PAS if voix["accords"] else PAS)
    if combien is None:
        return False
    if tete in _SILENCES:
        hauteurs = []
    elif voix["batterie"]:
        hauteurs = [_COUPS.get(coup) for coup in tete.split("+")]
    else:
        hauteurs, garde = accord(tete) if voix["accords"] else None, voix["derniere"]
        if hauteurs is None:
            hauteurs = []
            for partie in tete.split("+"):
                h = hauteur(partie, voix)
                hauteurs.append(h)
                voix["derniere"] = h if h is not None else voix["derniere"]
            if None in hauteurs and "+" not in tete:
                hauteurs = accord(tete) or [None]           # « Lam » au milieu d'une mélodie
            if None in hauteurs:
                voix["derniere"] = garde
    if None in hauteurs or (not hauteurs and tete not in _SILENCES):
        return False
    force = 64 if voix["accords"] or len(hauteurs) > 2 else 88 if voix["tourne"] else 96
    voix["notes"] += [(voix["t"], combien, h, _FORCES.get(h, 100) if voix["batterie"] else force) for h in hauteurs]
    voix["t"] += combien
    return True


def _reprendre(voix, fois):
    """« x3 » : la phrase en cours (depuis le début de la ligne ou de la voix) est jouée trois fois en tout."""
    depuis, t0 = voix["phrase"]
    phrase, longueur = voix["notes"][depuis:], voix["t"] - t0
    for tour in range(1, min(fois, 16)):
        voix["notes"] += [(t + tour * longueur, d, h, f) for t, d, h, f in phrase]
    voix["t"] += (min(fois, 16) - 1) * longueur
    voix["phrase"] = (len(voix["notes"]), voix["t"])


def lire(texte):
    """Comprend ce qu'il a écrit : rend la mélodie, avec son tempo, ses voix et les mots restés incompris."""
    melodie = {"tempo": TEMPO, "mesure": (4, 4), "voix": [], "incompris": [], "compris": 0, "trop": False}
    voix = None
    for ligne in mots(texte):
        if voix:
            voix["phrase"] = (len(voix["notes"]), voix["t"])
        ligne = list(reversed(ligne))
        while ligne:
            mot = ligne.pop()
            tete, deux_points, queue = mot.partition(":")
            base = re.sub(r"\d+$", "", tete)
            if tete in ("tempo", "bpm") or re.fullmatch(r"\d{2,3}bpm", mot):
                nombre = re.sub(r"\D", "", queue or mot) or (ligne.pop() if ligne and ligne[-1].isdigit() else "")
                if nombre:
                    melodie["tempo"] = min(max(int(nombre), 40), 240)
            elif tete == "mesure" or re.fullmatch(r"[2-9]/(?:2|4|8)", mot):
                ecrit = re.fullmatch(r"([2-9])/(2|4|8)", queue or (mot if "/" in mot else ligne.pop() if ligne else ""))
                if ecrit:
                    melodie["mesure"] = (int(ecrit.group(1)), int(ecrit.group(2)))
            elif (base in _VOIX or base in _BATTERIES) and not _NOTE.fullmatch(tete):
                voix = _voix(melodie, tete)
                voix["phrase"] = (len(voix["notes"]), voix["t"])
                if queue:
                    ligne.append(queue)
            elif _REPRISE.fullmatch(mot):
                if voix:
                    _reprendre(voix, int(re.sub(r"\D", "", mot) or 2))
            elif mot in _FIGURES and voix and voix["notes"]:        # « do4 blanche » : la figure dit la durée d'avant
                debut = voix["notes"][-1][0]
                voix["notes"] = [(t, duree(mot) if t == debut else d, h, f) for t, d, h, f in voix["notes"]]
                voix["t"] = debut + duree(mot)
            elif tete in ("diese", "bemol") and voix and voix["notes"] and not voix["batterie"]:
                debut, pas = voix["notes"][-1][0], 1 if tete == "diese" else -1     # « si bémol », en deux mots
                longue = duree(queue) if queue else None                            # « do dièse:2 »
                voix["notes"] = [(t, longue or d, min(max(h + pas, 0), 127), f) if t == debut else (t, d, h, f)
                                 for t, d, h, f in voix["notes"]]
                voix["t"], voix["derniere"] = debut + voix["notes"][-1][1], voix["notes"][-1][2]
            elif deux_points and not queue and not _NOTE.fullmatch(tete) and tete not in _SILENCES:
                pass                                        # « refrain : », « couplet : » : un repère pour lui
            else:
                voix = voix or _voix(melodie, "melodie")
                if sum(len(v["notes"]) for v in melodie["voix"]) >= MAX_NOTES:
                    melodie["trop"] = True                  # la suite n'est pas jouée, et on le lui dira
                elif _jouer(voix, mot):
                    melodie["compris"] += 1
                elif mot not in melodie["incompris"]:
                    melodie["incompris"].append(mot)
    return _finir(melodie)


def _finir(melodie):
    """Retire les voix vides, et rejoue en boucle sous la mélodie un accompagnement plus court qu'elle."""
    melodie["voix"] = [v for v in melodie["voix"] if v["notes"]]
    limite = MAX_TEMPS * PAS
    devant = [v["t"] for v in melodie["voix"] if not v["tourne"]] or [v["t"] for v in melodie["voix"]]
    fin = min(max(devant, default=0), limite)
    for voix in melodie["voix"]:
        motif, longueur = list(voix["notes"]), voix["t"]
        if voix["tourne"] and 0 < longueur < fin:
            voix["boucle"] = True
            for tour in range(1, -(-fin // longueur)):
                voix["notes"] += [(t + tour * longueur, d, h, f) for t, d, h, f in motif]
            voix["t"] = fin
        borne = fin if voix["boucle"] else limite
        gardees = [(t, min(d, borne - t), h, f) for t, d, h, f in voix["notes"] if t < borne][:MAX_NOTES]
        melodie["trop"] = melodie["trop"] or (len(gardees) < len(voix["notes"]) and not voix["boucle"])
        voix["notes"] = gardees
    melodie["pas"] = max((t + d for v in melodie["voix"] for t, d, _, _ in v["notes"]), default=0)
    melodie["secondes"] = melodie["pas"] / PAS * 60 / melodie["tempo"]
    return melodie


def _nombre_variable(n):
    """Un nombre écrit comme le veut un fichier MIDI : sept bits par octet, le dernier octet sans marque."""
    octets = [n & 0x7F]
    while n > 0x7F:
        n >>= 7
        octets.append(0x80 | (n & 0x7F))
    return bytes(reversed(octets))


def _piste(evenements):
    """Une piste du fichier : ses événements dans l'ordre du temps, chacun précédé de l'attente depuis le précédent."""
    corps, avant = bytearray(), 0
    for instant, _, octets in sorted(evenements):
        corps += _nombre_variable(instant - avant) + octets
        avant = instant
    corps += b"\x00\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(corps)) + bytes(corps)


def _nom(texte, genre=3):
    """Un nom de piste. Les logiciels ne s'accordent pas sur les accents dans un fichier MIDI : il n'en porte pas."""
    plat = unicodedata.normalize("NFD", str(texte))                     # « Noël » y devient « Noel »
    octets = "".join(c for c in plat if " " <= c <= "~").encode("ascii")[:60] or b"?"
    return bytes([0xFF, genre, len(octets)]) + octets


def midi(melodie, titre=""):
    """Le fichier MIDI d'une mélodie comprise par « lire » : une piste pour le tempo, puis une piste par voix."""
    battements, sur = melodie["mesure"]
    pistes = [_piste([(0, 0, _nom(titre or "melodie")),
                      (0, 1, b"\xff\x51\x03" + (60_000_000 // melodie["tempo"]).to_bytes(3, "big")),
                      (0, 2, bytes([0xFF, 0x58, 4, battements, {2: 1, 4: 2, 8: 3}[sur], 24, 8]))])]
    libres = [canal for canal in range(16) if canal != BATTERIE]
    for voix in melodie["voix"]:
        canal = BATTERIE if voix["batterie"] else libres.pop(0)
        evenements = [(0, 0, _nom(voix["nom"]))]
        if not voix["batterie"]:
            evenements.append((0, 1, bytes([0xC0 | canal, voix["instrument"]])))
        for instant, combien, h, force in voix["notes"]:
            evenements.append((instant, 3, bytes([0x90 | canal, h, force])))
            evenements.append((instant + combien, 2, bytes([0x80 | canal, h, 0])))      # une fin passe avant un début
        pistes.append(_piste(evenements))
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(pistes), PAS) + b"".join(pistes)


def nom_de_note(h):
    """Le nom d'une note d'après son numéro : 60 se dit « do4 »."""
    return f"{_NOMS[h % 12]}{h // 12 - 1}"


def beau_nom(voix):
    """Le nom d'une voix tel qu'on le lui redit, avec ses accents."""
    base = re.sub(r"\d+$", "", voix)
    return _ACCENTS.get(base, base) + voix[len(base):]


def _tant(nombre, mot):
    """« 1 note », « 3 notes »."""
    return f"{nombre} {mot}{'s' if nombre > 1 else ''}"


def raconter(melodie):
    """Ce qu'on lui dit de sa mélodie, puisqu'il ne l'entend pas : ce que son programme a compris et mesuré."""
    temps = f"{melodie['pas'] / PAS:.3g}".replace(".", ",")
    phrases = [f"{len(melodie['voix'])} voix, {temps} temps à {melodie['tempo']} battements par minute, soit "
               f"{_tant(max(1, round(melodie['secondes'])), 'seconde')}."]
    for voix in melodie["voix"]:
        notes = [h for _, _, h, _ in sorted(voix["notes"])]
        phrase = beau_nom(voix["nom"]) + " : "
        if voix["batterie"]:
            phrase += _tant(len(notes), "coup")
        elif voix["accords"]:
            phrase += _tant(len({t for t, _, _, _ in voix['notes']}), "accord")
        elif len(set(notes)) == 1:
            phrase += _tant(len(notes), "note") + (f", toujours {nom_de_note(notes[0])}" if len(notes) > 1
                                                    else f" : {nom_de_note(notes[0])}")
        else:
            phrase += (f"{len(notes)} notes, commence sur {nom_de_note(notes[0])}, va de {nom_de_note(min(notes))} "
                       f"à {nom_de_note(max(notes))}, finit sur {nom_de_note(notes[-1])}")
        phrases.append(phrase + (", en boucle jusqu'à la fin" if voix["boucle"] else "") + ".")
    if melodie["trop"]:
        phrases.append(f"C'était trop long pour un seul fichier : je me suis arrêté à {MAX_NOTES} notes ou {MAX_TEMPS} "
                       "temps, la suite n'est pas jouée.")
    if melodie["incompris"]:
        phrases.append("Mots que je n'ai pas compris, et qui ne sont pas joués : "
                       + ", ".join(f"« {mot} »" for mot in melodie["incompris"][:8]) + ".")
    return " ".join(phrases)
