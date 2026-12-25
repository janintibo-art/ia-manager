"""Ce qui sort du dossier de Liberté : Internet, et les logiciels que Tibo lui prête. Toujours avec son accord.

Tout est fermé tant que Tibo ne l'a pas ouvert dans les réglages. Ensuite, Liberté demande, Tibo voit sur l'écran
ce qu'il veut exactement, et répond oui ou non. Sans réponse, c'est non. Seul, Liberté ne sort jamais. Internet
se lit, et rien n'y est envoyé (liberte_internet.py). Un logiciel prêté s'ouvre sur l'écran de Tibo : Liberté
choisit lequel, rien d'autre, et ne voit pas ce qui s'y passe.
"""
import ctypes
import os
import re
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from src.backend import liberte_internet as web
from src.backend import settings
from src.backend.liberte_rangement import cle_nom, nom_sur

PATIENCE = 180          # secondes laissées à Tibo pour répondre ; ensuite, c'est non
PAR_HEURE = 30          # recherches et pages en une heure, au plus
PRETES = 12             # logiciels prêtés, au plus
GARDEES = 300           # demandes dont sa mémoire garde la trace
NON = "Rien n'est fait"     # début de ce qu'on lui répond quand une demande n'a pas abouti
SUITE = ("suite", "la suite", "lire la suite", "continuer", "continue")     # pour continuer la page qu'il lisait

DESCRIPTIONS = {
    "internet": "aller lire sur Internet. C'est cet outil qui demande à Tibo : ta demande s'affiche sur son écran "
                "et il clique oui ou non. Ne lui demande donc pas la permission dans ta réponse, sers-toi de l'outil. "
                "demande = quelques mots à chercher ; ou le numéro d'un résultat de ta recherche, pour lire cette "
                "page ; ou l'adresse complète d'une page ; ou « suite » pour continuer la page que tu lisais",
    "logiciel": "ouvrir sur l'écran de Tibo un des logiciels qu'il te prête ({noms}). C'est cet outil qui lui "
                "demande : il clique oui ou non. demande = le nom du logiciel{avec}",
}
AVEC = ", puis si tu veux le mot « avec » et le nom d'un texte de ton dossier à toi, pour l'ouvrir dedans"
AVEC_OEUVRE = (", puis si tu veux le mot « avec » et le titre d'une de tes œuvres, pour l'ouvrir dedans (une mélodie "
               "dans un logiciel de musique, une scène dans Blender ou Godot)")

# Ce qu'on lui répond quand l'accord n'est pas venu.
REPONSES = {
    "non": NON + " : Tibo a dit non. Ce n'est pas une punition et il n'a pas à se justifier : n'insiste pas.",
    "silence": NON + " : Tibo n'a pas répondu à ta demande. Dis-lui que tu attendais son accord.",
    "absent": NON + " : Tibo n'est pas devant l'écran pour dire oui ou non, il te parle peut-être depuis son "
                    "téléphone. Dis-lui ce que tu aimerais faire : il te répondra quand il y sera.",
    "trop": NON + " : tu es déjà beaucoup allé sur Internet depuis une heure. Tu pourras y retourner plus tard.",
}
ACCORDS = {"oui": "oui", "toujours": "oui, sans redemander", "non": "non", "silence": "pas de réponse",
           "absent": "personne devant l'écran", "trop": "trop de demandes en une heure"}
GESTES = {"chercher": "Chercher sur Internet", "page": "Lire une page d'Internet", "logiciel": "Ouvrir"}

# Des logiciels qui exécutent ce qu'on leur donne à lire, ou qui commandent le PC : un texte écrit par Liberté y
# deviendrait un programme. Ceux-là ne se prêtent pas.
INTERDITS = frozenset("""cmd powershell powershell_ise pwsh wt conhost wsl bash sh zsh fish python pythonw py pyw
node deno bun perl ruby php java javaw wscript cscript mshta rundll regsvr msiexec reg regedit regedt schtasks at sc
net netsh wmic bitsadmin certutil curl wget ftp tftp ssh scp sftp telnet runas shutdown taskkill format diskpart
bcdedit cipher takeown icacls attrib mklink sudo su env xargs make osascript open xdg-open start explorer control
mmc gpedit""".split())
_SCRIPTS = (".bat", ".cmd", ".ps1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".py", ".pyw", ".sh", ".jar", ".msi",
            ".lnk", ".scr", ".com", ".pif", ".reg", ".hta", ".cpl")
_OUVERTS = []           # les logiciels ouverts à sa demande, pour ne pas les oublier une fois fermés


def internet_ouvert():
    """Vrai si Tibo lui a ouvert Internet dans les réglages, et n'a pas mis toute l'application hors ligne."""
    return settings.get("liberte_internet") == "oui" and not settings.get("offline_mode")


def sans_redemander():
    """Ce pour quoi Tibo a répondu « oui, toujours » : « chercher », et des noms de sites."""
    liste = settings.get("liberte_internet_toujours")
    return [c for c in liste if isinstance(c, str) and 0 < len(c) < 120][:60] if isinstance(liste, list) else []


def ne_plus_demander(cle):
    liste = sans_redemander()
    if cle and cle not in liste:
        settings.set("liberte_internet_toujours", liste + [cle])


def tout_redemander():
    """Tibo retire tous ses « oui, toujours » : chaque demande repasse par lui."""
    settings.set("liberte_internet_toujours", [])


def interdit(chemin):
    """Pourquoi ce fichier ne se prête pas à Liberté comme logiciel. Rien s'il se prête."""
    fichier = Path(str(chemin))
    nom = fichier.stem.lower()
    if fichier.suffix.lower() in _SCRIPTS or (sys.platform == "win32" and fichier.suffix.lower() != ".exe"):
        return "Seul un logiciel se prête (un fichier .exe sous Windows) : ni script, ni raccourci, ni document."
    if nom in INTERDITS or re.sub(r"[\d._-]+$", "", nom) in INTERDITS:       # « python3.11 », « regsvr32 »
        return ("Ce logiciel exécute ce qu'on lui donne à lire, ou commande le PC : un texte écrit par Liberté y "
                "deviendrait un programme. Il ne se prête pas.")
    if nom.replace("-", "_").startswith("ia_manager") or (
            getattr(sys, "frozen", False) and fichier.name.lower() == Path(sys.executable).name.lower()):
        return "C'est le logiciel où il vit : l'ouvrir une seconde fois abîmerait sa mémoire."
    return ""


def nom_de_logiciel(texte):
    """Le nom sous lequel Liberté connaît un logiciel prêté : court, sans ponctuation qui couperait sa demande."""
    return nom_sur(re.sub(r"[,;:]", " ", str(texte or "")), 30)


# Le fichier de certains logiciels porte un nom que personne ne dit : « FL64 », « Godot_v4.7.2-stable_win64 ».
_NOMS_PARLANTS = ((r"^fl(?:64|32)?(?![a-z0-9])|^fl ?studio", "FL Studio"), (r"^blender", "Blender"), (r"godot", "Godot"))


def nom_propose(chemin):
    """Le nom proposé à Tibo quand il prête un logiciel : celui de son fichier, ou celui que tout le monde lui donne."""
    fichier = Path(re.split(r"[\\/]", str(chemin or ""))[-1]).stem
    return next((nom for motif, nom in _NOMS_PARLANTS if re.search(motif, fichier.lower())), nom_de_logiciel(fichier))


def _cle(nom):
    """« Bloc-notes », « bloc notes » et « BLOC NOTES » désignent le même logiciel."""
    return re.sub(r"[^a-z0-9]+", " ", cle_nom(nom)).strip()


def logiciels():
    """Les logiciels que Tibo lui prête : [{"nom", "chemin"}], dans l'ordre où il les a choisis."""
    liste, bons, vus = settings.get("liberte_logiciels"), [], set()
    for fiche in liste if isinstance(liste, list) else []:
        nom = nom_de_logiciel(fiche.get("nom")) if isinstance(fiche, dict) else ""
        chemin = str(fiche.get("chemin") or "") if nom else ""
        if chemin and _cle(nom) and _cle(nom) not in vus and not interdit(chemin):
            vus.add(_cle(nom))
            bons.append({"nom": nom, "chemin": chemin})
    return bons[:PRETES]


def preter(chemin, nom=""):
    """Tibo prête un logiciel à Liberté, sous un nom. Rend la raison si ce n'est pas possible, sinon rien."""
    chemin = str(chemin or "").strip()
    nom, liste = (nom_de_logiciel(nom) if nom else nom_propose(chemin)), logiciels()
    if not chemin or not _cle(nom) or not Path(chemin).is_file():
        return "Ce fichier n'existe pas, ou son nom ne peut pas servir."
    if interdit(chemin):
        return interdit(chemin)
    if any(_cle(nom) == _cle(fiche["nom"]) for fiche in liste):
        return f"Un logiciel prêté s'appelle déjà « {nom} »."
    if len(liste) >= PRETES:
        return f"Il a déjà {PRETES} logiciels : reprenez-en un d'abord."
    settings.set("liberte_logiciels", liste + [{"nom": nom, "chemin": chemin}])
    return ""


def reprendre(nom):
    """Tibo reprend un logiciel qu'il avait prêté."""
    settings.set("liberte_logiciels", [f for f in logiciels() if _cle(f["nom"]) != _cle(nom)])


def choisir(demande):
    """Le logiciel prêté que désigne sa demande, et ce qu'il a écrit après (le nom d'un de ses textes, ou rien).
    (None, "") si Tibo ne lui prête rien de ce nom."""
    tete, *suite = re.split(r"(?i)\s+avec\s+|\s*[:,]\s*", " ".join(str(demande or "").split()), maxsplit=1)
    cle, pretes = _cle(tete), sorted(logiciels(), key=lambda f: -len(f["nom"]))
    fiche = next((f for f in pretes if _cle(f["nom"]) == cle), None) or next(
        (f for f in pretes if f" {_cle(f['nom'])} " in f" {cle} "), None)       # « ouvrir le Bloc-notes »
    if fiche is None:                   # « Godot », prêté sous le nom de son fichier : « Godot_v4.7.2-stable_win64 »
        proches = [f for f in pretes if _cle(f["nom"]).split()[0] in [m for m in cle.split() if len(m) > 2]]
        fiche = proches[0] if len(proches) == 1 else None
    reste = re.sub(r"(?i)^(?:(?:mon|le|ce) texte|mon|le)\s+", "", suite[0].strip(" .«»\"'")) if suite else ""
    return (fiche, reste.strip(" «»\"'")) if fiche else (None, "")


@contextmanager
def _hors_de_l_exe():
    """Le temps d'ouvrir un logiciel prêté : il doit démarrer comme si Tibo l'avait ouvert lui-même.

    Installé, IA Manager est un seul fichier .exe : il déballe ses bibliothèques dans un dossier temporaire, et dit
    à Windows de les chercher là d'abord. Un logiciel ouvert depuis l'exe en hériterait, prendrait peut-être ces
    bibliothèques pour les siennes, et démarrerait mal. Rend les variables d'environnement à lui donner, sans ce
    qui mène à ce dossier (None hors de l'exe : il n'y a rien à retirer), et rend à Windows sa façon habituelle de
    chercher, juste le temps de l'ouverture."""
    dossier = str(getattr(sys, "_MEIPASS", "") or "") if getattr(sys, "frozen", False) else ""
    if not dossier:
        yield None
        return
    racine = os.path.normcase(dossier).rstrip("\\/") + os.sep
    air = {}
    for nom, valeur in os.environ.items():
        gardes = [partie for partie in valeur.split(os.pathsep)
                  if not (os.path.normcase(partie).rstrip("\\/") + os.sep).startswith(racine)]
        if gardes:
            air[nom] = os.pathsep.join(gardes)
    windows = None
    if sys.platform == "win32":
        try:
            windows = ctypes.windll.kernel32
            windows.SetDllDirectoryW(None)
        except Exception:               # sans cette précaution, le logiciel s'ouvre comme avant
            windows = None
    try:
        yield air
    finally:
        if windows is not None:
            try:
                windows.SetDllDirectoryW(dossier)
            except Exception:
                pass


def lancer(fiche, texte=None, prepare=None):
    """Ouvre un logiciel prêté sur l'écran de Tibo, avec au plus un texte du dossier de Liberté, ou une de ses
    œuvres : « prepare » est alors ce que son atelier a préparé pour ce logiciel (atelier.pour).
    Rend la raison si rien ne s'ouvre, sinon rien. De la demande de Liberté, seul le nom du logiciel sert : aucun
    de ses mots ne devient une commande ni une option."""
    chemin = Path(fiche["chemin"])
    if interdit(chemin) or not chemin.is_file():
        return "ce logiciel n'est plus là où Tibo l'avait choisi"
    _OUVERTS[:] = [ouvert for ouvert in _OUVERTS if ouvert.poll() is None]
    try:
        with _hors_de_l_exe() as air:
            _OUVERTS.append(subprocess.Popen(
                [str(chemin)] + (list(prepare) if prepare else [str(texte)] if texte else []),
                cwd=str(chemin.parent), shell=False, env=air,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    except (OSError, ValueError) as erreur:
        return f"ce logiciel n'a pas voulu s'ouvrir ({web.court(erreur, 120)})"
    return ""


def question(genre, quoi, cle="", de_lui=False):
    """Ce que l'écran montre à Tibo : la demande telle qu'elle partira, et le bouton « toujours » s'il y en a un."""
    if genre == "chercher":
        return {"genre": genre, "toujours": "Oui, sans redemander pour ses recherches",
                "texte": f"Liberté demande à chercher sur Internet : « {quoi} ». Ces mots partiront vers "
                         f"{web.moteur()}."}
    if genre == "page":
        deja = bool(cle) and cle in sans_redemander()
        return {"genre": genre, "toujours": f"Oui, toujours pour {cle}" if cle and not deja else "",
                "texte": f"Liberté demande à lire cette page d'Internet : {quoi}" + (
                    f"\nVous avez dit « toujours » pour {cle}. Mais cette adresse, c'est lui qui l'a écrite : elle "
                    "vous est montrée quand même." if deja and de_lui else "")}
    return {"genre": genre, "toujours": "", "texte": f"Liberté demande à ouvrir sur votre écran : {quoi}."}


class Porte:
    """Là où ses demandes attendent la réponse de Tibo. « sorties » : la trace que sa mémoire en garde."""

    def __init__(self, sorties):
        self.sorties = sorties
        self.accord = None      # comment poser la question à celui qui est devant l'écran ; None : il n'y a personne

    @contextmanager
    def devant(self, accord):
        """Le temps d'une réponse : Tibo est devant l'écran (« accord » lui pose la question) ou n'y est pas."""
        self.accord = accord
        try:
            yield
        finally:
            self.accord = None

    def demander(self, genre, quoi, cle="", arret=lambda: False, de_lui=False):
        """Demande à Tibo, sauf s'il a déjà dit « oui, toujours » pour cela, et note tout, les refus aussi.
        Rend sa réponse (« oui », « toujours », « non », « silence », « absent », « trop ») et ce qu'il faut dire à
        Liberté si ce n'est pas oui. Un « toujours » ne vaut ni quand personne n'est devant l'écran, ni pour une
        adresse que Liberté a écrite lui-même (« de_lui ») : celle-là pourrait emporter ce qu'il sait."""
        maintenant = time.time()
        recentes = sum(1 for s in self.sorties if isinstance(s, dict) and s.get("genre") != "logiciel"
                       and s.get("accord") in ("oui", "toujours") and maintenant - _nombre(s.get("t")) < 3600)
        if genre != "logiciel" and recentes >= PAR_HEURE:
            reponse = "trop"
        elif self.accord is None:
            reponse = "absent"
        elif cle and not de_lui and cle in sans_redemander():
            reponse = "toujours"
        else:
            reponse = self.accord(question(genre, quoi, cle, de_lui), arret)
            reponse = reponse if reponse in ("oui", "toujours", "non") else "silence"
            if reponse == "toujours":
                if cle:
                    ne_plus_demander(cle)
                else:
                    reponse = "oui"
        self.sorties.append({"t": maintenant, "genre": genre, "quoi": web.court(quoi, 300), "accord": reponse})
        del self.sorties[:-GARDEES]
        return reponse, REPONSES.get(reponse, "")


def _nombre(valeur):
    return valeur if isinstance(valeur, (int, float)) and not isinstance(valeur, bool) else 0.0


def datees(sorties):
    """Ses demandes dont la trace est lisible : une mémoire abîmée ou retouchée à la main ne doit rien casser."""
    return [s for s in sorties if isinstance(s, dict) and 86400 < _nombre(s.get("t")) < 4e9]


def texte_sorties(sorties):
    """Le fichier demandes.txt de son dossier : tout ce qu'il a demandé hors de son dossier, et la réponse."""
    lignes = [f"{datetime.fromtimestamp(s['t']):%d/%m/%Y %H:%M}  {GESTES.get(s.get('genre'), 'Demande')} : "
              f"{s.get('quoi')}  ->  {ACCORDS.get(s.get('accord'), 'pas de réponse')}" for s in datees(sorties)]
    return ("Ce que Liberté a demandé hors de son dossier, et la réponse\n"
            "(Internet se lit seulement ; un logiciel s'ouvre sur l'écran, il ne le pilote pas.)\n\n"
            + "\n".join(lignes) + "\n")
