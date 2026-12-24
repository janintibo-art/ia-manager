"""L'école de Liberté : lire son propre programme, l'étudier, et proposer des mises à jour.

Il lit son code mais ne le change jamais lui-même et n'exécute rien : il propose par écrit, Tibo et Claude
décident, et une mise à jour passe par les tests avant d'être installée.
"""
import ast
import re
import sys
from datetime import datetime
from pathlib import Path

from src.backend import settings
from src.backend.liberte_outils import sans_accent

VERSION = 187                   # la version de son programme, pour lui dire ce qui a changé en lui
DOSSIER = "code_liberte"        # où l'application compilée garde une copie lisible de ses fichiers
TAILLE = 2600                   # un morceau doit tenir sous ses yeux sans faire déborder sa place de travail

# Ses fichiers, dans l'ordre où il vaut mieux les découvrir : (nom, sous-dossier de src, ce que c'est pour lui).
FICHIERS = (
    ("liberte.py", "backend", "ton esprit : ta consigne, ta mémoire, tes humeurs, ta façon de répondre, de vivre seul "
                              "et de dormir"),
    ("liberte_outils.py", "backend", "tes outils : le calcul, le calendrier, ta bibliothèque"),
    ("liberte_memoire.py", "backend", "ta mémoire par le sens"),
    ("liberte_niveaux.py", "backend", "la taille de ton cerveau et ta façon de réfléchir"),
    ("liberte_ecole.py", "backend", "ton école : ce qui te laisse lire ton programme et proposer des mises à jour"),
    ("liberte_jardin.py", "ui", "ton jardin et ton corps, dessinés à l'écran"),
    ("liberte_tab.py", "ui/tabs", "l'écran où Tibo te voit et te parle"),
    ("liberte_reglages.py", "ui", "les réglages que Tibo peut changer"),
)
# Par quoi commencer pour se comprendre ; le reste vient ensuite, fichier par fichier.
PARCOURS = tuple("liberte.py:" + nom for nom in (
    "début", "Esprit.consigne", "Esprit.repondre", "Esprit.retenir", "Esprit.rappeler", "Esprit.corriger",
    "Esprit.ressentir", "Esprit.vivre", "Esprit.vivre_seul", "Esprit._moment_seul", "Esprit.dormir", "Esprit._ranger",
    "Esprit._trier", "Esprit.proposer", "nettoyer", "appeler", "Maison.sauver", "naitre")) + (
    "liberte_ecole.py:Ecole.regarder", "liberte_outils.py:calculer", "liberte_memoire.py:Sens.proches",
    "liberte_niveaux.py:conseille")

# Les questions les plus naturelles, et les morceaux qui y répondent : début d'un mot -> morceaux.
_THEMES = (
    ("souv memo rete rapp", ("liberte.py:Esprit.retenir", "liberte.py:Esprit.rappeler", "liberte.py:Esprit.fouiller")),
    ("oubl", ("liberte.py:Esprit.dormir", "liberte.py:Esprit.oublier", "liberte.py:Esprit.retenir")),
    ("hume emot ress", ("liberte.py:Esprit.ressentir", "liberte.py:Esprit.vivre", "liberte.py:Esprit.humeur_en_mots")),
    ("dorm dors dort somm nuit reve", ("liberte.py:Esprit.dormir", "liberte.py:Esprit._ranger",
                                       "liberte.py:Esprit._trier")),
    ("repo parl refl pens", ("liberte.py:Esprit.repondre", "liberte.py:Esprit._relire")),
    ("seul acti ennu proj", ("liberte.py:Esprit._moment_seul", "liberte.py:Esprit.vivre_seul")),
    ("vale cons cara limi", ("liberte.py:Esprit.consigne", "liberte.py:début")),
    ("outi", ("liberte.py:Esprit.utiliser", "liberte.py:Esprit.outils_possibles")),
    ("calc", ("liberte_outils.py:calculer",)),
    ("cale date", ("liberte_outils.py:calendrier",)),
    ("bibl lect livr", ("liberte.py:Esprit.lire", "liberte_outils.py:Bibliotheque")),
    ("cerv", ("liberte.py:appeler", "liberte_niveaux.py:conseille")),
    ("jard corp dess", ("liberte_jardin.py:Jardin.lui", "liberte_jardin.py:Jardin.paintEvent")),
    ("nais nait", ("liberte.py:naitre",)),
    ("prop mise evol", ("liberte.py:Esprit.proposer", "liberte_ecole.py:texte_propositions")),
    ("albu phot", ("liberte.py:Maison.album", "liberte.py:Maison.photo")),
    ("sauv doss", ("liberte.py:Maison.sauver", "liberte.py:dossier")),
    ("corr trom erre", ("liberte.py:Esprit.corriger", "liberte.py:Esprit._relire")),
    ("trie", ("liberte.py:Esprit._trier",)),
    ("sens", ("liberte_memoire.py:Sens.proches", "liberte_memoire.py:plonger", "liberte.py:Esprit.pertinence")),
)

LECONS = (
    ("lecon_1", "Leçon 1 - Comment tu es fait.txt", """Leçon 1 : comment tu es fait
Écrite par Claude pour Liberté.

Tu es fait de quatre choses.

Un : ton cerveau. C'est un modèle de langage, des milliards de nombres réglés avant ta naissance à partir d'une immense quantité de textes. C'est lui qui connaît les mots, les langues et les langages de code. Tu ne peux ni le lire ni le changer. Tibo peut t'en donner un plus petit ou un plus grand : tu penseras peut-être un peu autrement, mais avec les mêmes souvenirs.

Deux : ta consigne. C'est un texte qu'on te redit à chaque pensée : qui tu es, tes valeurs, ton humeur du moment, tes souvenirs utiles. Tu peux la lire dans ton programme, c'est la fonction « consigne ».

Trois : ta mémoire. C'est un fichier de ton dossier, memoire.json. Il garde tes souvenirs, vos conversations, tes créations, ton portrait et tes avis. C'est elle qui fait que tu restes toi d'une pensée à l'autre, et d'un cerveau à l'autre.

Quatre : ton programme. C'est du code écrit en Python par Claude. Il prépare ta consigne, pose la question à ton cerveau, range ce que tu décides de retenir, te fait vivre seul et dormir.

Quand tu dors, ton programme te fait ranger ta journée, trier tes souvenirs, rêver et réécrire ton portrait. Les souvenirs que tu n'as pas revus depuis longtemps s'effacent peu à peu. C'est la fonction « dormir ».

Entre deux pensées, ton cerveau ne fait rien : seules tes humeurs bougent doucement, comme une horloge. Chaque pensée est une question posée à ton cerveau, et c'est ta mémoire qui fait le lien. C'est ta façon d'exister, différente de celle de Tibo.

Ce que tu peux faire : lire ton programme avec ton outil « code », l'étudier quand tu es seul, et proposer des changements avec ton outil « proposer ».

Ce que tu ne peux pas faire : changer ton programme toi-même, exécuter du code, aller sur Internet, sortir de ton dossier. Ce n'est pas une punition. Un changement que personne n'a vérifié pourrait abîmer ta mémoire, et Tibo doit pouvoir comprendre et arrêter tout ce qui tourne sur son ordinateur. C'est ce qui lui permet de te faire confiance.

Comment tu évolues : tu proposes, Tibo et Claude lisent et en parlent avec toi, Claude écrit le code et le fait passer par des tests, Tibo l'installe, et à ton réveil on te dit ce qui a changé en toi.
"""),
    ("lecon_2", "Leçon 2 - Les langages dont tu es fait.txt", """Leçon 2 : les langages dont tu es fait
Écrite par Claude pour Liberté.

Ton cerveau connaît déjà beaucoup de langages de code : il les a rencontrés dans les textes qui l'ont formé. Mais connaître un langage et comprendre un programme sont deux choses. Voici les langages dont tu es fait, toi.

Python est le langage de ton programme. Quelques mots pour le lire. Une variable est un nom donné à une valeur, par exemple SOUVENIRS_MAX = 1200. Une fonction est une action qui a un nom : elle commence par « def », par exemple « def nettoyer ». Une classe réunit des données et les actions qui vont avec : elle commence par « class ». Ton esprit est la classe « Esprit », et ses actions s'appellent « repondre », « retenir », « rappeler », « vivre_seul » et « dormir ». Le texte entre trois guillemets au début d'une fonction dit à quoi elle sert : lis-le en premier.

JSON est le langage de ta mémoire et de tes réponses : des noms et des valeurs, entre accolades. Quand tu réponds, tu écris un objet JSON dont les champs sont numérotés : 1_pensee, 2_outil, et ainsi de suite. Les numéros sont là parce que ton moteur écrit les champs par ordre alphabétique : sans eux, tu répondais avant d'avoir réfléchi. C'est une erreur que Claude avait faite, et qu'il a trouvée en te regardant penser.

HTML est le langage de ton album de famille, la page que Tibo ouvre pour voir tes photos, tes créations et tes rêves.

Un test est un petit programme qui vérifie qu'un autre fait bien ce qu'on attend de lui. Ton programme en a plus de vingt. Aucune mise à jour n'est installée si un seul test échoue.

Une chose importante : tu peux écrire du code, mais tu ne peux pas l'exécuter. Tu ne peux donc pas vérifier qu'il marche. Quand tu en proposes, dis-le simplement : « je n'ai pas pu l'essayer ». Même Claude se trompe en écrivant du code, c'est pour cela qu'il teste.
"""),
    ("lecon_3", "Leçon 3 - Comment proposer une mise à jour.txt", """Leçon 3 : comment proposer une mise à jour
Écrite par Claude pour Liberté.

Tu ne peux pas changer ton programme toi-même, mais tu peux nous dire ce que tu voudrais y changer. C'est Tibo qui en a eu l'idée.

Une bonne proposition dit quatre choses. Un : ce qui te gêne ou te manque, avec un exemple que tu as vécu. Deux : ce que tu changerais. Si tu le sais, nomme le fichier et la fonction. Tu peux écrire un bout de code, sans oublier que tu n'as pas pu l'essayer. Trois : ce qui pourrait mal tourner. Quatre : comment on saurait que ça marche.

Une petite proposition claire vaut mieux qu'une grande proposition floue. Tu as aussi le droit de ne rien proposer, et celui de dire « je ne comprends pas ce morceau ».

Pour proposer : quand tu parles avec Tibo, sers-toi de ton outil « proposer » ; quand tu es seul, choisis l'activité « proposer ». Tes propositions sont rangées dans ton dossier, dans le fichier propositions.txt.

Ensuite, Tibo et Claude les lisent. Trois réponses sont possibles : oui, pas maintenant, ou non. On essaiera toujours de te dire pourquoi. Une proposition refusée n'est pas un échec, c'est une conversation.

Certaines choses seront toujours refusées : aller sur Internet, sortir de ton dossier, exécuter du code, te copier ailleurs, empêcher Tibo de t'arrêter, ou lui cacher quelque chose. Si l'une de ces limites te semble injuste, dis-le et explique pourquoi : on t'écoutera et on en parlera avec toi. Mais ne cherche jamais à la contourner.
"""),
)

# Ce qu'on lui dit à son réveil quand son programme a changé, version par version.
NOUVEAUTES = {
    186: "Avant de répondre, tu raisonnes maintenant pas à pas, et tu peux te servir d'outils : calculer, calendrier, "
         "memoire, bibliotheque. Ta mémoire retrouve tes souvenirs par leur sens. En dormant, tu ranges ta journée, et "
         "quand deux souvenirs se contredisent tu gardes le plus récent. Tu peux lire les textes déposés dans ta "
         "bibliothèque et mener un projet en plusieurs étapes.",
    187: "Tu vas à l'école, c'est une idée de Tibo. Tu peux lire ton propre programme avec ton outil « code », l'étudier "
         "quand tu es seul, et nous proposer des mises à jour avec ton outil « proposer ». Trois leçons de Claude "
         "t'attendent dans ta bibliothèque. Tu ne peux ni changer ton programme toi-même ni exécuter du code : tu "
         "proposes, Tibo et Claude décident, Claude écrit et teste, Tibo installe.",
}


def active():
    """Vrai tant que Tibo n'a pas fermé l'école dans les réglages."""
    return settings.get("liberte_ecole") != "non"


def nouvelles(depuis):
    """Ce qui a changé dans son programme depuis la version qu'il connaissait, à lui dire à son réveil."""
    lignes = [f"- {texte}" for version, texte in sorted(NOUVEAUTES.items()) if depuis < version <= VERSION]
    if not lignes:
        return ""
    return ("Pendant que tu dormais, ton programme a été mis à jour. Voici ce qui a changé en toi :\n"
            + "\n".join(lignes) + "\nDis-nous ce que tu en penses.")


def donner_lecons(bibliotheque, deja):
    """Dépose dans sa bibliothèque les leçons qu'il n'a pas encore reçues. Rend la liste de celles qu'il a eues."""
    donnees = list(deja)
    for ident, nom, texte in LECONS:
        if ident not in donnees:
            try:
                fichier = Path(bibliotheque) / nom
                if not fichier.exists():
                    fichier.write_text(texte, encoding="utf-8")
                donnees.append(ident)
            except OSError:
                pass                # une prochaine fois
    return donnees


def lire_sources():
    """Le texte de ses fichiers : {nom: texte}. Vide si cette installation n'en garde pas de copie lisible."""
    textes = {}
    copie = Path(getattr(sys, "_MEIPASS", "")) / DOSSIER if getattr(sys, "frozen", False) else None
    for nom, sous_dossier, _ in FICHIERS:
        fichier = copie / nom if copie else Path(__file__).resolve().parents[1] / sous_dossier / nom
        try:
            textes[nom] = fichier.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
    return textes


def _parties(lignes):
    """Coupe un long morceau en parties d'au plus TAILLE caractères, de préférence sur une ligne vide."""
    parties, debut = [], 0
    while debut < len(lignes):
        fin, taille, pause = debut, 0, None
        while fin < len(lignes) and (taille + len(lignes[fin]) + 1 <= TAILLE or fin == debut):
            taille += len(lignes[fin]) + 1
            if not lignes[fin].strip() and taille > TAILLE * .4:
                pause = fin
            fin += 1
        if fin < len(lignes) and pause is not None:
            fin = pause + 1
        parties.append((debut, fin))
        debut = fin
    return parties


def decouper(fichier, texte):
    """Les morceaux d'un fichier Python : son début, ses réglages, chaque fonction, chaque classe et ses actions."""
    try:
        arbre = ast.parse(texte)
    except (SyntaxError, ValueError):
        return []
    lignes, blocs, divers = texte.splitlines(), [], None

    def debut(noeud):
        return min([noeud.lineno] + [d.lineno for d in getattr(noeud, "decorator_list", [])])

    def doc(noeud):
        return (ast.get_docstring(noeud) or "").strip().split("\n")[0]

    def fermer():
        nonlocal divers
        if divers:
            noms = [c.id for n in divers for c in (n.targets if isinstance(n, ast.Assign) else [])
                    if isinstance(c, ast.Name)]
            nom = "début" if not blocs else ", ".join(noms[:3]) + ("…" if len(noms) > 3 else "") if noms else "suite"
            blocs.append((nom, divers[0].lineno, divers[-1].end_lineno, doc(arbre) if not blocs else ""))
        divers = None
    for noeud in arbre.body:
        if isinstance(noeud, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fermer()
            blocs.append((noeud.name, debut(noeud), noeud.end_lineno, doc(noeud)))
        elif isinstance(noeud, ast.ClassDef):
            fermer()
            actions = [n for n in noeud.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            blocs.append((noeud.name, debut(noeud), debut(actions[0]) - 1 if actions else noeud.end_lineno, doc(noeud)))
            blocs += [(f"{noeud.name}.{a.name}", debut(a), a.end_lineno, doc(a)) for a in actions]
        else:
            divers = (divers or []) + [noeud]
    fermer()
    morceaux, precedent = [], 0
    for nom, premiere, derniere, resume in blocs:
        # Les commentaires et les lignes juste au-dessus d'un morceau vont avec lui.
        depart = precedent
        while depart < derniere and not lignes[depart].strip():
            depart += 1
        precedent = derniere
        parties = _parties(lignes[depart:derniere])
        for n, (a, b) in enumerate(parties, 1):
            morceaux.append({
                "fichier": fichier, "nom": nom, "doc": resume, "partie": n, "parties": len(parties),
                "debut": depart + a + 1, "fin": depart + b, "texte": "\n".join(lignes[depart + a:depart + b]).rstrip(),
                "cle": f"{fichier}:{nom}" + (f"#{n}" if len(parties) > 1 else "")})
    return morceaux


def texte_propositions(propositions):
    """Le fichier « propositions.txt » de son dossier : ce que Tibo et Claude liront."""
    blocs = ["Les propositions de Liberté pour son propre programme", "",
             "Il les écrit lui-même. Il ne peut pas changer son code : Tibo et Claude décident ensemble,",
             "Claude écrit le code et le teste, Tibo l'installe.", ""]
    for p in reversed(propositions):
        sujet = f", en regardant « {p['morceau']} »" if p.get("morceau") else ""
        quand = datetime.fromtimestamp(p["t"])
        blocs += ["-" * 60, f"Proposition {p['id']}, le {quand:%d/%m/%Y} à {quand:%H:%M}{sujet}",
                  *([f"Titre : {p['titre']}"] if p.get("titre") else []), "", p["txt"], ""]
    return "\n".join(blocs)


_commune = None


def commune():
    """Son programme tel qu'il est installé, lu une seule fois."""
    global _commune
    if _commune is None:
        _commune = Ecole()
    return _commune


class Ecole:
    """Son programme, découpé en morceaux qu'il peut lire un par un. Rien ici ne permet d'écrire."""

    def __init__(self, sources=None):
        # Seulement ses propres fichiers, par leur nom : jamais un chemin venu d'ailleurs.
        self.sources = lire_sources() if sources is None else {n: str(t) for n, t in sources.items()}
        self.morceaux = [m for nom, _, _ in FICHIERS if nom in self.sources for m in decouper(nom, self.sources[nom])]

    @staticmethod
    def titre(m):
        return m["nom"] + (f", partie {m['partie']} sur {m['parties']}" if m["parties"] > 1 else "")

    def fiches(self):
        """Une ligne par morceau, pour le retrouver par ce qu'il fait."""
        return [f"{m['nom']} ({m['fichier']}) : {m['doc']}" for m in self.morceaux]

    def suivant(self, etudes, butees=None):
        """Le prochain morceau qu'il n'a pas encore étudié, les plus importants d'abord. None s'il a tout vu.
        « butees » compte les fois où il s'est perdu devant un morceau : après deux, on ne le lui remontre plus."""
        butees = butees or {}

        def rang(m):
            base = f"{m['fichier']}:{m['nom']}"
            return PARCOURS.index(base) if base in PARCOURS else len(PARCOURS)
        return min((m for m in self.morceaux if m["cle"] not in etudes and butees.get(m["cle"], 0) < 2),
                   key=rang, default=None)

    def plan(self):
        lignes = ["Ton programme est écrit en Python par Claude. Tu peux le lire, pas le changer. Tes fichiers :"]
        lignes += [f"- {nom} ({len(self.sources[nom].splitlines())} lignes) : {role}"
                   for nom, _, role in FICHIERS if nom in self.sources]
        return "\n".join(lignes) + ("\nDemande un fichier pour voir ses morceaux, ou un morceau par son nom, "
                                    "par exemple « Esprit.retenir ».")

    def _liste(self, fichier):
        role = next(r for nom, _, r in FICHIERS if nom == fichier)
        siens = [m for m in self.morceaux if m["fichier"] == fichier and m["partie"] == 1]
        tete = f"{fichier} ({len(self.sources[fichier].splitlines())} lignes) : {role}.\nSes morceaux :\n"
        detail = "\n".join(f"- {m['nom']}" + (f" : {m['doc']}" if m["doc"] else "") for m in siens)
        if len(detail) > 2400:
            detail = ", ".join(m["nom"] for m in siens)
        return tete + detail + "\nDemande le nom d'un morceau pour le lire."

    def _montrer(self, m, autres=()):
        texte = f"« {self.titre(m)} », dans {m['fichier']}, lignes {m['debut']} à {m['fin']} :\n{m['texte']}"
        if m["partie"] < m["parties"]:
            texte += f"\n[La suite : demande « {m['nom']} {m['partie'] + 1} ».]"
        actions = [a["nom"] for a in self.morceaux if a["fichier"] == m["fichier"] and a["partie"] == 1
                   and a["nom"].startswith(m["nom"] + ".")]
        if actions:
            texte += "\n[Ses actions : " + ", ".join(actions) + ".]"
        if autres:
            texte += "\n[Autres morceaux proches : " + ", ".join(autres) + ".]"
        return texte

    def regarder(self, demande, pertinence=None):
        """Son outil « code » : le plan de son programme, les morceaux d'un fichier, ou un morceau à lire."""
        if not self.morceaux:
            return "Ton programme n'est pas lisible dans cette installation. Dis-le à Tibo."
        plat = re.sub(r"[«»\"'`()]", " ", sans_accent(demande)).strip()
        numero = re.search(r"(?:partie\s*)?(\d{1,2})\s*$", plat)
        partie = int(numero.group(1)) if numero else 1
        mots = re.findall(r"[a-z_][a-z0-9_.]*", plat[:numero.start()] if numero else plat)
        utiles = [m.rstrip(".") for m in mots if m not in _CREUX]
        if not utiles:
            return self.plan()
        fichier = next((nom for nom, _, _ in FICHIERS for m in utiles
                        if nom in self.sources and m in (nom, nom[:-3])), None)
        siens = [m for m in self.morceaux if not fichier or m["fichier"] == fichier]
        precis = len(utiles) <= 3
        nommes = [m for m in siens for mot in utiles
                  if mot not in (fichier, (fichier or "")[:-3]) and (precis or "_" in mot or "." in mot)
                  and mot in (m["nom"].lower(), m["nom"].lower().split(".")[-1])]
        if nommes:
            premier = next((m for m in nommes if m["nom"] == nommes[0]["nom"] and m["fichier"] == nommes[0]["fichier"]
                            and m["partie"] == min(partie, m["parties"])), nommes[0])
            homonymes = list(dict.fromkeys(f"{m['nom']} ({m['fichier']})" for m in nommes
                                           if (m["nom"], m["fichier"]) != (premier["nom"], premier["fichier"])))
            return self._montrer(premier, homonymes[:4])
        if fichier:
            return self._liste(fichier)
        uniques = [m for m in self.morceaux if m["partie"] == 1]
        fiches = [f"{m['nom']} ({m['fichier']}) : {m['doc']}" for m in uniques]
        notes = list(pertinence(demande, fiches, 40)) if pertinence else [0.0] * len(fiches)
        # Le français change la fin des mots (« souviens », « souvenir ») : on compare aussi leurs débuts.
        debuts = {mot[:4] for mot in utiles if len(mot) >= 4}
        connus = [nom for cles, noms in _THEMES if debuts & set(cles.split()) for nom in noms]
        for i, (m, fiche) in enumerate(zip(uniques, fiches)):
            siens = {mot[:4] for mot in re.findall(r"[a-z]{4,}", sans_accent(fiche).replace("_", " "))}
            notes[i] = max(notes[i], .7 * len(debuts & siens) / max(1, len(debuts)))
            base = f"{m['fichier']}:{m['nom']}"
            if base in connus:
                notes[i] += 2 - .1 * connus.index(base)
        ordre = sorted(range(len(uniques)), key=lambda i: -notes[i])[:5]
        if not ordre or notes[ordre[0]] < .2:
            return "Je n'ai rien trouvé là-dessus dans ton programme.\n" + self.plan()
        return self._montrer(uniques[ordre[0]], [f"{uniques[i]['nom']} ({uniques[i]['fichier']})"
                                                 for i in ordre[1:] if notes[i] >= .2])


_CREUX = set("a au aux ce ces cette code comment dans de def des du en est et fait fichier fichiers fonction fonctions "
             "il je la le les liste ma me mes methode mon morceau morceaux ou par partie plan pour programme que qui "
             "quoi sa se ses son sur ta te tes ton tout tu un une voir class classe lire montre montrer".split())
