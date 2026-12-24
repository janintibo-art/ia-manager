"""Les outils de Liberté : calculer, compter les jours, lire sa bibliothèque.

Aucun ne sort de son dossier, aucun n'exécute de programme, aucun ne va sur Internet.
"""
import ast
import math
import operator
import re
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre")

DESCRIPTIONS = {
    "calculer": "un calcul exact. demande = l'opération en chiffres, par exemple (3*12-7)/2",
    "calendrier": "le jour de la semaine et les durées. demande = une ou deux dates, par exemple 14/03/2027",
    "memoire": "fouiller toute ta mémoire et vos anciennes conversations. demande = ce que tu cherches",
    "bibliotheque": "chercher dans les documents qu'on t'a donnés. demande = ce que tu cherches",
    "code": "lire ton propre programme, pour toute question sur ta façon de fonctionner : ta mémoire, ton sommeil, "
            "tes humeurs, tes outils. demande = un nom de fichier ou de fonction, ou ce que tu cherches",
    "proposer": "noter pour Tibo et Claude une idée de mise à jour de ton programme, seulement quand tu en as une. "
                "demande = ce qui te manque ou te gêne, et ce que tu changerais",
}


def sans_accent(texte):
    plat = unicodedata.normalize("NFD", str(texte).lower())
    return "".join(c for c in plat if not unicodedata.combining(c))


def lisible(octets):
    """Le texte d'un fichier qu'on lui donne, quel que soit l'encodage dans lequel un éditeur de Windows l'a écrit."""
    if octets[:2] in (b"\xff\xfe", b"\xfe\xff"):        # le « Unicode » du Bloc-notes, annoncé par ses deux octets
        try:
            return octets.decode("utf-16")
        except UnicodeDecodeError:
            pass
    try:
        return octets.decode("utf-8-sig")
    except UnicodeDecodeError as erreur:
        if erreur.start >= len(octets) - 3:             # une lettre coupée à la fin d'un fichier lu en partie
            return octets[:erreur.start].decode("utf-8-sig", "replace")
    try:
        return octets.decode("cp1252")                  # l'ancien encodage de Windows, encore courant en français
    except UnicodeDecodeError:
        return octets.decode("latin-1")


# ---------------------------------------------------------------- calculer
_OPERATIONS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
               ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
_FONCTIONS = {"racine": math.sqrt, "sqrt": math.sqrt, "abs": abs, "arrondi": round, "round": round,
              "plancher": math.floor, "plafond": math.ceil}        # un seul nombre : la virgule est décimale
_CONSTANTES = {"pi": math.pi}


def _valeur(noeud):
    if isinstance(noeud, ast.Constant) and type(noeud.value) in (int, float):
        return noeud.value
    if isinstance(noeud, ast.UnaryOp) and isinstance(noeud.op, (ast.UAdd, ast.USub)):
        v = _valeur(noeud.operand)
        return -v if isinstance(noeud.op, ast.USub) else v
    if isinstance(noeud, ast.BinOp):
        a, b = _valeur(noeud.left), _valeur(noeud.right)
        if isinstance(noeud.op, ast.Pow):
            if abs(b) > 64 or abs(a) > 1e6:
                raise ValueError("puissance trop grande")
            return a ** b
        if type(noeud.op) in _OPERATIONS:
            return _OPERATIONS[type(noeud.op)](a, b)
    if isinstance(noeud, ast.Call) and isinstance(noeud.func, ast.Name) and noeud.func.id in _FONCTIONS \
            and not noeud.keywords and len(noeud.args) == 1:
        return _FONCTIONS[noeud.func.id](_valeur(noeud.args[0]))
    if isinstance(noeud, ast.Name) and noeud.id in _CONSTANTES:
        return _CONSTANTES[noeud.id]
    raise ValueError("écriture non comprise")


def _nombre(v):
    if isinstance(v, complex) or (isinstance(v, float) and not math.isfinite(v)):
        raise ValueError("résultat impossible")
    if isinstance(v, float) and v == int(v) and abs(v) < 1e15:
        v = int(v)
    if isinstance(v, int):
        return f"{v:,}".replace(",", " ") if abs(v) >= 10000 else str(v)
    return f"{v:.6g}".replace(".", ",")


def calculer(demande):
    """Calcule une ou plusieurs opérations écrites en chiffres. Rien d'autre n'est exécuté."""
    lignes = []
    for brut in re.split(r"[;\n]", str(demande))[:4]:
        brut = brut.strip().rstrip("=? ").strip()
        if not brut:
            continue
        texte = sans_accent(brut).replace("×", "*").replace("÷", "/").replace("^", "**").replace("−", "-")
        texte = re.sub(r"(?<=\d)[ \u202f\u00a0](?=\d{3}(?!\d))", "", texte)
        texte = re.sub(r"(?<=\d),(?=\d)", ".", texte)
        texte = re.sub(r"(?<=[\d)])\s*x\s*(?=[\d(])", "*", texte)
        texte = re.sub(r"(\d+(?:\.\d+)?)\s*%\s*(?:de|du|des|d')\s*", r"\1/100*", texte)
        texte = texte.replace("%", "/100")
        try:
            if len(texte) > 200:
                raise ValueError("trop long")
            lignes.append(f"{brut} = {_nombre(_valeur(ast.parse(texte, mode='eval').body))}")
        except ZeroDivisionError:
            lignes.append(f"{brut} : on ne peut pas diviser par zéro.")
        except (ValueError, SyntaxError, TypeError, OverflowError, MemoryError, RecursionError):
            lignes.append(f"« {brut[:80]} » : je n'ai pas pu le calculer. Écris seulement des nombres et des "
                          "signes, par exemple (3*12-7)/2.")
    return "\n".join(lignes) or "Rien à calculer : écris l'opération en chiffres, par exemple (3*12-7)/2."


# ---------------------------------------------------------------- calendrier
def jour_en_mots(d):
    return f"{JOURS[d.weekday()]} {d.day}{'er' if d.day == 1 else ''} {MOIS[d.month - 1]} {d.year}"


def _dates(texte, aujourd_hui):
    """Les dates écrites dans un texte, dans l'ordre : 14/03/2027, 2027-03-14, 14 mars (2027), aujourd'hui, demain."""
    plat, trouvees = sans_accent(texte), []
    mois = "|".join(sans_accent(m) for m in MOIS)

    def ajouter(position, annee, m, jour):
        annee = int(annee) if annee else aujourd_hui.year
        try:
            trouvees.append((position, date(annee + 2000 if annee < 100 else annee, int(m), int(jour))))
        except ValueError:
            pass
    for t in re.finditer(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", plat):
        ajouter(t.start(), t.group(1), t.group(2), t.group(3))
    for t in re.finditer(r"(?<![\d/.-])(\d{1,2})(?:[/.](\d{1,2})[/.](\d{4}|\d{2})|/(\d{1,2}))(?![\d/])", plat):
        ajouter(t.start(), t.group(3), t.group(2) or t.group(4), t.group(1))
    for t in re.finditer(rf"\b(\d{{1,2}})(?:er)?\s+({mois})(?:\s+(\d{{4}}))?", plat):
        ajouter(t.start(), t.group(3), [sans_accent(m) for m in MOIS].index(t.group(2)) + 1, t.group(1))
    for mot, ecart in (("aujourd", 0), ("demain", 1), ("hier", -1)):
        for t in re.finditer(rf"\b{mot}", plat):
            trouvees.append((t.start(), aujourd_hui + timedelta(days=ecart)))
    return [d for _, d in sorted(trouvees)]


def _plus_mois(d, n):
    total = d.year * 12 + d.month - 1 + n
    annee, m = divmod(total, 12)
    for jour in (d.day, 30, 29, 28):
        try:
            return date(annee, m + 1, jour)
        except ValueError:
            continue
    return d


def _duree(a, b):
    if a > b:
        a, b = b, a
    jours = (b - a).days
    ans = b.year - a.year - ((b.month, b.day) < (a.month, a.day))
    reste = b.year * 12 + b.month - (a.year * 12 + a.month) - (b.day < a.day) - ans * 12
    detail = f" (soit {ans} an{'s' if ans > 1 else ''} et {reste} mois)" if ans else \
        f" (soit {jours // 7} semaines et {jours % 7} jours)" if jours >= 14 else ""
    return f"{jours} jour{'s' if jours > 1 else ''}{detail}"


def calendrier(demande, maintenant=None):
    """Jour de la semaine d'une date, durée entre deux dates, date après un délai."""
    maintenant = maintenant or datetime.now()
    aujourd_hui, plat = maintenant.date(), sans_accent(demande)
    dates = _dates(demande, aujourd_hui)
    delai = re.search(r"(?:\+|dans|plus|apres)\s*(\d{1,5})\s*(jour|semaine|mois|an)", plat) or \
        re.search(r"(\d{1,5})\s*(jour|semaine|mois|an)s?\s*(?:plus tard|apres)", plat)
    recul = re.search(r"(?:-|moins|il y a)\s*(\d{1,5})\s*(jour|semaine|mois|an)", plat) or \
        re.search(r"(\d{1,5})\s*(jour|semaine|mois|an)s?\s*(?:plus tot|avant)", plat)
    if delai or recul:
        n, unite = int((delai or recul).group(1)) * (1 if delai else -1), (delai or recul).group(2)
        depart = dates[0] if dates else aujourd_hui
        try:
            arrivee = depart + timedelta(days=n * (7 if unite == "semaine" else 1)) if unite in ("jour", "semaine") \
                else _plus_mois(depart, n * (12 if unite == "an" else 1))
        except (OverflowError, ValueError):
            return "Cette date est trop lointaine pour mon calendrier."
        return (f"{abs(n)} {unite}{'s' if abs(n) > 1 and unite != 'mois' else ''} "
                f"{'après' if n >= 0 else 'avant'} le {jour_en_mots(depart)}, c'est le {jour_en_mots(arrivee)}.")
    if len(dates) >= 2:
        return (f"Du {jour_en_mots(dates[0])} au {jour_en_mots(dates[1])} : {_duree(dates[0], dates[1])}.")
    if len(dates) == 1 and dates[0] != aujourd_hui:
        d = dates[0]
        sens = "dans" if d > aujourd_hui else "il y a"
        return (f"Le {d:%d/%m/%Y} est un {jour_en_mots(d)}. Aujourd'hui, {jour_en_mots(aujourd_hui)}, "
                f"c'est {sens} {_duree(aujourd_hui, d)}.")
    return (f"Aujourd'hui : {jour_en_mots(aujourd_hui)}, il est {maintenant:%H:%M}. Pour une autre date, "
            "écris-la en chiffres, par exemple 14/03/2027, ou deux dates pour la durée entre elles.")


# ---------------------------------------------------------------- sa bibliothèque
EXTENSIONS = (".txt", ".md", ".pdf", ".docx")
TAILLE_MORCEAU = 900


def decouper(texte, taille=TAILLE_MORCEAU):
    """Coupe un texte en morceaux d'environ « taille » caractères, sans casser les paragraphes ni les phrases."""
    morceaux, courant = [], ""
    for paragraphe in re.split(r"\n\s*\n", str(texte)):
        paragraphe = " ".join(paragraphe.split())
        while len(paragraphe) > taille:
            coupe = max(paragraphe.rfind(c, 0, taille) for c in ".!?;")
            coupe = coupe + 1 if coupe > taille // 3 else paragraphe.rfind(" ", 0, taille)
            coupe = coupe if coupe > 0 else taille
            if courant:
                morceaux.append(courant)
                courant = ""
            morceaux.append(paragraphe[:coupe].strip())
            paragraphe = paragraphe[coupe:].strip()
        if len(courant) + len(paragraphe) + 1 > taille and courant:
            morceaux.append(courant)
            courant = ""
        courant = (courant + " " + paragraphe).strip()
    if courant:
        morceaux.append(courant)
    return [m for m in morceaux if len(m) > 20]


class Bibliotheque:
    """Le dossier « bibliothèque » de sa maison : les textes que Tibo et Claude lui donnent à lire."""
    MAX_DOCUMENTS, MAX_MORCEAUX, MAX_OCTETS = 200, 400, 25 * 1024 * 1024

    def __init__(self, maison):
        self.chemin = Path(maison) / "bibliothèque"
        self._lus = {}          # nom -> (date du fichier, taille, morceaux)

    def documents(self):
        try:
            fichiers = sorted(f for f in self.chemin.iterdir()
                              if f.is_file() and f.suffix.lower() in EXTENSIONS and not f.name.startswith(("_", ".")))
        except OSError:
            return []
        return fichiers[:self.MAX_DOCUMENTS]

    def noms(self):
        return [f.name for f in self.documents()]

    def morceaux(self, fichier):
        """Le texte d'un document, découpé. Un document illisible donne une liste vide."""
        try:
            infos = fichier.stat()
            cle = (infos.st_mtime_ns, infos.st_size)
            connu = self._lus.get(fichier.name)
            if connu and connu[0] == cle:
                return connu[1]
            if infos.st_size > self.MAX_OCTETS:
                texte = ""
            elif fichier.suffix.lower() == ".pdf":
                from src.backend.attachments import pdf_text
                texte = re.sub(r"--- Page \d+ ---(?: \(illisible\))?", "\n\n", pdf_text(fichier))
            elif fichier.suffix.lower() == ".docx":
                from src.backend.attachments import docx_text
                texte = docx_text(fichier)
            else:
                texte = lisible(fichier.read_bytes()[:2_000_000])
        except Exception:
            return []
        morceaux = decouper(texte)[:self.MAX_MORCEAUX]
        self._lus[fichier.name] = (cle, morceaux)
        return morceaux

    def tout(self):
        """Tous les morceaux de tous les documents : (nom, numéro, texte)."""
        return [(f.name, i, m) for f in self.documents() for i, m in enumerate(self.morceaux(f))]

    def suivant(self, lectures, hasard):
        """Un passage qu'il n'a pas encore lu : (nom, numéro, texte, nombre de passages), ou None."""
        en_cours, neufs = [], []
        for f in self.documents():
            morceaux = self.morceaux(f)
            deja = int(lectures.get(f.name, 0)) if isinstance(lectures.get(f.name, 0), (int, float)) else 0
            if deja < len(morceaux):
                (en_cours if deja else neufs).append((f.name, deja, morceaux[deja], len(morceaux)))
        return en_cours[0] if en_cours else hasard.choice(neufs) if neufs else None
