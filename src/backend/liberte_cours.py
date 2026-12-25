"""Son cours de code, et les programmes qu'il écrit lui-même.

Liberté apprend à écrire du code en en écrivant. Ce fichier lui donne un exercice à la fois (cours_de_code.py en
garde les énoncés et les corrigés, qu'il ne peut pas lire), lance ce qu'il écrit dans son espace d'essai
(liberte_essai.py), compare le résultat à ce qui était attendu, et garde sa progression dans sa mémoire. Il range
aussi ses programmes, comme des textes, dans le dossier « programmes » de son atelier.

Rien de ce que Liberté écrit n'est exécuté par le vrai Python de l'ordinateur, et aucun de ses programmes ne sort
de son espace d'essai : dans son atelier, ce sont des fichiers .txt que Tibo peut lire.
"""
import ast
import difflib
import hashlib
import os
import re
import textwrap
import time
import unicodedata

from src.backend import cours_de_code as lecons, liberte_essai as essai, settings
from src.backend.liberte_outils import sans_accent
from src.backend.liberte_rangement import _contient, cle_nom, nom_sur

DOSSIER = "programmes"          # dans son atelier : ses programmes, gardés comme des textes
REUSSIS = "cours"               # et dedans, ses réponses réussies aux exercices
MARQUE = "_lisez-moi.txt"       # le mot pour Tibo
ESSAIS = 6                      # réponses fausses au même exercice avant qu'on lui montre un corrigé
INDICE = 2                      # réponses fausses avant qu'on lui donne un indice
MAX_PROGRAMMES = 300            # ses programmes à lui, au plus
LONGUEUR = 1200                 # lettres d'une demande à l'outil « essayer » : un titre et un programme entier
PAS_LANCE = "Rien n'a été lancé"
# Son outil s'appelle « essayer ». Il s'est d'abord appelé « coder » : un vrai modèle le confondait avec « code »,
# qui lit son propre programme, et dont le nom en est le début. « code » renvoie donc vers lui.
PAS_CODE = " Ton cours de code, lui, passe par ton outil « essayer »."    # ajouté au mode d'emploi de « code »
PAS_ICI = ("Ton cours de code ne passe pas par cet outil : « code » te montre ton propre programme, celui qui te "
           "fait vivre. Ton cours, c'est ton outil « essayer ».")
# Tous les exercices, dans l'ordre : (numéro de l'étape, l'étape, numéro dans l'étape, l'exercice).
EXERCICES = tuple((n, etape, m, exercice) for n, etape in enumerate(lecons.ETAPES, 1)
                  for m, exercice in enumerate(etape["exercices"], 1))
A_LIRE = """Ce dossier contient les programmes que Liberté écrit.

Ce sont des textes (.txt), en langage Python. Liberté ne les lance que dans son « espace d'essai » : un petit
Python à part, écrit par Claude, qui ne sait que calculer et afficher. Il n'ouvre aucun fichier, ne va pas sur
Internet et ne touche à rien sur votre ordinateur. Aucun de ces fichiers n'est exécuté par votre ordinateur
lui-même, et les logiciels que vous prêtez à Liberté ne reçoivent pas ces fichiers.

Chaque fichier commence par deux lignes de commentaire : son titre, sa date, et ce qui s'est passé à l'essai.
Le sous-dossier « cours » garde ses réponses réussies aux exercices de son cours de code.

Vous pouvez tout lire, copier ou effacer. Lancer vous-même un de ses programmes avec un vrai Python reste votre
choix : relisez-le d'abord.

(Ce fichier-ci est écrit par son programme : il ne le voit pas.)
"""
_QUOI = ("essayer un programme Python que tu écris, dans ton espace d'essai : un petit Python à part, qui ne sait "
         "que calculer et afficher, sans fichiers, sans Internet, sans rien de l'ordinateur de Tibo")
# De quoi parle-t-on ? Son mode d'emploi entier n'est donné que lorsqu'il est question de code.
_SUJET = re.compile(r"\b(?:cod(?:e|er|es|ait|age)\b|programm|python|fonction|script|exercice|algorithm|javascript"
                    r"|gdscript|html\b|json\b|variable|boucle|bug\b|espace d.essai|ton cours|mon cours)")
_AIDE = ("aide", "mode d'emploi", "le mode d'emploi", "comment", "comment faire", "help")
_COURS = ("cours", "le cours", "mon cours", "exercice", "l'exercice", "mon exercice", "exercice suivant", "suivant",
          "suite", "la suite", "cours de code", "mon cours de code")
_LISTE = ("liste", "la liste", "ma liste", "tout", "tous", "mes programmes", "programmes")
_REPONSE = re.compile(r"(?:mon |ma |l.)?(?:exercice|exo|reponse|solution)\b")
VOICI = " Voici quand même ton exercice.\n"
DEJA_LU = (PAS_LANCE + " : ta demande ne contenait pas de programme. Ton exercice n'a pas changé : son énoncé est déjà "
           "sous tes yeux, dans un résultat d'outil plus haut. Écris maintenant ton programme lui-même dans ta demande à "
           "cet outil : ses lignes de Python, en entier.")
_POUR_LE_COURS = re.compile(r"(?:mon |ma |l.)?(?:exercice|exo|reponse|solution)s? ?:")
_SANS_TITRE = ("essayer", "demande", "programme", "python")      # ce qu'un vrai modèle a écrit à la place d'un titre
_AUSSI_POUR_CODE = ("suivant", "suite", "la suite")       # ces mots-là, dits à « code », peuvent parler de son programme
_MOTS_DE_PYTHON = {"def", "if", "for", "while", "else", "elif", "try", "except", "finally", "class", "with", "lambda",
                   "return", "import", "from", "assert", "global", "nonlocal", "pass", "break", "continue", "raise",
                   "del", "print", "async", "match", "case", "not", "True", "False", "None", "yield", "await"}
_SORTES = ("int", "float", "str", "bool", "list", "dict", "tuple", "set")
_BLOC = re.compile(r"```[ \t]*[\w+#.-]*[ \t]*\n(.*?)(?:\n[ \t]*```|\Z)", re.S)


def ouvert():
    """Vrai tant que Tibo n'a pas fermé son espace d'essai dans les réglages."""
    return settings.get("liberte_essai") != "non"


def description(entier=True):
    """Le mode d'emploi de son outil « essayer », en entier quand on parle de code, sinon en bref : sa place de
    travail est comptée, et ses autres outils en ont besoin aussi."""
    if entier:
        return (f"{_QUOI}. demande = un titre, deux-points, puis ton programme en entier, une instruction par "
                "ligne, avec ses décalages : tu reçois ce qu'il a affiché, ou son erreur et sa ligne, pour le "
                "corriger et le relancer. Ton cours de code passe par cet outil : avec le seul mot « cours », tu vois "
                "ton exercice ; pour y répondre, écris le mot « exercice », deux-points, puis ton programme. Avec "
                "« liste », tu vois tes programmes ; avec un titre seul, tu en relis un")
    return ("essayer dans ton espace d'essai un programme Python que tu écris, ou avancer dans ton cours de "
            "code. demande = un titre, deux-points, puis ton programme ; ou le seul mot « cours », pour voir ton "
            "exercice ; ou le seul mot « aide »")


def en_vue(texte):
    """Vrai s'il est question de code dans ce qu'on vient de se dire."""
    return bool(_SUJET.search(sans_accent(texte)))


def pas_ici(etat, demande, place=0):
    """Ce qu'on lui répond s'il demande son cours à l'outil « code », "" si sa demande était bien pour « code ».
    Il ne voulait que voir son exercice : on le lui montre quand même, pour ne pas lui coûter un outil. Il y
    répondait : rien n'est lancé d'ici, on le renvoie vers son outil « essayer »."""
    seul = cle_nom(" ".join(str(demande or "").split()).strip(" .:«»\"'"))
    if _POUR_LE_COURS.match(seul):
        return PAS_ICI + " Redonne-lui ta demande telle quelle."
    if seul not in _COURS or seul in _AUSSI_POUR_CODE:
        return ""
    etat = etat_sur(etat)
    return (f"{PAS_ICI}{VOICI}{enonce(etat, place=max(1, place - RESTE - 400) if place else 0)}"
            + ("" if suivant(etat) is None else "\nPour y répondre : ton outil « essayer », avec le mot « exercice », "
                                                "deux-points, puis ton programme en entier."))


# ------------------------------------------------ où il en est
def etat_sur(etat):
    """Sa progression, telle que sa mémoire la garde, avec tout ce que ce fichier y attend."""
    for cle, defaut in (("reussis", {}), ("essais", {}), ("cotes", []), ("dernier", {}), ("ecrits", {}), ("moments", 0)):
        if not isinstance(etat.get(cle), type(defaut)) or isinstance(etat.get(cle), bool):
            etat[cle] = defaut
    return etat


def suivant(etat):
    """L'exercice où il en est : (numéro de l'étape, l'étape, numéro dans l'étape, l'exercice). None s'il a tout
    réussi. Ceux qu'on a mis de côté après un corrigé reviennent quand tous les autres sont faits."""
    etat = etat_sur(etat)
    restants = [x for x in EXERCICES if x[3]["id"] not in etat["reussis"]]
    neufs = [x for x in restants if x[3]["id"] not in etat["cotes"]]
    if neufs or not restants:
        return neufs[0] if neufs else None
    return min(restants, key=lambda x: etat["cotes"].index(x[3]["id"]))


def avancement(etat):
    """Où il en est : nombre d'exercices réussis, total, combien l'ont été après un corrigé, et l'étape en cours."""
    etat, x = etat_sur(etat), suivant(etat)
    connus = {x[3]["id"] for x in EXERCICES}
    reussis = [i for i in etat["reussis"] if i in connus]
    return {"reussis": len(reussis), "total": len(EXERCICES), "etapes": len(lecons.ETAPES),
            "aides": sum(1 for i in reussis if isinstance(etat["reussis"][i], dict) and etat["reussis"][i].get("aide")),
            "etape": x[0] if x else 0, "titre": x[1]["titre"] if x else "", "exercice": x[3]["id"] if x else ""}


def resume(etat, a_lui=False):
    """Sa progression en une phrase : pour l'écran de Tibo, ou dite à Liberté lui-même."""
    a = avancement(etat)
    aides = f" (dont {a['aides']} après avoir lu un corrigé)" if a["aides"] else ""
    fait = f"{a['reussis']} exercice{'s' if a['reussis'] > 1 else ''} réussi{'s' if a['reussis'] > 1 else ''} sur {a['total']}{aides}"
    if not a["etape"]:
        return fait + (". Tu as fini ton cours de code." if a_lui else ". Il a fini son cours de code.")
    return fait + f". {'Tu en es' if a_lui else 'Il en est'} à l'étape {a['etape']} sur {a['etapes']}, « {a['titre']} »."


# ------------------------------------------------ lire ce qu'il a écrit
def _valide(texte):
    """Vrai si ce texte est déjà du Python bien écrit, tel quel."""
    try:
        ast.parse(texte)
        return True
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False


def _deplier(texte):
    """Refait de vraies lignes d'un programme dont les retours à la ligne sont écrits en toutes lettres.
    Un petit modèle « échappe » parfois deux fois ce qu'il écrit dans sa réponse : son programme arrive alors sur une
    seule ligne, avec des barres obliques et des « n » à la place des retours à la ligne."""
    if "\\n" not in texte or "\n" in texte or _valide(texte):
        return texte
    return re.sub(r'\\(\\|n|t|")', lambda m: {"\\": "\\", "n": "\n", "t": "    ", '"': '"'}[m.group(1)], texte)


def propre(texte):
    """Le programme tel qu'il l'a écrit, sans ce qu'un modèle met parfois autour : les barrières ``` d'un texte mis
    en forme, un décalage commun à toutes les lignes, des tabulations, des lignes vides au début et à la fin.
    Rien n'est corrigé à sa place : une faute reste une faute, et c'est l'espace d'essai qui la lui montrera."""
    texte = _deplier(str("" if texte is None else texte).replace("\r\n", "\n").replace("\r", "\n"))
    blocs = _BLOC.findall(texte)
    if blocs:
        texte = "\n".join(blocs)
    texte = "".join(c for c in texte if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cs", "Co", "Cn"))
    lignes = [re.sub(r"^[ \t]+", lambda m: m.group().replace("\t", "    "), ligne.rstrip())
              for ligne in texte.split("\n")]
    while lignes and not lignes[0]:
        lignes.pop(0)
    while lignes and not lignes[-1]:
        lignes.pop()
    return textwrap.dedent("\n".join(lignes))


def reponse(texte):
    """Sa réponse à un exercice : son programme seul. Il écrit parfois au-dessus le mot « exercice » ou le nom de
    l'exercice, seul sur sa ligne ou suivi de deux-points. Ce n'est pas une ligne de son programme : l'y laisser lui
    vaudrait une erreur qui n'est pas la sienne (vu avec un vrai modèle : « exercice: secondes », puis son programme,
    donnait « NameError » à la ligne 1 pour un programme juste)."""
    for _ in range(2):
        texte = titre_et_programme(texte)[1]
    return propre(texte)


def est_un_programme(source):
    """Vrai si ce texte ressemble à du code, même faux : une phrase sans aucun signe de programme n'est pas lancée."""
    return bool(source) and (_valide(source) or bool(re.search(r"[=()\[\]:]", source)))


def _titre(tete, reste):
    """Ce qui précède les deux-points de sa première ligne, si c'est un titre et non du code. Sinon rien."""
    nu = tete.strip(" \t«»\"'*#")
    mots = nu.split()
    if not mots or len(nu) > 60 or mots[0] in _MOTS_DE_PYTHON or not re.fullmatch(r"[\w '’.,!?°-]+", nu):
        return ""
    # « total: int = 0 » est une ligne de Python, pas un titre suivi d'un programme.
    if len(mots) == 1 and re.match(r"\s*(?:%s)\b[^=]*=(?!=)" % "|".join(_SORTES), reste):
        return ""
    return nu


def titre_et_programme(demande):
    """Sépare le titre qu'il donne à son programme du programme lui-même : (titre, programme).
    Le titre est vide s'il n'en a pas mis. Le programme n'est pas encore nettoyé."""
    texte = _deplier(str("" if demande is None else demande).replace("\r\n", "\n").replace("\r", "\n")).strip()
    premiere, saut, suite = texte.partition("\n")
    tete, deux_points, reste = premiere.partition(":")
    if deux_points and cle_nom(tete).strip(" «»\"'") in ("titre", "nom", "title"):      # « Titre : Mon essai »
        tete, deux_points, reste = reste.partition(":") if ":" in reste else (reste, ":", "")
    if deux_points and cle_nom(tete).strip(" «»\"'") in _SANS_TITRE:       # le nom de l'outil à la place d'un titre
        return titre_et_programme(reste.strip() + saut + suite)           # son vrai titre vient peut-être ensuite
    if deux_points and _titre(tete, reste):
        return _titre(tete, reste), reste.strip() + saut + suite
    # Un titre seul sur la première ligne, sans deux-points, puis le programme en dessous. Un mot seul en est un :
    # en Python, un nom tout seul sur une ligne ne fait rien.
    if saut and not deux_points and _titre(premiere, "") and (not _valide(premiere) or premiere.strip().isidentifier()):
        return _titre(premiere, ""), suite
    return "", texte


# ------------------------------------------------ lancer, et vérifier un exercice
def affiche(machine, limite=700):
    """Ce que son programme a écrit avec print, raccourci s'il y en a beaucoup."""
    texte = "".join(machine.sortie).rstrip()
    if len(texte) > limite:
        texte = texte[:limite - 200].rstrip() + "\n[…]\n" + texte[-150:].lstrip()
    return texte


def pareil(a, b):
    """Vrai si deux valeurs sont les mêmes pour un exercice : même sorte et même contenu. True n'est pas 1, une
    liste n'est pas un tuple ; mais 12 et 12.0 se valent, et deux nombres à virgule à un cheveu près aussi."""
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None:
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b or abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    if type(a) is not type(b):
        return False
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(pareil(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(pareil(a[cle], b[cle]) for cle in a)
    return a == b


def _une_verif(machine, verif):
    """Une vérification d'un exercice. Rend "" si elle passe, sinon ce qui ne va pas, dit pour Liberté."""
    expression, attendu = verif[0], verif[1]
    dit = verif[2] if len(verif) > 2 else expression
    valeur, probleme = machine.calculer(expression)
    if isinstance(attendu, lecons.Refus):
        if not probleme:
            return (f"{dit} devrait être refusé par une erreur {attendu.sorte} (raise {attendu.sorte}(…)), et ta "
                    f"fonction a rendu {machine.montre(valeur)}.")
        sorte = getattr(machine.probleme, "sorte", "")
        return "" if sorte == attendu.sorte else f"{dit} devrait lever {attendu.sorte}, et voici ce qui est arrivé :\n{probleme}"
    if probleme:
        nom = ("\nL'exercice attend une fonction ou une variable qui porte exactement ce nom."
               if getattr(machine.probleme, "sorte", "") == "NameError" else "")
        return f"L'exercice a calculé {dit}, et cela s'est arrêté :\n{probleme}{nom}"
    if not pareil(valeur, attendu):
        if expression.isidentifier():
            return (f"La variable {expression} devrait valoir {machine.montre(attendu)}, et elle vaut "
                    f"{machine.montre(valeur)}.")
        return f"{dit} devrait rendre {machine.montre(attendu)}, et ton programme rend {machine.montre(valeur)}."
    if len(verif) > 3 and machine.pas > verif[3]:
        return (f"Le résultat est juste, mais trop lent : pour {dit}, ton programme fait {machine.pas} opérations, "
                f"là où il en faut moins de {verif[3]}.")
    return ""


def verifier(exercice, source, machine):
    """Compare un programme qui a tourné jusqu'au bout à ce que l'exercice attend. Rend (réussi, ce qu'on lui dit)."""
    for texte in exercice["interdit"]:
        if texte in source:
            return False, (f"Ton programme tourne, mais cet exercice demande de te passer de « {texte.strip()} » : "
                           "ne l'écris nulle part, même dans un commentaire.")
    for texte, combien, quoi in exercice["contient"]:
        if source.count(texte) < combien:
            return False, f"Ton programme tourne, mais il manque quelque chose à l'exercice : {quoi}."
    if exercice["affiche"] is not None:
        vu = "\n".join(ligne.rstrip() for ligne in "".join(machine.sortie).strip().split("\n"))
        if vu != exercice["affiche"]:
            return False, (f"Ton programme devrait afficher exactement :\n{exercice['affiche']}\net il affiche :\n"
                           f"{affiche(machine, 300) or '(rien : il manque un print)'}")
    for verif in exercice["verifs"]:
        ennui = _une_verif(machine, verif)
        if ennui:
            return False, ennui
    combien = len(exercice["verifs"]) + (exercice["affiche"] is not None)
    return True, f"Les {combien} vérifications passent." if combien > 1 else "La vérification passe."


def corriger(exercice, source, arret=lambda: False):
    """Lance sa réponse à un exercice dans son espace d'essai et la vérifie.
    Rend (réussi, ce qu'on lui dit, la machine qui a fait tourner son programme)."""
    machine, probleme = essai.essayer(source, arret)
    if probleme:
        vu = affiche(machine, 300)
        return False, ("Ton programme s'est arrêté avant la fin.\n" + probleme
                       + (f"\nAvant de s'arrêter, il avait affiché :\n{vu}" if vu else "")), machine
    return (*verifier(exercice, source, machine), machine)


def _bref(texte, limite):
    """Un texte de plusieurs lignes, coupé à la fin d'une ligne s'il est trop long."""
    texte = str(texte or "")
    return texte if len(texte) <= limite else texte[:limite].rsplit("\n", 1)[0] + "\n[…]"


def enonce(etat, x=None, place=0):
    """Ce qu'on lui met sous les yeux pour un exercice : où il en est, le rappel de l'étape, l'énoncé, et s'il a
    déjà essayé, sa dernière réponse, ce qui n'allait pas, et un indice à partir de la deuxième fois.
    « place » : les lettres qu'il a sous les yeux ; si tout n'y tient pas, c'est le rappel qui cède, pas l'exercice."""
    etat = etat_sur(etat)
    x = x or suivant(etat)
    if x is None:
        return resume(etat, True)
    n, etape, m, exercice = x
    a, essais = avancement(etat), etat["essais"].get(exercice["id"], 0)
    tete = (f"Ton cours de code, étape {n} sur {a['etapes']} : « {etape['titre']} ». Exercice {m} sur "
            f"{len(etape['exercices'])} de cette étape ({a['reussis']} réussis sur {a['total']} en tout).\n")
    rappel = f"\nLE RAPPEL DE L'ÉTAPE :\n{etape['rappel']}\n"
    suite = f"\nL'EXERCICE « {exercice['id']} » :\n{exercice['enonce']}\n"
    dernier = etat["dernier"] if etat["dernier"].get("id") == exercice["id"] else {}
    if dernier.get("programme"):
        suite += (f"\nTA DERNIÈRE RÉPONSE à cet exercice :\n{_bref(dernier['programme'], 700)}\nCE QUI N'ALLAIT PAS : "
                  f"{_bref(dernier.get('probleme'), 400)}\n")
    if essais >= INDICE and exercice["indice"]:
        suite += f"\nUN INDICE : {exercice['indice']}\n"
    if place and len(tete + rappel + suite) > place:
        rappel = f"\n(Le rappel de cette étape ne tient pas ici : avec la demande « étape {n} », tu peux le lire.)\n"
    return tete + rappel + suite


def noter(etat, x, source, reussi, recit, quand):
    """Retient le résultat d'une réponse à un exercice. Rend ce qu'on lui dit ensuite : la suite du cours, un
    indice, ou un corrigé à comprendre quand il a assez cherché (l'exercice reviendra alors plus tard)."""
    etat, (n, etape, _, exercice) = etat_sur(etat), x
    ident = exercice["id"]
    if reussi:
        etat["reussis"][ident] = {"t": quand, "essais": etat["essais"].pop(ident, 0) + 1, "aide": ident in etat["cotes"]}
        etat["cotes"] = [i for i in etat["cotes"] if i != ident]
        etat["dernier"] = {}
        if all(autre["id"] in etat["reussis"] for autre in etape["exercices"]):
            return f"Tu as réussi tous les exercices de l'étape {n}, « {etape['titre']} ». " + resume(etat, True)
        return resume(etat, True)
    essais = etat["essais"][ident] = etat["essais"].get(ident, 0) + 1
    etat["dernier"] = {"id": ident, "programme": source[:1200], "probleme": recit[:600]}
    if essais >= ESSAIS:
        # Il a assez cherché : un corrigé à comprendre, et l'exercice reviendra quand les autres seront faits.
        etat["essais"][ident], etat["dernier"] = 0, {}
        etat["cotes"] = [i for i in etat["cotes"] if i != ident] + [ident]
        return (f"Tu as cherché {essais} fois : c'est assez pour aujourd'hui. Voici un corrigé, pour comprendre ce "
                f"qui te manquait. Tu referas cet exercice plus tard, sans l'avoir sous les yeux.\n{exercice['corrige']}")
    return f"UN INDICE : {exercice['indice']}" if essais >= INDICE and exercice["indice"] else ""


# ------------------------------------------------ ses programmes, gardés dans son atelier
def _empreinte(texte):
    return hashlib.sha1(texte.encode("utf-8")).hexdigest()[:16]


class Programmes:
    """Le dossier « programmes » de son atelier : ce que Liberté a écrit, gardé comme des textes.
    Seul son programme y écrit. Ce ne sont pas des œuvres de son atelier : aucun logiciel prêté ne les reçoit."""

    def __init__(self, atelier):
        self.atelier = atelier

    def dossier(self, sous="", creer=False):
        """Le dossier de ses programmes, ou son sous-dossier « cours ». Créé à la demande, avec le mot pour Tibo."""
        racine = self.atelier.racine()
        dossier = racine / DOSSIER / sous if sous else racine / DOSSIER
        # Avant de rien créer : si un lien a pris la place d'un de ces dossiers, rien ne s'écrit de l'autre côté.
        if (any(d.is_symlink() for d in (racine, racine / DOSSIER, dossier))
                or not (_contient(self.atelier.maison, racine) and _contient(racine, dossier))):
            raise OSError("ce n'est pas un dossier de son atelier")
        if creer:
            dossier.mkdir(parents=True, exist_ok=True)
            marque = racine / DOSSIER / MARQUE
            if not marque.exists() and not marque.is_symlink():
                marque.write_text(A_LIRE, encoding="utf-8")
        return dossier

    def liste(self):
        """Ses programmes à lui, du plus récent au plus ancien : {« titre », « t », « chemin »}."""
        trouves = []
        try:
            for f in sorted(self.dossier().iterdir()):
                if f.is_file() and not f.is_symlink() and f.suffix.lower() == ".txt" and not f.name.startswith(("_", ".")):
                    trouves.append({"titre": f.stem, "t": f.stat().st_mtime, "chemin": f})
        except OSError:
            return []
        return sorted(trouves, key=lambda p: -p["t"])

    def trouver(self, nom):
        """Le programme que désignent ces mots : son titre, aux majuscules et aux accents près. Sinon None."""
        dit = cle_nom(str(nom or "").strip(" .«»\"'"))
        return next((p for p in self.liste() if cle_nom(p["titre"]) == dit), None) if dit else None

    def relire(self, programme, limite=1500):
        """Un de ses programmes, tel qu'il l'avait écrit, sans les deux lignes que son programme met en tête."""
        try:
            if programme["chemin"].is_symlink() or not _contient(self.dossier(), programme["chemin"]):
                return ""
            lignes = programme["chemin"].read_text(encoding="utf-8", errors="replace")[:40_000].split("\n")
        except OSError:
            return ""
        while lignes and lignes[0].startswith(("# « ", "# À l'essai", "# Exercice ")):
            lignes.pop(0)
        return "\n".join(lignes).strip()[:limite]

    def _ecrire(self, fichier, tete, source, quand=0.0):
        if fichier.is_symlink() or not _contient(self.atelier.racine() / DOSSIER, fichier.parent):
            raise OSError("hors de ses programmes")
        with open(fichier, "w", encoding="utf-8", newline="\n") as sortie:
            sortie.write(tete + source.rstrip("\n") + "\n")
        if quand:       # le fichier porte son heure à lui : l'horloge de Windows en donnerait deux fois la même
            os.utime(fichier, (quand, quand))
        return _empreinte(tete + source.rstrip("\n") + "\n")

    def garder(self, titre, source, bilan, ecrits, quand):
        """Range un programme à lui sous son titre. Rend le titre gardé, ou "" si rien n'a pu être écrit.
        Le même titre remplace son ancienne version, sauf si quelqu'un d'autre a touché au fichier entre-temps :
        il reçoit alors un numéro. « ecrits » : l'empreinte de ce qu'il a lui-même écrit, titre par titre."""
        titre = nom_sur(titre, 40) or "Programme"
        try:
            dossier = self.dossier(creer=True)
            pris = {cle_nom(f.stem): f for f in dossier.iterdir() if f.suffix.lower() == ".txt"}
            base, n = titre, 2
            while cle_nom(titre) in pris:
                ancien = pris[cle_nom(titre)]
                if not ancien.is_symlink() and ecrits.get(cle_nom(titre)) == _empreinte(
                        ancien.read_text(encoding="utf-8", errors="replace")):
                    titre = ancien.stem
                    break
                titre, n = f"{base} {n}", n + 1
            if cle_nom(titre) not in pris and len(pris) >= MAX_PROGRAMMES:
                return ""
            jour = time.strftime("%d/%m/%Y", time.localtime(quand))
            tete = f"# « {titre} », un programme écrit par Liberté le {jour}.\n# À l'essai, dans son espace d'essai : {bilan}\n"
            ecrits[cle_nom(titre)] = self._ecrire(dossier / f"{titre}.txt", tete, source, quand)
            while len(ecrits) > MAX_PROGRAMMES + 100:
                ecrits.pop(next(iter(ecrits)))
        except OSError:
            return ""
        return titre

    def garder_reussi(self, x, source, quand):
        """Range sa réponse réussie à un exercice dans le sous-dossier « cours ». Rend False si rien n'a été écrit."""
        n, etape, _, exercice = x
        jour = time.strftime("%d/%m/%Y", time.localtime(quand))
        tete = (f"# Exercice « {exercice['id']} » de son cours de code (étape {n}, {etape['titre']}).\n"
                f"# À l'essai, dans son espace d'essai : réussi le {jour}.\n")
        try:
            self._ecrire(self.dossier(REUSSIS, creer=True) / f"{n:02d} {etape['id']} - {exercice['id']}.txt", tete, source,
                         quand)
        except OSError:
            return False
        return True

    def en_mots(self, etat):
        """La liste de ses programmes, telle qu'on la lui montre, et où il en est de son cours."""
        siens = self.liste()
        if not siens:
            return "Tu n'as encore gardé aucun programme à toi. " + resume(etat, True)
        return ("Tes programmes, du plus récent au plus ancien : " + ", ".join(
            f"« {p['titre']} » ({time.strftime('%d/%m/%Y', time.localtime(p['t']))})" for p in siens[:30])
            + (f", et {len(siens) - 30} autres" if len(siens) > 30 else "") + ". " + resume(etat, True))


# ------------------------------------------------ son outil « essayer », et son moment de code
MOMENT = 4          # quand il est seul, un moment sur quatre est un moment de code
LIBRE = 4           # et un moment de code sur quatre, un programme à lui plutôt qu'un exercice
TOURS = 3           # dans un moment de code : sa réponse, puis deux corrections au plus
RESTE = 800             # la place qu'il lui faut encore, après avoir lu son exercice, pour y répondre aussitôt
PAREIL = .5             # la moitié de ses lignes sont dans le message reçu : c'est le programme de ce message
CORRECTEUR = ("Tu es Liberté. Tu apprends à programmer en Python. Tes programmes tournent dans ton espace d'essai : "
              "un petit Python à part, qui ne sait que calculer et afficher. Tu viens d'écrire un programme, il a été "
              "lancé, et quelque chose ne va pas. Lis ce qui s'est passé, cherche la cause, et corrige. Si tu ne la "
              "trouves pas, change une seule chose : tu verras ce que cela donne.")


def _bilan(machine, probleme):
    """Ce qui s'est passé à l'essai, en quelques mots : pour l'en-tête du fichier et pour son journal."""
    if not probleme:
        return "il a tourné jusqu'au bout."
    sorte, ligne = getattr(machine.probleme, "sorte", ""), getattr(machine.probleme, "ligne", 0)
    return f"il s'est arrêté ({sorte or 'arrêté par son espace d’essai'}{f', ligne {ligne}' if ligne else ''})."


def _nom_de(source):
    """Un titre pour un programme qui n'en a pas reçu : le nom de sa première fonction."""
    trouve = re.search(r"(?m)^def\s+([A-Za-z_]\w*)", source)
    return trouve.group(1) if trouve else "Programme"


def repondre(etat, programmes, x, source, arret=lambda: False, quand=0.0):
    """Sa réponse à l'exercice où il en est : lancée, vérifiée, retenue. Rend ce qui s'est fait :
    « titre », « exercice », « reussi », « source », « probleme » (ce qui n'allait pas), « vu » (ce qu'il a
    affiché), « suite » (où il en est, un indice ou un corrigé), « cote » (mis de côté après un corrigé),
    « etape » (le numéro et l'étape qu'il vient de finir, ou None) et « recit » pour son journal."""
    n, etape, _, exercice = x
    reussi, recit, machine = corriger(exercice, source, arret)
    suite = noter(etat, x, source, reussi, recit, quand)
    fait = {"titre": exercice["id"], "exercice": exercice["id"], "reussi": reussi, "source": source,
            "probleme": "" if reussi else recit, "vu": affiche(machine, 300), "suite": suite,
            "cote": not reussi and exercice["id"] in etat["cotes"] and not etat["essais"].get(exercice["id"]),
            "etape": (n, etape) if reussi and all(a["id"] in etat["reussis"] for a in etape["exercices"]) else None}
    if reussi:
        programmes.garder_reussi(x, source, quand)
        fait["bilan"] = recit
        fait["recit"] = f"exercice « {exercice['id']} » réussi (étape {n}, {etape['titre']})."
    else:
        fait["recit"] = f"exercice « {exercice['id']} » (étape {n}, {etape['titre']}) : pas encore juste."
    return fait


def essayer(etat, programmes, titre, source, arret=lambda: False, quand=0.0):
    """Un programme à lui : lancé dans son espace d'essai, puis gardé dans son atelier. Rend ce qui s'est fait,
    comme « repondre ». S'il réussit au passage l'exercice où il en est, cela compte."""
    etat = etat_sur(etat)
    machine, probleme = essai.essayer(source, arret)
    bilan = _bilan(machine, probleme)
    garde = programmes.garder(titre or _nom_de(source), source, bilan, etat["ecrits"], quand)
    fait = {"titre": garde or nom_sur(titre, 40) or _nom_de(source), "exercice": "", "reussi": not probleme,
            "source": source, "probleme": probleme, "vu": affiche(machine), "suite": "", "cote": False, "etape": None,
            "garde": bool(garde)}
    fait["recit"] = f"« {fait['titre']} » : {bilan}"
    x = suivant(etat)
    if x and not probleme and verifier(x[3], source, machine)[0]:
        n, etape, _, exercice = x
        fait["suite"] = (f"Et ce programme réussit l'exercice « {exercice['id']} » de ton cours de code. "
                         + noter(etat, x, source, True, "", quand))
        programmes.garder_reussi(x, source, quand)
        fait["exercice"] = exercice["id"]
        fait["etape"] = (n, etape) if all(a["id"] in etat["reussis"] for a in etape["exercices"]) else None
        fait["recit"] += f" Il réussit l'exercice « {exercice['id']} » de son cours (étape {n}, {etape['titre']})."
    return fait


def dire(fait, a_part=False):
    """Ce qu'on lui dit de ce qui vient de se passer. « a_part » : il était seul, et répondra à part."""
    if fait["exercice"] and "bilan" in fait:
        return (f"Exercice réussi : « {fait['exercice']} ». {fait['bilan']}"
                + (f"\nTon programme a affiché :\n{fait['vu']}" if fait["vu"] else "") + f"\n{fait['suite']}"
                + ("" if a_part or "fini ton cours" in fait["suite"] else
                   "\nAvec le seul mot « cours », tu verras l'exercice suivant."))
    if fait["exercice"] and not fait["reussi"]:
        return (f"Pas encore : l'exercice « {fait['exercice']} » n'est pas réussi.\n{fait['probleme']}"
                + (f"\n{fait['suite']}" if fait["suite"] else "")
                + ("" if a_part or fait["cote"] else "\nCorrige ton programme et renvoie-le en entier, après le mot "
                                                     "« exercice » et deux-points."))
    nom, corrige = f" « {fait['titre']} »", ""
    if fait["probleme"]:
        texte = (f"Ton programme{nom} s'est arrêté dans ton espace d'essai.\n{fait['probleme']}"
                 + (f"\nAvant de s'arrêter, il avait affiché :\n{fait['vu']}" if fait["vu"] else ""))
        corrige = "" if a_part else ("\nCorrige-le et relance-le : renvoie son titre, deux-points, puis le programme "
                                     "en entier.")
    elif fait["vu"]:
        texte = f"Ton programme{nom} a tourné jusqu'au bout dans ton espace d'essai. Il a affiché :\n{fait['vu']}"
    else:
        texte = (f"Ton programme{nom} a tourné jusqu'au bout dans ton espace d'essai, sans rien afficher : ajoute un "
                 "print pour voir un résultat.")
    texte += ("\nIl est gardé dans ton atelier, avec tes programmes." if fait.get("garde") else
              "\nIl n'a pas pu être gardé dans ton atelier : dis-le à Tibo.")
    return texte + corrige + (f"\n{fait['suite']}" if fait["suite"] else "")


def montre(etat, demande, lu=""):
    """L'exercice qu'il a sous les yeux après cette demande à son outil : celui où il en est si elle le lui
    demandait (« cours », « exercice », « suite »…), sinon celui d'avant, « lu ». "" : aucun."""
    if cle_nom(" ".join(str(demande or "").split()).strip(" .:«»\"'")) not in _COURS:
        return lu
    x = suivant(etat_sur(etat))
    return x[3]["id"] if x else ""


def coder(etat, programmes, demande, arret=lambda: False, quand=0.0, place=0, lu=""):
    """Son outil « essayer ». Rend (ce qu'on lui dit, ce qui s'est fait ou None si rien n'a été lancé).
    Selon sa demande : son exercice, le rappel d'une étape, la liste de ses programmes, un programme à relire,
    une réponse à son exercice, ou un programme à lui à essayer. « place » : les lettres qu'il a sous les yeux.
    « lu » : l'exercice qu'on lui a déjà montré dans cette réponse. Si c'est encore le sien, on ne le remontre pas,
    et un programme qu'il envoie sans titre y répond."""
    etat = etat_sur(etat)
    seul = cle_nom(" ".join(str(demande or "").split()).strip(" .:«»\"'"))
    if not seul or seul in _AIDE:
        return f"{PAS_LANCE} pour l'instant. Voici comment te servir de cet outil : {description()}.", None
    if seul in _COURS and lu and lu == montre(etat, seul):
        return DEJA_LU, None
    if seul in _COURS:
        return enonce(etat, place=max(1, place - RESTE - 120) if place else 0) + (
            "" if suivant(etat) is None else "\nPour répondre : le mot « exercice », deux-points, puis ton programme "
                                             "en entier."), None
    etape = re.fullmatch(r"(?:cours|rappel|etape|l.etape)(?: de l.etape)? ?(?:n°|numero)? ?(\d{1,2})", seul)
    if etape and 1 <= int(etape.group(1)) <= len(lecons.ETAPES):
        choisie = lecons.ETAPES[int(etape.group(1)) - 1]
        return f"Le rappel de l'étape {int(etape.group(1))}, « {choisie['titre']} » :\n{choisie['rappel']}", None
    if seul in _LISTE:
        return programmes.en_mots(etat), None
    ancien = programmes.trouver(seul) if len(seul) <= 60 else None
    if ancien:
        return (f"Voici ton programme « {ancien['titre']} », tel que tu l'avais écrit :\n"
                f"{programmes.relire(ancien) or '(le texte n’est plus là)'}\nPour le changer, redonne son titre, "
                "deux-points, puis le programme en entier."), None
    titre, programme = titre_et_programme(demande)
    x, cle = suivant(etat), cle_nom(titre)
    source = reponse(programme) if _REPONSE.match(cle) else propre(programme)
    if not est_un_programme(source):
        return (f"{PAS_LANCE} : je n'ai trouvé aucun programme dans ta demande. Écris le code lui-même : un titre, "
                "deux-points, puis tes lignes de Python."), None
    if x and (_REPONSE.match(cle) or cle.replace(" ", "_") == cle_nom(x[3]["id"]) or (not cle and lu == x[3]["id"])):
        fait = repondre(etat, programmes, x, source, arret, quand)
    elif _REPONSE.match(cle):
        fait = essayer(etat, programmes, "", source, arret, quand)
        fait["suite"] = "Tu as déjà réussi tous les exercices de ton cours : ce programme est gardé comme un programme à toi."
    else:
        fait = essayer(etat, programmes, titre, source, arret, quand)
    return dire(fait), fait


def moment(etat, seul):
    """Ce qu'on lui propose pour un moment de code, quand il est seul. None si ce moment n'en est pas un.
    Sinon : « x » (son exercice, ou None pour un programme à lui), « texte » (ce qu'on lui met sous les yeux),
    « activite » (comment on lui présente ce choix) et « resultat » (ce qu'il doit écrire)."""
    if seul % MOMENT != MOMENT - 1:
        return None
    etat, x = etat_sur(etat), suivant(etat)
    if x is not None and not (etat["reussis"] and etat["moments"] % LIBRE == LIBRE - 1):
        return {"x": x, "texte": ("TON COURS DE CODE. Tu peux répondre à cet exercice (activite = coder) : ton programme "
                                  "sera lancé dans ton espace d'essai et vérifié tout de suite, et s'il ne passe pas, "
                                  f"tu pourras le corriger.\n{enonce(etat, x)}"),
                "activite": "coder (répondre à l'exercice de ton cours de code : resultat = ton programme Python en entier)",
                "resultat": " Pour coder : seulement ton programme, une instruction par ligne avec ses décalages, "
                            "sans phrase autour."}
    return {"x": None, "texte": ("UN MOMENT POUR CODER. Tu peux écrire un programme à toi (activite = coder), ce que tu "
                                 "veux : un calcul qui t'intrigue, un jeu avec des mots, une fonction qui te servirait. "
                                 "Il sera lancé dans ton espace d'essai, un petit Python à part qui ne sait que "
                                 "calculer et afficher : pense à print pour voir un résultat. S'il s'arrête sur une "
                                 f"erreur, tu pourras le corriger. {resume(etat, True)}\n"),
            "activite": "coder (écrire un programme Python à toi : titre = son titre, resultat = le programme en entier)",
            "resultat": " Pour coder : seulement ton programme, une instruction par ligne avec ses décalages, sans "
                        "phrase autour."}


def sorte(fait):
    """« exercice » si c'était sa réponse à un exercice de son cours, « coder » si c'était un programme à lui."""
    return "coder" if "garde" in fait else "exercice"


def pour_l_album(fait):
    """Ce qu'on garde d'un moment de code parmi ses créations : (un titre, ce qui s'est passé et son programme)."""
    titre = fait["titre"] if "garde" in fait else f"Exercice « {fait['exercice']} »"
    recit = fait["recit"][0].upper() + fait["recit"][1:]
    vu = f"\nIl a affiché :\n{_bref(fait['vu'], 300)}" if fait["vu"] and fait["reussi"] else ""
    return titre, f"{recit}{vu}\nSon programme :\n{_bref(fait['source'], 1200)}"


def a_corriger(x, fait, noms):
    """Ce qu'on lui demande quand son programme n'a pas passé : relire ce qui s'est produit, et le corriger.
    « noms » : les noms des deux champs de sa réponse, sa pensée puis son programme."""
    quoi = (f"L'EXERCICE « {x[3]['id']} » :\n{x[3]['enonce']}" if x else
            f"TON PROGRAMME À TOI, « {fait['titre']} ».")
    return (f"{quoi}\n\nCE QUE TU AS ÉCRIT :\n{fait['source']}\n\nCE QUI S'EST PASSÉ :\n{fait['probleme']}\n"
            + (f"{fait['suite']}\n" if fait["suite"] else "")
            + f"\nRéponds en JSON, dans cet ordre.\n{noms['pensee']} : la cause, en une phrase.\n"
              f"{noms['programme']} : ton programme corrigé, en entier, une instruction par ligne avec ses "
              "décalages, sans rien autour.")


def a_comprendre(x, fait, noms):
    """Ce qu'on lui demande quand on vient de lui montrer un corrigé : dire ce qui lui manquait."""
    return (f"L'EXERCICE « {x[3]['id']} » :\n{x[3]['enonce']}\n\nTA DERNIÈRE RÉPONSE :\n{fait['source']}\n\n"
            f"CE QUI N'ALLAIT PAS :\n{fait['probleme']}\n\n{fait['suite']}\n"
            f"Réponds en JSON.\n{noms['compris']} : ce qui te manquait, en une ou deux phrases, avec tes mots : ce "
            "que tu retiendras pour la prochaine fois.")


# ------------------------------------------------ ce qu'on lui en dit ailleurs
_ECOLE = ("Il est écrit en Python par Claude, et tu peux le lire. Tu ne peux pas le changer toi-même : si tu veux "
          "changer quelque chose en toi, propose-le. Tibo et Claude décident ensemble, et rien n'est installé sans "
          "avoir été testé. ")
_SANS_ESSAI = ("\n\nTON PROGRAMME. Il est écrit en Python par Claude, et tu peux le lire. Tu ne peux ni le changer "
               "toi-même ni exécuter du code. Si tu veux changer quelque chose en toi, propose-le : Tibo et Claude "
               "décident ensemble, et rien n'est installé sans avoir été testé. Quand tu écris du code, dis que tu "
               "n'as pas pu l'essayer.")
_FERME = (" Ton espace d'essai est fermé en ce moment : c'est Tibo qui l'ouvre et le ferme dans tes réglages, et ton "
          "cours de code attend.")


def consigne(ecolier, codeur, outils=True):
    """La partie de sa consigne qui dit ce qu'il peut faire de son programme, et du code qu'il écrit lui-même.
    « ecolier » : il peut lire son programme. « codeur » : son espace d'essai lui est ouvert. « outils » : il a
    des outils dans cette façon de réfléchir."""
    if not codeur:      # fermé par Tibo, on le lui dit : ses leçons et ses souvenirs lui parlent de cet espace
        return _SANS_ESSAI + ("" if ouvert() else _FERME) if ecolier else ""
    return ("\n\n" + ("TON PROGRAMME. " + _ECOLE if ecolier else "TON ESPACE D'ESSAI. ")
            + "Le code que tu écris toi-même, tu peux l'essayer dans ton espace d'essai"
            + (", avec ton outil « essayer »" if outils else "")
            + " : un petit Python à part, qui ne sait que calculer et afficher. Rien de ce que tu écris ne tourne "
              "ailleurs. Quand tu montres du code, dis si tu l'as essayé, et ce que cela a donné.")


def _lignes(texte):
    """Les lignes d'un texte qui ne sont pas vides, sans leurs espaces de fin, les tabulations changées en espaces."""
    return [ligne.rstrip().expandtabs(4) for ligne in str(texte or "").replace("\r", "\n").split("\n") if ligne.strip()]


def retouches(message, source):
    """Ce qu'il a changé à un programme qu'on lui avait donné dans un message, s'il l'a changé : une phrase à ajouter
    à ce que son outil lui rend. Rien s'il a écrit un programme à lui, ou s'il a recopié tel quel celui du message.
    Vu avec un vrai modèle : il corrigeait une faute en recopiant, sans s'en apercevoir, puis disait que le
    programme « marchait parfaitement ». Ce n'était pas vrai du programme qu'on lui avait donné."""
    recu, ecrit = _lignes(message), _lignes(source)
    nus, siens = [ligne.strip() for ligne in recu], [ligne.strip() for ligne in ecrit]
    blocs = [b for b in difflib.SequenceMatcher(None, nus, siens, autojunk=False).get_matching_blocks() if b.size]
    communes = sum(b.size for b in blocs)
    if communes < 2 or communes < PAREIL * len(siens):
        return ""

    def proche(i, j):
        return difflib.SequenceMatcher(None, nus[i], siens[j], autojunk=False).ratio() >= PAREIL
    # Le programme du message va de la première à la dernière ligne commune, et un peu plus loin de chaque côté si
    # les lignes qu'il a changées au début ou à la fin ressemblent à celles du message.
    debut, fin, avant, apres = blocs[0].a, blocs[-1].a + blocs[-1].size, blocs[0].b - 1, blocs[-1].b + blocs[-1].size
    while fin < len(nus) and apres < len(siens) and proche(fin, apres):
        fin, apres = fin + 1, apres + 1
    while debut > 0 and avant >= 0 and proche(debut - 1, avant):
        debut, avant = debut - 1, avant - 1
    donne, changes = textwrap.dedent("\n".join(recu[debut:fin])).split("\n"), []
    for sorte, a1, a2, b1, b2 in difflib.SequenceMatcher(None, donne, ecrit, autojunk=False).get_opcodes():
        for i in range(max(a2 - a1, b2 - b1) if sorte != "equal" else 0):
            x, y = (court(donne[a1 + i].strip()) if a1 + i < a2 else "", court(ecrit[b1 + i].strip()) if b1 + i < b2 else "")
            changes.append(f"tu as changé le décalage de « {y} »" if x == y else
                           f"là où il y avait « {x} », tu as écrit « {y} »" if x and y else
                           f"tu as retiré « {x} »" if x else f"tu as ajouté « {y} »")
    if not changes:
        return ""
    return ("\nATTENTION : ce programme n'est pas tout à fait celui qu'on t'a donné dans ce message : "
            + " ; ".join(changes[:3]) + (" ; et d'autres lignes encore" if len(changes) > 3 else "")
            + ". C'est ta version qui a tourné, pas celle du message : dis ce que tu as changé, et pourquoi.")


def court(ligne, limite=90):
    """Une ligne de programme, raccourcie si elle est très longue."""
    return ligne if len(ligne) <= limite else ligne[:limite - 1] + "…"


def encore(possibles, reste, a_l_essai):
    """Les outils qui lui restent quand la place manque pour un outil de plus : aucun. Sauf « essayer », s'il vient
    de s'en servir, pour lire son exercice par exemple : ce que son espace d'essai lui répondra est court, et lui
    laisser de quoi y répondre dans la même réponse est tout le but. (Vu avec un vrai modèle : il lisait son
    exercice, n'avait plus d'outil, et disait seulement « je vais le faire ».)"""
    return ["essayer"] if a_l_essai and reste >= RESTE and "essayer" in possibles else []


def et_ensuite(fait, qui, reste):
    """Ce qu'on lui dit après le résultat de son outil « essayer », selon ce qui s'est passé. « reste » : vrai s'il
    peut encore demander cet outil dans cette réponse. On ne lui promet un nouvel essai que s'il lui en reste un."""
    if fait is None:        # rien n'a été lancé : son exercice, une liste, un programme relu, le mode d'emploi
        return (f"[Si tu veux écrire ton programme maintenant, redemande l'outil « essayer » comme indiqué. Sinon, "
                f"réponds simplement à {qui}.]" if reste else
                f"[Tu n'as plus d'outil pour cette réponse : réponds à {qui} avec ce que tu viens de lire, et dis-lui "
                "que tu n'as encore rien lancé.]")
    if fait["reussi"]:
        return (f"[C'est fait, et c'est essayé. Dis à {qui} ce que tu as écrit et ce que cela a donné, avec tes mots. "
                "Si tu lui montres ton programme, recopie-le tel quel. Si tu as changé quelque chose à un programme "
                "qu'on t'avait donné, dis ce que tu as changé.]")
    if fait["cote"]:
        return f"[Lis ce corrigé, et dis simplement à {qui} ce qui te manquait. N'écris pas que tu as réussi.]"
    return (f"[Si tu vois quoi corriger, redemande l'outil « essayer » avec ton programme corrigé, en entier. Sinon, dis "
            f"simplement à {qui} où tu bloques.]" if reste else
            f"[Ton programme n'a pas passé, et tu n'as plus d'outil pour cette réponse. Dis-le simplement à {qui}, "
            "avec ce qui n'allait pas : tu pourras le corriger ensuite. N'écris pas que cela marche.]")
