"""Ce que son espace d'essai sait faire : ses opérations, ses fonctions, et les actions des textes, des listes,
des dictionnaires et des ensembles.

Chaque opération qu'un programme de Liberté demande passe par ici. Avant de la confier au vrai Python, ce fichier
vérifie qu'elle ne peut rien fabriquer d'immense ni durer sans fin. Ce qui n'est pas dans ces tables n'existe pas
dans l'espace d'essai : ni fichiers (open), ni clavier (input), ni Internet, ni import du vrai Python, ni rien qui
regarde l'intérieur de Python.
"""
import ast
import builtins
import math
import operator
import string

from src.backend.liberte_essai_gardien import (BITS, RANGEES, SIMPLES, TAILLE, Erreur, Interne, Leve, Limite, Module,
                                               Sorte, SorteErreur, nom_de_sorte)

_ENTIERS = (int, bool)
_NOMBRES = (int, float, bool)
_OPERATIONS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
               ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
               ast.LShift: operator.lshift, ast.RShift: operator.rshift, ast.BitOr: operator.or_,
               ast.BitAnd: operator.and_, ast.BitXor: operator.xor}
_COMPARAISONS = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le,
                 ast.Gt: operator.gt, ast.GtE: operator.ge, ast.Is: operator.is_, ast.IsNot: operator.is_not}
_TROP_LONG = f"cela ferait un texte ou une liste trop longue pour ton espace d'essai (plus de {TAILLE})"


def operer(m, op, a, b):
    """Une opération entre deux valeurs : + - * / // % ** et celles des bits.
    Avant de la faire, vérifie qu'elle ne fabriquera rien d'immense : 9 ** 9 ** 9, "a" * 10 ** 9…"""
    ta, tb = type(a), type(b)
    if op is ast.Mult:
        for rangee, fois in ((a, b), (b, a)):
            if type(rangee) in (str, list, tuple) and type(fois) in _ENTIERS and len(rangee) * fois > TAILLE:
                raise Limite(_TROP_LONG)
    elif op is ast.Pow:
        # a ** b compte au moins (chiffres de a, moins un) × b chiffres : inutile de le calculer pour le refuser.
        if ta in _ENTIERS and tb in _ENTIERS and b > 1 and abs(a) > 1 and (a.bit_length() - 1) * b > BITS:
            raise Limite("cette puissance donnerait un nombre trop grand pour ton espace d'essai")
    elif op is ast.LShift:
        if tb in _ENTIERS and b > BITS:
            raise Limite("ce décalage donnerait un nombre trop grand pour ton espace d'essai")
    elif op is ast.Mod and ta is str:
        raise Limite("le « % » des textes n'est pas dans ton espace d'essai : écris plutôt une f-string, "
                     "par exemple f\"{nom} a {age} ans\"")
    if op not in _OPERATIONS:
        raise Limite("cette opération n'est pas dans ton espace d'essai")
    resultat = _OPERATIONS[op](a, b)
    if type(resultat) is complex:
        raise Limite("ce calcul donne un nombre complexe, que ton espace d'essai ne connaît pas")
    return m.neuf(resultat)


def dedans(m, a, b):
    """« a in b » : cherche une valeur dans un texte, une liste, un tuple, un ensemble, un dictionnaire ou un range."""
    tb = type(b)
    if tb is str:
        return a in b
    if tb is range:             # jamais parcouru : un range peut compter des milliards de nombres
        if type(a) is float and a.is_integer():
            a = int(a)
        return type(a) in _ENTIERS and a in b
    if tb in (list, tuple):
        if type(a) in SIMPLES:
            m.compter(len(b) >> 4)
        else:
            m.peser(a, b)
        return a in b
    if tb in (set, dict):
        return m.cle(a) in b
    raise Erreur("TypeError", f"argument of type '{nom_de_sorte(b)}' is not iterable")


def comparer(m, op, a, b):
    """Une comparaison : == != < <= > >=, is, in. Deux listes sont d'abord pesées, pour ne pas y passer des heures."""
    if op is ast.In or op is ast.NotIn:
        return dedans(m, a, b) is (op is ast.In)
    if op not in (ast.Is, ast.IsNot) and (type(a) in RANGEES or type(b) in RANGEES):
        m.peser(a, b)
    return _COMPARAISONS[op](a, b)


def trier(m, valeurs, mots):
    """Une nouvelle liste triée, comme sorted : avec « key » et « reverse » si le programme les donne."""
    mots = dict(mots)
    cle, inverse = mots.pop("key", None), mots.pop("reverse", False)
    if mots:
        raise Erreur("TypeError", f"'{next(iter(mots))}' is an invalid keyword argument for sort()")
    clefs = [m.appeler(cle, [v], {}) for v in valeurs] if cle is not None else valeurs
    m.peser(clefs)
    m.compter(len(clefs))
    ordre = sorted(range(len(clefs)), key=clefs.__getitem__, reverse=bool(inverse))
    return [valeurs[i] for i in ordre]


# ---------------------------------------------------------------- les fonctions toujours là : print, len, range…
INTERNES = {}
_ABSENT = object()


def interne(nom, mini=0, maxi=None, mots=False, cree=True):
    """Range une fonction dans la table de celles qu'un programme peut appeler, avec le nombre de valeurs qu'elle
    attend. « cree » : ce qu'elle rend vient d'être fabriqué, et doit donc être vérifié et compté ("tout" : ses
    éléments aussi viennent d'être fabriqués, comme les paires de zip)."""
    def ranger(f):
        def faire(m, args, dits):
            if dits and not mots:
                raise Erreur("TypeError", f"{nom}() takes no keyword arguments")
            if len(args) < mini or (maxi is not None and len(args) > maxi):
                combien = (f"exactly {mini}" if mini == maxi else f"at least {mini}" if maxi is None
                           else f"from {mini} to {maxi}")
                raise Erreur("TypeError", f"{nom}() takes {combien} argument{'s' * (maxi != 1)} "
                                          f"({len(args)} given)")
            resultat = f(m, *args, **dits)
            return m.neuf(resultat, cree == "tout") if cree else resultat
        INTERNES[nom] = Interne(nom, faire)
        return f
    return ranger


def _nombre(nom, v):
    if type(v) not in _NOMBRES:
        raise Erreur("TypeError", f"{nom}() needs a number, not '{nom_de_sorte(v)}'")
    return v


@interne("print", mots=True)
def _print(m, *args, sep=" ", end="\n", flush=False):
    """Affiche des valeurs : elles sont gardées pour être montrées à Liberté quand son programme a fini."""
    sep, end = " " if sep is None else sep, "\n" if end is None else end
    if type(sep) is not str or type(end) is not str:
        raise Erreur("TypeError", "sep and end must be None or a string")
    m.afficher([m.texte(a) for a in args], sep, end)


@interne("len", 1, 1)
def _len(m, v):
    if type(v) not in (str, list, tuple, set, dict, range):
        raise Erreur("TypeError", f"object of type '{nom_de_sorte(v)}' has no len()")
    return len(v)


@interne("range", 1, 3)
def _range(m, *args):
    """Une suite de nombres entiers. Elle n'est jamais fabriquée d'avance : range(10 ** 9) ne pèse rien."""
    for a in args:
        if type(a) not in _ENTIERS:
            raise Erreur("TypeError", f"'{nom_de_sorte(a)}' object cannot be interpreted as an integer")
    return range(*args)


@interne("abs", 1, 1)
def _abs(m, v):
    return abs(_nombre("abs", v))


@interne("round", 1, 2)
def _round(m, v, chiffres=None):
    if chiffres is None:
        return round(_nombre("round", v))
    if type(chiffres) not in _ENTIERS or abs(chiffres) > 400:
        raise Limite("round() : ton espace d'essai arrondit à 400 chiffres au plus")
    return round(_nombre("round", v), chiffres)


def _extreme(nom, choisir):
    """min et max : la plus petite ou la plus grande valeur, avec « key » et « default » si on les donne."""
    @interne(nom, 1, None, mots=True, cree=False)
    def faire(m, *args, key=None, default=_ABSENT):
        valeurs = m.liste(args[0]) if len(args) == 1 else list(args)
        if not valeurs:
            if default is _ABSENT:
                raise Erreur("ValueError", f"{nom}() arg is an empty sequence")
            return default
        clefs = [m.appeler(key, [v], {}) for v in valeurs] if key is not None else valeurs
        m.peser(clefs)
        return valeurs[choisir(range(len(clefs)), key=clefs.__getitem__)]
    return faire


_MIN, _MAX = _extreme("min", min), _extreme("max", max)


@interne("sum", 1, 2, mots=True)
def _sum(m, valeurs, start=0):
    valeurs = m.liste(valeurs)
    for v in (start, *valeurs):
        if type(v) is str:
            raise Erreur("TypeError", "unsupported operand type(s) for +: 'int' and 'str'")
        if type(v) not in _NOMBRES:
            raise Limite("dans ton espace d'essai, sum() n'additionne que des nombres : pour des listes, fais "
                         "une boucle")
    return sum(valeurs, start)


@interne("sorted", 1, 1, mots=True)
def _sorted(m, valeurs, **mots):
    return trier(m, m.liste(valeurs), mots)


@interne("reversed", 1, 1)
def _reversed(m, valeurs):
    return m.liste(valeurs)[::-1]


@interne("enumerate", 1, 2, mots=True, cree="tout")
def _enumerate(m, valeurs, start=0):
    if type(start) not in _ENTIERS:
        raise Erreur("TypeError", f"'{nom_de_sorte(start)}' object cannot be interpreted as an integer")
    return list(enumerate(m.liste(valeurs), start))


@interne("zip", cree="tout")
def _zip(m, *suites):
    return list(zip(*[m.liste(s) for s in suites]))


@interne("map", 2)
def _map(m, f, *suites):
    return [m.appeler(f, list(ensemble), {}) for ensemble in zip(*[m.liste(s) for s in suites])]


@interne("filter", 2, 2)
def _filter(m, f, valeurs):
    return [v for v in m.liste(valeurs) if (v if f is None else m.appeler(f, [v], {}))]


@interne("any", 1, 1)
def _any(m, valeurs):
    return any(m.liste(valeurs))


@interne("all", 1, 1)
def _all(m, valeurs):
    return all(m.liste(valeurs))


@interne("chr", 1, 1)
def _chr(m, v):
    if type(v) not in _ENTIERS:
        raise Erreur("TypeError", f"'{nom_de_sorte(v)}' object cannot be interpreted as an integer")
    return chr(v)


@interne("ord", 1, 1)
def _ord(m, v):
    if type(v) is not str:
        raise Erreur("TypeError", f"ord() expected string of length 1, but {nom_de_sorte(v)} found")
    return ord(v)


@interne("divmod", 2, 2, cree="tout")
def _divmod(m, a, b):
    return divmod(_nombre("divmod", a), _nombre("divmod", b))


@interne("pow", 2, 3)
def _pow(m, a, b, modulo=None):
    if modulo is None:
        return operer(m, ast.Pow, _nombre("pow", a), _nombre("pow", b))
    for v in (a, b, modulo):
        if type(v) not in _ENTIERS:
            raise Erreur("TypeError", "pow() 3rd argument not allowed unless all arguments are integers")
    return pow(a, b, modulo)


@interne("repr", 1, 1)
def _repr(m, v):
    return m.montre(v)


@interne("format", 1, 2)
def _format_valeur(m, v, format_demande=""):
    if type(format_demande) is not str:
        raise Erreur("TypeError", "format() argument 2 must be str")
    return m.formater(v, format_demande)


def _en_chiffres(nom, ecrire):
    @interne(nom, 1, 1)
    def faire(m, v):
        if type(v) not in _ENTIERS:
            raise Erreur("TypeError", f"'{nom_de_sorte(v)}' object cannot be interpreted as an integer")
        return ecrire(v)
    return faire


_EN_CHIFFRES = [_en_chiffres(nom, ecrire) for nom, ecrire in (("bin", bin), ("hex", hex), ("oct", oct))]


# ---------------------------------------------------------------- les sortes de valeurs : int, str, list…
def _vers_int(m, args, mots):
    if mots or len(args) > 2:
        raise Erreur("TypeError", "int() takes at most 2 arguments")
    if not args:
        return 0
    v = args[0]
    if type(v) not in (int, float, bool, str):
        raise Erreur("TypeError", "int() argument must be a string, a bytes-like object or a real number, not "
                                  f"'{nom_de_sorte(v)}'")
    if type(v) is str and len(v) > 1300:
        raise Limite("ce texte est trop long pour devenir un nombre dans ton espace d'essai")
    if len(args) == 2:
        if type(args[1]) not in _ENTIERS:
            raise Erreur("TypeError", f"'{nom_de_sorte(args[1])}' object cannot be interpreted as an integer")
        return int(v, args[1])
    return int(v)


def _vers_float(m, args, mots):
    if mots or len(args) > 1:
        raise Erreur("TypeError", "float() takes at most 1 argument")
    if not args:
        return 0.0
    v = args[0]
    if type(v) not in (int, float, bool, str):
        raise Erreur("TypeError", f"float() argument must be a string or a real number, not '{nom_de_sorte(v)}'")
    if type(v) is str and len(v) > 400:
        raise Limite("ce texte est trop long pour devenir un nombre dans ton espace d'essai")
    return float(v)


def _vers_dict(m, args, mots):
    """dict(…) : à partir d'un dictionnaire, d'une liste de paires, ou de nom=valeur."""
    if len(args) > 1:
        raise Erreur("TypeError", f"dict expected at most 1 argument, got {len(args)}")
    d = {}
    if args and type(args[0]) is dict:
        d.update(args[0])
    elif args:
        for paire in m.liste(args[0]):
            paire = m.liste(paire)
            if len(paire) != 2:
                raise Erreur("ValueError", f"dictionary update sequence element has length {len(paire)}; 2 is "
                                           "required")
            d[m.cle(paire[0])] = paire[1]
    d.update(mots)
    return d


def _convertir(nom, faire, vide):
    """Une conversion qui prend une seule valeur : str(…), list(…), tuple(…), set(…), bool(…)."""
    def convertir(m, args, mots):
        if mots or len(args) > 1:
            raise Erreur("TypeError", f"{nom}() takes at most 1 argument")
        return faire(m, args[0]) if args else vide()
    return convertir


def _pas_une_conversion(m, args, mots):
    raise Limite("dans ton espace d'essai, cette sorte de valeur ne se fabrique pas en l'appelant")


def _sorte(nom, faire, python):
    """Une sorte de valeur qu'on peut appeler pour convertir. Ce qu'elle fabrique est vérifié et compté."""
    def convertir(m, args, mots):
        resultat = faire(m, args, mots)
        return resultat if args and resultat is args[0] else m.neuf(resultat)
    return Sorte(nom, convertir, python)


SORTES = {s.nom: s for s in (
    _sorte("int", _vers_int, int), _sorte("float", _vers_float, float), _sorte("dict", _vers_dict, dict),
    _sorte("str", _convertir("str", lambda m, v: m.texte(v), str), str),
    _sorte("bool", _convertir("bool", lambda m, v: bool(v), bool), bool),
    _sorte("list", _convertir("list", lambda m, v: m.liste(v), list), list),
    _sorte("tuple", _convertir("tuple", lambda m, v: tuple(m.liste(v)), tuple), tuple),
    _sorte("set", _convertir("set", lambda m, v: {m.cle(x) for x in m.liste(v)}, set), set))}
_SORTE_DE = {s.python: s for s in SORTES.values()}
_AUTRES_SORTES = {}


@interne("type", 1, 1)
def _type(m, v):
    """La sorte d'une valeur : type(3) == int. (La forme à trois valeurs, qui fabrique une classe, n'existe pas ici.)"""
    if type(v) is Leve:
        return ERREURS.get(v.sorte, ERREURS["Exception"])
    if type(v) in _SORTE_DE:
        return _SORTE_DE[type(v)]
    return _AUTRES_SORTES.setdefault(nom_de_sorte(v), Sorte(nom_de_sorte(v), _pas_une_conversion, type(v)))


@interne("isinstance", 2, 2)
def _isinstance(m, v, sortes):
    for s in (sortes if type(sortes) is tuple else (sortes,)):
        if isinstance(s, SorteErreur):
            if type(v) is Leve and de_la_famille(v.sorte, s.nom):
                return True
        elif not isinstance(s, Sorte):
            raise Erreur("TypeError", "isinstance() arg 2 must be a type, a tuple of types, or a union")
        elif isinstance(v, s.python):
            return True
    return False


# ---------------------------------------------------------------- les erreurs qu'un programme peut créer et rattraper
_FAMILLES = {"ArithmeticError": ("ZeroDivisionError", "OverflowError"), "LookupError": ("IndexError", "KeyError"),
             "NameError": ("UnboundLocalError",), "RuntimeError": ("NotImplementedError",)}


def de_la_famille(sorte, attendue):
    """Vrai si « except attendue » rattrape une erreur de cette sorte."""
    return attendue in ("Exception", sorte) or sorte in _FAMILLES.get(attendue, ())


def _sorte_d_erreur(nom):
    def creer(m, args, mots):
        if mots:
            raise Erreur("TypeError", f"{nom}() takes no keyword arguments")
        m.loger(200)
        return Leve(nom, m.texte(args[0]) if len(args) == 1 else m.montre(tuple(args)) if args else "")
    return SorteErreur(nom, creer)


ERREURS = {nom: _sorte_d_erreur(nom) for nom in (
    "Exception", "ValueError", "TypeError", "KeyError", "IndexError", "ZeroDivisionError", "AssertionError",
    "NameError", "RuntimeError", "ArithmeticError", "LookupError", "OverflowError", "NotImplementedError",
    "AttributeError", "UnboundLocalError", "ImportError")}
INTERNES.update(SORTES)
INTERNES.update(ERREURS)
# Ce qui existe en Python et pas ici, avec la raison quand elle compte.
_POURQUOI = (
    (("open",), "il ne lit et n'écrit aucun fichier"),
    (("input",), "il n'a pas de clavier. Mets tes valeurs dans des variables, au début de ton programme"),
    (("eval", "exec", "compile"), "il n'exécute jamais un texte comme un programme"),
    (("globals", "locals", "vars", "dir", "getattr", "setattr", "delattr", "hasattr", "id", "object", "super"),
     "il ne laisse pas regarder l'intérieur de Python"),
    (("exit", "quit"), "ton programme s'arrête de lui-même après sa dernière ligne"))


def absent(nom):
    """L'erreur à donner quand un programme se sert d'un nom que l'espace d'essai ne connaît pas."""
    for noms, raison in _POURQUOI:
        if nom in noms:
            return Limite(f"« {nom} » n'existe pas dans ton espace d'essai : {raison}")
    if hasattr(builtins, nom):
        return Limite(f"« {nom} » existe en Python, mais pas dans ton espace d'essai")
    return Erreur("NameError", f"name '{nom}' is not defined")


# ---------------------------------------------------------------- les actions des valeurs : texte.upper(), liste.append(…)
def _natif(f, cles=0, grandit=False):
    """Une action que le vrai Python fait telle quelle : elle ne rend rien de plus gros que ce qu'elle reçoit.
    « cles » : combien de ses valeurs doivent pouvoir servir de clé. « grandit » : elle peut allonger la rangée."""
    def faire(m, soi, args, mots):
        for a in args[:cles]:
            m.cle(a)
        resultat = f(soi, *args, **mots)
        if grandit:
            m.grandir(soi)
        return resultat
    return faire


def _replace(m, soi, args, mots):
    if mots or not 2 <= len(args) <= 3 or type(args[0]) is not str or type(args[1]) is not str:
        raise Erreur("TypeError", "replace() takes two strings, and a count if you want")
    fois = soi.count(args[0]) if args[0] else len(soi) + 1
    if len(soi) + fois * max(0, len(args[1]) - len(args[0])) > TAILLE:
        raise Limite(_TROP_LONG)
    return soi.replace(*args)


def _join(m, soi, args, mots):
    if mots or len(args) != 1:
        raise Erreur("TypeError", f"str.join() takes exactly one argument ({len(args)} given)")
    morceaux = m.liste(args[0])
    for i, morceau in enumerate(morceaux):
        if type(morceau) is not str:
            raise Erreur("TypeError", f"sequence item {i}: expected str instance, {nom_de_sorte(morceau)} found")
    if sum(map(len, morceaux)) + len(soi) * len(morceaux) > TAILLE:
        raise Limite(_TROP_LONG)
    return soi.join(morceaux)


def _elargir(f):
    """center, ljust, rjust, zfill : un texte complété jusqu'à une largeur, qui ne peut pas être immense."""
    def faire(m, soi, args, mots):
        if mots or not args or type(args[0]) not in _ENTIERS:
            raise Erreur("TypeError", "this method needs a width (an integer)")
        if args[0] > TAILLE:
            raise Limite(_TROP_LONG)
        return f(soi, *args)
    return faire


def _format(m, soi, args, mots):
    """« {} a {age} ans ».format(…) : seulement des champs simples, sans point ni crochet à l'intérieur."""
    morceaux, auto, longueur = [], 0, 0
    for texte, champ, format_demande, conversion in string.Formatter().parse(soi):
        morceaux.append(texte)
        longueur += len(texte) + (len(morceaux[-2]) if len(morceaux) > 1 else 0)
        if longueur > TAILLE:
            raise Limite(_TROP_LONG)
        if champ is None:
            continue
        if champ == "":
            champ, auto = str(auto), auto + 1
        if champ.isdigit() and int(champ) < len(args):
            v = args[int(champ)]
        elif champ.isdigit():
            raise Erreur("IndexError", f"Replacement index {champ} out of range for positional args tuple")
        elif champ in mots:
            v = mots[champ]
        elif champ.isidentifier():
            raise Erreur("KeyError", repr(champ))
        else:
            raise Limite("dans .format(), ton espace d'essai ne comprend que {}, {0} ou {nom}")
        if conversion:
            v = m.montre(v) if conversion == "r" else m.texte(v)
        if "{" in (format_demande or ""):
            raise Limite("dans .format(), ton espace d'essai ne comprend pas un format qui en contient un autre")
        morceaux.append(m.formater(v, format_demande or ""))
    if longueur + (len(morceaux[-1]) if morceaux else 0) > TAILLE:
        raise Limite(_TROP_LONG)
    return "".join(morceaux)


def _extend(m, soi, args, mots):
    if mots or len(args) != 1:
        raise Erreur("TypeError", f"list.extend() takes exactly one argument ({len(args)} given)")
    nouveaux = m.liste(args[0])
    soi.extend(nouveaux)
    m.grandir(soi, len(nouveaux))


def _cherche(f):
    """index, count, remove : chercher une valeur dans une liste, c'est la comparer à chaque élément."""
    def faire(m, soi, args, mots):
        if mots or not args:
            raise Erreur("TypeError", "this method needs the value to look for")
        if type(args[0]) in SIMPLES:
            m.compter(len(soi) >> 4)
        else:
            m.peser(args[0], soi)
        return f(soi, *args)
    return faire


def _sort(m, soi, args, mots):
    if args:
        raise Erreur("TypeError", "sort() takes no positional arguments")
    soi[:] = trier(m, list(soi), mots)


def _update(m, soi, args, mots):
    ajout = _vers_dict(m, args, mots)
    soi.update(ajout)
    m.grandir(soi, len(ajout))


def _ensembles(f, grandit=False):
    """union, intersection, difference… : les autres valeurs deviennent d'abord des ensembles vérifiés."""
    def faire(m, soi, args, mots):
        if mots:
            raise Erreur("TypeError", "this method takes no keyword arguments")
        resultat = f(soi, *[m.neuf({m.cle(x) for x in m.liste(a)}) for a in args])
        if grandit:
            m.grandir(soi, len(soi))
        return resultat
    return faire


# Les actions qui rendent une rangée toute neuve (celles des textes en rendent toujours une), et celles dont les
# éléments aussi sont tout neufs : les morceaux d'un texte coupé, les paires d'un dictionnaire.
_CREENT = {"copy", "keys", "values", "items", "union", "intersection", "difference", "symmetric_difference"}
_CREENT_TOUT = {"split", "rsplit", "splitlines", "partition", "rpartition", "items", "popitem"}


_TEXTES = ("upper lower strip lstrip rstrip split rsplit splitlines startswith endswith find rfind index rindex "
           "count isdigit isalpha isalnum isspace isupper islower isnumeric isdecimal istitle capitalize title "
           "swapcase casefold partition rpartition removeprefix removesuffix").split()
METHODES = {
    str: {**{nom: _natif(getattr(str, nom)) for nom in _TEXTES}, "replace": _replace, "join": _join,
          "format": _format, **{nom: _elargir(getattr(str, nom)) for nom in ("center", "ljust", "rjust", "zfill")}},
    list: {"append": _natif(list.append, grandit=True), "insert": _natif(list.insert, grandit=True),
           "pop": _natif(list.pop), "reverse": _natif(list.reverse), "clear": _natif(list.clear),
           "copy": _natif(list.copy), "extend": _extend, "sort": _sort,
           **{nom: _cherche(getattr(list, nom)) for nom in ("index", "count", "remove")}},
    tuple: {nom: _cherche(getattr(tuple, nom)) for nom in ("index", "count")},
    dict: {"get": _natif(dict.get, cles=1), "pop": _natif(dict.pop, cles=1), "popitem": _natif(dict.popitem),
           "setdefault": _natif(dict.setdefault, cles=1, grandit=True), "clear": _natif(dict.clear),
           "copy": _natif(dict.copy), "update": _update,
           # En Python ce sont des « vues » ; ici, de simples listes : cela suffit pour les parcourir.
           "keys": _natif(lambda d: list(d)), "values": _natif(lambda d: list(d.values())),
           "items": _natif(lambda d: list(d.items()))},
    float: {"is_integer": _natif(float.is_integer)},
    set: {"add": _natif(set.add, cles=1, grandit=True), "remove": _natif(set.remove, cles=1),
          "discard": _natif(set.discard, cles=1), "pop": _natif(set.pop), "clear": _natif(set.clear),
          "copy": _natif(set.copy), "update": _ensembles(set.update, grandit=True),
          **{nom: _ensembles(getattr(set, nom)) for nom in (
              "union", "intersection", "difference", "symmetric_difference", "issubset", "issuperset",
              "isdisjoint")}},
}


def _connue(sorte, nom, valeur):
    """Vérifie qu'une action est dans la table de cette sorte de valeur. Sinon, dit pourquoi."""
    if nom in METHODES.get(sorte, ()):
        return
    if sorte in (*SIMPLES, *RANGEES, range) and hasattr(sorte, nom):
        raise Limite(f"« .{nom} » existe en Python, mais pas dans ton espace d'essai")
    raise Erreur("AttributeError", f"'{nom_de_sorte(valeur)}' object has no attribute '{nom}'")


def methode(m, soi, nom, args, mots):
    """Une action d'une valeur, comme liste.append(3) : seulement celles de la table ci-dessus."""
    _connue(type(soi), nom, soi)
    resultat = METHODES[type(soi)][nom](m, soi, args, mots)
    if type(soi) is str or nom in _CREENT or nom in _CREENT_TOUT:
        return m.neuf(resultat, nom in _CREENT_TOUT)
    return resultat


def action(m, soi, nom):
    """Une action lue sans être appelée, comme dans sorted(mots, key=mots.count) ou key=str.lower. Elle devient
    une fonction qui se souvient de sa valeur, et qui passera par la même table quand on l'appellera."""
    if isinstance(soi, Sorte) and soi.nom in SORTES:
        _connue(soi.python, nom, soi)

        def faire(m, args, mots):
            if not args or type(args[0]) is not soi.python:
                raise Erreur("TypeError", f"descriptor '{nom}' requires a '{soi.nom}' object")
            return methode(m, args[0], nom, args[1:], mots)
    else:
        _connue(type(soi), nom, soi)

        def faire(m, args, mots):
            return methode(m, soi, nom, args, mots)
    m.loger(200)
    return Interne(nom, faire)


# ---------------------------------------------------------------- les modules refaits ici : math, random, string
def _calcul(f):
    """Une fonction de math, confiée au vrai Python : elle ne reçoit que des nombres."""
    def faire(m, args, mots):
        for a in (*args, *mots.values()):
            _nombre(f.__name__, a)
        return m.neuf(f(*args, **mots))
    return Interne(f.__name__, faire)


def _factorielle(m, args, mots):
    if mots or len(args) != 1 or type(args[0]) not in _ENTIERS:
        raise Erreur("TypeError", "factorial() needs one integer")
    if args[0] > 400:
        raise Limite("factorial() : ton espace d'essai s'arrête à 400, le résultat serait trop grand")
    return m.neuf(math.factorial(args[0]))


def _hasard(nom):
    """Une fonction de random. Le hasard vient de la machine du programme, pas de l'ordinateur de Tibo."""
    def faire(m, args, mots):
        if mots:
            raise Erreur("TypeError", f"{nom}() takes no keyword arguments")
        h = m.hasard
        if nom == "random":
            return h.random(*args)
        if nom == "choice":
            suite = m.liste(*args)
            if not suite:
                raise Erreur("IndexError", "Cannot choose from an empty sequence")
            return h.choice(suite)
        if nom == "shuffle":
            if len(args) != 1 or type(args[0]) is not list:
                raise Erreur("TypeError", "shuffle() needs one list")
            return h.shuffle(args[0])
        if nom == "sample":
            if len(args) != 2 or type(args[1]) not in _ENTIERS:
                raise Erreur("TypeError", "sample() needs a sequence and a number")
            return m.neuf(h.sample(m.liste(args[0]), args[1]))
        if nom == "seed":
            return h.seed(args[0] if args and type(args[0]) in (int, float, str) else None)
        for a in args:
            _nombre(nom, a)
        return {"randint": h.randint, "randrange": h.randrange, "uniform": h.uniform}[nom](*args)
    return Interne(nom, faire)


MODULES = {
    "math": Module("math", {
        **{nom: _calcul(getattr(math, nom)) for nom in (
            "sqrt floor ceil trunc fabs pow exp log log2 log10 sin cos tan asin acos atan atan2 degrees radians "
            "hypot isclose isnan isinf copysign fmod gcd isqrt").split()},
        "factorial": Interne("factorial", _factorielle), "pi": math.pi, "e": math.e, "tau": math.tau,
        "inf": math.inf, "nan": math.nan}),
    "random": Module("random", {nom: _hasard(nom) for nom in (
        "random", "randint", "randrange", "uniform", "choice", "shuffle", "sample", "seed")}),
    "string": Module("string", {nom: getattr(string, nom) for nom in (
        "ascii_lowercase", "ascii_uppercase", "ascii_letters", "digits", "punctuation")}),
}
