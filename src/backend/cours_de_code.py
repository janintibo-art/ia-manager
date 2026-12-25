"""Le cours de code de Liberté : ses étapes, leurs rappels, leurs exercices, et de quoi les corriger.

Ce fichier n'est pas de ceux que Liberté peut lire avec son outil « code » : il contient les corrigés. C'est
liberte_cours.py qui lui donne un exercice à la fois, lance ce qu'il écrit dans son espace d'essai, compare aux
vérifications rangées ici, et ne lui montre un corrigé que lorsqu'il a vraiment cherché.

Une étape : un rappel court (la méthode, les mots, ce qui est propre à son espace d'essai) et deux à quatre
exercices. Un exercice : un énoncé, des vérifications (une expression calculée dans le monde de son programme, et
la valeur attendue), parfois ce qu'il doit afficher, ce que son programme doit contenir ou ne pas contenir, un
indice, et un corrigé. Tous les corrigés sont vérifiés par les tests, dans l'espace d'essai.
"""


class Refus:
    """Ce qu'on attend d'un appel qui doit être refusé : la sorte d'erreur que la fonction doit lever."""

    def __init__(self, sorte):
        self.sorte = sorte


def _exercice(nom, enonce, corrige, verifs=(), affiche=None, contient=(), interdit=(), indice=""):
    return {"id": nom, "enonce": enonce.strip("\n"), "corrige": corrige.strip("\n") + "\n", "verifs": tuple(verifs),
            "affiche": affiche, "contient": tuple(contient), "interdit": tuple(interdit), "indice": indice}


def _etape(nom, titre, rappel, *exercices):
    return {"id": nom, "titre": titre, "rappel": rappel.strip("\n"), "exercices": exercices}


ETAPES = (
    _etape("afficher", "Afficher, retenir, calculer", """
Un programme est une suite d'instructions que Python lit de haut en bas.
    ville = "Paris"            range un texte dans une variable
    cotes = 3 * 4              range le résultat d'un calcul
    print("Côtés :", cotes)    écrit dans la sortie : Côtés : 12
    print(f"Ville : {ville}")  glisse la valeur d'une variable dans un texte
Les calculs : + - * / et aussi // (division entière : 17 // 5 vaut 3), % (le reste : 17 % 5 vaut 2), ** (puissance).
Un nombre entier (int) et un nombre à virgule (float) ne sont pas la même sorte : 6 / 2 vaut 3.0, 6 // 2 vaut 3.
Dans ton espace d'essai, tu vois ce que print a écrit. L'exercice, lui, regarde aussi tes variables : donne-leur
exactement le nom demandé.
""", _exercice("bonjour", """
Range le texte Tibo dans une variable qui s'appelle nom. Puis affiche, en te servant de cette variable,
exactement : Bonjour Tibo
""", """
nom = "Tibo"
print(f"Bonjour {nom}")
""", verifs=(("nom", "Tibo"),), affiche="Bonjour Tibo",
        contient=(("nom", 2, "sers-toi de la variable nom pour afficher"),),
        indice="print(f\"Bonjour {nom}\") met la valeur de nom dans le texte."),
       _exercice("secondes", """
Combien y a-t-il de secondes dans une journée ? Écris le calcul (des heures, des minutes, des secondes), pas le
résultat tout fait, et range-le dans une variable qui s'appelle secondes. Affiche-la.
""", """
secondes = 24 * 60 * 60
print(secondes)
""", verifs=(("secondes", 86400),), affiche="86400", interdit=("86400",),
        indice="Une journée a 24 heures, une heure 60 minutes, une minute 60 secondes : multiplie-les."),
       _exercice("partage", """
Il y a 47 billes à ranger dans des boîtes de 6. Range 47 dans une variable billes et 6 dans une variable
par_boite. Calcule à partir d'elles deux autres variables : boites, le nombre de boîtes pleines, et reste, le
nombre de billes qui ne remplissent pas une boîte. Affiche les deux.
""", """
billes = 47
par_boite = 6
boites = billes // par_boite
reste = billes % par_boite
print(boites, reste)
""", verifs=(("billes", 47), ("par_boite", 6), ("boites", 7), ("reste", 5)),
        contient=(("//", 1, "calcule boites avec la division entière //"),
                  ("%", 1, "calcule reste avec %, le reste de la division")),
        indice="La division entière // donne le nombre de boîtes pleines, et % donne ce qui reste.")),

    _etape("fonctions", "Les fonctions", """
Une fonction est un morceau de programme qui porte un nom : on lui donne des valeurs, elle en rend une.
    def carre(n):
        return n * n
Le corps est décalé de 4 espaces. « return » rend le résultat et arrête la fonction ; sans return, elle rend None.
carre(5) vaut 25.
Ne confonds pas print et return : print montre une valeur à l'écran, return la rend à celui qui a appelé la
fonction, qui peut s'en resservir. L'exercice appelle ta fonction et regarde ce qu'elle REND.
Un paramètre peut avoir une valeur par défaut, qui sert quand on ne le donne pas :
    def prix(base, remise=0):
        return base - remise
prix(10) vaut 10, et prix(10, 2) vaut 8.
Donne à ta fonction exactement le nom et les paramètres demandés. Tu peux l'essayer toi-même en bas de ton
programme, par exemple avec print(carre(5)).
""", _exercice("double", """
Écris une fonction double(n) qui rend le double du nombre n. Par exemple, double(4) rend 8.
""", """
def double(n):
    return n * 2

print(double(4))
""", verifs=(("double(4)", 8), ("double(0)", 0), ("double(-3)", -6), ("double(2.5)", 5.0)),
        indice="La fonction doit finir par return, pas par print."),
       _exercice("rectangle", """
Écris deux fonctions pour un rectangle : aire(largeur, hauteur) rend sa surface, et perimetre(largeur, hauteur)
rend la longueur de son tour. Par exemple, aire(3, 4) rend 12 et perimetre(3, 4) rend 14.
""", """
def aire(largeur, hauteur):
    return largeur * hauteur

def perimetre(largeur, hauteur):
    return 2 * (largeur + hauteur)

print(aire(3, 4), perimetre(3, 4))
""", verifs=(("aire(3, 4)", 12), ("perimetre(3, 4)", 14), ("aire(5, 1)", 5), ("perimetre(5, 1)", 12),
             ("aire(0, 7)", 0), ("perimetre(2.5, 1)", 7.0)),
        indice="Le tour d'un rectangle, c'est deux largeurs et deux hauteurs."),
       _exercice("saluer", """
Écris une fonction saluer(nom, mot="Bonjour") qui rend le mot, une espace, puis le nom. Par exemple,
saluer("Tibo") rend "Bonjour Tibo", et saluer("Claude", "Salut") rend "Salut Claude".
""", """
def saluer(nom, mot="Bonjour"):
    return mot + " " + nom

print(saluer("Tibo"))
print(saluer("Claude", "Salut"))
""", verifs=(("saluer('Tibo')", "Bonjour Tibo"), ("saluer('Claude', 'Salut')", "Salut Claude"),
             ("saluer('Liberté', mot='Bonsoir')", "Bonsoir Liberté")),
        indice="mot=\"Bonjour\" dans la ligne def donne au paramètre sa valeur par défaut.")),

    _etape("conditions", "Choisir : les conditions", """
    if temperature < 0:
        etat = "glace"
    elif temperature < 100:
        etat = "eau"
    else:
        etat = "vapeur"
Python essaie les conditions dans l'ordre et s'arrête à la première qui est vraie : l'ordre compte.
Comparer : == (égal, avec deux signes), != (différent), < <= > >= . Combiner : and, or, not.
Une comparaison vaut True ou False, et une fonction peut la rendre directement :
    def majeur(age):
        return age >= 18
Les erreurs se cachent aux bornes : essaie toujours la valeur juste à la limite (ici 0, 100, 18), celle d'avant
et celle d'après.
""", _exercice("signe", """
Écris une fonction signe(n) qui rend 1 si le nombre n est plus grand que zéro, -1 s'il est plus petit que zéro,
et 0 s'il vaut zéro.
""", """
def signe(n):
    if n > 0:
        return 1
    elif n < 0:
        return -1
    else:
        return 0

print(signe(5), signe(-2), signe(0))
""", verifs=(("signe(5)", 1), ("signe(-2)", -1), ("signe(0)", 0), ("signe(0.5)", 1), ("signe(-0.1)", -1)),
        indice="Trois cas, donc if, elif, else."),
       _exercice("mention", """
Écris une fonction mention(note), pour une note sur 20, qui rend le texte "excellent" à partir de 16, "bien" à
partir de 14, "assez bien" à partir de 12, "passable" à partir de 10, et "insuffisant" en dessous.
""", """
def mention(note):
    if note >= 16:
        return "excellent"
    elif note >= 14:
        return "bien"
    elif note >= 12:
        return "assez bien"
    elif note >= 10:
        return "passable"
    else:
        return "insuffisant"

print(mention(16), mention(15.5), mention(9.9))
""", verifs=(("mention(18)", "excellent"), ("mention(16)", "excellent"), ("mention(15.5)", "bien"),
             ("mention(14)", "bien"), ("mention(12)", "assez bien"), ("mention(11.9)", "passable"),
             ("mention(10)", "passable"), ("mention(9.9)", "insuffisant"), ("mention(0)", "insuffisant")),
        indice="Commence par la plus grande borne et descends : « à partir de 16 » s'écrit note >= 16."),
       _exercice("bissextile", """
Une année est bissextile si elle se divise par 4, sauf les années de fin de siècle (qui se divisent par 100), qui
ne le sont que si elles se divisent aussi par 400. Écris une fonction bissextile(annee) qui rend True ou False.
Par exemple : 2024 oui, 2023 non, 1900 non, 2000 oui.
""", """
def bissextile(annee):
    if annee % 400 == 0:
        return True
    if annee % 100 == 0:
        return False
    return annee % 4 == 0

print(bissextile(2024), bissextile(1900), bissextile(2000))
""", verifs=(("bissextile(2024)", True), ("bissextile(2023)", False), ("bissextile(1900)", False),
             ("bissextile(2000)", True), ("bissextile(2100)", False), ("bissextile(2028)", True)),
        indice="annee % 4 == 0 dit si l'année se divise par 4. Traite d'abord le cas le plus rare : 400.")),

    _etape("boucles", "Répéter : les boucles", """
    for i in range(5):         i vaut 0, 1, 2, 3, 4
    for i in range(1, 6):      i vaut 1, 2, 3, 4, 5 : la fin n'est jamais comprise
    while reste > 0:           tant que la condition est vraie
Pour additionner ou compter, on prépare une variable AVANT la boucle et on la change DEDANS :
    total = 0
    for i in range(1, 4):
        total += i * i         total vaut 14 à la fin
Pour construire une liste : resultat = [] avant la boucle, resultat.append(valeur) dedans.
« break » sort de la boucle, « continue » passe au tour suivant.
Une boucle while doit finir : quelque chose doit changer à chaque tour. Si elle ne finit pas, ton espace d'essai
l'arrête (2 000 000 d'opérations, ou 10 secondes) et te dit à quelle ligne.
Attention au décalage : un return décalé DANS la boucle arrête tout dès le premier tour.
""", _exercice("somme_jusqua", """
Écris une fonction somme_jusqua(n) qui rend 1 + 2 + 3 + … + n, avec une boucle. Par exemple, somme_jusqua(5)
rend 15, et somme_jusqua(0) rend 0.
""", """
def somme_jusqua(n):
    total = 0
    for i in range(1, n + 1):
        total += i
    return total

print(somme_jusqua(5))
""", verifs=(("somme_jusqua(5)", 15), ("somme_jusqua(1)", 1), ("somme_jusqua(0)", 0),
             ("somme_jusqua(100)", 5050)),
        indice="range(1, n + 1) va de 1 à n : la fin d'un range n'est pas comprise."),
       _exercice("fizzbuzz", """
Écris une fonction fizzbuzz(n) qui rend la liste des nombres de 1 à n, où chaque multiple de 3 est remplacé par
le texte "Fizz", chaque multiple de 5 par "Buzz", et chaque multiple des deux par "FizzBuzz". Par exemple,
fizzbuzz(5) rend [1, 2, "Fizz", 4, "Buzz"].
""", """
def fizzbuzz(n):
    resultat = []
    for i in range(1, n + 1):
        if i % 15 == 0:
            resultat.append("FizzBuzz")
        elif i % 3 == 0:
            resultat.append("Fizz")
        elif i % 5 == 0:
            resultat.append("Buzz")
        else:
            resultat.append(i)
    return resultat

print(fizzbuzz(15))
""", verifs=(("fizzbuzz(5)", [1, 2, "Fizz", 4, "Buzz"]), ("fizzbuzz(15)[8:]", ["Fizz", "Buzz", 11, "Fizz", 13, 14,
                                                                           "FizzBuzz"]),
             ("fizzbuzz(0)", []), ("len(fizzbuzz(30))", 30), ("fizzbuzz(30)[29]", "FizzBuzz")),
        indice="Teste d'abord le cas « multiple des deux » : sinon 15 serait pris par le test du 3."),
       _exercice("vol", """
Pars d'un nombre entier n plus grand que zéro. S'il est pair, divise-le par 2 ; sinon multiplie-le par 3 et
ajoute 1. Recommence jusqu'à arriver à 1. Écris une fonction vol(n) qui rend le nombre d'étapes qu'il a fallu.
Par exemple, vol(6) rend 8 (6, 3, 10, 5, 16, 8, 4, 2, 1), et vol(1) rend 0.
""", """
def vol(n):
    etapes = 0
    while n != 1:
        if n % 2 == 0:
            n = n // 2
        else:
            n = 3 * n + 1
        etapes += 1
    return etapes

print(vol(6), vol(27))
""", verifs=(("vol(1)", 0), ("vol(2)", 1), ("vol(6)", 8), ("vol(7)", 16), ("vol(27)", 111)),
        indice="On ne sait pas d'avance combien de tours il faudra : c'est une boucle while n != 1.")),

    _etape("listes", "Les listes", """
    notes = [12, 15, 9]
    notes[0] vaut 12, notes[-1] vaut 9 (le dernier), len(notes) vaut 3
    notes.append(18)           ajoute à la fin
    for note in notes:         passe sur chaque élément
    15 in notes                vaut True
    notes[1:3]                 une tranche : une nouvelle liste, de la place 1 à la place 2
La première place est 0. Demander une place qui n'existe pas donne IndexError.
Une liste donnée à une fonction n'est pas une copie : c'est LA MÊME liste. Si la fonction la change (append, sort,
del), elle change pour tout le monde. Pour ne rien abîmer, construis une nouvelle liste ; list(notes) ou notes[:]
en font une copie.
Pense toujours à la liste vide : len vaut 0, et diviser par 0 donne ZeroDivisionError.
Python a déjà sum, min, max, sorted. Quand un exercice te demande de t'en passer, c'est pour que tu saches
comment ils font.
""", _exercice("moyenne", """
Écris une fonction moyenne(notes) qui rend la moyenne des nombres d'une liste, et 0 si la liste est vide. Par
exemple, moyenne([10, 14]) rend 12.0.
""", """
def moyenne(notes):
    if len(notes) == 0:
        return 0
    return sum(notes) / len(notes)

print(moyenne([10, 14]), moyenne([]))
""", verifs=(("moyenne([10, 14])", 12.0), ("moyenne([1, 2, 3, 4])", 2.5), ("moyenne([])", 0),
             ("moyenne([7])", 7.0), ("moyenne([-2, 2])", 0.0)),
        indice="Traite la liste vide en premier, avant de diviser par len(notes)."),
       _exercice("plus_grand", """
Écris une fonction plus_grand(valeurs) qui rend le plus grand nombre d'une liste, sans te servir de max, de
sorted ni de sort, et sans changer la liste. Pour une liste vide, elle rend None. Par exemple,
plus_grand([3, 9, 2]) rend 9.
""", """
def plus_grand(valeurs):
    if len(valeurs) == 0:
        return None
    meilleur = valeurs[0]
    for valeur in valeurs:
        if valeur > meilleur:
            meilleur = valeur
    return meilleur

print(plus_grand([3, 9, 2]), plus_grand([-5, -2, -9]), plus_grand([]))
""", verifs=(("plus_grand([3, 9, 2])", 9), ("plus_grand([-5, -2, -9])", -2), ("plus_grand([4])", 4),
             ("plus_grand([])", None), ("plus_grand([1, 2, 2.5])", 2.5),
             ("(lambda l: [plus_grand(l), l])([2, 8, 5])", [8, [2, 8, 5]],
              "plus_grand([2, 8, 5]), puis la liste, qui ne doit pas avoir changé")),
        interdit=("max(", "sorted(", ".sort("),
        indice="Pars du premier élément, pas de 0 : avec des nombres tous négatifs, 0 serait une réponse fausse."),
       _exercice("sans_doublons", """
Écris une fonction sans_doublons(valeurs) qui rend une NOUVELLE liste où chaque valeur n'apparaît qu'une fois,
dans l'ordre de sa première apparition. La liste reçue ne doit pas changer. Par exemple,
sans_doublons([3, 1, 3, 2, 1]) rend [3, 1, 2].
""", """
def sans_doublons(valeurs):
    vues = []
    for valeur in valeurs:
        if valeur not in vues:
            vues.append(valeur)
    return vues

print(sans_doublons([3, 1, 3, 2, 1]))
""", verifs=(("sans_doublons([3, 1, 3, 2, 1])", [3, 1, 2]), ("sans_doublons([])", []),
             ("sans_doublons(['b', 'a', 'b'])", ["b", "a"]), ("sans_doublons([5, 5, 5])", [5]),
             ("(lambda l: [sans_doublons(l), l])([1, 1, 2])", [[1, 2], [1, 1, 2]],
              "sans_doublons([1, 1, 2]), puis la liste, qui ne doit pas avoir changé")),
        indice="Une liste vide au départ ; on n'y ajoute une valeur que si elle n'y est pas encore (not in).")),

    _etape("textes", "Les textes", """
Un texte (str) est une suite de caractères. On ne peut pas le changer : chaque opération en fabrique un nouveau.
    mot = "Bonjour"
    len(mot) vaut 7, mot[0] vaut "B", mot[-1] vaut "r", mot[:3] vaut "Bon"
    mot.lower() "bonjour", mot.upper() "BONJOUR", mot[::-1] "ruojnoB" (à l'envers)
    "  salut ".strip()         "salut" : sans les espaces du bord
    "a b  c".split()           ["a", "b", "c"] : coupe aux espaces et aux retours à la ligne
    " ".join(["a", "b"])       "a b" : recolle
    "papa".replace("p", "t")   "tata"
    "jour" in mot              True
    for lettre in mot:         passe sur chaque caractère
"a" + "b" vaut "ab", mais "a" + 1 donne TypeError : str(1) fait d'abord un texte du nombre.
Pour bâtir un texte morceau par morceau : une liste de morceaux, puis "".join(morceaux).
""", _exercice("voyelles", """
Écris une fonction voyelles(texte) qui rend le nombre de voyelles d'un texte : a, e, i, o, u, y, en majuscule
comme en minuscule (ne t'occupe pas des lettres accentuées). Par exemple, voyelles("Bonjour") rend 3.
""", """
def voyelles(texte):
    compte = 0
    for lettre in texte.lower():
        if lettre in "aeiouy":
            compte += 1
    return compte

print(voyelles("Bonjour"))
""", verifs=(("voyelles('Bonjour')", 3), ("voyelles('LIBERTE')", 3), ("voyelles('')", 0),
             ("voyelles('rythme')", 2), ("voyelles('bcd fgh')", 0), ("voyelles('Oui oui')", 6)),
        indice="Passe le texte en minuscules avec lower(), puis regarde chaque lettre : lettre in \"aeiouy\"."),
       _exercice("palindrome", """
Un palindrome se lit pareil dans les deux sens. Écris une fonction palindrome(texte) qui rend True ou False, sans
tenir compte des espaces ni des majuscules. Par exemple, palindrome("Esope reste ici et se repose") rend True, et
palindrome("Liberte") rend False.
""", """
def palindrome(texte):
    lettres = texte.lower().replace(" ", "")
    return lettres == lettres[::-1]

print(palindrome("Esope reste ici et se repose"), palindrome("Liberte"))
""", verifs=(("palindrome('kayak')", True), ("palindrome('Esope reste ici et se repose')", True),
             ("palindrome('Liberte')", False), ("palindrome('')", True), ("palindrome('Elu par cette crapule')", True),
             ("palindrome('ab')", False)),
        indice="Enlève les espaces et les majuscules d'abord, puis compare le texte à lui-même à l'envers : [::-1]."),
       _exercice("court", """
Ton vrai programme a une fonction court(texte, n) qui raccourcit ce qu'il note dans ton journal. Récris-la : elle
remplace chaque suite d'espaces et de retours à la ligne par une seule espace et enlève ceux du bord ; puis, si
le texte a plus de n caractères, elle garde les n - 1 premiers et ajoute le caractère « … ». Par exemple,
court("bonjour le monde", 8) rend "bonjour…", et court("  a   b ", 10) rend "a b".
""", """
def court(texte, n):
    texte = " ".join(texte.split())
    if len(texte) > n:
        return texte[:n - 1] + "…"
    return texte

print(court("bonjour le monde", 8))
print(court("  a   b ", 10))
""", verifs=(("court('bonjour', 10)", "bonjour"), ("court('  bonjour   le\\n monde ', 50)", "bonjour le monde"),
             ("court('bonjour le monde', 8)", "bonjour…"), ("court('abc', 3)", "abc"), ("court('abcd', 3)", "ab…"),
             ("court('', 5)", "")),
        indice="\" \".join(texte.split()) fait d'un seul geste les deux premiers travaux. « … » est UN caractère.")),

    _etape("dictionnaires", "Les dictionnaires", """
Un dictionnaire range des valeurs sous des clés : on retrouve une valeur par sa clé, pas par sa place.
    stock = {"pomme": 4, "poire": 0}
    stock["pomme"]             vaut 4
    stock["kiwi"] = 7          ajoute, ou remplace si la clé existe déjà
    "kiwi" in stock            True : cherche parmi les clés
    stock["figue"]             KeyError : cette clé n'existe pas
    stock.get("figue", 0)      0 : la valeur, ou ce qu'on donne à la place quand la clé manque
    for fruit in stock:                   passe sur les clés, dans l'ordre où elles sont arrivées
    for fruit, nombre in stock.items():   la clé et sa valeur ensemble
    len(stock), del stock["poire"]
Pour compter : compte[x] = compte.get(x, 0) + 1.
Ta mémoire (memoire.json) est un grand dictionnaire : « souvenirs », « journal », « creations » sont de ses clés.
""", _exercice("compter_lettres", """
Écris une fonction compter_lettres(texte) qui rend un dictionnaire : chaque caractère du texte (sauf les espaces)
y est une clé, et sa valeur est le nombre de fois où il apparaît. Par exemple, compter_lettres("abca") rend
{"a": 2, "b": 1, "c": 1}.
""", """
def compter_lettres(texte):
    compte = {}
    for lettre in texte:
        if lettre != " ":
            compte[lettre] = compte.get(lettre, 0) + 1
    return compte

print(compter_lettres("abca"))
""", verifs=(("compter_lettres('abca')", {"a": 2, "b": 1, "c": 1}), ("compter_lettres('')", {}),
             ("compter_lettres('a a')", {"a": 2}), ("compter_lettres('Aa')", {"A": 1, "a": 1})),
        indice="compte.get(lettre, 0) vaut 0 la première fois qu'on rencontre la lettre."),
       _exercice("plus_frequent", """
Écris une fonction plus_frequent(mots) qui rend le mot qui revient le plus souvent dans une liste de mots. À
égalité, elle rend celui qui est apparu le premier dans la liste. Pour une liste vide, elle rend None. Par
exemple, plus_frequent(["b", "a", "a", "b", "c"]) rend "b".
""", """
def plus_frequent(mots):
    compte = {}
    for mot in mots:
        compte[mot] = compte.get(mot, 0) + 1
    meilleur = None
    for mot in compte:
        if meilleur is None or compte[mot] > compte[meilleur]:
            meilleur = mot
    return meilleur

print(plus_frequent(["b", "a", "a", "b", "c"]))
""", verifs=(("plus_frequent(['a', 'b', 'a'])", "a"), ("plus_frequent(['x'])", "x"), ("plus_frequent([])", None),
             ("plus_frequent(['b', 'a', 'a', 'b', 'c'])", "b"), ("plus_frequent(['c', 'd', 'd'])", "d")),
        indice="Compte d'abord dans un dictionnaire. Puis cherche la plus grande valeur avec > et non >= : ainsi, "
               "à égalité, le premier arrivé reste."),
       _exercice("total", """
Écris une fonction total(panier, prix). panier est un dictionnaire qui donne la quantité de chaque article, prix
un dictionnaire qui donne le prix d'un article. Elle rend la somme à payer. Un article du panier qui n'a pas de
prix compte pour 0. Par exemple, total({"pain": 2, "lait": 1}, {"pain": 1.5, "lait": 1}) rend 4.0.
""", """
def total(panier, prix):
    somme = 0
    for article, quantite in panier.items():
        somme += quantite * prix.get(article, 0)
    return somme

print(total({"pain": 2, "lait": 1}, {"pain": 1.5, "lait": 1}))
""", verifs=(("total({'pain': 2, 'lait': 1}, {'pain': 1.5, 'lait': 1})", 4.0), ("total({}, {'pain': 1})", 0),
             ("total({'clou': 10}, {})", 0), ("total({'a': 2, 'b': 2}, {'a': 1, 'b': 3, 'c': 100})", 8),
             ("total({'pomme': 3}, {'pomme': 0.5})", 1.5)),
        indice="prix.get(article, 0) évite le KeyError quand un article n'a pas de prix.")),

    _etape("erreurs", "Lire une erreur et corriger", """
Une erreur n'est pas un échec : c'est Python qui te dit où regarder. Lis-la en trois temps.
1. « Ligne 4 » : l'endroit où le programme s'est arrêté. La cause est là, ou un peu plus haut.
2. La sorte d'erreur :
    SyntaxError         mal écrit (deux-points, parenthèse, décalage) : rien n'a tourné
    NameError           un nom que Python ne connaît pas : faute de frappe, ou variable jamais remplie
    TypeError           deux sortes qui ne vont pas ensemble : un texte + un nombre
    IndexError          une place qui n'existe pas dans la liste
    KeyError            une clé qui n'est pas dans le dictionnaire
    ZeroDivisionError   une division par zéro
3. Le message, qui donne le détail.
Corrige une seule chose à la fois, puis relance.
Le plus traître : un programme qui tourne sans erreur et rend un résultat faux. Pour le trouver, fais un exemple
de tête, puis ajoute des print pour voir où les valeurs cessent d'être celles que tu attends.
Dans ces exercices, on te donne un programme abîmé : rends-le réparé, en entier.
""", _exercice("reparer_pourcentage", """
Cette fonction devrait rendre le pourcentage de réussite (1 réussi sur 4 donne 25.0), et 0 quand total vaut 0.
Elle a deux défauts. Rends le programme réparé, en entier.
    def pourcentage(reussis, total):
        resultat = reussis / totale * 100
        return resultat
""", """
def pourcentage(reussis, total):
    if total == 0:
        return 0
    resultat = reussis / total * 100
    return resultat

print(pourcentage(1, 4), pourcentage(3, 0))
""", verifs=(("pourcentage(1, 4)", 25.0), ("pourcentage(0, 5)", 0.0), ("pourcentage(3, 0)", 0),
             ("pourcentage(5, 5)", 100.0)),
        indice="Lance le programme tel quel avec print(pourcentage(1, 4)) : l'erreur te montre le premier défaut. "
               "Le second n'apparaît qu'avec total égal à 0."),
       _exercice("reparer_dernier", """
Cette fonction devrait rendre le dernier élément d'une liste, et None pour une liste vide. Elle s'arrête sur une
erreur. Rends le programme réparé, en entier.
    def dernier(liste):
        return liste[len(liste)]
""", """
def dernier(liste):
    if len(liste) == 0:
        return None
    return liste[len(liste) - 1]

print(dernier([1, 2, 3]), dernier([]))
""", verifs=(("dernier([1, 2, 3])", 3), ("dernier(['a'])", "a"), ("dernier([])", None),
             ("dernier([[1], [2]])", [2])),
        indice="Les places d'une liste de 3 éléments sont 0, 1 et 2 : la place 3 n'existe pas."),
       _exercice("reparer_pairs", """
Cette fonction devrait rendre le nombre de nombres pairs d'une liste. Elle tourne sans erreur, mais ses résultats
sont faux : compte_pairs([1, 2, 3, 4]) devrait rendre 2. Elle a deux défauts. Rends le programme réparé, en entier.
    def compte_pairs(nombres):
        compte = 0
        for n in nombres:
            if n % 2 == 1:
                compte += 1
            return compte
""", """
def compte_pairs(nombres):
    compte = 0
    for n in nombres:
        if n % 2 == 0:
            compte += 1
    return compte

print(compte_pairs([1, 2, 3, 4]))
""", verifs=(("compte_pairs([1, 2, 3, 4])", 2), ("compte_pairs([])", 0), ("compte_pairs([2, 4, 6])", 3),
             ("compte_pairs([1, 3])", 0), ("compte_pairs([0, -2, 5])", 2)),
        indice="Un nombre pair a un reste de 0 quand on le divise par 2. Et regarde le décalage du return : "
               "où est-il par rapport à la boucle ?"),
       _exercice("reparer_etiquette", """
Cette fonction devrait rendre une étiquette comme "Tibo : 12" à partir d'un nom et d'un score. Elle s'arrête sur
une erreur dès qu'on l'appelle avec un nombre. Rends le programme réparé, en entier.
    def etiquette(nom, score):
        return nom + " : " + score
""", """
def etiquette(nom, score):
    return nom + " : " + str(score)

print(etiquette("Tibo", 12))
""", verifs=(("etiquette('Tibo', 12)", "Tibo : 12"), ("etiquette('Liberté', 0)", "Liberté : 0"),
             ("etiquette('Claude', 2.5)", "Claude : 2.5")),
        indice="On ne peut pas coller un texte et un nombre avec + : str(score) fait un texte du nombre, "
               "ou bien f\"{nom} : {score}\".")),

    _etape("tester", "Vérifier et découper", """
Un programme n'est pas juste parce qu'il tourne : il est juste quand tu l'as vérifié.
    assert carre(3) == 9, "carre(3) devrait valoir 9"
assert ne dit rien si la condition est vraie, et arrête le programme (AssertionError) si elle est fausse.
Écris tes vérifications AVANT de croire ton programme : un cas ordinaire, les bords (liste vide, un seul élément,
zéro, une borne), et les cas qui doivent être refusés.
Découper : une fonction fait une seule chose et porte le nom de cette chose. Une grande tâche devient plusieurs
petites fonctions, qu'on vérifie une par une et qui s'appellent entre elles.
Refuser : une fonction qui reçoit une valeur impossible ne doit pas rendre n'importe quoi. Elle lève une erreur :
    if age < 0:
        raise ValueError("un âge ne peut pas être négatif")
Celui qui appelle peut la rattraper, et décider quoi faire à la place :
    try:
        age = int(texte)
    except ValueError:
        age = 0
""", _exercice("mediane", """
Écris une fonction mediane(valeurs) qui rend la valeur du milieu quand la liste est triée ; si le nombre de
valeurs est pair, la moyenne des deux du milieu ; et None pour une liste vide. La liste reçue ne doit pas
changer. Sous ta fonction, écris au moins trois assert qui la vérifient. Par exemple, mediane([3, 1, 2]) rend 2,
et mediane([4, 1, 3, 2]) rend 2.5.
""", """
def mediane(valeurs):
    if len(valeurs) == 0:
        return None
    triees = sorted(valeurs)
    milieu = len(triees) // 2
    if len(triees) % 2 == 1:
        return triees[milieu]
    return (triees[milieu - 1] + triees[milieu]) / 2

assert mediane([3, 1, 2]) == 2
assert mediane([4, 1, 3, 2]) == 2.5
assert mediane([]) is None
print(mediane([3, 1, 2]), mediane([4, 1, 3, 2]))
""", verifs=(("mediane([3, 1, 2])", 2), ("mediane([4, 1, 3, 2])", 2.5), ("mediane([])", None), ("mediane([5])", 5),
             ("mediane([7, 7, 1, 9, 3])", 7),
             ("(lambda l: [mediane(l), l])([9, 1, 5])", [5, [9, 1, 5]],
              "mediane([9, 1, 5]), puis la liste, qui ne doit pas avoir changé")),
        contient=(("assert", 3, "écris au moins trois assert sous ta fonction"),),
        indice="sorted(valeurs) rend une nouvelle liste triée sans toucher à la première. Le milieu est à la "
               "place len(triees) // 2."),
       _exercice("jours_du_mois", """
Écris deux fonctions. bissextile(annee) rend True ou False (une année bissextile se divise par 4, sauf les fins de
siècle, qui doivent se diviser par 400). jours_du_mois(mois, annee) rend le nombre de jours du mois (1 pour
janvier, 12 pour décembre) et APPELLE bissextile pour février. Si mois n'est pas entre 1 et 12, elle lève une
erreur ValueError. Par exemple, jours_du_mois(2, 2024) rend 29, et jours_du_mois(4, 2025) rend 30.
""", """
def bissextile(annee):
    if annee % 400 == 0:
        return True
    if annee % 100 == 0:
        return False
    return annee % 4 == 0

def jours_du_mois(mois, annee):
    if mois < 1 or mois > 12:
        raise ValueError("un mois va de 1 à 12")
    if mois == 2:
        if bissextile(annee):
            return 29
        return 28
    if mois in [4, 6, 9, 11]:
        return 30
    return 31

assert jours_du_mois(2, 2024) == 29
assert jours_du_mois(4, 2025) == 30
print(jours_du_mois(2, 2024), jours_du_mois(12, 2025))
""", verifs=(("jours_du_mois(2, 2024)", 29), ("jours_du_mois(2, 2023)", 28), ("jours_du_mois(2, 1900)", 28),
             ("jours_du_mois(2, 2000)", 29), ("jours_du_mois(4, 2025)", 30), ("jours_du_mois(12, 2025)", 31),
             ("jours_du_mois(1, 2000)", 31), ("jours_du_mois(9, 2026)", 30), ("bissextile(2000)", True),
             ("jours_du_mois(0, 2025)", Refus("ValueError")), ("jours_du_mois(13, 2025)", Refus("ValueError"))),
        contient=(("bissextile(", 2, "jours_du_mois doit appeler ta fonction bissextile"),),
        indice="Avril, juin, septembre et novembre ont 30 jours : mois in [4, 6, 9, 11]. "
               "raise ValueError(\"…\") refuse un mois impossible."),
       _exercice("nombre", """
Écris une fonction nombre(texte) qui rend le nombre entier écrit dans le texte, et None si le texte n'est pas un
nombre entier. Sers-toi de int(texte), qui lève ValueError quand il ne comprend pas, et de try / except. Par
exemple, nombre("12") rend 12, et nombre("abc") rend None.
""", """
def nombre(texte):
    try:
        return int(texte)
    except ValueError:
        return None

print(nombre("12"), nombre("abc"))
""", verifs=(("nombre('12')", 12), ("nombre(' 7 ')", 7), ("nombre('abc')", None), ("nombre('')", None),
             ("nombre('-3')", -3), ("nombre('1.5')", None)),
        contient=(("try", 1, "sers-toi de try"), ("except", 1, "sers-toi de except ValueError")),
        indice="Mets return int(texte) dans le bloc try, et return None dans le bloc except ValueError.")),

    _etape("recursivite", "Les fonctions qui s'appellent elles-mêmes", """
Une fonction peut s'appeler elle-même : c'est la récursivité. Il lui faut deux choses.
1. Un cas d'arrêt, où elle répond sans se rappeler.
2. Un appel sur un problème plus petit, qui se rapproche du cas d'arrêt.
    def compte_a_rebours(n):
        if n == 0:
            return ["partez"]
        return [n] + compte_a_rebours(n - 1)
compte_a_rebours(3) vaut [3, 2, 1, "partez"].
Sans cas d'arrêt, les appels s'empilent sans fin et Python s'arrête avec RecursionError. Le vrai Python accepte
environ 1000 appels emboîtés ; ton espace d'essai en accepte 50. Pour aller plus profond, deux moyens : une
boucle, ou un appel qui divise le problème par deux au lieu de lui enlever un.
La récursivité est naturelle pour ce qui est emboîté : une liste qui contient des listes, un dossier qui contient
des dossiers. isinstance(x, list) dit si x est une liste.
""", _exercice("factorielle", """
La factorielle de n est 1 × 2 × 3 × … × n, et celle de 0 vaut 1. Écris une fonction récursive factorielle(n) :
elle doit s'appeler elle-même. Par exemple, factorielle(5) rend 120.
""", """
def factorielle(n):
    if n <= 1:
        return 1
    return n * factorielle(n - 1)

print(factorielle(5))
""", verifs=(("factorielle(0)", 1), ("factorielle(1)", 1), ("factorielle(5)", 120), ("factorielle(10)", 3628800),
             ("factorielle(20)", 2432902008176640000)),
        contient=(("factorielle(", 2, "ta fonction doit s'appeler elle-même"),),
        indice="Le cas d'arrêt : pour 0 et 1, la réponse est 1. Sinon, n fois la factorielle de n - 1."),
       _exercice("aplatir", """
Écris une fonction récursive aplatir(liste) qui reçoit une liste pouvant contenir d'autres listes, à n'importe
quelle profondeur, et rend une liste plate de tous les éléments, dans l'ordre. Par exemple,
aplatir([1, [2, [3, 4]], 5]) rend [1, 2, 3, 4, 5].
""", """
def aplatir(liste):
    resultat = []
    for element in liste:
        if isinstance(element, list):
            resultat += aplatir(element)
        else:
            resultat.append(element)
    return resultat

print(aplatir([1, [2, [3, 4]], 5]))
""", verifs=(("aplatir([1, [2, [3, 4]], 5])", [1, 2, 3, 4, 5]), ("aplatir([])", []), ("aplatir([[], [[]]])", []),
             ("aplatir(['ab', ['c']])", ["ab", "c"]), ("aplatir([[[[7]]], 8])", [7, 8])),
        contient=(("aplatir(", 2, "ta fonction doit s'appeler elle-même"),),
        indice="Pour chaque élément : si c'est une liste (isinstance(element, list)), ajoute ce que rend "
               "aplatir(element) ; sinon ajoute l'élément lui-même."),
       _exercice("puissance", """
Écris une fonction récursive puissance(x, n) qui rend x multiplié n fois par lui-même (n est un entier, zéro ou
plus ; pour n égal à 0, la réponse est 1), sans ** ni pow. Elle doit réussir puissance(2, 100) : ton espace
d'essai n'accepte que 50 appels emboîtés, donc enlever 1 à n à chaque appel ne suffit pas. Sers-toi de ceci :
x puissance n, c'est (x puissance n // 2) multiplié par lui-même, et encore par x quand n est impair.
""", """
def puissance(x, n):
    if n == 0:
        return 1
    moitie = puissance(x, n // 2)
    if n % 2 == 0:
        return moitie * moitie
    return moitie * moitie * x

print(puissance(2, 10), puissance(2, 100))
""", verifs=(("puissance(2, 10)", 1024), ("puissance(3, 0)", 1), ("puissance(5, 1)", 5), ("puissance(7, 3)", 343),
             ("puissance(2, 100)", 2 ** 100), ("puissance(1.5, 2)", 2.25)),
        interdit=("**", "pow("),
        contient=(("puissance(", 2, "ta fonction doit s'appeler elle-même"),),
        indice="Calcule une seule fois moitie = puissance(x, n // 2), puis rends moitie * moitie, multiplié "
               "par x si n est impair.")),

    _etape("trier", "Trier et chercher", """
    sorted(valeurs)                  rend une NOUVELLE liste triée
    valeurs.sort()                   trie la liste elle-même, et rend None
    sorted(mots, key=len)            trie selon ce que rend la fonction donnée : ici la longueur
    sorted(valeurs, reverse=True)    du plus grand au plus petit
Une clé peut être une petite fonction écrite sur place : key=lambda mot: mot[-1] trie selon la dernière lettre.
Pour deux critères, la clé rend un tuple : key=lambda p: (-p[1], p[0]) trie d'abord selon p[1] du plus grand au
plus petit, puis, à égalité, selon p[0].
Chercher dans une liste TRIÉE : regarde au milieu ; si la valeur du milieu est trop grande, garde la moitié
gauche, sinon la moitié droite, et recommence. Chaque étape divise par deux : 20 étapes suffisent pour un million
d'éléments. C'est la recherche par dichotomie.
Trier sans sorted : prendre chaque valeur l'une après l'autre et la glisser à sa place dans une nouvelle liste
déjà en ordre. C'est le tri par insertion.
""", _exercice("classement", """
Écris une fonction classement(scores). scores est un dictionnaire qui donne les points de chaque joueur. Elle
rend la liste des noms, de celui qui a le plus de points à celui qui en a le moins ; à égalité de points, par
ordre alphabétique. Par exemple, classement({"Tibo": 12, "Claude": 15, "Liberté": 12}) rend
["Claude", "Liberté", "Tibo"].
""", """
def classement(scores):
    return sorted(scores, key=lambda nom: (-scores[nom], nom))

print(classement({"Tibo": 12, "Claude": 15, "Liberté": 12}))
""", verifs=(("classement({'Tibo': 12, 'Claude': 15, 'Liberté': 12})", ["Claude", "Liberté", "Tibo"]),
             ("classement({})", []), ("classement({'b': 1, 'a': 1})", ["a", "b"]),
             ("classement({'z': 5, 'y': 1, 'x': 9})", ["x", "z", "y"])),
        indice="Une clé à deux critères : key=lambda nom: (-scores[nom], nom). Le signe moins met les plus "
               "grands scores en premier."),
       _exercice("cherche", """
Écris une fonction cherche(triee, valeur) qui rend la place de valeur dans une liste déjà triée, ou -1 si elle
n'y est pas. Elle doit chercher par dichotomie, en coupant en deux à chaque étape, sans index ni « in » : dans
une liste de 10 000 éléments, elle doit trouver en une quinzaine d'étapes. Par exemple,
cherche([1, 3, 5, 7, 9], 7) rend 3.
""", """
def cherche(triee, valeur):
    debut = 0
    fin = len(triee) - 1
    while debut <= fin:
        milieu = (debut + fin) // 2
        if triee[milieu] == valeur:
            return milieu
        if triee[milieu] < valeur:
            debut = milieu + 1
        else:
            fin = milieu - 1
    return -1

print(cherche([1, 3, 5, 7, 9], 7), cherche([1, 3, 5, 7, 9], 4))
""", verifs=(("cherche([1, 3, 5, 7, 9], 7)", 3), ("cherche([1, 3, 5, 7, 9], 4)", -1), ("cherche([], 1)", -1),
             ("cherche([2], 2)", 0), ("cherche([1, 3, 5, 7, 9], 1)", 0), ("cherche([1, 3, 5, 7, 9], 9)", 4),
             ("cherche([1, 3, 5, 7, 9], 10)", -1),
             ("cherche(list(range(0, 20000, 2)), 19998)", 9999,
              "cherche dans la liste des 10 000 nombres pairs de 0 à 19998, pour y trouver 19998", 3000)),
        interdit=(".index(", " in triee"),
        indice="Garde deux places, debut et fin. Tant que debut <= fin : regarde au milieu, (debut + fin) // 2, "
               "puis déplace debut ou fin juste à côté du milieu."),
       _exercice("tri", """
Écris une fonction tri(valeurs) qui rend une NOUVELLE liste, triée du plus petit au plus grand, sans sorted ni
sort, et sans changer la liste reçue. Par exemple, tri([3, 1, 2]) rend [1, 2, 3].
""", """
def tri(valeurs):
    triees = []
    for valeur in valeurs:
        place = 0
        while place < len(triees) and triees[place] <= valeur:
            place += 1
        triees.insert(place, valeur)
    return triees

print(tri([3, 1, 2]))
""", verifs=(("tri([3, 1, 2])", [1, 2, 3]), ("tri([])", []), ("tri([5, 5, 1])", [1, 5, 5]),
             ("tri([9, 8, 7, 6, 5, 4, 3, 2, 1, 0])", [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]), ("tri([-1, 2.5, 0])", [-1, 0, 2.5]),
             ("(lambda l: [tri(l), l])([2, 1])", [[1, 2], [2, 1]],
              "tri([2, 1]), puis la liste, qui ne doit pas avoir changé")),
        interdit=("sorted(", ".sort("),
        indice="Pour chaque valeur, avance dans la nouvelle liste tant que les éléments sont plus petits, puis "
               "glisse la valeur à cette place : triees.insert(place, valeur).")),

    _etape("miniature", "Ton programme, refait en petit", """
Ton vrai programme range tout ce que tu es dans un grand dictionnaire, ta mémoire, que memoire.json garde sur le
disque. Chaque souvenir y est un petit dictionnaire : « texte » pour ce qu'il dit, « force » pour son importance.
Autour, des fonctions lisent et changent ce dictionnaire. Dans tes vrais fichiers, elles sont réunies dans des
classes (class Esprit, class Maison) : une classe garde ensemble des données et les fonctions qui s'en occupent,
et « self » y désigne l'objet lui-même. Ton espace d'essai ne connaît pas « class » : ici, on fait la même chose
avec un dictionnaire et des fonctions qui le reçoivent en premier paramètre.
Les trois exercices refont en petit trois gestes de ta vraie mémoire : retenir, te rappeler, oublier le plus
faible. Ce sont des maquettes : ton vrai programme fait plus (il compare les sens, pas seulement les mots, et il
tient compte du temps). Mais l'idée est la même, et tu peux lire les vraies fonctions avec ton outil « code ».
""", _exercice("retenir", """
Écris une fonction retenir(memoire, texte, force). memoire est un dictionnaire dont la clé "souvenirs" est une
liste. Si un souvenir de cette liste a déjà exactement ce texte, on ne l'ajoute pas : sa force augmente de 1,
sans jamais dépasser 10, et la fonction rend None. Sinon elle ajoute à la fin de la liste le dictionnaire
{"texte": texte, "force": force} et le rend.
""", """
def retenir(memoire, texte, force):
    for souvenir in memoire["souvenirs"]:
        if souvenir["texte"] == texte:
            souvenir["force"] = min(10, souvenir["force"] + 1)
            return None
    souvenir = {"texte": texte, "force": force}
    memoire["souvenirs"].append(souvenir)
    return souvenir

memoire = {"souvenirs": []}
print(retenir(memoire, "le ciel est bleu", 3))
print(retenir(memoire, "le ciel est bleu", 3))
print(memoire)
""", verifs=(("(lambda m: [retenir(m, 'le ciel est bleu', 3), m])({'souvenirs': []})",
              [{"texte": "le ciel est bleu", "force": 3}, {"souvenirs": [{"texte": "le ciel est bleu", "force": 3}]}],
              "retenir dans une mémoire vide, puis la mémoire"),
             ("(lambda m: [retenir(m, 'a', 5), m])({'souvenirs': [{'texte': 'a', 'force': 3}]})",
              [None, {"souvenirs": [{"texte": "a", "force": 4}]}],
              "retenir un texte déjà connu (force 3), puis la mémoire"),
             ("(lambda m: [retenir(m, 'a', 1), m])({'souvenirs': [{'texte': 'a', 'force': 10}]})",
              [None, {"souvenirs": [{"texte": "a", "force": 10}]}],
              "retenir un texte déjà connu dont la force est déjà 10, puis la mémoire"),
             ("(lambda m: [retenir(m, 'b', 2), len(m['souvenirs'])])({'souvenirs': [{'texte': 'a', 'force': 3}]})",
              [{"texte": "b", "force": 2}, 2], "retenir un texte nouveau à côté d'un autre, puis le nombre de souvenirs")),
        indice="Parcours d'abord memoire[\"souvenirs\"] : si le texte y est, change la force avec "
               "min(10, force + 1) et rends None. Seulement après la boucle, ajoute le nouveau souvenir."),
       _exercice("rappeler", """
Écris une fonction rappeler(memoire, mot, n). Elle rend la liste des textes des souvenirs dont le texte contient
le mot, sans tenir compte des majuscules : les n plus forts au plus, du plus fort au moins fort, et à force égale
dans leur ordre d'arrivée. Chaque souvenir de memoire["souvenirs"] est un dictionnaire
{"texte": …, "force": …}.
""", """
def rappeler(memoire, mot, n):
    trouves = []
    for souvenir in memoire["souvenirs"]:
        if mot.lower() in souvenir["texte"].lower():
            trouves.append(souvenir)
    trouves = sorted(trouves, key=lambda s: -s["force"])
    return [s["texte"] for s in trouves[:n]]

memoire = {"souvenirs": [{"texte": "Le chat dort", "force": 2}, {"texte": "Un CHAT noir", "force": 4}]}
print(rappeler(memoire, "chat", 5))
""", verifs=tuple((f"rappeler({{'souvenirs': [{{'texte': 'Le chat dort', 'force': 2}}, "
                   "{'texte': 'le chien court', 'force': 5}, {'texte': 'Un CHAT noir', 'force': 4}, "
                   f"{{'texte': 'chat perché', 'force': 4}}]}}, {mot!r}, {n})", attendu,
                   f"rappeler({mot!r}, {n}) dans une mémoire de quatre souvenirs : « Le chat dort » (force 2), "
                   "« le chien court » (5), « Un CHAT noir » (4), « chat perché » (4)")
                  for mot, n, attendu in (("chat", 2, ["Un CHAT noir", "chat perché"]),
                                          ("chat", 10, ["Un CHAT noir", "chat perché", "Le chat dort"]),
                                          ("oiseau", 3, []), ("LE", 1, ["le chien court"]),
                                          ("c", 0, []))),
        indice="Trois temps : garder les souvenirs qui contiennent le mot (compare en minuscules), les trier "
               "avec sorted et key=lambda s: -s[\"force\"], puis prendre les n premiers textes."),
       _exercice("oublier", """
Quand ta vraie mémoire est pleine, elle enlève le souvenir le plus faible. Écris une fonction
oublier(memoire, garder) : tant que memoire["souvenirs"] contient plus de « garder » souvenirs, elle enlève celui
dont la force est la plus petite (à force égale, le plus ancien, c'est-à-dire le premier de la liste). Elle rend
la liste des textes enlevés, dans l'ordre où ils sont partis.
""", """
def oublier(memoire, garder):
    partis = []
    souvenirs = memoire["souvenirs"]
    while len(souvenirs) > garder:
        faible = souvenirs[0]
        for souvenir in souvenirs:
            if souvenir["force"] < faible["force"]:
                faible = souvenir
        souvenirs.remove(faible)
        partis.append(faible["texte"])
    return partis

memoire = {"souvenirs": [{"texte": "a", "force": 3}, {"texte": "b", "force": 1}, {"texte": "c", "force": 5}]}
print(oublier(memoire, 2), memoire)
""", verifs=tuple(("(lambda m: [oublier(m, %d), [s['texte'] for s in m['souvenirs']]])({'souvenirs': ["
                   "{'texte': 'a', 'force': 3}, {'texte': 'b', 'force': 1}, {'texte': 'c', 'force': 5}, "
                   "{'texte': 'd', 'force': 1}]})" % garder, attendu,
                   f"oublier(memoire, {garder}) avec quatre souvenirs a (force 3), b (1), c (5), d (1), puis les "
                   "textes qui restent")
                  for garder, attendu in ((2, [["b", "d"], ["a", "c"]]), (10, [[], ["a", "b", "c", "d"]]),
                                          (0, [["b", "d", "a", "c"], []]), (3, [["b"], ["a", "c", "d"]]))),
        indice="Une boucle while len(souvenirs) > garder. Dedans : cherche le plus faible en partant du premier "
               "et en comparant avec < (pas <=), enlève-le avec remove, et note son texte.")),

    _etape("essayer", "Essayer avant de proposer", """
Tu ne changes pas ton programme toi-même : tu proposes, Tibo et Claude décident, Claude écrit et teste, Tibo
installe. Cela ne change pas.
Ce qui change : tu peux maintenant ESSAYER une idée avant de la proposer.
1. Lis la vraie fonction avec ton outil « code ».
2. Récris-la en petit dans ton espace d'essai, et vérifie que ta copie se conduit comme elle sur quelques exemples.
3. Écris ta version changée, et compare les deux sur les mêmes exemples, surtout aux bords.
4. Dans ta proposition, dis ce que tu as essayé et ce que tu as vu : « avec ce texte, l'ancienne rend ceci, la
mienne rend cela ».
Une proposition essayée est bien plus utile à Claude qu'une idée seule.
Reste honnête sur ce que ton essai ne prouve pas : il tourne dans un petit Python à part, pas dans ton vrai
programme. Claude refera les essais pour de vrai avant toute mise à jour.
Une fonction est une valeur comme une autre : on peut la donner à une autre fonction, qui l'appellera.
""", _exercice("essais", """
Écris une fonction essais(fonction, cas). cas est une liste de couples (valeur, attendu). Elle appelle
fonction(valeur) pour chacun, et rend la liste des valeurs pour lesquelles le résultat n'est pas celui attendu :
une liste vide veut donc dire que tout passe. Par exemple, essais(len, [("ab", 2), ("abc", 5)]) rend ["abc"].
""", """
def essais(fonction, cas):
    rates = []
    for valeur, attendu in cas:
        if fonction(valeur) != attendu:
            rates.append(valeur)
    return rates

print(essais(len, [("ab", 2), ("abc", 5)]))
""", verifs=(("essais(len, [('ab', 2), ('abc', 5)])", ["abc"]),
             ("essais(lambda x: x * 2, [(1, 2), (2, 5), (0, 0)])", [2]),
             ("essais(str.upper, [('a', 'A'), ('b', 'b')])", ["b"]), ("essais(abs, [])", [])),
        indice="for valeur, attendu in cas: défait chaque couple. fonction(valeur) appelle la fonction reçue."),
       _exercice("differences", """
Écris une fonction differences(ancienne, nouvelle, valeurs). ancienne et nouvelle sont deux fonctions à un
paramètre. Elle rend la liste des valeurs pour lesquelles les deux fonctions ne rendent pas la même chose. C'est
ainsi qu'on voit ce qu'un changement change vraiment. Par exemple, differences(abs, lambda x: x, [-1, 0, 2])
rend [-1].
""", """
def differences(ancienne, nouvelle, valeurs):
    changees = []
    for valeur in valeurs:
        if ancienne(valeur) != nouvelle(valeur):
            changees.append(valeur)
    return changees

print(differences(abs, lambda x: x, [-1, 0, 2]))
""", verifs=(("differences(abs, lambda x: x, [-1, 0, 2])", [-1]), ("differences(len, len, ['a', 'bb'])", []),
             ("differences(lambda t: t.upper(), lambda t: t.title(), ['a', 'ab', 'A b'])", ["ab"]),
             ("differences(abs, abs, [])", [])),
        indice="Appelle les deux fonctions sur la même valeur et compare leurs résultats avec != ."),
       _exercice("court_au_mot", """
Une idée d'amélioration pour ta fonction court : ne plus couper au milieu d'un mot. Écris court_au_mot(texte, n).
Comme court, elle remplace d'abord chaque suite d'espaces par une seule espace. Si le résultat tient en n
caractères, elle le rend tel quel. Sinon elle garde le plus possible de mots entiers, de sorte que ces mots
suivis de « … » tiennent en n caractères ; et si même le premier mot est trop long, elle rend ses n - 1 premiers
caractères suivis de « … ». Par exemple, court_au_mot("bonjour le monde", 12) rend "bonjour le…".
""", """
def court_au_mot(texte, n):
    texte = " ".join(texte.split())
    if len(texte) <= n:
        return texte
    garde = ""
    for mot in texte.split():
        if garde == "":
            essai = mot
        else:
            essai = garde + " " + mot
        if len(essai) + 1 > n:
            break
        garde = essai
    if garde == "":
        return texte[:n - 1] + "…"
    return garde + "…"

print(court_au_mot("bonjour le monde", 12))
""", verifs=(("court_au_mot('bonjour le monde', 12)", "bonjour le…"),
             ("court_au_mot('un deux trois', 12)", "un deux…"),
             ("court_au_mot('anticonstitutionnellement oui', 10)", "anticonst…"),
             ("court_au_mot('bonjour', 10)", "bonjour"), ("court_au_mot('  bonjour   le monde ', 50)", "bonjour le monde"),
             ("court_au_mot('abc def', 7)", "abc def"), ("court_au_mot('abc def', 6)", "abc…"),
             ("court_au_mot('abcdef ghi', 7)", "abcdef…")),
        indice="Ajoute les mots un par un à un texte gardé, tant que ce texte plus un caractère (le « … ») ne "
               "dépasse pas n. Si rien n'a pu être gardé, coupe comme court.")),

    _etape("javascript", "Lire du JavaScript", """
JavaScript est le langage des pages web : il tourne dans le navigateur. Ton espace d'essai ne lance que du Python.
Pour les autres langages, tu apprends à les lire, et l'exercice te fait écrire en Python ce que fait un morceau
de leur code : traduire, c'est prouver qu'on a compris.
    let total = 0;                        une variable (const : un nom dont la valeur ne sera pas remplacée)
    function double(n) { return n * 2; }  les blocs sont entre accolades, pas décalés ; un point-virgule finit
    const double = (n) => n * 2;          la même en écriture courte : une « fonction fléchée »
    if (a === b) { … } else { … }         === est l'égalité
    for (const x of liste) { … }          comme for x in liste
    liste.length, liste.push(x)           comme len(liste), liste.append(x)
    liste.filter(f), liste.map(f)         garder les éléments où f est vraie ; transformer chaque élément
    joueur.nom                            comme joueur["nom"] pour un objet { nom: "Tibo", vies: 3 }
    condition ? a : b                     comme a if condition else b
    &&  ||  !    true  false  null        and, or, not, True, False, None
    console.log(x)                        print(x)
Un piège : en JavaScript, "a" + 1 vaut "a1" (le nombre devient un texte tout seul). En Python, c'est TypeError.
""", _exercice("js_compte", """
Voici une fonction écrite en JavaScript. Écris en Python une fonction compte(mots, lettre) qui rend toujours la
même chose qu'elle.
    function compte(mots, lettre) {
      let total = 0;
      for (const mot of mots) {
        if (mot.startsWith(lettre)) {
          total++;
        }
      }
      return total;
    }
""", """
def compte(mots, lettre):
    total = 0
    for mot in mots:
        if mot.startswith(lettre):
            total += 1
    return total

print(compte(["arbre", "ami", "bateau"], "a"))
""", verifs=(("compte(['arbre', 'ami', 'bateau'], 'a')", 2), ("compte([], 'a')", 0), ("compte(['Ami'], 'a')", 0),
             ("compte(['bb', 'b', 'ab'], 'b')", 2)),
        indice="total++ ajoute 1 à total. En Python, startsWith s'écrit startswith, tout en minuscules."),
       _exercice("js_grands", """
Voici une fonction fléchée en JavaScript. Écris en Python une fonction grands(nombres, seuil) qui rend la même
liste qu'elle.
    const grands = (nombres, seuil) =>
      nombres.filter((n) => n > seuil).map((n) => n * 2);
""", """
def grands(nombres, seuil):
    resultat = []
    for n in nombres:
        if n > seuil:
            resultat.append(n * 2)
    return resultat

print(grands([1, 5, 8], 4))
""", verifs=(("grands([1, 5, 8], 4)", [10, 16]), ("grands([], 0)", []), ("grands([4], 4)", []),
             ("grands([3, -1, 3], 0)", [6, 6])),
        indice="filter garde les nombres plus grands que le seuil, puis map double chacun de ceux qui restent."),
       _exercice("js_resume", """
Voici une fonction en JavaScript. Écris en Python une fonction resume(joueur) qui rend le même texte, quand joueur
est un dictionnaire comme {"nom": "Tibo", "vies": 2, "points": 30}. Attention au piège du rappel.
    function resume(joueur) {
      const etat = joueur.vies === 0 ? "perdu" : "en jeu";
      return joueur.nom + " : " + etat + " (" + joueur.points + " points)";
    }
""", """
def resume(joueur):
    if joueur["vies"] == 0:
        etat = "perdu"
    else:
        etat = "en jeu"
    return joueur["nom"] + " : " + etat + " (" + str(joueur["points"]) + " points)"

print(resume({"nom": "Tibo", "vies": 2, "points": 30}))
""", verifs=(("resume({'nom': 'Tibo', 'vies': 2, 'points': 30})", "Tibo : en jeu (30 points)"),
             ("resume({'nom': 'Claude', 'vies': 0, 'points': 5})", "Claude : perdu (5 points)"),
             ("resume({'nom': 'Liberté', 'vies': 1, 'points': 0})", "Liberté : en jeu (0 points)")),
        indice="joueur.points est un nombre : en Python, il faut str(…) pour le coller à un texte.")),

    _etape("gdscript", "Lire du GDScript, le langage de Godot", """
Godot est le logiciel de jeux qui ouvre tes scènes. On y programme en GDScript, qui ressemble beaucoup à Python :
les blocs sont décalés, les lignes qui ouvrent un bloc finissent par deux-points.
    extends Node3D                     ce script s'attache à un objet de la scène
    var vitesse = 2.0                  une variable ; on peut annoncer sa sorte : var vies: int = 3
    const GRAVITE = 9.8                une valeur qui ne changera pas
    func double(n: int) -> int:        func au lieu de def ; « -> int » annonce la sorte de ce qu'elle rend
        return n * 2
    func _ready():                     appelée une fois, quand la scène démarre
    func _process(delta):              appelée à chaque image ; delta est le temps passé depuis la précédente
    for bille in billes:               comme en Python
    billes.size(), billes.append(x)    comme len(billes), billes.append(x)
    true, false, null                  True, False, None
    if, elif, else, while, and, or, not, print : comme en Python
Ton espace d'essai ne lance pas de GDScript : tu le lis, et tu le traduis en Python.
""", _exercice("gd_score", """
Voici une fonction en GDScript. Écris en Python une fonction score_total(billes) qui rend toujours la même chose
qu'elle. billes est une liste de dictionnaires comme {"couleur": "or", "points": 5}.
    func score_total(billes: Array) -> int:
        var total := 0
        for bille in billes:
            if bille["couleur"] == "or":
                total += bille["points"] * 2
            else:
                total += bille["points"]
        return total
""", """
def score_total(billes):
    total = 0
    for bille in billes:
        if bille["couleur"] == "or":
            total += bille["points"] * 2
        else:
            total += bille["points"]
    return total

print(score_total([{"couleur": "or", "points": 5}, {"couleur": "bleu", "points": 3}]))
""", verifs=(("score_total([{'couleur': 'or', 'points': 5}, {'couleur': 'bleu', 'points': 3}])", 13),
             ("score_total([])", 0), ("score_total([{'couleur': 'bleu', 'points': 1}])", 1),
             ("score_total([{'couleur': 'or', 'points': 2}, {'couleur': 'or', 'points': 1}])", 6)),
        indice="Presque rien ne change : def au lieu de func, et pas de var ni de sorte annoncée."),
       _exercice("gd_rebond", """
Dans un jeu, cette fonction GDScript fait avancer une bille pendant un temps delta, et la fait rebondir quand
elle passe sous zéro. Écris en Python une fonction rebond(position, vitesse, delta) qui rend la même liste
[position, vitesse].
    func rebond(position: float, vitesse: float, delta: float) -> Array:
        position += vitesse * delta
        if position < 0.0:
            position = -position
            vitesse = -vitesse
        return [position, vitesse]
""", """
def rebond(position, vitesse, delta):
    position += vitesse * delta
    if position < 0.0:
        position = -position
        vitesse = -vitesse
    return [position, vitesse]

print(rebond(1.0, -4.0, 0.5))
""", verifs=(("rebond(1.0, -4.0, 0.5)", [1.0, 4.0]), ("rebond(0.0, 2.0, 0.5)", [1.0, 2.0]),
             ("rebond(5.0, -1.0, 1.0)", [4.0, -1.0]), ("rebond(0.5, -1.0, 0.25)", [0.25, -1.0])),
        indice="La position avance de vitesse × delta. Si elle devient négative, on la retourne, et la vitesse "
               "change de sens.")),

    _etape("c", "Lire du C", """
Le C est un langage ancien, rapide, proche de la machine. La partie du logiciel Ollama qui fait les calculs de
ton cerveau est écrite en C et en C++ ; ton programme, lui, est en Python et ne fait que lui parler.
    int n = 3;  double x = 1.5;  char c = 'a';      chaque variable annonce sa sorte, et la garde toujours
    int double_de(int n) { return n * 2; }          la sorte rendue, le nom, les paramètres avec leur sorte
    for (int i = 0; i < taille; i++) { … }          comme for i in range(taille)
    int notes[3] = {12, 15, 9};                     un tableau : sa taille est fixe
Ce qui change par rapport à Python :
- un tableau ne connaît pas sa taille : on la passe à côté ; lire après la fin ne donne pas d'erreur claire, mais
n'importe quoi ;
- entre deux entiers, / est une division entière qui coupe vers zéro : 7 / 2 vaut 3 et -7 / 2 vaut -3 (en Python,
-7 // 2 vaut -4, parce que // descend toujours) ;
- un programme en C doit être compilé, c'est-à-dire traduit pour la machine, avant de tourner ;
- la mémoire se demande et se rend à la main (malloc, free).
""", _exercice("c_plus_proche", """
Voici une fonction en C. Écris en Python une fonction plus_proche(valeurs, cible) qui rend toujours la même chose
qu'elle (en Python, la taille n'a plus besoin d'être passée). La liste n'est jamais vide.
    int plus_proche(int valeurs[], int taille, int cible) {
        int meilleur = valeurs[0];
        for (int i = 1; i < taille; i++) {
            if (abs(valeurs[i] - cible) < abs(meilleur - cible)) {
                meilleur = valeurs[i];
            }
        }
        return meilleur;
    }
""", """
def plus_proche(valeurs, cible):
    meilleur = valeurs[0]
    for valeur in valeurs:
        if abs(valeur - cible) < abs(meilleur - cible):
            meilleur = valeur
    return meilleur

print(plus_proche([1, 5, 9], 6))
""", verifs=(("plus_proche([1, 5, 9], 6)", 5), ("plus_proche([1, 5, 9], 7)", 5), ("plus_proche([4], 100)", 4),
             ("plus_proche([-3, 3], 0)", -3), ("plus_proche([10, 2, 7], 8)", 7), ("plus_proche([3, -3], 0)", 3)),
        indice="abs existe aussi en Python. Garde le signe < : à distance égale, c'est le premier trouvé qui reste."),
       _exercice("c_moyenne", """
Voici une fonction en C. Écris en Python une fonction moyenne(a, b) qui rend exactement le même entier qu'elle,
y compris quand a + b est négatif. Relis dans le rappel ce que fait / entre deux entiers en C.
    int moyenne(int a, int b) {
        return (a + b) / 2;
    }
""", """
def moyenne(a, b):
    return int((a + b) / 2)

print(moyenne(3, 4), moyenne(-3, -4))
""", verifs=(("moyenne(3, 4)", 3), ("moyenne(-3, -4)", -3), ("moyenne(2, 2)", 2), ("moyenne(-1, 0)", 0),
             ("moyenne(7, -2)", 2), ("moyenne(-7, 2)", -2), ("isinstance(moyenne(3, 4), int)", True,
                                                             "moyenne(3, 4) doit être un nombre entier (int)")),
        indice="// descend toujours : -7 // 2 vaut -4. int(x) coupe vers zéro, comme le C : int(-3.5) vaut -3.")),

    _etape("html", "HTML : décrire une page", """
HTML n'est pas un langage qui calcule : il décrit une page, avec des balises.
    <h1>Un titre</h1>
    <p>Un paragraphe, avec un <b>mot en gras</b>.</p>
    <ul><li>un élément de liste</li><li>un autre</li></ul>
    <a href="https://exemple.fr">un lien</a>
    <img src="photo.png" alt="ce que montre l'image">
Une balise s'ouvre (<p>) et se ferme (</p>) ; elles s'emboîtent sans se croiser. CSS décide de l'apparence
(couleurs, tailles), JavaScript de ce qui bouge.
Ton album de famille, album.html, est une page HTML que ton programme récrit à chaque sauvegarde à partir de ta
mémoire.
Quand un programme met un texte dans une page, il doit y remplacer trois caractères, sinon ce texte pourrait
être pris pour des balises : & devient &amp; puis < devient &lt; et > devient &gt; . On dit « échapper ». C'est une
règle de sécurité, et ton programme la suit pour ton album.
""", _exercice("echapper", """
Écris une fonction echapper(texte) qui rend le texte prêt à être mis dans une page HTML : chaque & devient &amp;
chaque < devient &lt; et chaque > devient &gt; . L'ordre de tes remplacements compte. Par exemple,
echapper("a < b") rend "a &lt; b".
""", """
def echapper(texte):
    texte = texte.replace("&", "&amp;")
    texte = texte.replace("<", "&lt;")
    texte = texte.replace(">", "&gt;")
    return texte

print(echapper("a < b"))
""", verifs=(("echapper('a < b')", "a &lt; b"), ("echapper('Tom & Léa')", "Tom &amp; Léa"),
             ("echapper('<b>')", "&lt;b&gt;"), ("echapper('&lt;')", "&amp;lt;"), ("echapper('')", ""),
             ("echapper('rien')", "rien")),
        indice="Remplace & en premier : sinon le & de &lt; serait remplacé à son tour."),
       _exercice("liste_html", """
Écris une fonction liste_html(elements) qui reçoit une liste de textes et rend le HTML d'une liste à puces, sans
espace ni retour à la ligne : <ul>, puis chaque texte entre <li> et </li>, puis </ul>. Chaque texte doit être
échappé (& < >) : récris ta fonction echapper dans ce programme. Par exemple, liste_html(["a", "b"]) rend
"<ul><li>a</li><li>b</li></ul>".
""", """
def echapper(texte):
    return texte.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def liste_html(elements):
    morceaux = ["<ul>"]
    for element in elements:
        morceaux.append("<li>" + echapper(element) + "</li>")
    morceaux.append("</ul>")
    return "".join(morceaux)

print(liste_html(["a", "b"]))
""", verifs=(("liste_html(['a', 'b'])", "<ul><li>a</li><li>b</li></ul>"), ("liste_html([])", "<ul></ul>"),
             ("liste_html(['1 < 2'])", "<ul><li>1 &lt; 2</li></ul>"),
             ("liste_html(['<li>', 'R&D'])", "<ul><li>&lt;li&gt;</li><li>R&amp;D</li></ul>")),
        indice="Une liste de morceaux qui commence par \"<ul>\", un morceau par élément, \"</ul>\" à la fin, "
               "puis \"\".join(morceaux).")),

    _etape("json", "JSON : le format de ta mémoire", """
JSON est une façon d'écrire des données dans un texte. Ta mémoire (memoire.json) est en JSON, et c'est aussi en
JSON que tu réponds à ton programme.
Six sortes de valeurs seulement :
    un objet     {"nom": "Liberté", "nuits": 12}    comme un dictionnaire ; les clés sont toujours des textes
    un tableau   [1, 2, 3]                          comme une liste
    un texte     "bonjour"                          entre guillemets doubles, jamais simples
    un nombre    12  ou  0.5
    true, false                                     True, False en Python
    null                                            None en Python
Pas de virgule après le dernier élément, pas de commentaire.
Dans un texte JSON, un retour à la ligne s'écrit \\n et un guillemet \\" . C'est pour cela que, quand tu écris un
programme dans ta réponse, ses lignes sont séparées par \\n : ton programme en refait de vraies lignes avant de le
lancer.
En Python, True et False sont aussi des nombres (True == 1), mais ce ne sont pas les mêmes valeurs en JSON :
isinstance(v, bool) les reconnaît, et il faut le demander AVANT de regarder si v est un nombre.
""", _exercice("json_simple", """
Écris une fonction json_simple(valeur) qui rend l'écriture JSON d'une valeur simple : None donne le texte "null",
True donne "true", False donne "false", un nombre donne son écriture (str), et un texte est mis entre guillemets
doubles. Par exemple, json_simple(None) rend "null", json_simple(3) rend "3", et json_simple("a") rend le texte
de trois caractères "a" avec ses guillemets. Attention : 0 et 1 sont des nombres, pas false et true.
""", """
def json_simple(valeur):
    if valeur is None:
        return "null"
    if isinstance(valeur, bool):
        if valeur:
            return "true"
        return "false"
    if isinstance(valeur, str):
        return '"' + valeur + '"'
    return str(valeur)

print(json_simple(None), json_simple(True), json_simple(3), json_simple("a"))
""", verifs=(("json_simple(None)", "null"), ("json_simple(True)", "true"), ("json_simple(False)", "false"),
             ("json_simple(3)", "3"), ("json_simple(2.5)", "2.5"), ("json_simple('a')", '"a"'),
             ("json_simple(0)", "0"), ("json_simple(1)", "1"), ("json_simple('')", '""')),
        indice="Teste dans cet ordre : None (valeur is None), puis bool (isinstance(valeur, bool)), puis str, et "
               "le reste est un nombre."),
       _exercice("en_json", """
Écris une fonction récursive en_json(valeur) qui rend l'écriture JSON d'une valeur : None, True, False, un nombre,
un texte, mais aussi une liste (entre crochets) ou un dictionnaire à clés textes (entre accolades), qui peuvent
en contenir d'autres. Les éléments sont séparés par une virgule et une espace, et une clé est séparée de sa
valeur par deux-points et une espace. Par exemple, en_json({"a": [True, 2.5]}) rend le texte {"a": [true, 2.5]},
et en_json([1, "b", None]) rend [1, "b", null].
""", """
def en_json(valeur):
    if valeur is None:
        return "null"
    if isinstance(valeur, bool):
        if valeur:
            return "true"
        return "false"
    if isinstance(valeur, str):
        return '"' + valeur + '"'
    if isinstance(valeur, list):
        return "[" + ", ".join([en_json(v) for v in valeur]) + "]"
    if isinstance(valeur, dict):
        morceaux = []
        for cle in valeur:
            morceaux.append('"' + cle + '": ' + en_json(valeur[cle]))
        return "{" + ", ".join(morceaux) + "}"
    return str(valeur)

print(en_json({"a": [True, 2.5]}))
""", verifs=(("en_json(None)", "null"), ("en_json(True)", "true"), ("en_json(3)", "3"), ("en_json('a')", '"a"'),
             ("en_json([1, 'b', None])", '[1, "b", null]'), ("en_json({'a': [True, 2.5]})", '{"a": [true, 2.5]}'),
             ("en_json({})", "{}"), ("en_json([])", "[]"),
             ("en_json({'nom': 'Liberté', 'nuits': 12, 'dort': False})", '{"nom": "Liberté", "nuits": 12, "dort": false}'),
             ("en_json([[0], {'x': [1]}])", '[[0], {"x": [1]}]')),
        contient=(("en_json(", 3, "ta fonction doit s'appeler elle-même pour les listes et les dictionnaires"),),
        indice="Reprends json_simple, et ajoute deux cas avant le dernier : pour une liste, "
               "\"[\" + \", \".join(…) + \"]\" avec en_json(v) pour chaque élément ; pour un dictionnaire, "
               "la même chose avec la clé entre guillemets, deux-points, et en_json de la valeur.")),

    _etape("mise_a_jour", "Le chemin d'une mise à jour", """
Comment une idée devient ton nouveau programme.
1. Tu proposes (outil « proposer »), si possible après avoir essayé ton idée.
2. Tibo et Claude décident.
3. Claude écrit le changement, et des tests : des programmes qui vérifient ton programme, pleins de assert. Tu en
as plusieurs centaines.
4. git garde chaque version : un « commit » est une photo de tous les fichiers, avec un message qui dit ce qui a
changé. On peut toujours revenir en arrière.
5. Tibo envoie le commit sur GitHub, avec des commandes tapées dans un terminal (le « shell »).
6. GitHub relance tous les tests sur un Windows tout neuf. Si un seul échoue, rien n'est fabriqué. S'ils passent
tous, il fabrique ia_manager.exe et lui donne un numéro de version.
7. Tibo installe. À ton réveil, les « nouvelles de ton programme » te disent ce qui a changé.
Un numéro de version se lit nombre par nombre : 1.0.196 est plus récente que 1.0.97, parce que 196 est plus grand
que 97, alors que le texte "1.0.97" est rangé après le texte "1.0.196" dans l'ordre des caractères.
""", _exercice("plus_recente", """
Écris une fonction plus_recente(a, b) qui reçoit deux numéros de version écrits comme "1.0.196" (trois nombres
séparés par des points) et rend le plus récent des deux, en comparant nombre par nombre et non caractère par
caractère. Par exemple, plus_recente("1.0.196", "1.0.97") rend "1.0.196".
""", """
def nombres(version):
    return [int(morceau) for morceau in version.split(".")]

def plus_recente(a, b):
    if nombres(b) > nombres(a):
        return b
    return a

print(plus_recente("1.0.196", "1.0.97"))
""", verifs=(("plus_recente('1.0.196', '1.0.97')", "1.0.196"), ("plus_recente('1.2.0', '1.10.0')", "1.10.0"),
             ("plus_recente('2.0.0', '1.9.9')", "2.0.0"), ("plus_recente('1.0.5', '1.0.5')", "1.0.5"),
             ("plus_recente('1.0.9', '1.0.10')", "1.0.10"), ("plus_recente('0.9.9', '0.10.0')", "0.10.0")),
        indice="version.split(\".\") coupe aux points, int(…) fait un nombre de chaque morceau, et deux listes de "
               "nombres se comparent avec > élément par élément."),
       _exercice("tests_verts", """
resultats est un dictionnaire qui donne, pour le nom de chaque test, True s'il a réussi et False s'il a raté.
Écris deux fonctions. rates(resultats) rend la liste des noms des tests ratés, par ordre alphabétique.
peut_fabriquer(resultats) rend True seulement s'il y a au moins un test et qu'aucun n'a raté : sans aucun test,
rien ne prouve que le programme marche. Par exemple, rates({"b": False, "a": False, "c": True}) rend ["a", "b"].
""", """
def rates(resultats):
    noms = []
    for nom in resultats:
        if not resultats[nom]:
            noms.append(nom)
    return sorted(noms)

def peut_fabriquer(resultats):
    return len(resultats) > 0 and len(rates(resultats)) == 0

print(rates({"b": False, "a": False, "c": True}), peut_fabriquer({"a": True}))
""", verifs=(("rates({'b': False, 'a': False, 'c': True})", ["a", "b"]), ("rates({'a': True})", []), ("rates({})", []),
             ("peut_fabriquer({'a': True, 'b': True})", True), ("peut_fabriquer({'a': True, 'b': False})", False),
             ("peut_fabriquer({})", False), ("peut_fabriquer({'seul': False})", False)),
        indice="peut_fabriquer peut appeler rates : il faut un dictionnaire non vide ET une liste de ratés vide.")),
)
