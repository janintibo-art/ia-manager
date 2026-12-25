"""Le gardien de son espace d'essai : ce qui compte tout ce que fait un programme de Liberté, et l'arrête à temps.

Un programme écrit par Liberté ne tourne que dans son espace d'essai (liberte_essai.py). Ici sont ses limites : le
nombre d'opérations, le temps, la taille de ce qu'il fabrique, la profondeur de ses appels, la longueur de ce
qu'il affiche. Passé une limite, le programme est arrêté et Liberté en est averti, avec la ligne. C'est ce qui
fait qu'une boucle sans fin ou un nombre immense ne gèle jamais l'ordinateur de Tibo.
"""
import re
import sys
import time

PAS = 2_000_000         # opérations au plus dans un programme : environ une seconde
SECONDES = 10.0         # et jamais plus longtemps que cela
TAILLE = 20_000         # éléments d'une liste, lettres d'un texte
OCTETS = 100_000_000    # la place de tout ce qu'un programme fabrique, mis bout à bout : 100 Mo
BITS = 4_000            # un nombre entier : environ 1200 chiffres
APPELS = 50             # fonctions qui s'appellent les unes dans les autres (le vrai Python en permet environ 1000)
SORTIE = 3_000          # lettres affichées par print
SOURCE = 4_000          # lettres d'un programme
POIDS = 100_000         # éléments d'une structure qu'on compare, qu'on trie ou qu'on affiche d'un seul coup
CREUX = 100             # listes rangées les unes dans les autres
SIMPLES = (int, float, bool, str, type(None))
RANGEES = (list, tuple, set, dict)


class Erreur(Exception):
    """Une erreur du programme de Liberté, dite comme Python la dirait : sa sorte, son message, sa ligne."""

    def __init__(self, sorte, message="", ligne=0):
        super().__init__(message)
        self.sorte, self.message, self.ligne, self.dans = sorte, str(message)[:300], ligne, ""


class Limite(Exception):
    """L'espace d'essai arrête le programme : trop long, trop gros, ou une chose qu'il ne permet pas.
    Le « try » d'un programme ne peut pas la rattraper."""

    def __init__(self, message, ligne=0):
        super().__init__(message)
        self.message, self.ligne, self.dans = str(message)[:400], ligne, ""


class Fonction:
    """Une fonction que Liberté a écrite, avec « def » ou « lambda » : ses paramètres, son corps, et où elle est née."""
    __slots__ = ("nom", "noms", "defauts", "etoile", "corps", "dehors", "locales", "globales", "libres")


class Interne:
    """Une fonction que l'espace d'essai fournit (print, len, sqrt…) : son nom, et ce qui la réalise ici."""
    __slots__ = ("nom", "faire")

    def __init__(self, nom, faire):
        self.nom, self.faire = nom, faire


class Sorte(Interne):
    """Une sorte de valeur (int, str, list…) : on l'appelle pour convertir, et isinstance s'en sert."""
    __slots__ = ("python",)

    def __init__(self, nom, faire, python):
        super().__init__(nom, faire)
        self.python = python


class SorteErreur(Interne):
    """Une sorte d'erreur (ValueError, KeyError…) : on l'appelle pour en créer une, « except » la reconnaît."""
    __slots__ = ()


class Leve:
    """Une erreur que le programme a créée ou rattrapée : sa sorte et son message."""
    __slots__ = ("sorte", "message")

    def __init__(self, sorte, message=""):
        self.sorte, self.message = sorte, message


class Module:
    """Un des rares modules refaits ici (math, random, string) : son nom, et ce qu'il contient."""
    __slots__ = ("nom", "contenu")

    def __init__(self, nom, contenu):
        self.nom, self.contenu = nom, contenu


# Tout ce qui peut exister dans un programme. Rien d'autre n'y entre : ni fichier, ni objet du vrai Python.
PERMISES = SIMPLES + RANGEES + (range, Fonction, Interne, Sorte, SorteErreur, Leve, Module)
_FORMAT = re.compile(r"(?:(.)?([<>=^]))?([+\- ])?(#)?(0)?(\d{0,3})([,_])?(?:\.(\d{1,2}))?([bcdeEfFgGnosxX%])?")
_CROCHETS = {list: "[]", tuple: "()", set: "{}", dict: "{}"}
_TROP = {str: "ce texte {} trop long", tuple: "ce tuple {} trop long", set: "cet ensemble {} trop grand",
         dict: "ce dictionnaire {} trop grand"}


def trop(sorte, verbe="est"):
    """La phrase qui refuse un texte, une liste, un tuple, un ensemble ou un dictionnaire de plus de 20 000."""
    return (f"{_TROP.get(sorte, 'cette liste {} trop longue').format(verbe)} pour ton espace d'essai "
            f"(plus de {TAILLE} {'lettres' if sorte is str else 'éléments'})")


def nom_de_sorte(v):
    """Le nom que Python donne à la sorte d'une valeur : « int », « list », « function »…"""
    if isinstance(v, (Fonction, Interne)):
        return "type" if isinstance(v, (Sorte, SorteErreur)) else "function"
    return {Leve: "Exception", Module: "module", type(None): "NoneType"}.get(type(v), type(v).__name__)


class Gardien:
    """Les compteurs d'un programme en train de tourner, et tout ce qui les fait avancer."""

    def __init__(self, arret=lambda: False, pas=PAS, secondes=SECONDES, octets=OCTETS):
        self.arret, self.pas_max, self.secondes, self.octets_max = arret, pas, secondes, octets
        self.sortie, self.affiche = [], 0       # ce que print a écrit, et combien de lettres
        # La place de ce qu'il a fabriqué et le temps qui passe ne repartent jamais de zéro.
        self.octets, self.fin = 0, time.monotonic() + secondes
        self.repartir()

    def repartir(self):
        """Remet à zéro le compte des opérations : avant un programme, puis avant chaque vérification d'un
        exercice. Le temps et la place, eux, se comptent du début à la fin."""
        self.pas, self.appels, self.controle = 0, 0, 64

    def compter(self, n=1):
        """Une opération de plus. Arrête le programme s'il en fait trop, s'il dure trop, ou si Tibo l'arrête."""
        self.pas += n
        if self.pas > self.pas_max:
            raise Limite(f"ton programme fait trop d'opérations (plus de {self.pas_max:,}) : peut-être une "
                         "boucle qui ne s'arrête jamais".replace(",", " "))
        if self.pas >= self.controle:
            self.controle = self.pas + 64
            if self.arret():
                raise Limite("arrêté à la demande de Tibo")
            if time.monotonic() > self.fin:
                raise Limite(f"ton programme dure trop longtemps (plus de {self.secondes:g} secondes)")

    def loger(self, octets):
        """Compte la place de ce que le programme vient de fabriquer. Tout s'additionne depuis son début, même ce
        qu'il a déjà jeté : il ne peut donc jamais remplir la mémoire de l'ordinateur."""
        self.octets += octets
        if self.octets > self.octets_max:
            raise Limite("ton programme fabrique trop de textes et de listes pour ton espace d'essai : peut-être "
                         "une liste ou un texte reconstruit en entier à chaque tour de boucle")

    def neuf(self, v, tout=False):
        """Vérifie ce qu'une opération vient de fabriquer : rien de trop grand, rien d'étranger à l'espace d'essai.
        Et compte sa place. « tout » : ses éléments viennent d'être fabriqués eux aussi, et comptent avec elle."""
        t = type(v)
        if t is int:
            if v.bit_length() > BITS:
                raise Limite("ce nombre entier est trop grand pour ton espace d'essai (plus de 1200 chiffres)")
            if v.bit_length() > 60:
                self.loger(sys.getsizeof(v))
        elif t is str or t in RANGEES:
            if len(v) > TAILLE:
                raise Limite(trop(t))
            self.loger(sys.getsizeof(v) + (sum(map(sys.getsizeof, v)) if tout else 0))
        elif t not in PERMISES:
            raise Limite(f"une valeur de la sorte « {t.__name__} » n'existe pas dans ton espace d'essai")
        return v

    def grandir(self, rangee, n=1):
        """Une liste, un ensemble ou un dictionnaire vient de grandir : refuse s'il devient trop long."""
        if len(rangee) > TAILLE:
            raise Limite(trop(type(rangee), "devient"))
        self.loger(n * (8 if type(rangee) is list else 64))

    def peser(self, *valeurs):
        """Compte les éléments de ces valeurs, ceux de leurs éléments, et ainsi de suite.
        Avant de comparer, trier ou chercher : Python le ferait d'un seul coup, sans qu'on puisse l'arrêter."""
        pile, n = [(v, 0) for v in valeurs if type(v) in RANGEES], 0
        while pile:
            v, creux = pile.pop()
            n += len(v)
            if n > POIDS or creux >= CREUX:
                raise Limite("cette structure est trop grande ou trop profonde pour être comparée, triée ou "
                             "affichée d'un seul coup")
            for x in (v if type(v) is not dict else [*v, *v.values()]):
                if type(x) in RANGEES:
                    pile.append((x, creux + 1))
        self.compter(n >> 3)
        return n

    def cle(self, v):
        """Vérifie qu'une valeur peut servir de clé d'un dictionnaire ou d'élément d'un ensemble, et la rend."""
        t = type(v)
        if t in SIMPLES:
            return v
        if t is tuple:
            if self.peser(v) > 1000:
                raise Limite("ce tuple est trop grand pour servir de clé dans ton espace d'essai")
            for x in v:
                self.cle(x)
            return v
        if t in RANGEES:
            raise Erreur("TypeError", f"unhashable type: '{t.__name__}'")
        raise Limite(f"dans ton espace d'essai, une valeur de la sorte « {nom_de_sorte(v)} » ne peut pas servir de "
                     "clé : prends un nombre, un texte ou un tuple")

    def liste(self, v):
        """Les éléments d'une valeur qu'on peut parcourir, dans une nouvelle liste. Refuse ce qui serait trop long."""
        t = type(v)
        if t not in (list, tuple, str, set, dict, range):
            raise Erreur("TypeError", f"'{nom_de_sorte(v)}' object is not iterable")
        if len(v) > TAILLE:
            raise Limite(f"cela ferait une liste trop longue pour ton espace d'essai (plus de {TAILLE} éléments)")
        self.compter(len(v) >> 4)
        resultat = list(v)
        # Les nombres d'un range et les lettres d'un texte sont fabriqués à ce moment-là : ils comptent aussi.
        self.loger(sys.getsizeof(resultat) + len(v) * (32 if t is range else 80 if t is str and not v.isascii() else 0))
        return resultat

    def montre(self, v):
        """Une valeur écrite comme Python l'écrirait, guillemets compris, sans dépasser ce qui peut s'afficher."""
        morceaux, reste = [], [SORTIE + 400]

        def ecrire(x, en_cours):
            t = type(x)
            if t in SIMPLES or t is range:
                s = repr(x)
            elif t in RANGEES:
                ouvre, ferme = _CROCHETS[t]
                if id(x) in en_cours or len(en_cours) > CREUX:
                    s = ouvre + "..." + ferme
                elif t is set and not x:
                    s = "set()"
                else:
                    morceaux.append(ouvre)
                    for i, e in enumerate(x.items() if t is dict else x):
                        morceaux.append(", " if i else "")
                        if t is dict:
                            ecrire(e[0], en_cours | {id(x)})
                            morceaux.append(": ")
                            e = e[1]
                        ecrire(e, en_cours | {id(x)})
                    s = ("," if t is tuple and len(x) == 1 else "") + ferme
            elif t is Leve:
                s = f"{x.sorte}({x.message!r})" if x.message else f"{x.sorte}()"
            elif t is Module:
                s = f"<module '{x.nom}'>"
            elif isinstance(x, (Sorte, SorteErreur)):
                s = f"<class '{x.nom}'>"
            else:
                s = f"<{'built-in function' if type(x) is Interne else 'function'} {x.nom}>"
            reste[0] -= len(s) + 2
            if reste[0] < 0:
                raise Limite("cette valeur est trop longue à afficher d'un seul coup")
            morceaux.append(s)
        ecrire(v, frozenset())
        return "".join(morceaux)

    def texte(self, v):
        """Une valeur telle que print l'affiche : un texte sans ses guillemets, le reste comme Python l'écrit."""
        return v if type(v) is str else v.message if type(v) is Leve else self.montre(v)

    def formater(self, v, format_demande):
        """Une valeur mise en forme, comme dans f"{prix:.2f}" : seulement des formats courts et connus."""
        if not format_demande:
            return self.texte(v)
        lu = _FORMAT.fullmatch(format_demande)
        if not lu or int(lu.group(6) or 0) > 200:
            raise Limite(f"le format « {format_demande[:20]} » n'est pas permis dans ton espace d'essai")
        if type(v) not in (int, float, bool, str):
            raise Erreur("TypeError", f"unsupported format string passed to {nom_de_sorte(v)}.__format__")
        return format(v, format_demande)

    def afficher(self, morceaux, entre, fin):
        """Ce que print écrit : gardé pour être montré à Liberté, jusqu'à une certaine longueur. La longueur est
        comptée avant de recoller les morceaux, pour ne jamais fabriquer un texte immense."""
        self.affiche += sum(map(len, morceaux)) + len(entre) * max(len(morceaux) - 1, 0) + len(fin)
        if self.affiche > SORTIE:
            raise Limite(f"ton programme affiche trop de texte (plus de {SORTIE} lettres)")
        self.sortie.append(entre.join(morceaux) + fin)
