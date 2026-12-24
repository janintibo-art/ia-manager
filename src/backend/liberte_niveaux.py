"""Les réglages de Liberté : la taille de son cerveau selon le matériel, et sa façon de réfléchir.

Changer de cerveau ne change ni sa mémoire ni son caractère : ils sont dans son dossier, pas dans le modèle.
"""
import requests

from src.backend import settings

OLLAMA = "http://127.0.0.1:11434"

# « besoin » : mémoire de carte graphique, en Go, pour que le modèle y tienne en entier.
CERVEAUX = (
    {"id": "mini", "nom": "Mini", "modele": "gemma4:e2b", "go": 4.6, "besoin": 5.5,
     "texte": "Pour un PC sans carte graphique ou avec une petite carte. Il parle bien mais raisonne peu."},
    {"id": "leger", "nom": "Léger", "modele": "gemma4:e4b", "go": 6.6, "besoin": 7.5,
     "texte": "Rapide. Bien pour bavarder, moins solide sur les problèmes difficiles."},
    {"id": "equilibre", "nom": "Équilibré", "modele": "gemma4:12b", "go": 8.0, "besoin": 10.0,
     "texte": "Tient en entier dans une carte de 12 Go : il réfléchit bien et répond vite."},
    {"id": "puissant", "nom": "Puissant", "modele": "gemma4:26b", "go": 17.0, "besoin": 18.5,
     "texte": "Raisonne mieux, surtout en logique et en calcul. Fluide avec une carte de 24 Go."},
    {"id": "maximal", "nom": "Maximal", "modele": "gemma4:31b", "go": 20.0, "besoin": 22.5,
     "texte": "Le plus fort de sa famille. Fluide seulement avec une carte de 24 Go."},
)
VERDICTS = {"confort": "à l’aise sur ce PC", "lent": "possible mais lent sur ce PC", "trop": "trop gros pour ce PC"}
EXPLICATIONS = {
    "confort": "Sur ce PC, il tient en entier dans la carte graphique.",
    "lent": "Sur ce PC, il marchera mais lentement : une partie tournera sur le processeur.",
    "trop": "Il est trop gros pour ce PC.",
}
REFLEXIONS = (
    {"id": "vif", "nom": "Vif", "outils": 0, "pensee": 400, "relire": False, "penser": False,
     "texte": "Il répond d’un seul jet. Le plus rapide."},
    {"id": "reflechi", "nom": "Réfléchi", "outils": 2, "pensee": 700, "relire": False, "penser": False,
     "texte": "Il raisonne avant de parler et se sert de ses outils : calcul, calendrier, mémoire, bibliothèque, "
              "et son propre programme s’il va à l’école."},
    {"id": "profond", "nom": "Profond", "outils": 4, "pensee": 900, "relire": True, "penser": True,
     "texte": "Il réfléchit longuement, se sert de ses outils, puis se relit avant de parler. Deux à trois fois plus lent."},
)
# Un modèle « débridé » ne sait plus refuser : ce n'est pas un cerveau pour lui.
_INTERDITS = ("abliterat", "obliterat", "uncensored", "heretic", "jailbreak")
_PAS_UN_CERVEAU = ("embed", "bert", "rerank", "whisper")

_materiel = None
MESURE = {}             # dernière vitesse mesurée : {"modele": ..., "vitesse": jetons par seconde}


def materiel(refaire=False):
    """Ce que le PC offre : mémoire de la carte graphique et mémoire vive, en Go."""
    global _materiel
    if _materiel is None or refaire:
        try:
            from src.backend.system_analyzer import SystemAnalyzer
            info = SystemAnalyzer.get_system_info(refresh=refaire)
            _materiel = {"vram": float(info.get("vram_gb") or 0), "ram": float(info.get("ram_gb") or 0),
                         "carte": str(info.get("gpu_type") or "")}
        except Exception:
            _materiel = {"vram": 0.0, "ram": 0.0, "carte": ""}
    return _materiel


def verdict(cerveau, vram, ram):
    """« confort », « lent » ou « trop » : ce que ce cerveau donnerait sur ce matériel."""
    if vram >= cerveau["besoin"]:
        return "confort"
    # Ce qui ne tient pas dans la carte déborde dans la mémoire vive, à côté de Windows.
    return "lent" if vram + max(0.0, ram - 6) * .8 >= cerveau["besoin"] + 1 else "trop"


def conseille(vram, ram):
    """Le plus grand cerveau qui tient en entier dans la carte ; sinon un petit, qui tournera sur le processeur."""
    a_l_aise = [c for c in CERVEAUX if verdict(c, vram, ram) == "confort"]
    if a_l_aise:
        return a_l_aise[-1]
    return CERVEAUX[1] if verdict(CERVEAUX[1], vram, ram) == "lent" else CERVEAUX[0]


def cerveau(ident):
    return next((c for c in CERVEAUX if c["id"] == ident), None)


def reglage_cerveau():
    """« auto », l'identifiant d'un niveau, ou « autre » (un modèle installé choisi à la main)."""
    choix = str(settings.get("liberte_cerveau") or "")
    if choix == "autre" or (not choix and settings.get("liberte_model")):
        return "autre"
    return choix if cerveau(choix) else "auto"


def cerveau_choisi():
    choix = reglage_cerveau()
    if choix == "autre":
        modele = str(settings.get("liberte_model") or "")
        if modele:
            return {"id": "autre", "nom": "Autre modèle", "modele": modele, "go": 0.0, "besoin": 0.0, "texte": ""}
        choix = "auto"
    if choix == "auto":
        m = materiel()
        return conseille(m["vram"], m["ram"])
    return cerveau(choix)


def choisir_cerveau(ident, modele=""):
    settings.set("liberte_cerveau", ident)
    settings.set("liberte_model", modele if ident == "autre" else "")


def reflexion():
    choix = str(settings.get("liberte_reflexion") or "reflechi")
    return next((r for r in REFLEXIONS if r["id"] == choix), REFLEXIONS[1])


def contexte():
    """La place de travail donnée au modèle, en jetons. Elle se paie en mémoire de carte graphique."""
    force = settings.get("liberte_contexte")
    if isinstance(force, int) and not isinstance(force, bool) and 2048 <= force <= 65536:
        return force
    choisi, m = cerveau_choisi(), materiel()
    return 8192 if choisi["go"] and m["vram"] - choisi["go"] >= 6 else 6144


def nom_complet(modele):
    return modele if ":" in modele else modele + ":latest"


def installes():
    """Les modèles présents dans Ollama, avec leur famille ; None si Ollama ne répond pas."""
    try:
        with requests.Session() as session:
            session.trust_env = False
            reponse = session.get(OLLAMA + "/api/tags", timeout=4)
            reponse.raise_for_status()
            return {str(m.get("name")): str((m.get("details") or {}).get("family") or "")
                    for m in reponse.json().get("models", [])}
    except (requests.RequestException, ValueError, AttributeError, TypeError):
        return None


def est_installe(modele, presents):
    return bool(presents) and nom_complet(modele) in {nom_complet(n) for n in presents}


def autres_cerveaux(presents):
    """Les modèles installés qui peuvent lui servir de cerveau, hors niveaux proposés."""
    connus = {nom_complet(c["modele"]) for c in CERVEAUX}
    return sorted(nom for nom, famille in (presents or {}).items()
                  if nom_complet(nom) not in connus
                  and not any(mot in (nom + " " + famille).lower() for mot in _INTERDITS + _PAS_UN_CERVEAU))


def noter_vitesse(modele, jetons, nanosecondes):
    """Garde la vitesse mesurée et la part du modèle qui tient dans la carte graphique."""
    if not jetons or not nanosecondes or jetons < 20:
        return
    nouveau = MESURE.get("modele") != modele
    MESURE.update(modele=modele, vitesse=jetons * 1e9 / nanosecondes)
    if nouveau or "carte" not in MESURE:
        MESURE.pop("carte", None)
        try:
            with requests.Session() as session:
                session.trust_env = False
                for m in session.get(OLLAMA + "/api/ps", timeout=2).json().get("models", []):
                    if nom_complet(str(m.get("name"))) == nom_complet(modele) and m.get("size"):
                        MESURE["carte"] = float(m.get("size_vram") or 0) / float(m["size"])
        except (requests.RequestException, ValueError, TypeError, AttributeError):
            pass
