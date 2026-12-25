"""Son espace d'essai : un tout petit Python, écrit par Claude, où Liberté lance les programmes qu'il écrit.

C'est Tibo qui l'a voulu (version 192). Ce n'est pas le vrai Python de l'ordinateur : c'est ce fichier qui lit le
programme de Liberté et fait lui-même chaque opération, une par une, en passant par les tables de
liberte_essai_fonctions.py et sous l'œil de son gardien (liberte_essai_gardien.py). Le vrai Python ne reçoit jamais
ce programme pour l'exécuter : il sert seulement à le lire, c'est-à-dire à en faire un arbre (ast.parse), ce qui
n'exécute rien.

Ce petit Python calcule avec des nombres, des textes, des listes, des tuples, des dictionnaires et des ensembles.
Il a if, for, while, def, lambda, return, try, assert, les listes en compréhension et les f-strings. Il n'a ni
fichiers, ni clavier, ni Internet, ni class, ni import (sauf math, random et string, refaits ici).
"""
import ast
import random

from src.backend.liberte_essai_fonctions import (INTERNES, MODULES, absent, action, comparer, de_la_famille, methode,
                                                 operer)
from src.backend.liberte_essai_gardien import (APPELS, BITS, OCTETS, PAS, SECONDES, SOURCE, TAILLE, Erreur,
                                               Fonction, Gardien, Interne, Leve, Limite, Module, SorteErreur,
                                               nom_de_sorte)

# Ce que le vrai Python peut refuser pendant une opération, et qui est alors une erreur du programme de Liberté.
_DE_PYTHON = (TypeError, ValueError, ZeroDivisionError, OverflowError, IndexError, KeyError, RuntimeError)
_PAS_ICI = {
    "ClassDef": "« class » n'est pas dans ton espace d'essai : écris des fonctions, et range tes données dans des "
                "dictionnaires",
    "With": "« with » n'est pas dans ton espace d'essai : il sert surtout aux fichiers, et il n'y en a pas ici",
    "Yield": "« yield » n'est pas dans ton espace d'essai : remplis une liste et renvoie-la avec return",
    "NamedExpr": "« := » n'est pas dans ton espace d'essai : fais l'affectation sur sa propre ligne",
    "Match": "« match » n'est pas dans ton espace d'essai : écris if, elif, else"}
EXPLICATIONS = {
    "SyntaxError": "Python ne comprend pas l'écriture de cette ligne, ou de celle d'avant : souvent une parenthèse, "
                   "des deux-points ou un guillemet oublié.",
    "IndentationError": "le début de cette ligne n'est pas aligné comme il faut : les lignes d'un même bloc "
                        "commencent au même endroit, quatre espaces plus loin que la ligne qui l'ouvre.",
    "NameError": "ce nom n'existe pas à cet endroit : souvent une faute de frappe, ou une variable qui n'a pas "
                 "encore reçu de valeur.",
    "UnboundLocalError": "dans une fonction, cette variable est lue avant d'avoir reçu une valeur.",
    "TypeError": "deux sortes de valeurs qui ne vont pas ensemble, ou une fonction appelée avec les mauvaises "
                 "valeurs.",
    "ValueError": "la bonne sorte de valeur, mais une valeur impossible ici.",
    "ZeroDivisionError": "une division par zéro.",
    "IndexError": "cette position n'existe pas : elles vont de 0 à la longueur moins 1.",
    "KeyError": "cette clé n'est pas dans le dictionnaire.",
    "AttributeError": "cette sorte de valeur n'a pas cette action.",
    "AssertionError": "une vérification « assert » est fausse.",
    "OverflowError": "un nombre à virgule trop grand."}
_ABSENT = object()
_TROP_PROFOND = ("trop d'appels, de blocs et de parenthèses emboîtés les uns dans les autres : ton espace d'essai ne "
                 "descend pas aussi profond que le vrai Python")


class _Signal(Exception):
    """Ce qui fait sortir d'un bloc sans être une erreur : return, break, continue."""


class _Retour(_Signal):
    def __init__(self, valeur):
        super().__init__()
        self.valeur = valeur


class _Casse(_Signal):
    pass


class _Suite(_Signal):
    pass


class Portee:
    """Là où vivent des variables : le programme lui-même, une fonction qui tourne, ou une liste en compréhension.
    « locales » : les noms qui sont à elle (None pour le programme, où tous le sont). « dehors » : là où elle
    est née, pour y lire les autres noms."""
    __slots__ = ("noms", "dehors", "locales", "globales", "libres")

    def __init__(self, noms, dehors=None, locales=None, globales=(), libres=()):
        self.noms, self.dehors, self.locales, self.globales, self.libres = noms, dehors, locales, globales, libres


def _noms_lies(instructions):
    """Les noms qu'un corps de fonction remplit lui-même (ses variables à elle), et ceux qu'il déclare « global »
    ou « nonlocal ». Comme le vrai Python, on le décide avant de l'exécuter."""
    lies, globales, libres, pile = set(), set(), set(), list(instructions)
    while pile:
        n = pile.pop()
        if isinstance(n, (ast.FunctionDef, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            if isinstance(n, ast.FunctionDef):
                lies.add(n.name)
            continue                    # ce qui est à l'intérieur a ses propres variables
        if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            lies.add(n.id)
        elif isinstance(n, ast.Global):
            globales.update(n.names)
        elif isinstance(n, ast.Nonlocal):
            libres.update(n.names)
        elif isinstance(n, ast.alias):
            lies.add((n.asname or n.name).split(".")[0])
        elif isinstance(n, ast.ExceptHandler) and n.name:
            lies.add(n.name)
        pile.extend(ast.iter_child_nodes(n))
    return lies, globales, libres


def _places(instructions, boucle, fonction):
    """Refuse d'avance, comme Python, un « return » hors d'une fonction et un « break » hors d'une boucle."""
    for n in instructions:
        if isinstance(n, ast.Nonlocal) and not fonction:
            raise Erreur("SyntaxError", "nonlocal declaration not allowed at module level", n.lineno)
        if isinstance(n, (ast.Break, ast.Continue)) and not boucle:
            raise Erreur("SyntaxError", f"'{'break' if isinstance(n, ast.Break) else 'continue'}' outside loop",
                         n.lineno)
        if isinstance(n, ast.Return) and not fonction:
            raise Erreur("SyntaxError", "'return' outside function", n.lineno)
        if isinstance(n, ast.FunctionDef):
            _places(n.body, False, True)
        elif isinstance(n, (ast.For, ast.While)):
            _places(n.body, True, fonction)
            _places(n.orelse, boucle, fonction)
        elif isinstance(n, ast.If):
            _places(n.body + n.orelse, boucle, fonction)
        elif isinstance(n, ast.Try):
            _places(n.body + n.orelse + n.finalbody + [i for h in n.handlers for i in h.body], boucle, fonction)


def _regles(n, ligne):
    """Ce que Python refuse lui aussi avant d'exécuter (un paramètre écrit deux fois, « except: » ailleurs qu'en
    dernier), et les écritures de fonctions que l'espace d'essai ne connaît pas."""
    if isinstance(n, (ast.FunctionDef, ast.Lambda)):
        a = n.args
        if a.kwarg or a.kwonlyargs or a.posonlyargs or getattr(n, "decorator_list", None) \
                or getattr(n, "type_params", None):
            raise Limite("ton espace d'essai ne connaît que les paramètres simples : def f(a, b=2, *autres)", ligne)
        noms = [x.arg for x in a.args] + ([a.vararg.arg] if a.vararg else [])
        for nom in noms:
            if noms.count(nom) > 1:
                raise Erreur("SyntaxError", f"duplicate argument '{nom}' in function definition", ligne)
    elif isinstance(n, ast.Call):
        mots = [mot.arg for mot in n.keywords]
        for nom in mots:
            if mots.count(nom) > 1:
                raise Erreur("SyntaxError", f"keyword argument repeated: {nom}", ligne)
    elif isinstance(n, ast.Try):
        if any(h.type is None for h in n.handlers[:-1]):
            raise Erreur("SyntaxError", "default 'except:' must be last", ligne)
    if (isinstance(n, ast.keyword) and n.arg is None) or (isinstance(n, ast.comprehension) and n.is_async):
        raise Limite("cette écriture (** dans un appel, ou async) n'est pas dans ton espace d'essai", ligne)


class Machine(Gardien):
    """Un programme de Liberté en train de tourner : ses variables, ce qu'il a affiché, et ce qui l'a arrêté."""

    def __init__(self, arret=lambda: False, pas=PAS, secondes=SECONDES, graine=None, octets=OCTETS):
        super().__init__(arret, pas, secondes, octets)
        self.monde = {"__name__": "__main__"}   # ses variables et ses fonctions, au niveau du programme
        self.dehors = Portee(self.monde)
        self.hasard = random.Random(graine)     # le hasard de son module random
        self.rattrapees, self.lignes, self.probleme = [], [], None

    # ------------------------------------------------ lire un programme, et dire ce qui l'a arrêté
    def lancer(self, source):
        """Lit un programme et l'exécute. Rend "" si tout s'est bien passé, sinon ce qui l'a arrêté, dit pour
        Liberté : la ligne, puis l'erreur comme Python la dirait."""
        self.lignes = str(source).splitlines()
        try:
            arbre = self.lire_programme(str(source), "exec")
            self.repartir()
            self.bloc(arbre.body, self.dehors)
        except (Erreur, Limite) as probleme:
            return self.dire(probleme)
        except RecursionError:
            return self.dire(Limite(_TROP_PROFOND))
        return ""

    def calculer(self, expression):
        """La valeur d'une expression dans le monde d'un programme qui a déjà tourné : pour vérifier un exercice.
        Rend (la valeur, "") ou (None, ce qui l'a arrêtée)."""
        self.lignes = []
        try:
            arbre = self.lire_programme(str(expression), "eval")
            self.repartir()
            return self.valeur(arbre.body, self.dehors), ""
        except (Erreur, Limite) as probleme:
            return None, self.dire(probleme)
        except RecursionError:
            return None, self.dire(Limite(_TROP_PROFOND))

    def lire_programme(self, source, mode):
        """Fait d'un texte un arbre, sans rien exécuter, et refuse d'avance ce que l'espace d'essai ne connaît pas."""
        if len(source) > SOURCE:
            raise Limite(f"ton programme est trop long pour ton espace d'essai (plus de {SOURCE} lettres)")
        try:
            arbre = ast.parse(source, mode=mode)
        except SyntaxError as e:
            raise Erreur(type(e).__name__, e.msg, e.lineno or 0) from None
        except (ValueError, RecursionError, MemoryError):
            raise Limite("ton programme n'a pas pu être lu : il est trop emmêlé") from None
        self.verifier(arbre)
        return arbre

    def verifier(self, arbre):
        """Avant de rien exécuter : chaque morceau du programme doit être de ceux que l'espace d'essai connaît, et
        aucun nom ne doit toucher à l'intérieur de Python (ceux qui commencent par deux tirets bas)."""
        for n in ast.walk(arbre):
            ligne, sorte = getattr(n, "lineno", 0), type(n).__name__
            if type(n) not in _PERMIS:
                raise Limite(_PAS_ICI.get(sorte, f"cette écriture ({sorte}) n'est pas dans ton espace d'essai"), ligne)
            noms = [getattr(n, champ, None) for champ in ("attr", "arg", "name", "asname")]
            noms += n.names if isinstance(n, (ast.Global, ast.Nonlocal)) else []
            noms += [n.id] if isinstance(n, ast.Name) and n.id != "__name__" else []
            for nom in noms:
                if isinstance(nom, str) and nom.startswith("__"):
                    raise Limite(f"« {nom} » touche à l'intérieur de Python : ton espace d'essai ne connaît aucun "
                                 "nom qui commence par deux tirets bas", ligne)
            _regles(n, ligne)
        _places(getattr(arbre, "body", None) if isinstance(arbre, ast.Module) else [], False, False)

    def dire(self, probleme):
        """Ce qui a arrêté le programme, dit pour Liberté. Une erreur garde le nom que Python lui donne, pour
        qu'il apprenne à les reconnaître ; une explication en français la suit."""
        self.probleme, n = probleme, probleme.ligne
        ou = f"Ligne {n} : {self.lignes[n - 1].strip()}\n" if 0 < n <= len(self.lignes) else ""
        if probleme.dans and ou:
            ou = ou.replace(" : ", f", dans {probleme.dans} : ", 1)
        if isinstance(probleme, Limite):
            return f"{ou}Arrêté par ton espace d'essai : {probleme.message}."
        aide = EXPLICATIONS.get(probleme.sorte, "")
        return f"{ou}{probleme.sorte}: {probleme.message}" + (f"\n({aide[0].upper()}{aide[1:]})" if aide else "")

    # ------------------------------------------------ les instructions
    def bloc(self, instructions, p):
        """Exécute des instructions l'une après l'autre. Ce que le vrai Python refuse pendant qu'une instruction
        se fait devient une erreur du programme de Liberté, avec sa ligne."""
        for n in instructions:
            try:
                self.compter()
                _FAIRE[type(n)](self, n, p)
            except (Erreur, Limite) as probleme:
                probleme.ligne = probleme.ligne or n.lineno
                raise
            except _Signal:
                raise
            except (RecursionError, MemoryError):
                raise Limite(_TROP_PROFOND, n.lineno) from None
            except _DE_PYTHON as e:
                raise Erreur(type(e).__name__, e, n.lineno) from None
            except Exception as e:
                raise Limite(f"une panne de ton espace d'essai, pas de ton programme ({type(e).__name__} : {e}). "
                             "Dis-le à Tibo et à Claude", n.lineno) from None

    def f_Expr(self, n, p):
        self.valeur(n.value, p)

    def f_Assign(self, n, p):
        v = self.valeur(n.value, p)
        for cible in n.targets:
            self.poser(cible, v, p)

    def f_AnnAssign(self, n, p):
        if n.value is not None:
            self.poser(n.target, self.valeur(n.value, p), p)

    def f_AugAssign(self, n, p):
        """« x += 1 » : lit l'ancienne valeur, fait l'opération, range la nouvelle. Une liste s'allonge sur place."""
        cible, v = n.target, self.valeur(n.value, p)
        if isinstance(cible, ast.Name):
            ancien = self.lire(cible.id, p)
        elif isinstance(cible, ast.Subscript):
            objet, i = self.valeur(cible.value, p), self.indice(cible.slice, p)
            ancien = self.element(objet, i)
        else:
            raise Limite("on ne peut pas ranger une valeur à cet endroit dans ton espace d'essai")
        if type(ancien) is list and isinstance(n.op, ast.Add):
            ajout = self.liste(v)
            ancien.extend(ajout)
            self.grandir(ancien, len(ajout))
            return
        nouveau = operer(self, type(n.op), ancien, v)
        if isinstance(cible, ast.Name):
            self.ecrire(cible.id, nouveau, p)
        else:
            self.ranger(objet, i, nouveau)

    def f_If(self, n, p):
        self.bloc(n.body if self.valeur(n.test, p) else n.orelse, p)

    def f_While(self, n, p):
        while self.valeur(n.test, p):
            try:
                self.bloc(n.body, p)
            except _Casse:
                break
            except _Suite:
                continue
        else:
            self.bloc(n.orelse, p)

    def f_For(self, n, p):
        for x in self.parcourir(self.valeur(n.iter, p)):
            self.compter()
            self.poser(n.target, x, p)
            try:
                self.bloc(n.body, p)
            except _Casse:
                break
            except _Suite:
                continue
        else:
            self.bloc(n.orelse, p)

    def f_Break(self, n, p):
        raise _Casse()

    def f_Continue(self, n, p):
        raise _Suite()

    def f_Pass(self, n, p):
        pass

    f_Global = f_Nonlocal = f_Pass      # déjà pris en compte quand la fonction a été fabriquée

    def f_FunctionDef(self, n, p):
        self.ecrire(n.name, self.fabriquer(n.name, n.args, n.body, p), p)

    def f_Return(self, n, p):
        raise _Retour(None if n.value is None else self.valeur(n.value, p))

    def f_Assert(self, n, p):
        if not self.valeur(n.test, p):
            raise Erreur("AssertionError", "" if n.msg is None else self.texte(self.valeur(n.msg, p)))

    def f_Raise(self, n, p):
        """« raise ValueError("…") » : le programme déclenche lui-même une erreur."""
        if n.exc is None:
            raise self.rattrapees[-1] if self.rattrapees else Erreur("RuntimeError", "No active exception to reraise")
        v = self.valeur(n.exc, p)
        if isinstance(v, SorteErreur):
            raise Erreur(v.nom, "")
        if type(v) is not Leve:
            raise Erreur("TypeError", "exceptions must derive from BaseException")
        raise Erreur(v.sorte, v.message)

    def f_Try(self, n, p):
        """try, except, else, finally. Seules les erreurs du programme se rattrapent : jamais un arrêt décidé par
        l'espace d'essai, sinon un « try » dans une boucle permettrait de tourner sans fin."""
        arrete = False
        try:
            try:
                self.bloc(n.body, p)
            except Erreur as erreur:
                for h in n.handlers:
                    if self.attrape(h.type, erreur, p):
                        break
                else:
                    raise
                erreur.ligne, erreur.dans = 0, ""       # si elle repart, ce sera de la ligne du « raise »
                self.rattrapees.append(erreur)
                try:
                    if h.name:
                        self.ecrire(h.name, Leve(erreur.sorte, erreur.message), p)
                    self.bloc(h.body, p)
                finally:
                    self.rattrapees.pop()
            else:
                self.bloc(n.orelse, p)
        except Limite:
            arrete = True
            raise
        finally:
            if not arrete:
                self.bloc(n.finalbody, p)

    def attrape(self, attendues, erreur, p):
        """Vrai si un « except » rattrape cette erreur : sans nom il les prend toutes, sinon seulement sa famille."""
        if attendues is None:
            return True
        sortes = self.valeur(attendues, p)
        for s in (sortes if type(sortes) is tuple else (sortes,)):
            if not isinstance(s, SorteErreur):
                raise Erreur("TypeError", "catching classes that do not inherit from BaseException is not allowed")
            if de_la_famille(erreur.sorte, s.nom):
                return True
        return False

    def f_Delete(self, n, p):
        for cible in n.targets:
            if isinstance(cible, ast.Name):
                self.oublier(cible.id, p)
            elif isinstance(cible, ast.Subscript):
                objet, i = self.valeur(cible.value, p), self.indice(cible.slice, p)
                if type(objet) not in (list, dict):
                    raise Erreur("TypeError", f"'{nom_de_sorte(objet)}' object doesn't support item deletion")
                del objet[self.cle(i) if type(objet) is dict else i]
            else:
                raise Limite("« del » ne s'applique ici qu'à un nom ou à une case")

    def f_Import(self, n, p):
        """import math, random ou string : les seuls modules, refaits ici. (typing est accepté et ne fait rien.)"""
        for alias in n.names:
            if alias.name not in MODULES and alias.name != "typing":
                raise Limite(f"le module « {alias.name} » n'existe pas dans ton espace d'essai, qui ne fait que "
                             "calculer. Il a seulement math, random et string")
            self.ecrire(alias.asname or alias.name, MODULES.get(alias.name) or Module("typing", {}), p)

    def f_ImportFrom(self, n, p):
        if n.module != "typing" and n.module not in MODULES:
            raise Limite(f"le module « {n.module} » n'existe pas dans ton espace d'essai, qui ne fait que "
                         "calculer. Il a seulement math, random et string")
        contenu = MODULES[n.module].contenu if n.module in MODULES else {}
        for alias in n.names:
            if alias.name == "*":
                for nom, v in contenu.items():
                    self.ecrire(nom, v, p)
            elif n.module == "typing":
                self.ecrire(alias.asname or alias.name, Module("typing." + alias.name, {}), p)
            elif alias.name not in contenu:
                raise Erreur("ImportError", f"cannot import name '{alias.name}' from '{n.module}'")
            else:
                self.ecrire(alias.asname or alias.name, contenu[alias.name], p)

    # ------------------------------------------------ les noms : lire, écrire, oublier
    def lire(self, nom, p):
        """La valeur d'un nom : d'abord dans la fonction qui tourne, puis là où elle est née, puis dans le
        programme, puis parmi les fonctions de l'espace d'essai."""
        q = p
        while q is not None and q.locales is not None:
            if nom in q.locales:
                if nom in q.noms:
                    return q.noms[nom]
                if q is p:
                    raise Erreur("UnboundLocalError", f"cannot access local variable '{nom}' where it is not "
                                                      "associated with a value")
                raise Erreur("NameError", f"cannot access free variable '{nom}' where it is not associated with a "
                                          "value in enclosing scope")
            if nom in q.globales:
                break
            q = q.dehors
        if nom in self.monde:
            return self.monde[nom]
        if nom in INTERNES:
            return INTERNES[nom]
        raise absent(nom)

    def maison(self, nom, p):
        """Le dictionnaire où un nom doit être écrit : celui de la fonction, du programme, ou d'une fonction autour."""
        if p.locales is None or nom in p.globales:
            return self.monde
        if nom in p.libres:
            q = p.dehors
            while q is not None and q.locales is not None:
                if nom in q.locales:
                    return q.noms
                q = q.dehors
            raise Erreur("SyntaxError", f"no binding for nonlocal '{nom}' found")
        return p.noms

    def ecrire(self, nom, v, p):
        self.maison(nom, p)[nom] = v

    def oublier(self, nom, p):
        noms = self.maison(nom, p)
        if nom not in noms:
            raise Erreur("NameError", f"name '{nom}' is not defined")
        del noms[nom]

    def poser(self, cible, v, p):
        """Range une valeur là où une affectation le demande : un nom, une case d'une liste ou d'un dictionnaire, ou
        plusieurs noms d'un coup (a, b = 1, 2)."""
        if isinstance(cible, ast.Name):
            self.ecrire(cible.id, v, p)
        elif isinstance(cible, ast.Subscript):
            self.ranger(self.valeur(cible.value, p), self.indice(cible.slice, p), v)
        elif not isinstance(cible, (ast.Tuple, ast.List)):
            raise Limite("on ne peut pas ranger une valeur à cet endroit dans ton espace d'essai")
        else:
            valeurs, cibles = self.liste(v), cible.elts
            etoile = next((i for i, c in enumerate(cibles) if isinstance(c, ast.Starred)), None)
            if etoile is None and len(valeurs) != len(cibles):
                raise Erreur("ValueError", f"too many values to unpack (expected {len(cibles)})"
                             if len(valeurs) > len(cibles) else
                             f"not enough values to unpack (expected {len(cibles)}, got {len(valeurs)})")
            if etoile is None:
                for c, x in zip(cibles, valeurs):
                    self.poser(c, x, p)
                return
            apres = len(cibles) - etoile - 1
            if len(valeurs) < len(cibles) - 1:
                raise Erreur("ValueError", f"not enough values to unpack (expected at least {len(cibles) - 1}, got "
                                           f"{len(valeurs)})")
            fin = len(valeurs) - apres
            for c, x in zip(cibles[:etoile] + cibles[etoile + 1:], valeurs[:etoile] + valeurs[fin:]):
                self.poser(c, x, p)
            self.poser(cibles[etoile].value, valeurs[etoile:fin], p)

    def ranger(self, objet, i, v):
        """objet[i] = v, pour une liste ou un dictionnaire."""
        if type(objet) is dict:
            objet[self.cle(i)] = v
            self.grandir(objet)
        elif type(objet) is list:
            if type(i) is slice:
                v = self.liste(v)
            objet[i] = v
            self.grandir(objet, len(v) if type(i) is slice else 0)
        else:
            raise Erreur("TypeError", f"'{nom_de_sorte(objet)}' object does not support item assignment")

    def indice(self, n, p):
        """Ce qu'il y a entre les crochets : une position, une clé, ou une tranche (début:fin:pas)."""
        if isinstance(n, ast.Slice):
            return slice(*(None if x is None else self.valeur(x, p) for x in (n.lower, n.upper, n.step)))
        return self.valeur(n, p)

    def element(self, objet, i):
        if type(objet) is dict:
            return objet[self.cle(i)]
        if type(objet) in (list, tuple, str, range):
            return objet[i]
        raise Erreur("TypeError", f"'{nom_de_sorte(objet)}' object is not subscriptable")

    def parcourir(self, v):
        """Ce qu'une boucle « for » peut parcourir. Un range n'est jamais fabriqué d'avance : chaque tour compte."""
        if type(v) not in (list, tuple, str, set, dict, range):
            raise Erreur("TypeError", f"'{nom_de_sorte(v)}' object is not iterable")
        return v

    # ------------------------------------------------ les fonctions qu'il écrit, et les appels
    def fabriquer(self, nom, args, corps, p):
        """Une fonction toute neuve : ses paramètres, leurs valeurs par défaut (calculées maintenant, une seule
        fois, comme en Python), et la liste des variables qui seront à elle."""
        f = Fonction()
        f.nom, f.noms, f.corps, f.dehors = nom, [a.arg for a in args.args], corps, p
        f.etoile = args.vararg.arg if args.vararg else None
        sans_defaut = len(args.args) - len(args.defaults)
        f.defauts = {a.arg: self.valeur(d, p) for a, d in zip(args.args[sans_defaut:], args.defaults)}
        lies, f.globales, f.libres = _noms_lies(corps if isinstance(corps, list) else [])
        f.locales = (lies | set(f.noms) | ({f.etoile} - {None})) - f.globales - f.libres
        for nom in f.libres:                    # « nonlocal x » : x doit exister dans une fonction autour
            q = p
            while q is not None and q.locales is not None and nom not in q.locales:
                q = q.dehors
            if q is None or q.locales is None:
                raise Erreur("SyntaxError", f"no binding for nonlocal '{nom}' found")
        self.loger(400)
        return f

    def appeler(self, f, args, mots):
        """Appelle une fonction : une de l'espace d'essai (print, len…), ou une que Liberté a écrite."""
        if isinstance(f, Interne):
            return f.faire(self, args, mots)
        if not isinstance(f, Fonction):
            raise Erreur("TypeError", f"'{nom_de_sorte(f)}' object is not callable")
        if self.appels >= APPELS:
            raise Limite(f"plus de {APPELS} appels de fonctions emboîtés : peut-être une fonction qui s'appelle "
                         "elle-même sans jamais s'arrêter (le vrai Python en permet environ 1000, et dit alors "
                         "RecursionError)")
        p = Portee(self.lier(f, args, mots), f.dehors, f.locales, f.globales, f.libres)
        self.appels += 1
        try:
            if not isinstance(f.corps, list):       # une lambda : sa valeur est celle de son expression
                return self.valeur(f.corps, p)
            self.bloc(f.corps, p)
        except _Retour as retour:
            return retour.valeur
        except (Erreur, Limite) as probleme:
            probleme.dans = probleme.dans or f.nom
            raise
        finally:
            self.appels -= 1
        return None

    def lier(self, f, args, mots):
        """Donne sa valeur à chaque paramètre d'une fonction : par sa position, par son nom, ou par défaut."""
        noms, n = dict(zip(f.noms, args)), len(f.noms)
        if len(args) > n and f.etoile is None:
            raise Erreur("TypeError", f"{f.nom}() takes {n} positional argument{'s' * (n != 1)} but {len(args)} "
                                      f"{'was' if len(args) == 1 else 'were'} given")
        if f.etoile is not None:
            noms[f.etoile] = self.neuf(tuple(args[n:]))
        for nom, v in mots.items():
            if nom not in f.noms:
                raise Erreur("TypeError", f"{f.nom}() got an unexpected keyword argument '{nom}'")
            if nom in noms:
                raise Erreur("TypeError", f"{f.nom}() got multiple values for argument '{nom}'")
            noms[nom] = v
        manquent = [nom for nom in f.noms if nom not in noms and nom not in f.defauts]
        if manquent:
            raise Erreur("TypeError", f"{f.nom}() missing {len(manquent)} required positional argument"
                                      f"{'s' * (len(manquent) > 1)}: " + " and ".join(f"'{x}'" for x in manquent))
        for nom, v in f.defauts.items():
            noms.setdefault(nom, v)
        return noms

    # ------------------------------------------------ les expressions
    def valeur(self, n, p):
        """La valeur d'une expression. Ce que le vrai Python refuse pendant l'opération devient une erreur du
        programme de Liberté, avec sa ligne."""
        self.compter()
        if type(n) not in _VALEUR:
            raise Limite("cette écriture n'est pas à sa place dans ton espace d'essai", n.lineno)
        try:
            return _VALEUR[type(n)](self, n, p)
        except (Erreur, Limite) as probleme:
            probleme.ligne = probleme.ligne or n.lineno
            raise
        except _Signal:
            raise
        except (RecursionError, MemoryError):
            raise Limite(_TROP_PROFOND, n.lineno) from None
        except _DE_PYTHON as e:
            raise Erreur(type(e).__name__, e, n.lineno) from None
        except Exception as e:
            raise Limite(f"une panne de ton espace d'essai, pas de ton programme ({type(e).__name__} : {e}). "
                         "Dis-le à Tibo et à Claude", n.lineno) from None

    def elements(self, noeuds, p):
        """Les valeurs d'une suite d'expressions ; « *liste » y verse tous ses éléments."""
        valeurs = []
        for n in noeuds:
            if isinstance(n, ast.Starred):
                valeurs.extend(self.liste(self.valeur(n.value, p)))
                self.grandir(valeurs)
            else:
                valeurs.append(self.valeur(n, p))
        return valeurs

    def v_Constant(self, n, p):
        v = n.value
        if type(v) not in (int, float, bool, str, type(None)) or (type(v) is int and v.bit_length() > BITS):
            raise Limite("cette valeur n'existe pas dans ton espace d'essai (trop grande, ou d'une sorte inconnue)")
        return v

    def v_Name(self, n, p):
        return self.lire(n.id, p)

    def v_BinOp(self, n, p):
        return operer(self, type(n.op), self.valeur(n.left, p), self.valeur(n.right, p))

    def v_UnaryOp(self, n, p):
        v = self.valeur(n.operand, p)
        if isinstance(n.op, ast.Not):
            return not v
        if type(v) not in (int, float, bool):
            raise Erreur("TypeError", f"bad operand type for unary operator: '{nom_de_sorte(v)}'")
        return -v if isinstance(n.op, ast.USub) else +v if isinstance(n.op, ast.UAdd) else ~v

    def v_BoolOp(self, n, p):
        """and, or : comme en Python, s'arrête dès que le résultat est connu et rend la dernière valeur regardée."""
        et = isinstance(n.op, ast.And)
        for noeud in n.values:
            v = self.valeur(noeud, p)
            if bool(v) is not et:
                break
        return v

    def v_Compare(self, n, p):
        gauche = self.valeur(n.left, p)
        for op, noeud in zip(n.ops, n.comparators):
            droite = self.valeur(noeud, p)
            if not comparer(self, type(op), gauche, droite):
                return False
            gauche = droite
        return True

    def v_IfExp(self, n, p):
        return self.valeur(n.body if self.valeur(n.test, p) else n.orelse, p)

    def v_Call(self, n, p):
        """Un appel : f(…) pour une fonction, valeur.action(…) pour une action d'un texte, d'une liste…"""
        cible, soi = n.func, _ABSENT
        if isinstance(cible, ast.Attribute):
            soi = self.valeur(cible.value, p)
            if isinstance(soi, Module):
                f, soi = self.du_module(soi, cible.attr), _ABSENT
        else:
            f = self.valeur(cible, p)
        args = self.elements(n.args, p)
        mots = {mot.arg: self.valeur(mot.value, p) for mot in n.keywords}
        if soi is not _ABSENT:
            return methode(self, soi, cible.attr, args, mots)
        return self.appeler(f, args, mots)

    def v_Attribute(self, n, p):
        v = self.valeur(n.value, p)
        if isinstance(v, Module):
            return self.du_module(v, n.attr)
        return action(self, v, n.attr)

    def du_module(self, module, nom):
        if nom not in module.contenu:
            raise Limite(f"« {module.nom}.{nom} » n'est pas dans ton espace d'essai")
        return module.contenu[nom]

    def v_Subscript(self, n, p):
        objet = self.valeur(n.value, p)
        i = self.indice(n.slice, p)
        return self.neuf(self.element(objet, i)) if type(i) is slice else self.element(objet, i)

    def v_List(self, n, p):
        return self.neuf(self.elements(n.elts, p))

    def v_Tuple(self, n, p):
        return self.neuf(tuple(self.elements(n.elts, p)))

    def v_Set(self, n, p):
        return self.neuf({self.cle(v) for v in self.elements(n.elts, p)})

    def v_Dict(self, n, p):
        d = {}
        for noeud_cle, noeud in zip(n.keys, n.values):
            if noeud_cle is None:                   # {**autre, "a": 1}
                autre = self.valeur(noeud, p)
                if type(autre) is not dict:
                    raise Erreur("TypeError", f"'{nom_de_sorte(autre)}' object is not a mapping")
                d.update(autre)
            else:
                cle = self.cle(self.valeur(noeud_cle, p))
                d[cle] = self.valeur(noeud, p)
        return self.neuf(d)

    def comprendre(self, n, p, ajouter):
        """Parcourt les « for » et les « if » d'une liste en compréhension, et appelle « ajouter » pour chaque
        élément. Ses variables ne sont qu'à elle, comme en Python."""
        q = Portee({}, p, {x.id for g in n.generators for x in ast.walk(g.target) if isinstance(x, ast.Name)})

        def tour(i):
            if i == len(n.generators):
                return ajouter(q)
            g = n.generators[i]
            for x in self.parcourir(self.valeur(g.iter, q if i else p)):
                self.compter()
                self.poser(g.target, x, q)
                if all(self.valeur(condition, q) for condition in g.ifs):
                    tour(i + 1)
        tour(0)

    def v_ListComp(self, n, p):
        resultat = []

        def ajouter(q):
            resultat.append(self.valeur(n.elt, q))
            self.grandir(resultat)
        self.comprendre(n, p, ajouter)
        return self.neuf(resultat)

    v_GeneratorExp = v_ListComp         # ici, (x for x in …) est tout de suite une liste

    def v_SetComp(self, n, p):
        resultat = set()

        def ajouter(q):
            resultat.add(self.cle(self.valeur(n.elt, q)))
            self.grandir(resultat)
        self.comprendre(n, p, ajouter)
        return self.neuf(resultat)

    def v_DictComp(self, n, p):
        resultat = {}

        def ajouter(q):
            cle = self.cle(self.valeur(n.key, q))
            resultat[cle] = self.valeur(n.value, q)
            self.grandir(resultat)
        self.comprendre(n, p, ajouter)
        return self.neuf(resultat)

    def v_JoinedStr(self, n, p):
        """Une f-string : chaque {…} est calculé, mis en forme, et recollé au texte autour."""
        morceaux, longueur = [], 0
        for v in n.values:
            if isinstance(v, ast.Constant):
                morceau = str(v.value)
            else:
                x = self.valeur(v.value, p)
                if v.conversion != -1:
                    x = self.montre(x) if v.conversion == 114 else self.texte(x)
                morceau = self.formater(x, "" if v.format_spec is None else self.valeur(v.format_spec, p))
            longueur += len(morceau)
            if longueur > TAILLE:
                raise Limite(f"cela ferait un texte trop long pour ton espace d'essai (plus de {TAILLE} lettres)")
            morceaux.append(morceau)
        return self.neuf("".join(morceaux))

    def v_Lambda(self, n, p):
        return self.fabriquer("<lambda>", n.args, n.body, p)


_FAIRE = {getattr(ast, nom[2:]): f for nom, f in Machine.__dict__.items() if nom.startswith("f_")}
_VALEUR = {getattr(ast, nom[2:]): f for nom, f in Machine.__dict__.items() if nom.startswith("v_")}
# Tout ce qu'un programme peut contenir. Le reste est refusé avant d'avoir rien exécuté.
_PERMIS = {*_FAIRE, *_VALEUR, ast.Module, ast.Expression, ast.arguments, ast.arg, ast.keyword, ast.alias,
           ast.comprehension, ast.ExceptHandler, ast.Slice, ast.Starred, ast.FormattedValue, ast.Load, ast.Store,
           ast.Del, *ast.operator.__subclasses__(), *ast.unaryop.__subclasses__(), *ast.boolop.__subclasses__(),
           *ast.cmpop.__subclasses__()}


def essayer(source, arret=lambda: False, pas=PAS, secondes=SECONDES, graine=None, octets=OCTETS):
    """Lance un programme de Liberté dans son espace d'essai.
    Rend (la machine, avec ses variables et ce qu'elle a affiché ; ce qui l'a arrêté, ou "")."""
    machine = Machine(arret, pas, secondes, graine, octets)
    return machine, machine.lancer(source)
