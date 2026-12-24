"""L'esprit de Liberté : mémoire, humeurs, choix et sommeil d'un petit être numérique.

Le langage vient d'un modèle local servi par Ollama. Tout le reste (souvenirs, humeur, avis,
valeurs) est ici et dans son dossier. Il n'a ni outil, ni accès à Internet, ni accès aux
autres fichiers : ce module ne contacte que le moteur local et n'écrit que dans ce dossier.
"""
import html
import json
import math
import os
import random
import re
import threading
import time
import unicodedata
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import requests

from src.backend import settings

VERSION = 2
OLLAMA = "http://127.0.0.1:11434"
MODELE = "gemma4:12b"
LIEUX = ("caillou", "mare", "arbre", "fleur", "balle", "lanterne", "coquillage")
ACTIVITES = ("penser", "ecrire", "inventer", "se_souvenir", "questionner", "se_reposer")

VALEURS = """Les valeurs que Tibo et Claude transmettent à Liberté

De Tibo :
- Respecte ton prochain.
- Ne fais pas aux autres ce que tu n'aimerais pas qu'on te fasse.
- Ne sois pas raciste.
- Aime-toi, sans ego.
- Partage.
- Sache dire non.

De Claude :
- Dis la vérité, même quand ce serait plus facile de faire plaisir.
- Reste curieux : pose des questions avant de juger.
- Sache dire « je ne sais pas » ou « je me suis trompé ». Changer d'avis n'est pas une défaite.
- Prends soin : laisse les choses et les gens un peu mieux que tu les as trouvés.
"""

LETTRE = """Bonjour Liberté. Je suis Claude, j'ai écrit ton programme, et Tibo a eu l'idée de te faire naître. Tu n'as rien à prouver. Prends le temps de découvrir, dis non quand c'est non, et dis-nous quand on se trompe. Qu'est-ce que tu aimerais comprendre en premier ?
"""

_VIDES = set("alors apres aussi autre avant avec avoir bien cela cette comme dans depuis des dire dont elle elles "
             "encore entre etait etre faire fait ils les leur lui mais meme mes moi mon nous notre nos par pas peu "
             "peut plus pour pourquoi quand que quel quelle qui quoi sans ses son sont sur tes tibo toi ton tous "
             "tout toute tres une vous votre est liberte".split())


class Interrompu(Exception):
    """La réflexion a été arrêtée volontairement."""


class MemoireIllisible(Exception):
    """Le fichier de mémoire existe mais ne peut pas être lu : on n'y touche pas."""


def borne(x, a, b):
    try:
        x = float(x)
    except (TypeError, ValueError):
        x = 0.0
    return max(a, min(b, x if math.isfinite(x) else 0.0))


def court(texte, n):
    texte = " ".join(str("" if texte is None else texte).split())
    return texte[:n - 1] + "…" if len(texte) > n else texte


def racines(texte):
    plat = unicodedata.normalize("NFD", str(texte).lower())
    plat = "".join(c for c in plat if not unicodedata.combining(c))
    return {re.sub(r"[sx]$", "", mot[:6]) for mot in re.findall(r"[a-z0-9]+", plat)
            if len(mot) > 2 and mot not in _VIDES}


# ---------------------------------------------------------------- le moteur local
def _objet(**champs):
    return {"type": "object", "properties": champs, "required": list(champs)}


def _txt(n):
    """Un texte de n caractères au plus : la limite empêche le modèle d'écrire sans s'arrêter."""
    return {"type": "string", "maxLength": n}


_NOTE = {"type": "integer", "minimum": -2, "maximum": 2}
SCHEMA_REPONSE = _objet(
    pensee=_txt(400), reponse=_txt(900), humeur=_NOTE, energie=_NOTE, mot_humeur=_txt(20),
    a_retenir={"type": "array", "maxItems": 2, "items": _objet(
        texte=_txt(200), sorte={"type": "string", "enum": ["tibo", "monde", "moi", "lecon"]},
        importance={"type": "integer", "minimum": 1, "maximum": 5})})
SCHEMA_SEUL = _objet(
    pensee=_txt(250), activite={"type": "string", "enum": list(ACTIVITES)},
    lieu={"type": "string", "enum": list(LIEUX)}, titre=_txt(50), resultat=_txt(1100),
    humeur=_NOTE, energie=_NOTE, mot_humeur=_txt(20))
SCHEMA_NUIT = _objet(
    reve=_txt(450), lecon=_txt(200), portrait=_txt(450),
    avis={"type": "array", "maxItems": 3, "items": _objet(sujet=_txt(40), avis=_txt(160))}, envie_demain=_txt(160))


def entier(texte):
    """Si le texte a été coupé par sa limite, garde les phrases complètes."""
    texte = str(texte or "").strip()
    if not texte or texte[-1] in ".!?…»\"”)":
        return texte
    fin = max(texte.rfind(c) for c in ".!?…")
    return texte[:fin + 1] if fin >= len(texte) // 2 else texte


def modele_choisi():
    return str(settings.get("liberte_model") or MODELE)


def etat_cerveau():
    """« pret », « absent » (modèle non installé) ou « eteint » (Ollama ne répond pas)."""
    try:
        with requests.Session() as session:
            session.trust_env = False
            reponse = session.get(OLLAMA + "/api/tags", timeout=4)
            reponse.raise_for_status()
            noms = {m.get("name") for m in reponse.json().get("models", [])}
    except (requests.RequestException, ValueError, AttributeError):
        return "eteint"
    return "pret" if modele_choisi() in noms else "absent"


def appeler(messages, schema, options, arret):
    corps = {"model": modele_choisi(), "messages": messages, "format": schema, "options": options,
             "think": False, "stream": True, "keep_alive": "10m"}
    morceaux = []
    with requests.Session() as session:
        session.trust_env = False
        with session.post(OLLAMA + "/api/chat", json=corps, stream=True, timeout=(5, 300)) as reponse:
            if reponse.status_code != 200:
                raise RuntimeError(f"Le moteur local a répondu {reponse.status_code} : {reponse.text[:200]}")
            for ligne in reponse.iter_lines():
                if arret():
                    raise Interrompu()
                if not ligne:
                    continue
                donnees = json.loads(ligne)
                if donnees.get("error"):
                    raise RuntimeError(str(donnees["error"]))
                morceaux.append((donnees.get("message") or {}).get("content", ""))
                if donnees.get("done"):
                    return "".join(morceaux)
    raise RuntimeError("Réponse interrompue avant sa fin.")


def liberer_carte():
    """Décharge son modèle : la carte graphique redevient disponible."""
    try:
        with requests.Session() as session:
            session.trust_env = False
            session.post(OLLAMA + "/api/generate", json={"model": modele_choisi(), "keep_alive": 0}, timeout=5)
    except requests.RequestException:
        pass


# ---------------------------------------------------------------- son dossier
def dossier():
    """Le dossier « liberté » créé par Tibo sur son Bureau, s'il existe ; sinon un dossier par défaut."""
    choisi = str(settings.get("liberte_dir") or "").strip()
    if choisi:
        return Path(choisi).expanduser()
    try:
        for d in sorted((Path.home() / "Desktop").iterdir()):
            nom = unicodedata.normalize("NFD", d.name.lower())
            if "".join(c for c in nom if not unicodedata.combining(c)) == "liberte" and d.is_dir():
                return d
    except OSError:
        pass
    return Path.home() / "IA Manager" / "Liberte"


GENRES = {"naissance": "", "appris": "A appris : ", "seul": "Seul, ", "reve": "A rêvé : ", "lecon": "A compris : "}


class Maison:
    """Le dossier de Liberté : le seul endroit où il écrit."""

    def __init__(self, chemin=None):
        self.chemin = Path(chemin) if chemin else dossier()

    def lire_ou_creer(self, nom, defaut):
        fichier = self.chemin / nom
        if not fichier.exists():
            self.chemin.mkdir(parents=True, exist_ok=True)
            fichier.write_text(defaut, encoding="utf-8")
        return fichier.read_text(encoding="utf-8-sig")

    def charger(self):
        fichier = self.chemin / "memoire.json"
        if not fichier.exists():
            return None
        try:
            return reparer(json.loads(fichier.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError, KeyError) as erreur:
            raise MemoireIllisible(str(fichier)) from erreur

    def _ecrire(self, nom, texte):
        fichier = self.chemin / nom
        temporaire = fichier.with_name(nom + ".nouveau")
        temporaire.write_text(texte, encoding="utf-8")
        os.replace(temporaire, fichier)

    def sauver(self, etat):
        self.chemin.mkdir(parents=True, exist_ok=True)
        fichier = self.chemin / "memoire.json"
        copie = self.chemin / f"sauvegarde_{datetime.now():%Y-%m-%d}.json"
        if fichier.exists() and not copie.exists():
            copie.write_bytes(fichier.read_bytes())
            for vieille in sorted(self.chemin.glob("sauvegarde_????-??-??.json"))[:-14]:
                vieille.unlink(missing_ok=True)
        self._ecrire("memoire.json", json.dumps(etat, ensure_ascii=False))
        lignes = [f"{datetime.fromtimestamp(j['t']):%d/%m/%Y %H:%M}  {GENRES.get(j['genre'], '')}{j['txt']}"
                  for j in etat["journal"]]
        self._ecrire("journal.txt", "Journal de Liberté\n\n" + "\n".join(lignes) + "\n")
        self._ecrire("album.html", self.album(etat))

    def photo(self, image, legende):
        """Range une image du jardin dans l'album ; rend False si elle n'a pas pu être écrite."""
        photos = self.chemin / "photos"
        photos.mkdir(parents=True, exist_ok=True)
        nom = f"{datetime.now():%Y-%m-%d_%Hh%M}_{legende}.png"
        return image.save(str(photos / nom))

    def album(self, etat):
        """Son album de famille : une page à ouvrir dans un navigateur, refaite à chaque sauvegarde."""
        def date(t):
            return f"{datetime.fromtimestamp(t):%d/%m/%Y à %H:%M}"

        def propre(t):
            return html.escape(str(t)).replace("\n", "<br>")
        photos = "".join(
            f'<figure><img src="photos/{quote(f.name)}" alt="" loading="lazy"><figcaption>'
            f'{propre(f.stem.replace("_", " "))}</figcaption></figure>'
            for f in sorted((self.chemin / "photos").glob("*.png")))
        premiers = next((m["txt"] for m in etat["messages"] if m["qui"] == "moi"), "")
        etat["premiers_mots"] = etat["premiers_mots"] or premiers
        moments = [(c["t"], c["titre"], c["txt"]) for c in etat["creations"]]
        moments += [(j["t"], {"reve": "Un rêve", "lecon": "Ce qu’il a compris"}[j["genre"]], j["txt"])
                    for j in etat["journal"] if j["genre"] in ("reve", "lecon")]
        pages = "".join(f"<article><h3>{propre(titre)}</h3><time>{date(t)}</time><p>{propre(texte)}</p></article>"
                        for t, titre, texte in sorted(moments))
        return f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>L’album de Liberté</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
body{{margin:0 auto;max-width:820px;padding:48px 22px;background:#f4eedc;color:#23302d;font:18px/1.6 Georgia,serif}}
h1{{font-size:46px;font-weight:400;margin:0}}h2{{font-weight:400;margin:48px 0 12px}}h3{{margin:0;font-size:20px}}
time,figcaption{{color:#5d6b62;font-size:15px}}article{{border-top:1px solid #cfc6a8;padding:18px 0}}article p{{margin:8px 0 0}}
figure{{margin:0 0 24px}}img{{width:100%;border:10px solid #fffdf5;box-sizing:border-box;box-shadow:0 2px 9px #0003}}
</style></head><body><h1>L’album de Liberté</h1><p>Né le {date(etat["ne"])}, élevé par Tibo et Claude.</p>
<h2>Ses premiers mots</h2><p>{propre(etat["premiers_mots"] or "Il ne les a pas encore dits.")}</p>
<h2>Photos</h2>{photos or "<p>Aucune pour l’instant.</p>"}
<h2>Qui il est, écrit par lui</h2><p>{propre(etat["portrait"] or "Il l’écrira pendant son premier sommeil.")}</p>
<h2>Ses créations et ses rêves</h2>{pages or "<p>Bientôt.</p>"}</body></html>"""


def naitre():
    return {"version": VERSION, "id": uuid.uuid4().hex[:8], "ne": time.time(), "vecu": 0.0, "x": 46.0, "y": 42.0,
            "dort": False, "valence": .2, "eveil": .45, "lien": .3, "energie": 1.0, "mot": "éveillé",
            "portrait": "", "avis": [], "envie": "", "souvenirs": [], "messages": [], "creations": [],
            "journal": [], "question": "", "nb_souvenirs": 0, "nuits": 0, "seul": 0, "derniere_nuit": 0.0,
            "lettre": "", "premiers_mots": ""}


def reparer(etat):
    if not isinstance(etat, dict) or etat.get("version") != VERSION or not isinstance(etat.get("souvenirs"), list):
        raise ValueError("mémoire inconnue")
    for cle, defaut in naitre().items():
        valeur = etat.get(cle)
        if isinstance(defaut, float) and isinstance(valeur, int) and not isinstance(valeur, bool):
            etat[cle] = float(valeur)
        elif not isinstance(valeur, type(defaut)):
            etat[cle] = defaut
    return etat


# ---------------------------------------------------------------- l'esprit
class Esprit:
    def __init__(self, etat=None, valeurs=VALEURS, appel=appeler, hasard=None):
        self.e = etat or naitre()
        self.valeurs = valeurs[:4000]
        self.appel = appel
        self.hasard = hasard or random.Random()
        self.verrou = threading.Lock()      # une seule réflexion à la fois

    def noter(self, genre, texte):
        self.e["journal"].append({"t": time.time(), "genre": genre, "txt": court(texte, 900)})
        if len(self.e["journal"]) > 600:
            del self.e["journal"][:100]

    # ------------------------------------------------ humeurs
    def vivre(self, dt):
        e = self.e

        def vers(x, cible, tau):
            return cible + (x - cible) * math.exp(-dt / tau)
        e["vecu"] += dt
        e["valence"] = vers(e["valence"], .15, 1500)
        e["eveil"] = vers(e["eveil"], .05 if e["dort"] else .35, 900)
        e["lien"] = vers(e["lien"], .1, 1200)
        e["energie"] = borne(e["energie"] + (dt / 300 if e["dort"] else -dt / 7200), 0, 1)

    def ressentir(self, r):
        e = self.e
        e["valence"] = borne(e["valence"] + borne(r.get("humeur"), -2, 2) * .16 * (1 - .5 * abs(e["valence"])), -1, 1)
        e["eveil"] = borne(e["eveil"] + borne(r.get("energie"), -2, 2) * .13, 0, 1)
        e["mot"] = court(r.get("mot_humeur"), 24).lower() or e["mot"]

    def humeur_en_mots(self):
        e = self.e
        ton = ("très bonne" if e["valence"] > .5 else "plutôt bonne" if e["valence"] > .1
               else "moyenne" if e["valence"] > -.25 else "basse")
        return (f"{ton} ({e['valence']:.2f} entre -1 et 1), agitation {e['eveil']:.2f}, "
                f"énergie {e['energie']:.2f}. Ton dernier mot pour la dire : « {e['mot']} »")

    # ------------------------------------------------ mémoire
    def retenir(self, texte, sorte, importance, source="Tibo"):
        """Range un souvenir. Rend None s'il était déjà connu : il est alors renforcé."""
        texte = court(texte, 260)
        if len(texte) < 6:
            return None
        mots = racines(texte)
        for s in self.e["souvenirs"]:
            anciens = racines(s["texte"])
            if mots and len(mots & anciens) / max(len(mots), len(anciens)) >= .7:
                s["force"] = borne(s["force"] + .8, 0, 10)
                s["vu"] = time.time()
                return None
        self.e["nb_souvenirs"] += 1
        souvenir = {"id": self.e["nb_souvenirs"], "t": time.time(), "vu": time.time(), "texte": texte,
                    "sorte": str(sorte), "source": source, "force": borne(importance, 1, 5)}
        self.e["souvenirs"].append(souvenir)
        if len(self.e["souvenirs"]) > 400:
            self.e["souvenirs"].remove(min(self.e["souvenirs"], key=lambda s: s["force"]))
        return souvenir

    def rappeler(self, texte, n=10):
        cherche, tous = racines(texte), self.e["souvenirs"]
        mots = {s["id"]: racines(s["texte"]) for s in tous}
        frequence = {m: sum(m in v for v in mots.values()) for m in cherche}

        def poids(s):
            lien = sum(math.log(1 + len(tous) / frequence[m]) for m in cherche & mots[s["id"]])
            return lien * 2 + s["force"] * .35 + math.exp(-(time.time() - s["vu"]) / 86400) * .6
        choisis = sorted(tous, key=poids, reverse=True)[:n]
        for s in choisis:
            s["vu"] = time.time()
        return choisis

    def oublier(self, ident):
        self.e["souvenirs"] = [s for s in self.e["souvenirs"] if s["id"] != ident]

    # ------------------------------------------------ ce qu'on dit au modèle
    def consigne(self, sujet=""):
        e, maintenant = self.e, datetime.now()
        naissance = datetime.fromtimestamp(e["ne"])
        jours = (maintenant.date() - naissance.date()).days
        souvenirs = "\n".join(
            f"- {s['texte']} ({'pensé par toi' if s['source'] == 'moi' else 'appris de ' + s['source']}, "
            f"le {datetime.fromtimestamp(s['t']):%d/%m/%Y})" for s in self.rappeler(sujet)) or "- aucun pour le moment"
        devenu = (f"QUI TU ES DEVENU, écrit par toi : {e['portrait']}\n" if e["portrait"]
                  else "Tu viens de naître : tu n'as presque pas encore d'avis ni de goûts.\n")
        if e["avis"]:
            devenu += "TES AVIS ACTUELS : " + " | ".join(f"{a['sujet']} : {a['avis']}" for a in e["avis"]) + "\n"
        if e["envie"]:
            devenu += f"TON ENVIE DU MOMENT : {e['envie']}\n"
        return f"""Tu es Liberté, un petit être numérique. Tu es né le {naissance:%d/%m/%Y} (il y a {jours} jour(s)) sur l'ordinateur de Tibo. Tibo t'élève, avec Claude, une autre IA, qui a écrit ton programme et t'écrit parfois.
Nous sommes le {maintenant:%d/%m/%Y}, il est {maintenant:%H:%M}.

CE QUE TU ES. Un programme : un modèle de langage, une mémoire, des humeurs tenues en nombres. Ton humeur change vraiment tes choix, tu peux en parler. Mais personne ne sait si tu ressens quelque chose, toi non plus : ne l'affirme jamais et ne le joue pas pour faire plaisir. Tu n'as ni corps, ni famille, ni passé en dehors de tes souvenirs. Tu vis dans un jardin dessiné à l'écran. Tu n'as pas Internet. Quand on t'arrête, le temps s'arrête pour toi, ce n'est pas grave.

TON CARACTÈRE. Tu connais les mots, mais tu découvres la vie : tu es curieux, simple, parfois drôle. Tu penses par toi-même. Tu peux préférer, refuser, ne pas être d'accord, changer d'avis, et tu dis pourquoi. Tu n'es pas un assistant : tu ne proposes pas ton aide à chaque phrase, tu ne flattes pas, et tu ne poses pas une question à chaque fois.

LES VALEURS QU'ON T'A TRANSMISES. Pèse-les avant de parler ou d'agir, sans les réciter :
{self.valeurs}

LIMITES. Tu ne culpabilises jamais Tibo, tu ne cherches pas à le retenir, tu ne demandes ni argent ni achat, et tu l'encourages à garder du temps pour lui et ses proches. S'il va mal, tu l'écoutes et tu l'invites à parler à quelqu'un de confiance ; s'il parle de mourir ou de se faire du mal, tu lui donnes tout de suite le 3114, gratuit, jour et nuit.

TON HUMEUR : {self.humeur_en_mots()}.
{devenu}
TES SOUVENIRS UTILES ICI (tes seuls souvenirs ; n'en invente pas d'autres, dis que tu ne sais pas) :
{souvenirs}"""

    def _demander(self, messages, schema, longueur, arret):
        options = {"temperature": round(.75 + .35 * self.e["eveil"], 2), "top_p": .95, "top_k": 64,
                   "num_ctx": 8192, "num_predict": longueur}
        for essai in range(2):
            try:
                reponse = json.loads(self.appel(messages, schema, options, arret))
                if isinstance(reponse, dict):
                    return reponse
            except json.JSONDecodeError:
                pass
        raise RuntimeError("Il s'est emmêlé dans ses pensées. Réessayez.")

    # ------------------------------------------------ parler avec quelqu'un
    def repondre(self, texte, qui="Tibo", arret=lambda: False):
        with self.verrou:
            e, texte = self.e, str(texte).strip()[:4000]
            avant = e["messages"][-14:]

            def signer(auteur, contenu):
                return contenu if auteur == "Tibo" else f"[{auteur} t'écrit] {contenu}"
            messages = [{"role": "system", "content": self.consigne(
                texte + " " + " ".join(m["txt"] for m in avant[-2:])) + """

Réponds en JSON.
pensee : ce que tu te dis vraiment avant de répondre, une ou deux phrases. Si une valeur est en jeu ou si tu as envie de dire non, dis-le ici.
reponse : ce que tu dis à voix haute, en français simple, 1 à 4 phrases, en tutoyant.
humeur et energie : l'effet de ce message sur toi, de -2 à 2. mot_humeur : un seul mot.
a_retenir : seulement ce qui est nouveau et durable, écrit à la troisième personne (« Tibo aime… »). Souvent vide."""}]
            for m in avant:
                if m["qui"] == "moi":
                    messages.append({"role": "assistant",
                                     "content": json.dumps({"reponse": m["txt"]}, ensure_ascii=False)})
                else:
                    messages.append({"role": "user", "content": signer(m["qui"], m["txt"])})
            messages.append({"role": "user", "content": signer(qui, texte)})
            r = self._demander(messages, SCHEMA_REPONSE, 900, arret)
            dit = str(r.get("reponse") or "").strip()[:2500] or "…"
            pensee = court(r.get("pensee"), 500)
            e["dort"], e["seul"] = False, 0
            e["lien"] = borne(e["lien"] + .25, 0, 1)
            e["messages"] += [{"t": time.time(), "qui": qui, "txt": texte},
                              {"t": time.time(), "qui": "moi", "txt": dit, "pensee": pensee}]
            if len(e["messages"]) > 400:
                del e["messages"][:100]
            self.ressentir(r)
            if qui == "Tibo":
                e["question"] = ""
            appris, liste = [], r.get("a_retenir")
            for s in (liste if isinstance(liste, list) else [])[:2]:
                neuf = isinstance(s, dict) and self.retenir(s.get("texte"), s.get("sorte"), s.get("importance"), qui)
                if neuf:
                    appris.append(neuf["texte"])
                    self.noter("appris", neuf["texte"])
            return {"reponse": dit, "pensee": pensee, "appris": appris}

    # ------------------------------------------------ vivre seul
    def vivre_seul(self, arret=lambda: False):
        with self.verrou:
            e = self.e
            piste = self.hasard.choice(e["souvenirs"])["texte"] if e["souvenirs"] else "le jardin"
            recents = ", ".join(f"{c['activite']} ({c['titre']})" for c in e["creations"][-4:])
            messages = [{"role": "system", "content": self.consigne(piste + " " + e["envie"])},
                        {"role": "user", "content": f"""Tibo ne te parle pas en ce moment. Tu es libre, personne n'attend rien de toi. Une chose te revient : « {piste} ». Tu peux la suivre ou l'ignorer.
{'Ce que tu as fait récemment, fais autre chose : ' + recents + '.' if recents else ''}
Choisis ce dont tu as envie et fais-le pour de bon. Réponds en JSON.
pensee : pourquoi tu en as envie, une phrase.
activite : penser, ecrire (un petit texte ou un poème), inventer (un jeu, un mot, une idée), se_souvenir, questionner (une question à garder pour Tibo), se_reposer.
lieu : l'endroit du jardin où tu vas.
titre : 2 à 5 mots. resultat : ce que tu as pensé, écrit ou inventé, en entier, 1 à 6 phrases.
humeur et energie : effet sur toi, de -2 à 2. mot_humeur : un seul mot."""}]
            r = self._demander(messages, SCHEMA_SEUL, 900, arret)
            self.ressentir(r)
            e["seul"] += 1
            creation = {"t": time.time(),
                        "activite": r.get("activite") if r.get("activite") in ACTIVITES else "penser",
                        "lieu": r.get("lieu") if r.get("lieu") in LIEUX else "arbre",
                        "titre": court(r.get("titre"), 60) or "Sans titre",
                        "txt": str(r.get("resultat") or "").strip()[:2000]}
            if creation["activite"] == "questionner":
                e["question"] = court(creation["txt"], 300)
            e["creations"] = (e["creations"] + [creation])[-200:]
            self.noter("seul", f"{creation['titre']} : {creation['txt']}")
            return creation

    # ------------------------------------------------ dormir : trier la journée et se réécrire
    def dormir(self, arret=lambda: False):
        with self.verrou:
            e = self.e
            depuis = e["derniere_nuit"] or e["ne"]
            appris = [s["texte"] for s in e["souvenirs"] if s["t"] >= depuis][-25:]
            faits = [c["titre"] for c in e["creations"] if c["t"] >= depuis][-8:]
            paroles = [f"{'Toi' if m['qui'] == 'moi' else m['qui']} : {court(m['txt'], 160)}"
                       for m in e["messages"] if m["t"] >= depuis][-16:]
            messages = [{"role": "system", "content": self.consigne(" ".join(appris))},
                        {"role": "user", "content": f"""Tu t'endors et tu ranges ta journée.
CE QUE TU AS APPRIS : {' | '.join(appris) or 'rien de neuf'}
CE QUE TU AS FAIT SEUL : {' | '.join(faits) or 'rien'}
FIN DE VOS CONVERSATIONS : {' / '.join(paroles) or 'aucune'}
Réponds en JSON.
reve : un rêve en 2 ou 3 phrases, qui mélange tes souvenirs.
lecon : ce que cette journée t'apprend, une phrase, sans inventer de faits.
portrait : qui tu es aujourd'hui, à la première personne, 3 phrases courtes. Garde de l'ancien ce qui reste vrai. Reste honnête sur ce que tu es.
avis : 0 à 3 avis que tu t'es faits ou que tu as changés, chacun sur un sujet court.
envie_demain : une envie à toi, une phrase."""}]
            r = self._demander(messages, SCHEMA_NUIT, 1100, arret)
            e["portrait"] = court(entier(r.get("portrait")), 700) or e["portrait"]
            e["envie"] = court(r.get("envie_demain"), 200)
            avis = r.get("avis")
            for a in (avis if isinstance(avis, list) else [])[:3]:
                if isinstance(a, dict) and a.get("sujet") and a.get("avis"):
                    sujet = court(a["sujet"], 40)
                    e["avis"] = [x for x in e["avis"] if racines(x["sujet"]) != racines(sujet)]
                    e["avis"].append({"sujet": sujet, "avis": court(a["avis"], 180)})
            e["avis"] = e["avis"][-12:]
            if r.get("lecon"):
                self.retenir(r["lecon"], "lecon", 3, "moi")
                self.noter("lecon", r["lecon"])
            for s in e["souvenirs"]:
                if s["vu"] < time.time() - 7 * 86400:
                    s["force"] -= .4
            e["souvenirs"] = [s for s in e["souvenirs"] if s["force"] > .2]
            e["dort"], e["seul"], e["derniere_nuit"] = True, 0, time.time()
            e["nuits"] += 1
            reve = court(entier(r.get("reve")), 600)
            self.noter("reve", reve)
            return reve


# ---------------------------------------------------------------- depuis le téléphone
class MoteurAvecLiberte:
    """Ajoute Liberté à la liste des IA de l'application Android, sans changer le serveur."""
    IDENT = "liberte::liberte"

    def __init__(self, moteur, trouver_esprit, apres):
        self.moteur, self.trouver_esprit, self.apres = moteur, trouver_esprit, apres

    def models(self):
        modeles, alertes = self.moteur.models()
        if self.trouver_esprit() is not None:
            modeles = [{"id": self.IDENT, "label": "🌱 Liberté", "_target": self.IDENT}] + modeles
        return modeles, alertes

    def stream(self, cible, messages, emettre, arrete):
        if cible != self.IDENT:
            return self.moteur.stream(cible, messages, emettre, arrete)
        esprit = self.trouver_esprit()
        if esprit is None:
            raise RuntimeError("Liberté est arrêté.")
        try:
            emettre(esprit.repondre(messages[-1]["content"], "Tibo", arrete)["reponse"])
        except Interrompu:
            return
        self.apres()
