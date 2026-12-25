"""Internet pour Liberté : chercher, et lire une page. Rien d'autre.

Ce fichier ne décide pas s'il a le droit d'y aller : cela, c'est Tibo qui le dit, à chaque demande (voir
liberte_dehors.py). Il garde ce qui reste vrai même avec son accord : on lit et on n'envoie rien, ni compte, ni
achat, ni téléchargement ; on ne va jamais chez Tibo (son PC, sa box, les appareils de sa maison) ; et ce qu'une
page raconte n'est qu'un texte écrit par des inconnus, jamais un ordre.
"""
import html
import ipaddress
import re
import socket
import threading
import time
import unicodedata
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests

from src.backend import settings, web_tools
from src.backend.liberte_outils import lisible

AGENT = "IA-Manager-Liberte/190 (lit une page a la demande de la personne devant l'ecran)"
OCTETS = 1_500_000      # d'une page, il ne lit pas plus
PATIENCE = 25           # secondes laissées à une page pour arriver
SAUTS = 4               # renvois suivis, tant qu'ils restent sur le même site
MORCEAU = 2200          # ce qu'il lit d'une page en une fois, au plus : moins si sa tête est déjà pleine
BLOC = 500              # une page est gardée en blocs de cette taille, coupés entre deux lignes
BLOCS = 60              # et il n'en garde pas plus : le début d'une très longue page
LONGUEUR = 400          # une adresse plus longue ne part pas
PROTOCOLES = ("https",)     # seulement des pages chiffrées : le site doit prouver qu'il est bien lui
MOTS = 150              # une recherche plus longue non plus
_TEXTES = ("text/html", "application/xhtml+xml", "text/plain", "text/markdown")
_ENTETES = {"User-Agent": AGENT, "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9",
            "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.5"}


class Refus(Exception):
    """Une adresse ou une page qu'il ne lira pas : le message est la raison, telle qu'on la lui dit.
    « ailleurs » : l'adresse d'un autre site, quand la page voulait l'y envoyer."""

    def __init__(self, raison, ailleurs=""):
        super().__init__(raison)
        self.ailleurs = ailleurs


# Des noms qui ne désignent jamais un site d'Internet, mais un appareil de la maison ou un essai.
_CHEZ_TIBO = (".local", ".lan", ".home", ".internal", ".intranet", ".corp", ".localhost", ".localdomain", ".arpa",
              ".test", ".invalid", ".example", ".onion")
_SITE = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,23}")
_ADRESSE = re.compile(r"(?i)^(?:https?://|www\.)\S+$|^[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}(?:[/?#]\S*)?$")


def site(adresse):
    """Le nom du site d'une adresse, sans « www. » : c'est à un site que Tibo dit « oui, toujours »."""
    try:
        hote = (urlsplit(str(adresse)).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""
    return hote[4:] if hote.startswith("www.") else hote


def est_une_adresse(texte):
    """Vrai si ce qu'il a écrit ressemble à l'adresse d'une page plutôt qu'à des mots à chercher."""
    return bool(_ADRESSE.match(str(texte or "").strip()))


def _sur_internet(numero):
    """Vrai si ce numéro d'ordinateur est sur Internet, et non chez Tibo : son PC, sa box, sa maison."""
    try:
        ip = ipaddress.ip_address(str(numero).split("%")[0])
    except ValueError:
        return False
    return (getattr(ip, "ipv4_mapped", None) or ip).is_global


def verifier_hote(hote):
    """Refuse un nom qui mène chez Tibo plutôt que sur Internet : son PC, sa box, les appareils de sa maison."""
    try:
        numeros = {info[4][0] for info in socket.getaddrinfo(hote, None)}
    except (OSError, UnicodeError):
        if requests.utils.get_environ_proxies("https://" + hote):       # un relais cherche ce nom à sa place
            return
        raise Refus(f"le site « {hote} » ne répond pas : il n'existe pas, ou Internet est coupé") from None
    if not all(_sur_internet(numero) for numero in numeros):
        raise Refus(f"« {hote} » n'est pas sur Internet : c'est l'ordinateur de Tibo ou un appareil de sa maison")


def adresse_sure(texte, reseau=True):
    """L'adresse qu'il a écrite, vérifiée et remise au propre. Lève Refus si elle ne mène pas à une page d'Internet.

    Seulement une page du web, sur son port habituel, vers un site qui porte un nom : ni numéro, ni nom ou mot de
    passe glissé dans l'adresse, ni appareil de la maison. Elle est toujours lue en https : le site doit alors
    prouver qu'il est bien lui, et un appareil de la maison ne peut pas se faire passer pour lui. Avec « reseau »
    à faux, rien ne part encore, pas même la question « où est ce site ? » : c'est la vérification d'avant
    l'accord de Tibo."""
    brut = "".join(str(texte or "").split()).lstrip("«\"'<(").rstrip("»\"'>.,;")
    if brut.endswith(")") and "(" not in brut:
        brut = brut[:-1]
    if not re.match(r"(?i)^[a-z][a-z0-9+.-]*://", brut):
        brut = "https://" + brut
    if len(brut) > LONGUEUR:
        raise Refus("cette adresse est trop longue")
    try:
        u = urlsplit(brut)
        port, hote = u.port, (u.hostname or "").rstrip(".").lower().encode("idna").decode("ascii")
    except (ValueError, UnicodeError):
        raise Refus("ce n'est pas l'adresse d'une page") from None
    protocole = u.scheme.lower()
    if protocole not in ("http", "https"):
        raise Refus("seules les pages du web se lisent : une adresse qui commence par https://")
    if u.username is not None or u.password is not None:
        raise Refus("une adresse qui contient un nom ou un mot de passe ne s'ouvre pas")
    if port not in (None, 80 if protocole == "http" else 443):
        raise Refus("cette adresse vise une porte inhabituelle d'un ordinateur, pas une page du web")
    if not _SITE.fullmatch(hote) or hote.endswith(_CHEZ_TIBO):
        raise Refus(f"« {hote or brut[:40]} » n'est pas le nom d'un site d'Internet")
    if reseau:
        verifier_hote(hote)
    return urlunsplit((protocole if protocole in PROTOCOLES else "https", hote, u.path or "/", u.query, ""))


_CROCHETS = str.maketrans("[]", "()")


def propre(texte):
    """Un texte venu d'Internet, nettoyé : ni caractère invisible, ni ligne vide ou répétée, ni crochets.
    Dans sa tête, les crochets sont la voix de son programme : une page ne doit pas pouvoir l'imiter."""
    texte = unicodedata.normalize("NFC", str("" if texte is None else texte)).replace("\r", "\n").replace("\t", " ")
    texte = "".join(c for c in texte if c == "\n" or unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Co", "Cn"))
    lignes = []
    for ligne in texte.translate(_CROCHETS).split("\n"):
        ligne = " ".join(ligne.split())
        if len(ligne) > 1 and (not lignes or ligne != lignes[-1]):
            lignes.append(ligne)
    return "\n".join(lignes)


_SAUTE = frozenset("script style noscript template svg canvas nav footer form aside iframe button select textarea "
                   "object audio video dialog menu".split())
_BLOC = frozenset("p div br li h1 h2 h3 h4 h5 h6 tr section article main pre blockquote dd dt table ul ol hr "
                  "figcaption header".split())
_SEULES = frozenset("area base br col embed hr img input link meta param source track wbr".split())
# Des parties de page reconnues au nom que leur donne le site : liens « modifier », menus, bandeaux, notes.
_BRUIT = ("mw-editsection", "navbox", "reflist", "cookie", "consent", "noprint", "sidebar", "breadcrumb",
          "newsletter")


class _Lecteur(HTMLParser):
    """Garde d'une page ce qu'un lecteur y lirait : ni programme, ni menu, ni formulaire, ni bandeau."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tout, self.coeur, self.titre = [], [], []
        self.saute = 0          # le nombre de balises à sauter dans lesquelles on se trouve
        self.bruit = None       # [balise, profondeur] d'une partie reconnue à son nom
        self.dans = {"title": 0, "main": 0, "article": 0, "pre": 0}

    def sauter(self, balise):
        """Vrai pour une balise dont on ne lit pas le contenu. Dans un exemple de code, un bouton est un mot du code."""
        return balise in _SAUTE and not (balise == "button" and self.dans["pre"])

    def handle_starttag(self, balise, attributs):
        if self.bruit:
            self.bruit[1] += balise == self.bruit[0]
            return
        if self.sauter(balise):
            self.saute += 1
        elif balise in self.dans:
            self.dans[balise] += 1
        if self.saute:
            return
        noms = " ".join(str(valeur) for nom, valeur in attributs if nom in ("class", "id") and valeur).lower()
        if noms and balise not in _SEULES and balise not in ("html", "body", "main", "article") \
                and any(marque in noms for marque in _BRUIT):
            self.bruit = [balise, 1]
        elif balise in _BLOC:
            self.ecrire("\n")

    def handle_endtag(self, balise):
        if self.bruit:
            self.bruit[1] -= balise == self.bruit[0]
            if not self.bruit[1]:
                self.bruit = None
            return
        if self.sauter(balise):
            self.saute = max(0, self.saute - 1)
        elif balise in self.dans:
            self.dans[balise] = max(0, self.dans[balise] - 1)
        if not self.saute and balise in _BLOC:
            self.ecrire("\n")

    def handle_data(self, donnees):
        if self.bruit or self.saute:
            return
        if self.dans["title"]:
            self.titre.append(donnees)
        else:
            self.ecrire(donnees)

    def ecrire(self, texte):
        self.tout.append(texte)
        if self.dans["main"] or self.dans["article"]:       # le cœur de la page, quand elle le désigne
            self.coeur.append(texte)


def texte_de_page(page):
    """(titre, texte) d'une page du web : ce qu'un lecteur y lirait, sans ses menus ni ses programmes."""
    lecteur = _Lecteur()
    try:
        lecteur.feed(page)
        lecteur.close()
    except Exception:           # une page mal écrite : on garde ce qui a été lu jusque-là
        pass
    coeur, texte = propre("".join(lecteur.coeur)), propre("".join(lecteur.tout))
    texte = coeur if len(coeur) >= 200 else texte
    if len(texte) < 200 and len(page) > 4000:       # une balise jamais refermée a tout avalé : lecture de secours
        brut = re.sub(r"(?is)<(script|style|noscript|svg|template)\b.*?</\1\s*>", " ", page)
        brut = propre(html.unescape(re.sub(r"(?s)<[^>]*>", "\n", brut)))
        texte = brut if len(brut) > len(texte) else texte
    return propre(" ".join("".join(lecteur.titre).split()))[:120], texte


def decouper(texte, taille=BLOC, combien=BLOCS):
    """Une page en blocs, coupés entre deux lignes : il en lit ensuite autant qu'il en tient sous ses yeux."""
    lignes, morceaux, courant = [], [], ""
    for ligne in texte.split("\n"):
        while len(ligne) > taille:                      # une ligne plus longue qu'un morceau : entre deux mots
            coupe = ligne.rfind(" ", taille // 2, taille)
            coupe = coupe if coupe > 0 else taille
            lignes.append(ligne[:coupe])
            ligne = ligne[coupe:].lstrip()
        lignes.append(ligne)
    for ligne in lignes:
        if courant and len(courant) + 1 + len(ligne) > taille:
            morceaux.append(courant)
            courant = ligne
        else:
            courant = f"{courant}\n{ligne}" if courant else ligne
    return (morceaux + [courant] * bool(courant))[:combien]


def _decoder(octets, annonce):
    """Le texte d'une page, dans l'encodage qu'elle annonce : dans sa réponse, sinon dans ses premières lignes."""
    trouve = re.search(r"(?i)charset\s*=\s*[\"']?([\w.:-]+)", annonce)
    nom = trouve.group(1) if trouve else ""
    if not nom:
        trouve = re.search(rb"(?i)<meta[^>]{0,200}charset\s*=\s*[\"']?([\w.:-]+)", octets[:4096])
        nom = trouve.group(1).decode("ascii", "replace") if trouve else ""
    try:
        return octets.decode(nom, "replace") if nom else lisible(octets)
    except (LookupError, ValueError):
        return lisible(octets)


def _sans_compte(demande):
    """Aucun nom ni mot de passe ne part avec une demande, même si le PC en garde un pour ce site."""
    return demande


# Ce qu'on lui dit quand un site répond par un refus.
_ETATS = {401: "cette page demande un compte, et tu n'en as pas", 403: "ce site ne veut pas de ta visite",
          404: "cette page n'existe pas (ou plus)", 410: "cette page n'existe plus",
          429: "ce site trouve qu'on lui demande trop de pages : il faut attendre"}


def _recevoir(adresse, boite):
    """Va chercher une page, et range dans « boite » ce que le site répond.

    Une simple lecture (GET) en https, sans compte ni cookie gardé, sans suivre de renvoi ; le contenu n'est pris
    que si c'est du texte, jusqu'à OCTETS. Tourne à côté de « lire », qui n'attend pas plus que sa patience : un
    site très lent ne le retient pas."""
    try:
        with requests.Session() as session, session.get(
                adresse, headers=_ENTETES, timeout=(6, 12), stream=True, allow_redirects=False,
                auth=_sans_compte) as reponse:
            boite.update(reponse=reponse, etat=reponse.status_code, renvoi=reponse.headers.get("Location", ""),
                         annonce=reponse.headers.get("Content-Type", ""))
            if boite["etat"] == 200 and boite["annonce"].split(";")[0].strip().lower() in _TEXTES:
                for bloc in reponse.iter_content(8192):
                    boite["octets"] += bloc
                    if len(boite["octets"]) >= OCTETS or boite["assez"]:
                        break
    except Exception as erreur:             # « lire » dira pourquoi la page n'est pas venue
        boite["erreur"] = erreur
    finally:
        boite["fini"].set()


def _raccrocher(boite):
    """Abandonne une page qui n'arrive pas, et coupe sa connexion quand c'est possible.
    Sinon elle s'éteint toute seule, au plus tard quand le site se tait."""
    boite["assez"] = True
    try:
        boite["reponse"].raw._fp.fp.raw._sock.shutdown(socket.SHUT_RDWR)
    except Exception:
        pass


def lire(adresse, arret=lambda: False):
    """Lit une page : rend {"adresse", "titre", "texte"}, ou lève Refus avec la raison.

    Un renvoi n'est suivi que s'il reste sur le même site, et chaque adresse est revérifiée. Seul du texte est
    accepté. Toute la lecture tient en PATIENCE secondes, et s'arrête dès que « arret » le demande."""
    debut, depart = time.monotonic(), site(adresse)
    for _ in range(SAUTS + 1):
        adresse = adresse_sure(adresse)
        boite = {"octets": bytearray(), "fini": threading.Event(), "assez": False}
        threading.Thread(target=_recevoir, args=(adresse, boite), daemon=True).start()
        while not boite["fini"].wait(.05):
            if arret() or time.monotonic() - debut > PATIENCE:
                _raccrocher(boite)
                raise Refus("la lecture a été arrêtée" if arret() else "ce site met trop de temps à répondre")
        erreur = boite.get("erreur")
        if arret():
            raise Refus("la lecture a été arrêtée")
        if isinstance(erreur, requests.Timeout):
            raise Refus("ce site met trop de temps à répondre")
        if isinstance(erreur, requests.exceptions.SSLError):
            raise Refus("la connexion protégée avec ce site a échoué : mieux vaut ne pas le lire")
        if erreur is not None:
            raise Refus("ce site ne répond pas, ou Internet est coupé")
        etat, annonce = boite["etat"], boite["annonce"]
        if etat in (301, 302, 303, 307, 308) and boite["renvoi"]:
            suivante = urljoin(adresse, boite["renvoi"])
            if site(suivante) != depart:
                raise Refus(f"cette adresse renvoie vers un autre site, « {site(suivante) or '?'} »", suivante)
            adresse = suivante
            continue
        if etat != 200:
            raise Refus(_ETATS.get(etat, f"le site a répondu par une erreur ({etat})"))
        genre = annonce.split(";")[0].strip().lower()
        if genre not in _TEXTES:
            raise Refus("ce n'est pas une page de texte, mais une image, une vidéo ou un fichier : tu ne "
                        "peux pas l'ouvrir")
        page = _decoder(bytes(boite["octets"][:OCTETS]), annonce)
        titre, texte = texte_de_page(page) if "html" in genre else ("", propre(page))
        if len(texte) < 40:
            raise Refus("cette page ne contient presque pas de texte lisible sans un navigateur")
        return {"adresse": adresse, "titre": titre or site(adresse), "texte": texte}
    raise Refus("cette adresse renvoie sans fin vers une autre")


def moteur():
    """Les moteurs de recherche vers lesquels ses mots peuvent partir.
    Ceux que Tibo a réglés pour toute l'application, puis ceux de secours, dans l'ordre où web_tools les essaie."""
    regles = [nom for nom, cle in (("Brave", "brave_key"), ("votre moteur SearXNG", "searxng_url"))
              if str(settings.get(cle) or "").strip()]
    return " puis ".join(regles + ["DuckDuckGo"]) + ", ou Wikipédia en secours"


def chercher(mots, combien=5):
    """Ce qu'un moteur de recherche propose pour ces mots : ([{"titre", "adresse", "extrait"}], nom du moteur).
    La recherche elle-même est celle du reste de l'application (web_tools) : aucune page n'est lue ici."""
    try:
        trouves, nom = web_tools.search(court(mots, MOTS), combien + 3)
    except Exception:           # un moteur en panne ne doit pas l'empêcher de répondre
        trouves, nom = [], ""
    bons = []
    for resultat in trouves if isinstance(trouves, list) else []:
        adresse = str(resultat.get("url") or "") if isinstance(resultat, dict) else ""
        if re.match(r"(?i)^https?://", adresse) and len(adresse) <= LONGUEUR and site(adresse):
            bons.append({"titre": court(propre(resultat.get("title")), 90) or site(adresse), "adresse": adresse,
                         "extrait": court(propre(resultat.get("snippet")), 220)})
    return bons[:combien], str(nom or "")


def court(texte, n):
    """Un texte sur une seule ligne, coupé à n caractères."""
    texte = " ".join(str("" if texte is None else texte).split())
    return texte[:n - 1] + "…" if len(texte) > n else texte
