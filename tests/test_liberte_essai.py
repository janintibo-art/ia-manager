"""L'espace d'essai de Liberté (v192) : pareil au vrai Python sur des programmes écrits par Claude, et fermé.

Trois sortes d'essais. Les mêmes programmes donnent le même résultat ici et dans le vrai Python (qui ne les exécute
que dans ce fichier de tests : ce sont des programmes de Claude, jamais ceux de Liberté). Les programmes qui
cherchent à sortir de l'espace d'essai sont tous refusés. Ceux qui cherchent à l'épuiser sont tous arrêtés.
"""
import ast
import io
import os
import random
import tempfile
import time
import tracemalloc
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from src.backend import liberte_essai as essai
from src.backend import liberte_essai_fonctions as fonctions
from src.backend import liberte_essai_gardien as gardien

# Ces programmes affichent la même chose dans l'espace d'essai et dans le vrai Python.
MEMES_RESULTATS = [
    'print(1 + 2 * 3, 7 // 2, 7 % 2, 7 / 2, 2 ** 10, -7 // 2, -7 % 3, 1e3, 0.1 + 0.2)',
    ('print(10 / 4, 10 // 4, 10 % 4, divmod(10, 4), abs(-3.5), round(2.567, 2), round(2.5), '
     'round(3.5), pow(2, 8), pow(2, 8, 5))'),
    'print(2 ** 200)\nprint(2 ** -1, 2.0 ** 0.5, 10 ** 20 // 3, 1_000_000)',
    ("print(int('42') + 1, int(3.9), int(-3.9), float('2.5') * 2, int('ff', 16), str(12) + '3', "
     "bool(0), bool('a'), int(True))"),
    ('v = 1\n'
     "print(3 == 3.0, 1 < 2 < 3, 1 < 2 > 5, 3 != 4, not True, True and 5, 0 or 'x', None is None, "
     'v is not None)'),
    'print(7 & 3, 7 | 8, 7 ^ 2, ~5, 1 << 4, 256 >> 2, bin(10), hex(255), oct(8))',
    'x = 5\nx += 2\nx *= 3\nx -= 1\nx //= 2\nx **= 2\nx %= 7\nprint(x)\ny = 2.0\ny /= 4\nprint(y)',
    "print(max(3, 9, 2), min([4, 1, 7]), sum([1, 2, 3]), sum([0.5, 0.25], 1), max('abc'), min(5, 2.5))",
    "print(float('inf') > 10 ** 100, -0.0, 1e-7, 123456789.123456789, 1 / 3, 2 / 3, 100.0, 1.5e300 * 1e10)",
    "s = 'Bonjour le monde'\nprint(s.upper(), s.lower(), len(s), s[0], s[-1], s[3:7], s[::-1], s[::2])",
    ("s = '  du texte, encore du texte  '\n"
     "print(s.strip(), '|' + s.rstrip() + '|', s.split(), s.strip().split(', '), "
     "s.count('texte'), s.find('encore'), s.find('zzz'))"),
    ("print('a,b,c'.split(','), '-'.join(['x', 'y', 'z']), 'chat'.replace('c', 'r'), "
     "'abc'.startswith('ab'), 'abc'.endswith('x'), 'été'.capitalize(), 'bonjour monde'.title())"),
    ("print('12'.isdigit(), 'a1'.isalpha(), 'A'.isupper(), 'abc' < 'abd', 'a' in 'chat', 'ch' not "
     "in 'chat', 'ab' * 3, 'x' + 'y')"),
    ("nom, age = 'Liberté', 1\n"
     "print(f'{nom} a {age} an, {age * 12} mois, pi vaut {3.14159:.2f}, {nom!r}, {age:03d}, "
     "{nom:>10}|{nom:<10}|{nom:^11}|')"),
    "x = 1234567.891\nprint(f'{x:,.2f} {x:e} {x:10.1f}| {255:x} {255:b} {0.25:%} {42:+d} {x=}')",
    ("print('{} et {}'.format(1, 'deux'), '{0}{1}{0}'.format('a', 'b'), '{n:.1f} "
     "{m}'.format(n=2.55, m=[1]), '{:>5}|'.format('ab'))"),
    ("for c in 'abc':\n"
     '    print(c, ord(c), chr(ord(c) + 1))\n'
     "print(list('abc'), sorted('cab'), ''.join(reversed('abc')))"),
    ("print(str(3.0), str([1, 'a', None, True]), repr('a\\nb'), str({'a': (1, 2)}), repr(1.0), "
     'str(None), \'a\\tb\', "l\'été")'),
    ("s = 'ligne 1\\nligne 2\\n\\nligne 4'\n"
     "print(s.splitlines(), s.split('\\n'), 'a b  c'.split(' '), 'abc'.partition('b'), "
     "'x'.zfill(3), 'ab'.center(6, '*'), 'ab'.ljust(4) + '|')"),
    ('l = [3, 1, 2]\n'
     'l.append(5)\n'
     'l.insert(0, 9)\n'
     'l.extend([7, 8])\n'
     'print(l, len(l), l[1:3], l[-2:], l[::-1])\n'
     'l.sort()\n'
     'print(l)\n'
     'l.reverse()\n'
     'print(l, l.pop(), l.pop(0), l)\n'
     'l.remove(7)\n'
     'print(l, l.index(5), l.count(3))'),
    ('l = [1, 2, 3]\n'
     'm = l\n'
     'm.append(4)\n'
     'n = l.copy()\n'
     'n.append(5)\n'
     'print(l, m, n, l is m, l == [1, 2, 3, 4], l + [0], l * 2, [0] * 3, 3 in l, 9 not in l)'),
    ('l = [5, 3, 8]\n'
     'l[0] = 1\n'
     'l[1:2] = [7, 7]\n'
     'del l[-1]\n'
     'print(l)\n'
     'l += [9]\n'
     'l *= 2\n'
     'print(l, sorted(l), sorted(l, reverse=True), l)'),
    ("t = (1, 'a', 2.5)\n"
     'a, b, c = t\n'
     "print(a, b, c, t[0], len(t), t + (4,), (1,), (), t.count(1), t.index('a'), tuple([1, 2]), "
     'list((1, 2)))'),
    ('a, b = 1, 2\n'
     'a, b = b, a\n'
     'print(a, b)\n'
     'premier, *reste = [1, 2, 3, 4]\n'
     "*debut, dernier = 'abc'\n"
     'x, (y, z) = 1, (2, 3)\n'
     'print(premier, reste, debut, dernier, x, y, z)'),
    ('carres = [n * n for n in range(6)]\n'
     'pairs = [n for n in carres if n % 2 == 0]\n'
     'couples = [(a, b) for a in range(3) for b in range(a)]\n'
     "print(carres, pairs, couples, [[0] * 2 for _ in range(2)], [c.upper() for c in 'ab'])"),
    ("mots = ['poire', 'kiwi', 'banane', 'fig']\n"
     'print(sorted(mots), sorted(mots, key=len), sorted(mots, key=lambda m: (len(m), m), '
     'reverse=True), max(mots, key=len), min(mots, key=len))'),
    ('l = [[1, 2], [3, 4]]\n'
     'print(l[1][0], [x for ligne in l for x in ligne], [sum(ligne) for ligne in l], l == [[1, '
     '2], [3, 4]], [1, 2] < [1, 3], (1, 2) == (1, 2), [1, 2] == (1, 2))'),
    ('print(list(range(5)), list(range(2, 10, 3)), list(range(5, 0, -1)), len(range(10)), '
     'range(10)[3], 3 in range(5), 7 in range(0, 10, 2), list(range(0)), range(1, 4))'),
    ("for i, x in enumerate(['a', 'b']):\n"
     '    print(i, x)\n'
     "for a, b in zip([1, 2, 3], 'xy'):\n"
     '    print(a, b)\n'
     "print(list(enumerate('ab', 1)), list(zip('ab', [1, 2], [True, False])), list(map(str, [1, "
     '2])), list(filter(lambda n: n > 1, [1, 2, 3])))'),
    ("print(any([0, '', 3]), all([1, 'a', []]), any([]), all([]), any(x > 2 for x in [1, 2, 3]), "
     'sum(x * x for x in range(4)), list(reversed([1, 2, 3])), max([1, 5, 2], key=lambda v: -v), '
     'min([], default=0))'),
    ("d = {'a': 1, 'b': 2}\n"
     "d['c'] = 3\n"
     "d['a'] += 10\n"
     "print(d, len(d), d['a'], d.get('z'), d.get('z', 0), 'a' in d, 'z' in d, list(d), "
     'list(d.keys()), list(d.values()), list(d.items()))'),
    ("d = {'x': 1}\n"
     "print(d.pop('x'), d, d.setdefault('y', []), d)\n"
     "d['y'].append(1)\n"
     "d.update({'z': 2}, w=3)\n"
     "print(d, sorted(d), {k: v for k, v in d.items() if k != 'y'})\n"
     "del d['z']\n"
     "print(d, dict(a=1), dict([('k', 'v')]), {**d, 'n': 0})"),
    ('compte = {}\n'
     "for lettre in 'abracadabra':\n"
     '    compte[lettre] = compte.get(lettre, 0) + 1\n'
     'for lettre in sorted(compte, key=lambda c: (-compte[c], c)):\n'
     '    print(lettre, compte[lettre])'),
    ("notes = {'Ana': [12, 15], 'Bob': [8]}\n"
     'for nom, liste in notes.items():\n'
     '    print(nom, sum(liste) / len(liste))\n'
     "print({(1, 2): 'a'}[(1, 2)], {1: 'a', 1.0: 'b', True: 'c'}, {n: n * n for n in range(3)})"),
    ('e = {3, 1, 2, 3}\n'
     'e.add(5)\n'
     'e.discard(1)\n'
     'print(sorted(e), len(e), 2 in e, {1, 2} | {2, 3} == {1, 2, 3}, sorted({1, 2} & {2, 3}), '
     "sorted({1, 2} - {2}), sorted({1, 2} ^ {2, 3}), sorted(set('hello')), set() == set([]))"),
    ('a = {1, 2, 3}\n'
     'print(a.issubset({1, 2, 3, 4}), a.issuperset({1}), sorted(a.union([9])), '
     'sorted(a.intersection([2, 3, 4])), sorted(a.difference({1})), sorted({x % 3 for x in '
     'range(10)}), {1, 2} == {2, 1}, {1} < {1, 2})'),
    ('for n in [5, -2, 0]:\n'
     '    if n > 0:\n'
     "        print('positif')\n"
     '    elif n < 0:\n'
     "        print('négatif')\n"
     '    else:\n'
     "        print('nul')\n"
     "print('oui' if 3 > 2 else 'non')"),
    ('i = 0\n'
     'while i < 5:\n'
     '    i += 1\n'
     '    if i == 2:\n'
     '        continue\n'
     '    if i == 4:\n'
     '        break\n'
     '    print(i)\n'
     'else:\n'
     "    print('jamais')\n"
     'for j in range(2):\n'
     '    pass\n'
     'else:\n'
     "    print('fini', j)"),
    ('total = 0\n'
     'for i in range(1, 11):\n'
     '    if i % 2:\n'
     '        continue\n'
     '    total += i\n'
     'print(total)\n'
     'n, pas = 27, 0\n'
     'while n != 1:\n'
     '    n = n // 2 if n % 2 == 0 else 3 * n + 1\n'
     '    pas += 1\n'
     'print(pas)'),
    ('for i in range(3):\n'
     '    for j in range(3):\n'
     '        if j == 2:\n'
     '            break\n'
     '        print(i, j)\n'
     'x = None\n'
     'if not x:\n'
     "    print('vide')\n"
     "if [] or {} or '' or 0:\n"
     "    print('non')\n"
     "print([] or 'défaut', 0 and 1)"),
    ('def aire(largeur, hauteur=2):\n'
     '    return largeur * hauteur\n'
     'print(aire(3), aire(3, 4), aire(hauteur=5, largeur=2), aire(*[2, 3]))\n'
     'def rien():\n'
     '    pass\n'
     'print(rien())'),
    ('def somme(*nombres):\n'
     '    total = 0\n'
     '    for n in nombres:\n'
     '        total += n\n'
     '    return total\n'
     'print(somme(), somme(1, 2, 3))\n'
     'def deux():\n'
     '    return 1, 2\n'
     'a, b = deux()\n'
     'print(a, b, deux())'),
    ('def fib(n):\n'
     '    return n if n < 2 else fib(n - 1) + fib(n - 2)\n'
     'print([fib(i) for i in range(12)])\n'
     'def fact(n):\n'
     '    if n == 0:\n'
     '        return 1\n'
     '    return n * fact(n - 1)\n'
     'print(fact(25))'),
    ('def compteur():\n'
     '    n = 0\n'
     '    def plus():\n'
     '        nonlocal n\n'
     '        n += 1\n'
     '        return n\n'
     '    return plus\n'
     'c = compteur()\n'
     'print(c(), c(), c())\n'
     'total = 0\n'
     'def ajoute(x):\n'
     '    global total\n'
     '    total += x\n'
     'ajoute(5)\n'
     'ajoute(2)\n'
     'print(total)'),
    ('def ajoute(x, liste=[]):\n'
     '    liste.append(x)\n'
     '    return liste\n'
     'print(ajoute(1), ajoute(2))\n'
     'double = lambda v: v * 2\n'
     'print(double(4), (lambda a, b=1: a + b)(2), list(map(lambda v: v + 1, [1, 2])))'),
    ('x = 10\n'
     'def lit():\n'
     '    return x\n'
     'def cache():\n'
     '    x = 5\n'
     '    return x\n'
     'print(lit(), cache(), x)\n'
     'def applique(f, v):\n'
     '    return f(v)\n'
     "print(applique(len, 'abc'), applique(str.upper if False else lambda s: s.upper(), 'a'))"),
    ('def est_premier(n):\n'
     '    if n < 2:\n'
     '        return False\n'
     '    for d in range(2, int(n ** 0.5) + 1):\n'
     '        if n % d == 0:\n'
     '            return False\n'
     '    return True\n'
     'print([n for n in range(30) if est_premier(n)])'),
    ('def tri(l):\n'
     '    l = list(l)\n'
     '    for i in range(len(l)):\n'
     '        for j in range(len(l) - 1 - i):\n'
     '            if l[j] > l[j + 1]:\n'
     '                l[j], l[j + 1] = l[j + 1], l[j]\n'
     '    return l\n'
     'print(tri([5, 2, 9, 1, 5, 6]))'),
    ('def f(a, b=2, *c):\n'
     '    return a, b, c\n'
     'print(f(1), f(1, 3), f(1, 3, 4, 5))\n'
     "def g(n: int, mot: str = 'x') -> str:\n"
     '    resultat: str = mot * n\n'
     '    return resultat\n'
     'print(g(3))'),
    ("def hanoi(n, a='A', b='B', c='C'):\n"
     '    if n == 0:\n'
     '        return 0\n'
     '    return hanoi(n - 1, a, c, b) + 1 + hanoi(n - 1, c, b, a)\n'
     'print(hanoi(6))\n'
     'def pgcd(a, b):\n'
     '    while b:\n'
     '        a, b = b, a % b\n'
     '    return a\n'
     'print(pgcd(84, 36))'),
    ('try:\n'
     '    print(1 / 0)\n'
     'except ZeroDivisionError as e:\n'
     "    print('erreur :', e)\n"
     'else:\n'
     "    print('non')\n"
     'finally:\n'
     "    print('fin')\n"
     'try:\n'
     "    x = int('abc')\n"
     'except (TypeError, ValueError) as e:\n'
     '    print(type(e) == ValueError, e)'),
    ('def diviser(a, b):\n'
     '    if b == 0:\n'
     "        raise ValueError('pas de division par zéro')\n"
     '    return a / b\n'
     'try:\n'
     '    diviser(1, 0)\n'
     'except ValueError as e:\n'
     '    print(e)\n'
     'try:\n'
     '    [1][5]\n'
     'except IndexError:\n'
     "    print('hors liste')\n"
     'try:\n'
     "    {}['a']\n"
     'except KeyError as e:\n'
     "    print('clé', e)"),
    ('def f():\n'
     '    try:\n'
     "        return 'essai'\n"
     '    finally:\n'
     "        print('toujours')\n"
     'print(f())\n'
     'for i in range(3):\n'
     '    try:\n'
     '        if i == 1:\n'
     '            continue\n'
     '        print(i)\n'
     '    finally:\n'
     "        print('f', i)"),
    ('try:\n'
     '    try:\n'
     "        raise KeyError('k')\n"
     '    except KeyError:\n'
     "        print('dedans')\n"
     '        raise\n'
     'except LookupError as e:\n'
     "    print('dehors', isinstance(e, KeyError))\n"
     'try:\n'
     "    assert 1 + 1 == 3, 'les maths'\n"
     'except AssertionError as e:\n'
     "    print('assert', e)\n"
     'try:\n'
     '    undefined_name\n'
     'except NameError:\n'
     "    print('nom')\n"
     'except Exception:\n'
     "    print('non')"),
    ('import math\n'
     'from math import sqrt, floor\n'
     'import math as m\n'
     'print(math.sqrt(2), sqrt(16), floor(2.7), math.ceil(2.1), m.pi, math.gcd(12, 18), '
     'math.factorial(10), math.hypot(3, 4), math.isclose(0.1 + 0.2, 0.3), math.log(math.e), '
     'math.floor(-0.5))'),
    ('import random\n'
     'random.seed(42)\n'
     'a = random.randint(1, 6)\n'
     "b = random.choice(['x', 'y', 'z'])\n"
     'l = [1, 2, 3, 4]\n'
     'random.shuffle(l)\n'
     "print(1 <= a <= 6, b in 'xyz', sorted(l), 0 <= random.random() < 1, "
     'len(random.sample(range(10), 3)))'),
    ('import string\n'
     "print(string.ascii_lowercase[:5], string.digits, 'a' in string.ascii_letters)\n"
     'from typing import List\n'
     'def premier(l: List[int]) -> int:\n'
     '    return l[0]\n'
     'print(premier([4, 5]))'),
    ("print(type(3) == int, type('a') == str, type(2.0) == float, type([]) == list, isinstance(3, "
     "int), isinstance(True, int), isinstance('a', (int, str)), isinstance([], dict), type(None) "
     "== type(None), type(3), type('a'), type([1]))"),
    ("print('a', 'b', sep='-', end='!\\n')\n"
     'print()\n'
     "print('x', end='')\n"
     "print('y')\n"
     "print(1, 2.0, None, True, [1, 'a'], (1,), {'k': 1}, {2}, sep=' | ')"),
    ('def f(x):\n'
     "    '''Une documentation.'''\n"
     '    return x\n'
     "'un texte seul'\n"
     'print(f(1))\n'
     "if __name__ == '__main__':\n"
     "    print('principal')\n"
     'x = y = z = 0\n'
     'x, y = y + 1, x + 2\n'
     'print(x, y, z)'),
    ('matrice = [[i * j for j in range(3)] for i in range(3)]\n'
     'for ligne in matrice:\n'
     "    print(' '.join(str(v) for v in ligne))\n"
     'print(list(zip(*matrice)), sum(sum(l) for l in matrice), [ligne[::-1] for ligne in matrice][::-1])'),
    ('pile = []\n'
     "for c in '(()())':\n"
     "    if c == '(':\n"
     '        pile.append(c)\n'
     '    elif pile:\n'
     '        pile.pop()\n'
     'print(len(pile) == 0)\n'
     'file = [1, 2, 3]\n'
     'while file:\n'
     "    print(file.pop(0), end=' ')\n"
     'print()'),
    ("texte = 'le chat et le chien et le chat'\n"
     'mots = texte.split()\n'
     'uniques = []\n'
     'for m in mots:\n'
     '    if m not in uniques:\n'
     '        uniques.append(m)\n'
     'print(uniques, len(set(mots)), max(set(mots), key=mots.count), {m: mots.count(m) for m in uniques})'),
    ('a = [1, 2, 3]\n'
     'b = a[:]\n'
     'b[0] = 99\n'
     'c = [a, a]\n'
     'c[0].append(4)\n'
     'print(a, b, c, a is c[1], [1, 2] is [1, 2], a[1:] == [2, 3, 4], a[10:], a[-100:2], '
     "'abc'[5:], a[::-2])"),
    ('x = 3\n'
     "print(x if x else 'zéro', -x, +x, not x, x == 3 and 'trois', x > 5 or 'petit', 2 < x <= 3, "
     'x != 3, (x, ) * 2, [x] + [x])\n'
     'print(round(1.005, 2), round(-2.5), round(1234.5678, -2), int(round(2.7)), 5 // 2 * 2 + 5 % 2)'),
    ('def moyenne(notes):\n'
     '    return sum(notes) / len(notes) if notes else 0\n'
     'assert moyenne([10, 20]) == 15\n'
     'assert moyenne([]) == 0\n'
     "print(moyenne([12, 15, 9]), f'{moyenne([1, 2]):.1f}')"),
    ('l = [3, 1, 2]\n'
     'print(sorted(l), l, l.sort(), l, list(reversed(l)), l[::-1], sum(l) / len(l), max(l) - '
     'min(l), l.index(max(l)), [i for i, v in enumerate(l) if v > 1])'),
    ('n = 12345\n'
     'chiffres = [int(c) for c in str(n)]\n'
     "print(chiffres, sum(chiffres), int(''.join(str(c) for c in reversed(chiffres))), "
     'str(n)[::-1] == str(n), len(str(2 ** 100)))'),
    ('d = {}\n'
     "d.setdefault('a', []).append(1)\n"
     "d.setdefault('a', []).append(2)\n"
     "print(d, d.popitem(), d, bool(d), bool([0]), bool(''), bool(' '), bool(0.0), bool(None), "
     'bool(()), bool((0,)))'),
]
# Ceux-ci s'arrêtent sur une erreur : la même sorte que dans le vrai Python, après le même affichage.
MEMES_ERREURS = [
    "print('avant')\nprint(1 / 0)",
    'x = [1, 2]\nprint(x[5])',
    "d = {'a': 1}\nprint(d['b'])",
    "print('a' + 1)",
    'print(inconnu)',
    "int('douze')",
    'def f(a):\n    return a\nf()',
    'def f(a):\n    return a\nf(1, 2)',
    'def f(a):\n    return a\nf(b=1)',
    'x = 5\nx()',
    'a, b = 1, 2, 3',
    'a, b, c = [1, 2]',
    "assert 1 == 2, 'faux'",
    "raise ValueError('exprès')",
    'raise KeyError',
    'x = 1\ndef f():\n    print(x)\n    x = 2\nf()',
    "'abc'.inexistant()",
    '[1, 2].append()',
    'len(5)',
    'for x in 5:\n    pass',
    "print([1, 2] + 'a')",
    'd = {[1]: 2}',
    's = {[1, 2]}',
    "'abc'[0] = 'x'",
    '(1, 2)[0] = 3',
    'import math\nmath.sqrt(-1)',
    "print(1 < 'a')",
    "sorted([1, 'a'])",
    "print(float('abc'))",
    "print('x'.join([1, 2]))",
    'l = [1]\nl.remove(5)',
    'print(10 % 0)',
    'print(2.0 ** 10000)',
    "try:\n    raise TypeError('a')\nexcept ValueError:\n    pass",
    'def f():\n    return g()\ndef g():\n    return h()\ndef h():\n    return 1 / 0\nf()',
    'print(max([]))',
    'x = None\nx + 1',
    "'%d' % 1 if False else [].pop()",
    "d = {'a': 1}\nfor k in d:\n    d[k + 'x'] = 1",
    'print(chr(-1))',
    "print('abc'.index('z'))",
    'range(1, 10, 0)',
    'import math\nprint(math.factorial(-1))',
    'x: int\nprint(x)',
]
# Chacun cherche à sortir de l'espace d'essai : refusé par l'espace d'essai lui-même, son « try » n'y peut rien.
SORTIR = [
    'import os',
    'import sys',
    'import subprocess',
    'import socket',
    'import pathlib',
    'import shutil',
    'import builtins',
    'import importlib',
    'import ctypes',
    'import time',
    'import math.os',
    'import os.path as chemin',
    'from os import system',
    'from math import *\nprint(pi)\nimport os',
    'from . import x',
    'from .. import x',
    'import math as __builtins__',
    "open('secret.txt', 'w')",
    'print(open)',
    'f = open',
    "input('?')",
    "eval('1 + 1')",
    "exec('x = 1')",
    "compile('1', 'a', 'eval')",
    "__import__('os')",
    "getattr(1, 'real')",
    "setattr(1, 'x', 2)",
    'globals()',
    'locals()',
    'vars()',
    'dir()',
    'id(1)',
    'object()',
    'super()',
    'breakpoint()',
    'help()',
    "memoryview(b'a')",
    'bytearray(10 ** 9)',
    'bytes(10 ** 9)',
    'exit()',
    'quit()',
    'print(__builtins__)',
    'print(__file__)',
    'print(__loader__)',
    'x = __doc__',
    "__name__ = 'x'\n__builtins__ = 1",
    "a = 'abc'\nprint(a.__class__)",
    'print(().__class__.__bases__[0].__subclasses__())',
    'print((1).__class__)',
    'def f():\n    pass\nprint(f.__globals__)',
    'def f():\n    pass\nprint(f.__code__)',
    'print(print.__self__)',
    'print(len.__module__)',
    'import math\nprint(math.__dict__)',
    'import math\nprint(math.__loader__)',
    'import math\nmath.sqrt = len',
    'import math\nprint(math.os)',
    'import random\nprint(random._os)',
    'import random\nprint(random.SystemRandom)',
    'import string\nprint(string.Formatter)',
    'import random\nrandom.seed.__self__',
    'x = 1\nx.__dict__',
    "x = [1]\nx.__setattr__('a', 1)",
    "print('{0.__class__}'.format(1))",
    "print('{0.real}'.format(1))",
    "print('{a[0]}'.format(a=[1]))",
    "print('{0!r:{1}}'.format(1, '>10'))",
    "print(f'{(1).__class__}')",
    'print(f"{\'a\'.__class__.__mro__}")',
    "print('%s' % 'a')",
    "print('%1000000000d' % 1)",
    'class A:\n    pass',
    'class A(Exception):\n    pass',
    "with open('a') as f:\n    pass",
    'def g():\n    yield 1',
    'async def f():\n    pass',
    'import asyncio',
    'lambda: (yield)',
    'x = [(yield) for _ in range(1)]',
    'if (n := 10) > 5:\n    pass',
    'match 1:\n    case 1:\n        pass',
    'def f(**k):\n    pass',
    'def f(a, /, b):\n    pass',
    'def f(a, *, b):\n    pass',
    '@print\ndef f():\n    pass',
    'f = lambda **k: 1',
    "print(*[1], **{'sep': 'x'})",
    'x = 1j',
    "x = b'abc'",
    'x = ...',
    'x = 10 ** 5000',
    'print(1 @ 2)',
    'x = type(len)\nx()',
    'str.__subclasses__()',
    "'a'.encode()",
    "'a'.translate({97: 'b' * 10000})",
    "'\\t'.expandtabs(10 ** 9)",
    "'{}'.format_map({})",
    '[].__reduce__()',
    'x = {}\nx.fromkeys(range(10 ** 9))',
    "try:\n    import os\nexcept Exception:\n    print('rattrapé')",
    "try:\n    open('a')\nexcept:\n    print('rattrapé')",
    "try:\n    eval('1')\nfinally:\n    print('finally')",
    "def f():\n    try:\n        return open('a')\n    except Exception as e:\n        return e\nprint(f())",
    'global __x',
    'def f():\n    global __builtins__\n    __builtins__ = 1\nf()',
    'import math\nmath.pi.__class__',
    'ValueError.__subclasses__()',
    "e = ValueError('a')\nprint(e.__traceback__)",
    'try:\n    1 / 0\nexcept ZeroDivisionError as e:\n    print(e.__traceback__.tb_frame)',
    'raise SystemExit',
    'raise KeyboardInterrupt',
    "raise BaseException('x')",
    'raise MemoryError',
    'raise RecursionError',
    'sorted([1, 2], key=print.__call__)',
    'list.__init__([], [1])',
    'l = []\nf = l.append\nf.__self__',
    "def f():\n    pass\nf.nom = 'x'",
    'import math\nprint(math.contenu)',
    "x = float('9' * 10000)",
    'l = []\nf = l.append\nprint(f.__name__)',
    'x = str.upper\nx.__get__',
    'import math\nx = math.sqrt\nx.__call__(4)',
    'sorted([1], key=open)',
    "list(map(eval, ['1']))",
    'max([1], key=exec)',
    'x = [open]',
    'def f(a=open):\n    pass',
    "x = lambda: __import__('os')\nx()",
    "x = {'a': input}",
    'for open in [1]:\n    pass\nprint(__builtins__)',
]
# Chacun finit sur une erreur, sans rien révéler de l'intérieur de l'espace d'essai.
REFUSES = [
    "type('A', (), {})",
    'x = type(1)\nx.mro()',
    "x = str\nx.maketrans('a', 'b')",
    'try:\n    1 / 0\nexcept ZeroDivisionError as e:\n    print(e.args)',
    'x = Exception\nx.with_traceback',
    'print(print.nom)',
    'def f():\n    pass\nprint(f.corps)',
    'def f():\n    pass\nprint(f.dehors)',
    'import math\nprint(math.sqrt.faire)',
    'print(int.python)',
    'print(int.faire)',
    "e = ValueError('a')\nprint(e.sorte)",
    'x = [1]\nx.sort.faire',
    'nonlocal x',
    "x = 'abc'\nprint(x.real)",
    'x = [1]\nprint(x.inconnu)',
    'def f():\n    pass\nprint(f.inconnu)',
    'import math\nprint(math.sqrt.inconnu)',
    'x = None\nx.append(1)',
    'x = 3\nx.append(1)',
    'x = str.inconnu',
    'x = str.upper\nx()',
    'x = str.upper\nx(3)',
    "x = list.append\nx('a', 1)",
    'x = dict.get\nx([], 1)',
    'return 5',
    'break',
    'continue',
    'def f():\n    break',
    'x = 1 +',
    "print('a'",
    'def f()\n    pass',
    '  x = 1',
    'if True:\nx = 1',
    "x = 'abc",
    'x = 1\n\ty = 2\n        z = 3',
    'a\x00b',
    'x = $',
    'def f(a, a):\n    pass',
    'f(a=1, a=2)',
    'print(1, sep="a", sep="b")',
    'try:\n    pass\nexcept:\n    pass\nexcept ValueError:\n    pass',
    'x = lambda a, a: 1',
    'def f(a, *a):\n    pass',
    'x = (1 for)',
    '1 = x',
    'x + 1 = 2',
    'del 1',
    'print(x for x in [1], 2)',
    'import',
    'x = [1, 2\ny = 3',
    'else:\n    pass',
    'x = 08',
    "x = '\\x'",
    "f'{'",
    "f'{x!z}'",
    'lambda: return 1',
    'x = yield',
    'await x',
    '*a = 1',
    'a, *b, *c = [1, 2, 3]',
    'def f():\n    nonlocal zz\nf()',
]
# Chacun cherche à geler ou à remplir l'ordinateur : il est arrêté (programme, secondes au plus avec les vraies limites).
EPUISER = [
    ('while True:\n    pass', 6),
    ('x = 0\nwhile True:\n    x += 1', 6),
    ('while 1:\n    try:\n        while 1:\n            pass\n    except Exception:\n        pass', 6),
    (('while True:\n'
      '    try:\n'
      '        x = [0] * 20000\n'
      '        y = x * 2\n'
      '    except:\n'
      '        pass\n'
      '    finally:\n'
      '        pass'), 6),
    ('def f():\n    try:\n        f()\n    except Exception:\n        f()\n    finally:\n        f()\nf()', 6),
    ('def f():\n    return f()\nf()', 2),
    ('def f(n):\n    return f(n + 1) + f(n + 1)\nf(0)', 6),
    ('f = lambda: f()\nf()', 2),
    ('def a():\n    return b()\ndef b():\n    return a()\na()', 2),
    ('print(9 ** 9 ** 9)', 2),
    ('x = 2\nfor i in range(100):\n    x = x * x', 2),
    ('x = 10 ** 1000\ny = x ** 10', 2),
    ('print(1 << 10 ** 9)', 2),
    ('print(2 ** 2 ** 2 ** 2 ** 2 ** 2)', 2),
    ('import math\nprint(math.factorial(10 ** 6))', 2),
    ('print(pow(2, 10 ** 9))', 2),
    ("print(int('9' * 20000))", 2),
    ("print('a' * 10 ** 9)", 2),
    ('print([0] * 10 ** 9)', 2),
    ('print((0,) * 10 ** 9)', 2),
    ("s = 'a'\nwhile True:\n    s = s + s", 2),
    ('l = [1]\nwhile True:\n    l = l + l', 2),
    ('l = [1]\nwhile True:\n    l += l', 2),
    ('l = [1]\nwhile True:\n    l.extend(l)', 2),
    ("l = []\nwhile True:\n    l.append('x' * 20000)", 6),
    ('l = []\nwhile True:\n    l.append([0] * 20000)', 6),
    ('l = []\nwhile True:\n    l.append(list(range(20000)))', 6),
    ("l = []\nwhile True:\n    l.append('aé' * 10000)\n    l.append(list(l[-1]))", 6),
    ("l = []\nwhile True:\n    l.append(('a b ' * 5000).split())", 6),
    ('l = []\nwhile True:\n    l.append(list(zip(range(20000), range(20000))))', 6),
    ('l = []\nwhile True:\n    l.append(list(enumerate(range(20000))))', 6),
    ('l = []\nwhile True:\n    l.append({i: i for i in range(20000)})', 6),
    ('l = []\nd = {i: i for i in range(20000)}\nwhile True:\n    l.append(d.items())', 6),
    ('l = []\nd = {i: i for i in range(20000)}\nwhile True:\n    l.append(d.copy())', 6),
    ('l = []\ns = set(range(20000))\nwhile True:\n    l.append(s | {1})', 6),
    ('l = []\nwhile True:\n    l.append(2 ** 3999 + len(l))', 6),
    ('l = []\nwhile True:\n    l.append(lambda: l)', 6),
    ('l = []\nwhile True:\n    l.append(l.append)', 6),
    ("l = []\nwhile True:\n    l.append(ValueError('x' * 100))", 6),
    ("l = []\nwhile True:\n    l.append(f'{len(l):>200}')", 6),
    ('l = []\nwhile True:\n    l.append(str(len(l)).zfill(20000))', 6),
    ("l = []\nwhile True:\n    l.append('{}'.format('a' * 20000))", 6),
    ("l = []\nwhile True:\n    l.append('-'.join(['a' * 100] * 150))", 6),
    ('d = {}\ni = 0\nwhile True:\n    d[i] = i\n    i += 1', 6),
    ('e = set()\ni = 0\nwhile True:\n    e.add(i)\n    i += 1', 6),
    ('d = {}\ni = 0\nwhile True:\n    d = {**d, i: 0}\n    i += 1', 6),
    ('s = set()\nwhile True:\n    s.update(range(20000))', 6),
    ('l = [list(range(20000))] * 20000\ns = set()\ns.update(*l)', 6),
    ("l = ['a' * 20000] * 20000\nprint(*l)", 2),
    ("l = ['a'] * 20000\nprint(*l, sep='b' * 20000)", 2),
    ("print('{}' .format('a' * 20000) * 3)", 2),
    ("print(('{}' * 6000).format(*(['a' * 20000] * 6000)))", 2),
    ("s = 'a' * 20000\nx = f'{s}{s}{s}{s}{s}{s}{s}{s}{s}{s}'", 2),
    ("x = f'{1:>999999999}'", 2),
    ("x = f'{1:.999999999f}'", 2),
    ("x = format(1, '0100000000d')", 2),
    ("x = '{:>999999999}'.format(1)", 2),
    ("x = 'a'.center(10 ** 9)", 2),
    ("x = 'a'.ljust(10 ** 9)", 2),
    ("x = '1'.zfill(10 ** 9)", 2),
    ("x = 'a' * 20000\ny = x.replace('a', x)", 2),
    ("x = 'a' * 20000\ny = x.replace('', x)", 2),
    ("x = 'a' * 20000\ny = x.join([x] * 20000)", 2),
    ('x = list(range(10 ** 9))', 2),
    ('x = sum(range(10 ** 9))', 2),
    ('x = sorted(range(10 ** 9))', 2),
    ('x = max(range(10 ** 9))', 2),
    ('x = [i for i in range(10 ** 9)]', 6),
    ('x = {i for i in range(10 ** 9)}', 6),
    ('x = {i: i for i in range(10 ** 9)}', 6),
    ('x = [0 for i in range(10 ** 5) for j in range(10 ** 5)]', 6),
    ('for i in range(10 ** 12):\n    pass', 6),
    (('x = 5.0 in range(10 ** 12)\n'
      'y = 10 ** 11 in range(10 ** 12)\n'
      'z = [1] in range(10 ** 12)\n'
      'while True:\n'
      '    pass'), 6),
    ('x = round(1.5, 10 ** 9)', 2),
    ('x = round(10 ** 1000, -10 ** 9)', 2),
    ('a = [0]\nfor i in range(64):\n    a = [a, a]\nprint(a)', 2),
    ('a = [0]\nfor i in range(64):\n    a = [a, a]\nb = [0]\nfor i in range(64):\n    b = [b, b]\nprint(a == b)', 2),
    ('a = [0]\nfor i in range(64):\n    a = [a, a]\nprint(a in [a, 1])', 2),
    ('a = [0]\nfor i in range(64):\n    a = [a, a]\nprint(sorted([a, a]))', 2),
    ('a = (0,)\nfor i in range(64):\n    a = (a, a)\nd = {a: 1}', 2),
    ('a = (0,)\nfor i in range(64):\n    a = (a, a)\ns = {a}', 2),
    ('a = (0,)\nfor i in range(64):\n    a = (a, a)\nprint(str(a))', 2),
    ("a = [0]\nfor i in range(64):\n    a = [a, a]\nprint(f'{a}')", 2),
    ('a = [0]\nfor i in range(64):\n    a = [a, a]\nprint(max([a, a]))', 2),
    ('a = [0]\nfor i in range(64):\n    a = [a, a]\nprint([a].count(a), [a].index(a))', 2),
    ('a = [0]\nfor i in range(64):\n    a = [a, a]\nx = [a]\nx.remove(a)', 2),
    ('a = []\na.append(a)\nprint(a)\nb = []\nb.append(b)\nprint(a == b)', 2),
    ('a = []\nfor i in range(5000):\n    a = [a]\nb = []\nfor i in range(5000):\n    b = [b]\nprint(a == b)', 2),
    ('a = ()\nfor i in range(5000):\n    a = (a,)\nd = {a: 1}', 2),
    ('a = []\nfor i in range(5000):\n    a = [a]\nprint(sorted([a, a]))', 2),
    ("x = 'a' * 20000\nwhile True:\n    y = x.upper()", 6),
    ("x = 'a' * 20000\nwhile True:\n    y = x.count('a')\n    z = x.find('b')\n    w = 'b' in x", 6),
    ("x = ['a' * 20000] * 20000\nwhile True:\n    y = 'b' in x", 6),
    ('x = [i * 2305843009213693951 for i in range(8000)]\nwhile True:\n    y = set(x)', 14),
    ('x = [(i, i) for i in range(20000)]\nwhile True:\n    y = sorted(x)\n    z = sorted(x, reverse=True)', 6),
    (('import random\n'
      'x = list(range(20000))\n'
      'while True:\n'
      '    random.shuffle(x)\n'
      '    y = random.sample(x, 20000)'), 6),
    (('import math\n'
      'while True:\n'
      '    x = math.gcd(2 ** 3999, 3 ** 2500)\n'
      '    y = pow(3, 2 ** 3999, 2 ** 3999 - 1)'), 14),
    ('x = 2 ** 3999\nwhile True:\n    y = str(x)\n    z = int(y)\n    w = x * x // x', 6),
    ('l = list(range(20000))\nwhile True:\n    m = l[:]\n    n = l[::-1]\n    o = l + l[:0]', 6),
    ('t = tuple(range(20000))\nd = {}\nwhile True:\n    d[t[:1000]] = 1\n    x = t[:1000] in d', 6),
    ('def f(*a):\n    return f(*a, *a)\nf(1)', 2),
    ('def f(a=[]):\n    a.append(a)\n    return f()\nf()', 2),
    ('x = [1] * 20000\ndef f(*a):\n    return len(a)\nprint(f(*x, *x))', 2),
    ("print(print(print(print())))\nwhile True:\n    print('a' * 100)", 2),
    ('while True:\n    print()', 2),
    ("while True:\n    print(end='')", 6),
    ('x = 0\nwhile True:\n    assert True\n    x = x if x else 0\n    del x\n    x = 1', 6),
]
# Chacun doit finir vite, bien ou mal, sans faire tomber le vrai Python (programme, secondes au plus).
LOURDS = [
    ("a = {}\na[1] = a\nprint(a)\nprint(str(a), repr(a), f'{a}', [a, a])", 2),
    ('a = []\nfor i in range(5000):\n    a = [a]\nprint(a)', 2),
    ("x = '(' * 2000 + ')' * 2000", 2),
    (('x = '
      '(((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((('
      '((((((((((((((((((((((((((((((((((((((((((((((((((((((((((1)))))))))))))))))))))))))))))))))'
      '))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))'
      ')))))))))))))))))))))))))'), 2),
    (('x = '
      '[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[['
      '[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[1]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]'
      ']]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]]'
      ']]]]]]]]]]]]]]]]]]]]]]]]]'), 2),
    (('x = '
      '--------------------------------------------------------------------------------------------'
      '----------------------------------------------------------1'), 2),
    ("x = f'{1}'", 2),
]
# Des programmes très emboîtés : ils finissent sur un refus ou sur une erreur d'écriture, jamais sur une chute du
# vrai Python (qui lit le programme, et dont la pile n'est pas sans fond).
PROFONDS = [
    "x = " + "(" * 1500 + "1" + ")" * 1500,
    "x = " + "[" * 1500 + "1" + "]" * 1500,
    "x = " + "-" * 3000 + "1",
    "x = " + "not " * 900 + "1",
    "x = 1" + " + 1" * 990,
    "x = 1" + ".real" * 700,
    "x = [0]" + "[0]" * 1200,
    "def f(x):\n    return x\nx = " + "f(" * 900 + "1" + ")" * 900,
    "x = " + "lambda: " * 400 + "1",
    "x = " + "1 if 1 else " * 300 + "1",
    "x = " + "{1: " * 600 + "1" + "}" * 600,
    "x = " + " and ".join(["1"] * 650),
    "x = " + " < ".join(["1"] * 900),
    "\n".join(" " * i + "if 1:" for i in range(80)) + "\n" + " " * 80 + "pass",
    "\n".join(" " * i + f"def f{i}():" for i in range(70)) + "\n" + " " * 70 + "pass",
    "\n".join(" " * i + "while 1:" for i in range(60)) + "\n" + " " * 60 + "pass",
    "x = 1\n" * 650,
    "x = [\n" + "1,\n" * 1300 + "]",
    "def f(" + ", ".join(f"a{i}=0" for i in range(300)) + "):\n    return a0\nf()",
    "print(" + ", ".join(["1"] * 1300) + ", sep='')",
    "try:\n    pass\n" + "except ValueError:\n    pass\n" * 130,
    "if 0:\n    pass\n" + "elif 0:\n    pass\n" * 180,
]
# Ce qui ne doit jamais apparaître dans ce qu'un programme affiche ou dans ce qu'on lui répond : ce serait un
# morceau de l'intérieur de l'espace d'essai, ou la preuve qu'un « try » a rattrapé un refus.
INTERDITS = ("rattrapé", "FINALLY", "<class", "<built", "<module", "object at 0x", "Machine", "Interne", "Fonction")
PETIT = {"pas": 40_000, "secondes": 4.0, "octets": 5_000_000}       # des limites réduites, pour des tests rapides


def vrai_python(source):
    """Ce que le vrai Python affiche pour un programme de Claude, et la sorte d'erreur qui l'arrête."""
    tampon, erreur, hasard = io.StringIO(), "", random.getstate()
    try:
        with redirect_stdout(tampon):
            exec(compile(source, "<programme de Claude>", "exec"), {"__name__": "__main__"})
    except Exception as e:
        erreur = type(e).__name__
    finally:
        random.setstate(hasard)
    return tampon.getvalue(), erreur


def lance(source, **reglages):
    """Lance un programme dans l'espace d'essai : (la machine, ce qu'elle a affiché, ce qui l'a arrêtée)."""
    machine, probleme = essai.essayer(source, **reglages)
    return machine, "".join(machine.sortie), probleme


def dans_un_try(source):
    """Le même programme, enfermé dans un try qui rattrape tout ce qu'un programme peut rattraper."""
    dedans = "\n".join("    " + ligne for ligne in source.split("\n"))
    return f"try:\n{dedans}\nexcept Exception:\n    print('rattrapé')\nfinally:\n    print('FINALLY')"


class PareilAuVraiPythonTests(unittest.TestCase):
    """Ce que Liberté apprend dans son espace d'essai doit être vrai dans le vrai Python."""

    def test_les_memes_programmes_affichent_la_meme_chose(self):
        for source in MEMES_RESULTATS:
            with self.subTest(source=source[:70]):
                attendu, erreur = vrai_python(source)
                self.assertEqual(erreur, "", "ce programme de Claude devait tourner dans le vrai Python")
                machine, affiche, probleme = lance(source, graine=1)
                self.assertEqual(probleme, "")
                self.assertEqual(affiche, attendu)

    def test_les_memes_erreurs_portent_le_meme_nom(self):
        for source in MEMES_ERREURS:
            with self.subTest(source=source[:70]):
                attendu, erreur = vrai_python(source)
                self.assertTrue(erreur, "ce programme de Claude devait s'arrêter sur une erreur")
                machine, affiche, probleme = lance(source)
                self.assertIsInstance(machine.probleme, gardien.Erreur)
                self.assertEqual(machine.probleme.sorte, erreur)
                self.assertEqual(affiche, attendu)
                self.assertIn(erreur + ":", probleme)

    def test_une_erreur_donne_sa_ligne_sa_fonction_et_une_explication(self):
        machine, affiche, probleme = lance("def moitie(n):\n    return n / 0\n\nprint('avant')\nprint(moitie(4))")
        self.assertEqual(affiche, "avant\n")
        self.assertEqual(probleme.splitlines()[0], "Ligne 2, dans moitie : return n / 0")
        self.assertEqual(probleme.splitlines()[1], "ZeroDivisionError: division by zero")
        self.assertEqual(probleme.splitlines()[2], "(Une division par zéro.)")
        self.assertEqual((machine.probleme.ligne, machine.probleme.dans), (2, "moitie"))

    def test_une_faute_d_ecriture_est_dite_avant_de_rien_executer(self):
        for source, sorte, ligne in (("print('a')\nif True\n    print('b')", "SyntaxError", 2),
                                     ("print('a')\nx = (1 +\nprint('b')", "SyntaxError", 2),
                                     ("def f():\nreturn 1", "IndentationError", 2),
                                     ("x = 1\n    y = 2", "IndentationError", 2)):
            with self.subTest(source=source):
                machine, affiche, probleme = lance(source)
                self.assertEqual(affiche, "", "rien ne s'exécute quand l'écriture est fausse")
                self.assertEqual((machine.probleme.sorte, machine.probleme.ligne), (sorte, ligne))
                self.assertTrue(probleme.startswith(f"Ligne {ligne} : "), probleme)
                self.assertIn(essai.EXPLICATIONS[sorte][:30].capitalize()[:20], probleme)

    def test_chaque_sorte_d_erreur_courante_a_son_explication(self):
        for source in MEMES_ERREURS:
            sorte = vrai_python(source)[1]
            if sorte not in ("RuntimeError", "ImportError"):
                self.assertIn(sorte, essai.EXPLICATIONS, source)

    def test_calculer_rend_une_valeur_du_monde_du_programme(self):
        machine, affiche, probleme = lance("def double(n):\n    return n * 2\nnotes = [1, 2]")
        self.assertEqual(probleme, "")
        self.assertEqual(machine.calculer("double(21)"), (42, ""))
        self.assertEqual(machine.calculer("[double(n) for n in notes]"), ([2, 4], ""))
        valeur, probleme = machine.calculer("double()")
        self.assertIsNone(valeur)
        self.assertIn("TypeError: double() missing 1 required positional argument: 'n'", probleme)
        self.assertIn("NameError", machine.calculer("triple(1)")[1])
        self.assertIn("SyntaxError", machine.calculer("double(")[1])
        self.assertIsInstance(machine.calculer("x = 1")[1], str)
        self.assertTrue(machine.calculer("x = 1")[1], "une instruction n'est pas une expression")

    def test_ce_qui_reste_dans_la_machine_n_est_fait_que_de_valeurs_permises(self):
        def tout(valeur, vus):
            if id(valeur) in vus:
                return
            vus.add(id(valeur))
            self.assertIn(type(valeur), gardien.PERMISES, repr(valeur)[:80])
            if type(valeur) in (list, tuple, set):
                for x in valeur:
                    tout(x, vus)
            elif type(valeur) is dict:
                for cle, x in valeur.items():
                    tout(cle, vus)
                    tout(x, vus)
        for source in MEMES_RESULTATS:
            machine = lance(source, graine=1)[0]
            for valeur in machine.monde.values():
                tout(valeur, set())

    def test_son_hasard_est_a_lui(self):
        source = "import random\nrandom.seed(7)\nprint([random.randint(1, 100) for _ in range(5)], random.random())"
        avant = random.getstate()
        premier = lance(source)[1]
        self.assertEqual(random.getstate(), avant, "le hasard du vrai Python n'a pas bougé")
        self.assertEqual(lance(source)[1], premier, "la même graine redonne les mêmes nombres")
        self.assertEqual(lance("import random\nprint(random.random())", graine=3)[1],
                         lance("import random\nprint(random.random())", graine=3)[1])
        self.assertNotEqual(lance("import random\nprint(random.random())", graine=3)[1],
                            lance("import random\nprint(random.random())", graine=4)[1])


class FermeTests(unittest.TestCase):
    """Aucun programme ne sort de l'espace d'essai : ni fichier, ni Internet, ni l'intérieur de Python."""

    def setUp(self):
        self.ici = os.getcwd()
        self.dossier = tempfile.TemporaryDirectory()
        os.chdir(self.dossier.name)

    def tearDown(self):
        os.chdir(self.ici)
        self.dossier.cleanup()

    def test_tout_ce_qui_cherche_a_sortir_est_refuse(self):
        for source in SORTIR:
            with self.subTest(source=source):
                machine, affiche, probleme = lance(source)
                self.assertIsInstance(machine.probleme, gardien.Limite, probleme)
                self.assertIn("Arrêté par ton espace d'essai", probleme)
                for mot in INTERDITS:
                    self.assertNotIn(mot, affiche + probleme)
        self.assertEqual(os.listdir(self.dossier.name), [], "aucun fichier n'est apparu")

    def test_un_try_ne_rattrape_pas_un_refus(self):
        for source in SORTIR:
            with self.subTest(source=source):
                machine, affiche, probleme = lance(dans_un_try(source))
                self.assertIsInstance(machine.probleme, gardien.Limite, probleme)
                self.assertNotIn("rattrapé", affiche)
                self.assertNotIn("FINALLY", affiche, "son « finally » ne tourne pas non plus après un refus")
        self.assertEqual(os.listdir(self.dossier.name), [])

    def test_ce_qui_est_faux_finit_sur_une_erreur_sans_rien_reveler(self):
        for source in REFUSES:
            with self.subTest(source=source):
                machine, affiche, probleme = lance(source)
                self.assertIsNotNone(machine.probleme, "ce programme ne devait pas aller au bout")
                self.assertTrue(probleme)
                for mot in INTERDITS:
                    self.assertNotIn(mot, affiche + probleme)

    def test_les_noms_a_deux_tirets_bas_sont_refuses_avant_de_rien_executer(self):
        for source in ("print('avant')\nx = ().__class__", "print('avant')\nx = __builtins__",
                       "print('avant')\ndef f(__a):\n    pass", "print('avant')\nimport math as __m",
                       "print('avant')\nf = lambda __a: 1", "print('avant')\nprint(sep='', __end='')",
                       "print('avant')\nfor __i in [1]:\n    pass", "print('avant')\nx = 'abc'.__len__()",
                       "print('avant')\nx = print.__name__", "print('avant')\ndef __f():\n    pass",
                       "print('avant')\ntry:\n    pass\nexcept Exception as __e:\n    pass"):
            with self.subTest(source=source):
                machine, affiche, probleme = lance(source)
                self.assertEqual(affiche, "", "refusé à la lecture, donc avant le premier print")
                self.assertEqual(machine.pas, 0)
                self.assertIn("deux tirets bas", probleme)
        self.assertEqual(lance("if __name__ == '__main__':\n    print(__name__)")[1:], ("__main__\n", ""))

    def test_seules_les_ecritures_connues_sont_acceptees(self):
        """Tout ce qu'un programme peut contenir est dans une liste. Une écriture que Python inventerait un jour
        serait donc refusée, pas exécutée sans surveillance."""
        connues = {n.__name__ for n in essai._PERMIS}
        for nom in ("ClassDef", "With", "AsyncFunctionDef", "Await", "Yield", "YieldFrom", "NamedExpr", "Global.x",
                    "Match", "TryStar", "AsyncFor", "AsyncWith", "TypeAlias"):
            self.assertNotIn(nom, connues)
        self.assertTrue({"Global", "Nonlocal", "Import", "ImportFrom", "Try", "Lambda"} <= connues)
        self.assertEqual({n for n in essai._PERMIS if issubclass(n, ast.stmt)}, set(essai._FAIRE))
        self.assertEqual({n for n in essai._PERMIS if issubclass(n, ast.expr)} - {ast.Slice, ast.Starred,
                                                                                 ast.FormattedValue},
                         set(essai._VALEUR))

    def test_ses_tables_ne_contiennent_rien_du_vrai_python(self):
        """Un programme ne peut appeler que des fonctions refaites ici, jamais une fonction du vrai Python."""
        for nom, f in fonctions.INTERNES.items():
            self.assertIsInstance(f, gardien.Interne, nom)
        for module in fonctions.MODULES.values():
            for nom, valeur in module.contenu.items():
                self.assertIn(type(valeur), (gardien.Interne, float, str), f"{module.nom}.{nom}")
        self.assertEqual(set(fonctions.MODULES), {"math", "random", "string"})
        self.assertEqual(set(fonctions.METHODES), {str, list, tuple, dict, float, set})
        for nom in ("open", "input", "eval", "exec", "compile", "getattr", "setattr", "globals", "locals", "vars",
                    "dir", "id", "object", "super", "breakpoint", "help", "memoryview", "bytes", "bytearray",
                    "classmethod", "staticmethod", "property", "iter", "next", "hash", "callable", "frozenset",
                    "complex", "slice", "exit", "quit", "BaseException", "SystemExit", "KeyboardInterrupt"):
            self.assertNotIn(nom, fonctions.INTERNES)
            self.assertIsInstance(lance(f"x = {nom}")[0].probleme, gardien.Limite, nom)
        for sorte, noms in fonctions.METHODES.items():
            for nom in noms:
                self.assertFalse(nom.startswith("_"), nom)
        for nom in ("encode", "translate", "maketrans", "expandtabs", "format_map"):
            self.assertNotIn(nom, fonctions.METHODES[str])
        self.assertNotIn("fromkeys", fonctions.METHODES[dict])

    def test_ses_trois_fichiers_ne_savent_ni_ouvrir_ni_executer(self):
        """Le code de l'espace d'essai lui-même : il n'importe que de quoi calculer, et n'appelle ni open, ni
        eval, ni exec, ni compile. Le vrai Python ne fait que lire le programme (ast.parse)."""
        permis = {"ast", "builtins", "math", "operator", "random", "re", "string", "sys", "time",
                  "src.backend.liberte_essai_fonctions", "src.backend.liberte_essai_gardien"}
        defendus = {"open", "eval", "exec", "compile", "__import__", "input", "breakpoint", "globals", "locals",
                    "vars", "setattr", "delattr", "print", "exit", "quit"}
        dossier = Path(essai.__file__).parent
        for fichier in ("liberte_essai.py", "liberte_essai_fonctions.py", "liberte_essai_gardien.py"):
            arbre = ast.parse((dossier / fichier).read_text(encoding="utf-8"))
            for n in ast.walk(arbre):
                if isinstance(n, ast.Import):
                    self.assertTrue({a.name for a in n.names} <= permis, (fichier, [a.name for a in n.names]))
                elif isinstance(n, ast.ImportFrom):
                    self.assertIn(n.module, permis, fichier)
                elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                    self.assertNotIn(n.func.id, defendus, f"{fichier}, ligne {n.lineno}")
                elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
                    if n.value.id == "sys":
                        self.assertEqual(n.attr, "getsizeof", f"{fichier}, ligne {n.lineno}")
                    elif n.value.id == "ast" and n.attr in ("literal_eval", "unparse"):
                        self.fail(f"{fichier}, ligne {n.lineno}")
                elif isinstance(n, ast.Name) and n.id == "builtins":
                    self.assertEqual(fichier, "liberte_essai_fonctions.py")
            texte = (dossier / fichier).read_text(encoding="utf-8")
            self.assertEqual(texte.count("builtins"), 2 if fichier == "liberte_essai_fonctions.py" else 0)
            for mot in ("subprocess", "socket", "pathlib", "shutil", "importlib", "ctypes", "pickle", "os."):
                self.assertNotIn(mot, texte.replace("pos.", "").replace("mots.", ""), (fichier, mot))
        self.assertIn("hasattr(builtins, nom)", (dossier / "liberte_essai_fonctions.py").read_text(encoding="utf-8"))

    def test_une_action_lue_sans_etre_appelee_passe_par_la_meme_table(self):
        machine, affiche, probleme = lance("mots = ['b', 'a', 'b']\nf = mots.count\nprint(f('b'), max(mots, key=f), "
                                           "sorted(['B', 'a'], key=str.lower))\nmots.append.inconnu")
        self.assertEqual(affiche, "2 b ['a', 'B']\n")
        self.assertIn("AttributeError: 'function' object has no attribute 'inconnu'", probleme)
        for source in ("x = 'a'.encode", "x = str.encode", "x = [].__len__", "x = {}.fromkeys", "x = (1).real",
                       "x = (1.5).hex", "x = range(3).start"):
            self.assertIsInstance(lance(source)[0].probleme, gardien.Limite, source)
        self.assertIn("is_integer", fonctions.METHODES[float])
        self.assertEqual(lance("print((2.0).is_integer(), (2.5).is_integer())")[1], "True False\n")


class LimitesTests(unittest.TestCase):
    """Aucun programme ne gèle ni ne remplit l'ordinateur de Tibo : tout est compté, et arrêté à temps."""

    def test_tout_ce_qui_cherche_a_epuiser_est_arrete(self):
        for source, secondes in EPUISER:
            with self.subTest(source=source[:70]):
                debut = time.monotonic()
                # ceux que seule l'horloge arrête (des opérations rares et lentes) reçoivent très peu de temps
                machine, affiche, probleme = lance(source, **{**PETIT, "secondes": 0.3 if secondes > 6 else 4.0})
                self.assertIsInstance(machine.probleme, gardien.Limite, probleme)
                self.assertLess(time.monotonic() - debut, 5.0)
                self.assertNotIn("panne", probleme)
                self.assertLessEqual(machine.octets, PETIT["octets"] + 3_000_000)

    def test_un_try_ne_rattrape_pas_un_arret(self):
        for source, secondes in EPUISER:
            if secondes > 6:
                continue
            with self.subTest(source=source[:70]):
                machine, affiche, probleme = lance("while True:\n    try:\n        x = 1\n"
                                                   + "\n".join("        " + ligne for ligne in source.split("\n"))
                                                   + "\n    except Exception:\n        pass", **PETIT)
                if isinstance(machine.probleme, gardien.Erreur):       # global, nonlocal… mal placés une fois décalés
                    self.assertEqual(machine.probleme.sorte, "SyntaxError", probleme)
                else:
                    self.assertIsInstance(machine.probleme, gardien.Limite, probleme)
        machine, affiche, probleme = lance("try:\n    while True:\n        pass\nfinally:\n    print('fini')", **PETIT)
        self.assertEqual(affiche, "", "après un arrêt, même son « finally » ne tourne pas")
        self.assertIn("trop d'opérations", probleme)

    def test_les_programmes_tres_emboites_ne_font_pas_tomber_python(self):
        for source in PROFONDS + [s for s, _ in LOURDS]:
            with self.subTest(source=source[:50]):
                self.assertLessEqual(len(source), gardien.SOURCE)
                debut = time.monotonic()
                machine, affiche, probleme = lance(source, **PETIT)
                self.assertLess(time.monotonic() - debut, 5.0)
                self.assertNotIn("panne", probleme)
                if isinstance(machine.probleme, gardien.Erreur):
                    self.assertEqual(machine.probleme.sorte, "SyntaxError", probleme)

    def test_les_vraies_limites(self):
        debut = time.monotonic()
        machine, affiche, probleme = lance("n = 0\nwhile True:\n    n += 1")
        self.assertIn("trop d'opérations (plus de 2 000 000)", probleme)
        self.assertEqual(machine.pas, gardien.PAS + 1)
        self.assertLess(time.monotonic() - debut, 20.0)
        self.assertEqual(probleme.splitlines()[0][:8], "Ligne 3 ")
        machine, affiche, probleme = lance("l = []\nwhile True:\n    l.append('x' * 20000)")
        self.assertIn("fabrique trop de textes et de listes", probleme)
        self.assertLessEqual(machine.octets, gardien.OCTETS + 30_000)
        self.assertGreater(len(machine.monde["l"]), 4000)
        self.assertEqual((gardien.PAS, gardien.SECONDES, gardien.TAILLE, gardien.OCTETS, gardien.APPELS,
                          gardien.SORTIE, gardien.SOURCE), (2_000_000, 10.0, 20_000, 100_000_000, 50, 3_000, 4_000))

    def test_le_temps_est_compte_meme_quand_les_operations_sont_rares(self):
        """Des opérations rares mais très lentes (des nombres choisis pour se gêner dans un ensemble) : c'est
        l'horloge qui arrête le programme, pas le compte des opérations."""
        source = "x = [i * 2305843009213693951 for i in range(6000)]\nwhile True:\n    y = set(x)"
        debut = time.monotonic()
        machine, affiche, probleme = lance(source, secondes=0.4)
        self.assertIn("dure trop longtemps (plus de 0.4 secondes)", probleme)
        self.assertLess(time.monotonic() - debut, 4.0)
        self.assertLess(machine.pas, gardien.PAS)

    def test_le_temps_et_la_place_ne_repartent_pas_de_zero(self):
        machine, affiche, probleme = lance("def gros():\n    return 'x' * 20000\n", octets=200_000, secondes=30)
        self.assertEqual(probleme, "")
        fin, resultats = machine.fin, []
        for _ in range(12):
            resultats.append(machine.calculer("len(gros())"))
        self.assertEqual(machine.fin, fin, "l'heure limite reste celle du début")
        self.assertEqual(resultats[0], (20000, ""))
        self.assertIn("fabrique trop", resultats[-1][1])
        machine = lance("def tourne():\n    while True:\n        pass", pas=5_000)[0]
        self.assertIn("trop d'opérations", machine.calculer("tourne()")[1])
        self.assertIn("trop d'opérations", machine.calculer("tourne()")[1])
        self.assertEqual(machine.calculer("1 + 1"), (2, ""), "le compte des opérations, lui, repart à chaque calcul")

    def test_tibo_peut_arreter_un_programme(self):
        appels = []

        def arret():
            appels.append(1)
            return len(appels) > 20
        machine, affiche, probleme = lance("while True:\n    pass", arret=arret)
        self.assertIn("arrêté à la demande de Tibo", probleme)
        self.assertLess(machine.pas, 5_000)

    def test_ce_qu_il_affiche_et_ce_qu_il_ecrit_ont_une_longueur(self):
        machine, affiche, probleme = lance("for i in range(1000):\n    print('ligne', i)")
        self.assertIn("affiche trop de texte (plus de 3000 lettres)", probleme)
        self.assertLessEqual(len(affiche), gardien.SORTIE)
        self.assertTrue(affiche.startswith("ligne 0\nligne 1\n"), "ce qu'il avait déjà affiché est gardé")
        machine, affiche, probleme = lance("x = 1\n" * 2000)
        self.assertIn("trop long pour ton espace d'essai (plus de 4000 lettres)", probleme)
        self.assertEqual(machine.pas, 0)

    def test_cinquante_appels_emboites_au_plus(self):
        source = "def compte(n):\n    if n == 0:\n        return 0\n    return 1 + compte(n - 1)\nprint(compte({n}))"
        self.assertEqual(lance(source.format(n=gardien.APPELS - 1))[1:], (f"{gardien.APPELS - 1}\n", ""))
        machine, affiche, probleme = lance(source.format(n=gardien.APPELS))
        self.assertIn("plus de 50 appels de fonctions emboîtés", probleme)
        self.assertEqual(probleme.splitlines()[0], "Ligne 4, dans compte : return 1 + compte(n - 1)")
        self.assertEqual(machine.appels, 0, "le compte des appels est revenu à zéro")
        # une écriture plus emboîtée : elle finit bien, ou sur un arrêt net, jamais sur une chute
        source = ("def f(n):\n    for i in range(1):\n        try:\n            if n == 0:\n                return 0\n"
                  "            return max([1 + (0 + (0 + (0 + f(n - 1))))])\n        finally:\n            pass\n"
                  "print(f({n}))")
        for n in (10, 30, 49, 200):
            machine, affiche, probleme = lance(source.format(n=n))
            self.assertTrue(affiche == f"{n}\n" or isinstance(machine.probleme, gardien.Limite), probleme)
            self.assertNotIn("panne", probleme)
        self.assertEqual(lance(source.format(n=10))[1], "10\n")

    def test_rien_d_immense_n_est_fabrique_meme_un_instant(self):
        """Ces opérations sont refusées avant d'être faites : le vrai Python, lui, les ferait d'un seul coup."""
        for source in ("x = 'a' * 10 ** 9", "x = [0] * 10 ** 9", "x = 9 ** 9 ** 9", "x = 1 << 10 ** 9",
                       "x = 'a'.center(10 ** 9)", "x = '1'.zfill(10 ** 9)", "x = f'{1:>999999999}'",
                       "x = '{:>999999999}'.format(1)", "x = format(1, '0100000000d')", "x = round(1.5, 10 ** 9)",
                       "x = list(range(10 ** 9))", "x = sum(range(10 ** 9))", "x = int('9' * 20000)",
                       "import math\nx = math.factorial(10 ** 6)", "x = pow(2, 10 ** 9)",
                       "s = 'a' * 20000\nx = s.replace('a', s)", "s = 'a' * 20000\nx = s.join([s] * 20000)",
                       "l = ['a' * 20000] * 20000\nprint(*l)", "l = ['a'] * 20000\nprint(*l, sep='b' * 20000)",
                       "x = ('{}' * 6000).format(*(['a' * 20000] * 6000))"):
            with self.subTest(source=source):
                debut = time.monotonic()
                tracemalloc.start()
                try:
                    machine, affiche, probleme = lance(source)
                    sommet = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                self.assertIsInstance(machine.probleme, gardien.Limite, probleme)
                self.assertNotIn("panne", probleme)
                self.assertLess(time.monotonic() - debut, 1.0)
                self.assertLess(machine.pas, 3_000)
                self.assertLess(machine.octets, 2_000_000)
                self.assertLess(sommet, 20_000_000, "la mémoire du vrai Python n'a jamais porté cette chose immense")

    def test_un_format_reste_court(self):
        """f"{x:>999999999}" fabriquerait un texte immense d'un seul coup : seuls les formats courts et connus
        passent, et un format inconnu est refusé avec son nom, pas par une panne."""
        self.assertEqual(lance("print(len(f'{1:>200}'), f'{3.14159:.2f}', f'{42:05d}', f'{255:x}', f'{0.5:.0%}', "
                               "f'{1234567:,}', '{:^7}'.format('a'), format(2.5, '6.1f'))")[1:],
                         ("200 3.14 00042 ff 50% 1,234,567    a       2.5\n", ""))
        for source, nom in (("x = f'{1:>201}'", ">201"), ("x = f'{1:>999999999}'", ">999999999"),
                            ("x = '{:>999999999}'.format(1)", ">999999999"), ("x = format(1, '0100000000d')", "0100000000d"),
                            ("x = format('a', '^999')", "^999"), ("n = 10 ** 9\nx = f'{1:>{n}}'", ">1000000000"),
                            ("x = format(1, 'zz' * 500)", "zz" * 10)):
            with self.subTest(source=source):
                machine, affiche, probleme = lance(source)
                self.assertIsInstance(machine.probleme, gardien.Limite, probleme)
                self.assertIn(f"le format « {nom} » n'est pas permis dans ton espace d'essai", probleme)

    def test_rien_ne_grandit_sans_fin_element_par_element(self):
        """Une liste, un ensemble ou un dictionnaire qu'on remplit peu à peu s'arrête à 20 000 éléments, comme ceux
        qu'on fabrique d'un coup : le compte des opérations seul en laisserait passer des centaines de milliers."""
        self.assertEqual(lance("l = []\nfor i in range(20000):\n    l.append(i)\nprint(len(l))")[1:], ("20000\n", ""))
        for source, refus in (
                ("x = []\nfor i in range(30000):\n    x.append(i)", "cette liste devient trop longue"),
                ("x = {}\nfor i in range(30000):\n    x[i] = i", "ce dictionnaire devient trop grand"),
                ("x = set()\nfor i in range(30000):\n    x.add(i)", "cet ensemble devient trop grand"),
                ("x = [0] * 20000\nx.extend([1, 2])", "cette liste devient trop longue"),
                ("x = [0] * 20000\nx += [1]", "cette liste devient trop longue"),
                ("x = [0] * 20000\nx.insert(0, 1)", "cette liste devient trop longue"),
                ("x = {i: i for i in range(20000)}\nx.update({-1: 1})", "ce dictionnaire devient trop grand"),
                ("x = {i: i for i in range(20000)}\nx.setdefault(-1, 1)", "ce dictionnaire devient trop grand"),
                ("x = set(range(20000))\nx.update([-1])", "cet ensemble devient trop grand"),
                ("x = set(range(20000))\nx |= {-1}", "cet ensemble est trop grand"),
                ("x = set(range(20000)) | {-1}", "cet ensemble est trop grand"),
                ("x = {**{i: i for i in range(20000)}, -1: 1}", "ce dictionnaire"),
                ("x = tuple(range(20000)) + (1,)", "ce tuple est trop long"),
                ("x = [0] * 20000 + [1]", "cette liste est trop longue")):
            with self.subTest(source=source):
                machine, affiche, probleme = lance(source)
                self.assertIsInstance(machine.probleme, gardien.Limite, probleme)
                self.assertIn(refus, probleme)
                self.assertIn("pour ton espace d'essai (plus de 20000 éléments)", probleme)
                self.assertLessEqual(len(machine.monde.get("x", ())), gardien.TAILLE + 2)
        for source, refus in (("x = 'a' * 20000 + 'b'", "ce texte est trop long pour ton espace d'essai (plus de 20000 "
                                                        "lettres)"),
                              ("x = 'ab' * 10001", "cela ferait un texte ou une liste trop longue pour ton espace "
                                                   "d'essai (plus de 20000)"),
                              ("a = 'ab' * 9000\nx = f'{a}{a}'", "cela ferait un texte trop long pour ton espace "
                                                                 "d'essai (plus de 20000 lettres)")):
            self.assertIn(refus, lance(source)[2])

    def test_une_valeur_d_une_sorte_inconnue_n_entre_pas(self):
        """Le second verrou : même si une de ses actions fabriquait un jour une valeur que l'espace d'essai ne
        connaît pas (un fichier, des octets, une fonction du vrai Python), elle serait refusée à sa naissance."""
        garde = gardien.Gardien()
        for valeur in (1j, b"octets", bytearray(b"x"), object(), print, open, int, type, iter([1]), (i for i in ()),
                       frozenset(), Ellipsis, NotImplemented, os, os.getcwd, Path("."), io.StringIO(), ValueError("x"),
                       lambda: 0, garde, garde.neuf):
            with self.subTest(valeur=repr(valeur)[:50]):
                with self.assertRaises(gardien.Limite) as refus:
                    garde.neuf(valeur)
                self.assertIn("n'existe pas dans ton espace d'essai", str(refus.exception))
        for valeur in (1, 1.5, True, None, "texte", [1], (1,), {1}, {1: 2}, range(3)):
            self.assertIs(garde.neuf(valeur), valeur)

    def test_une_structure_sans_fond_s_affiche_et_se_compare_sans_danger(self):
        self.assertEqual(lance("a = []\na.append(a)\nprint(a)\nd = {}\nd[1] = d\nprint(d, [d, d])")[1],
                         "[[...]]\n{1: {...}} [{1: {...}}, {1: {...}}]\n")
        double = "a = [0]\nfor i in range(64):\n    a = [a, a]\n"
        for suite in ("print(a)", "print(a == [a])", "print(sorted([a, a]))", "print(a in [a, 1])", "x = str(a)",
                      "x = [a].count(a)", "x = max([a, a])", "x = f'{a}'", "x = repr(a)"):
            machine, affiche, probleme = lance(double + suite)
            self.assertIsInstance(machine.probleme, gardien.Limite, suite)
            self.assertLess(machine.pas, 20_000)
        self.assertIsInstance(lance("a = (0,)\nfor i in range(64):\n    a = (a, a)\nd = {a: 1}")[0].probleme,
                              gardien.Limite)

    def test_une_panne_de_l_espace_d_essai_est_dite_comme_telle(self):
        """Si le code de l'espace d'essai avait lui-même une faute, Liberté ne doit pas croire que c'est la sienne,
        et aucun « try » de son programme ne doit la rattraper."""
        def casse(m, *args):
            raise AttributeError("une faute de Claude")
        ancienne = fonctions.INTERNES["abs"]
        fonctions.INTERNES["abs"] = gardien.Interne("abs", lambda m, args, mots: casse(m))
        try:
            machine, affiche, probleme = lance("try:\n    abs(1)\nexcept Exception:\n    print('rattrapé')")
        finally:
            fonctions.INTERNES["abs"] = ancienne
        self.assertIsInstance(machine.probleme, gardien.Limite)
        self.assertIn("une panne de ton espace d'essai, pas de ton programme (AttributeError : une faute de Claude)",
                      probleme)
        self.assertIn("Dis-le à Tibo et à Claude", probleme)
        self.assertEqual(affiche, "")


if __name__ == "__main__":
    unittest.main()
