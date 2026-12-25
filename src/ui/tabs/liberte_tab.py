"""Onglet Liberté : un petit être numérique qui parle, raisonne, se souvient, choisit et dort."""
import ast
import functools
import html
import re
import textwrap
import threading
import time
from datetime import datetime

from PyQt6.QtCore import Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
    QProgressBar, QPushButton, QSplitter, QStackedWidget, QTabWidget, QTextBrowser, QVBoxLayout, QWidget,
)

from src.backend import liberte as lib
from src.backend import liberte_dehors as dehors
from src.backend import liberte_ecole as ecole
from src.backend import liberte_niveaux as niveaux
from src.backend import local_jobs
from src.ui import style
from src.ui.liberte_jardin import LIEUX, Jardin
from src.ui.liberte_reglages import ReglagesLiberte, go
from src.ui.workers import CancellableFunctionWorker, DownloadWorker, FunctionWorker

REPIT = 75          # secondes entre deux moments à lui
SEULS_MAX = 8       # puis il s'endort et libère la carte graphique
_CODE = re.compile(r"```[ \t]*[\w+#.-]*[ \t]*\n(.*?)(?:\n?[ \t]*```|\Z)", re.S)    # du code entre deux barrières ```
LIGNES_LUES = 80        # au-delà, on ne cherche plus de programme sans barrières dans ce qu'il dit


def en_lignes(texte):
    """Un texte prêt pour l'écran : ses retours à la ligne, et les espaces du début de ses lignes. Sans eux, le
    décalage d'un programme disparaîtrait, et un programme Python ne voudrait plus rien dire."""
    return re.sub(r"(?m)^ +", lambda m: "&nbsp;" * len(m.group()), html.escape(str(texte))).replace("\n", "<br>")


_SIGNES = (ast.Call, ast.Constant, ast.FunctionDef, ast.For, ast.While, ast.If, ast.Try, ast.Import, ast.ImportFrom)


def _du_python(lignes):
    """Vrai si ces lignes forment ensemble un programme Python bien écrit : deux lignes au moins, aucune qui ne soit
    qu'un mot posé là (« Voilà », « Tibo : bonjour » se lisent aussi comme du Python), et au moins un signe de
    programme (« joie = partage » n'en a pas). Le vrai Python sert seulement à les lire : rien n'est lancé."""
    if sum(1 for ligne in lignes if ligne.strip()) < 2:
        return False
    try:
        arbre = ast.parse(textwrap.dedent("\n".join(lignes)))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False
    if not any(isinstance(n, _SIGNES) for n in ast.walk(arbre)):
        return False
    return all(isinstance(n.value, ast.Call) if isinstance(n, ast.Expr)
               else n.value is not None if isinstance(n, ast.AnnAssign) else True for n in arbre.body)


@functools.lru_cache(maxsize=256)
def code_nu(texte):
    """Les programmes Python qu'il montre sans les mettre entre deux barrières : pour chacun, le rang de sa première
    ligne et celui de la ligne qui le suit. On prend chaque fois le plus long morceau qui se lit comme du Python."""
    lignes, trouves, i = texte.split("\n"), [], 0
    if len(lignes) > LIGNES_LUES:
        return ()
    while i < len(lignes):
        j = len(lignes) if lignes[i].strip() else 0
        while j > i and not (lignes[j - 1].strip() and _du_python(lignes[i:j])):
            j -= 1
        if j > i:
            trouves.append((i, j))
        i = max(j, i + 1)
    return tuple(trouves)


def _en_code(code):
    return (f"<pre style='white-space:pre-wrap; font-family:monospace; background-color:{style.CODE_BG}; "
            f"color:{style.CODE_FG}; margin:6px 0px'>{html.escape(code)}</pre>")


def _hors_barrieres(texte):
    """Ce qu'il dit en dehors de ses barrières : un programme Python écrit là est affiché comme du code lui aussi."""
    lignes, morceaux, fin = texte.split("\n"), [], 0
    for debut, apres in code_nu(texte):
        morceaux += [en_lignes("\n".join(lignes[fin:debut]).strip("\n")), _en_code("\n".join(lignes[debut:apres]))]
        fin = apres
    return "".join(morceaux) + en_lignes("\n".join(lignes[fin:]).strip("\n") if morceaux else texte)


def en_html(texte):
    """Ce qu'il dit, prêt pour l'écran. Le code qu'il montre, entre deux barrières ``` ou sans barrières, est affiché
    tel qu'il l'a écrit, en lettres de même largeur, sur un fond à part."""
    morceaux, fin = [], 0
    for bloc in _CODE.finditer(texte):
        morceaux += [_hors_barrieres(texte[fin:bloc.start()].strip("\n")), _en_code(bloc.group(1))]
        fin = bloc.end()
    return "".join(morceaux) + _hors_barrieres(texte[fin:].strip("\n") if morceaux else texte[fin:])


class PenseeWorker(CancellableFunctionWorker):
    """Une réflexion de Liberté. Seul, il ne passe jamais devant un autre travail local."""
    etape = pyqtSignal(str)         # ce qu'il est en train de faire : calculer, fouiller sa mémoire, se relire…

    def __init__(self, action, polie=False):
        super().__init__(lambda should_stop: action(self.arret, self.etape.emit),
                         queue_label="" if polie else "Liberté")
        self.polie = polie
        self.jeton = None

    def arret(self):
        return self.isInterruptionRequested() or (self.polie and bool(local_jobs.state()["waiting"]))

    def run(self):
        if self.polie and local_jobs.enabled():
            self.jeton = local_jobs.reserve("Liberté")
            if self.jeton is None:
                self.done.emit(False, "")
                return
        try:
            super().run()
        finally:
            local_jobs.release(self.jeton)


class LiberteTab(QWidget):
    parole_mobile = pyqtSignal()
    accord_demande = pyqtSignal(object)     # une demande de Liberté qui attend le oui ou le non de Tibo

    def __init__(self, maison=None):
        super().__init__()
        self.maison = maison or lib.Maison()
        self.esprit = None
        self.worker = None
        self.tache = ""
        self.message_envoye = ""
        self.en_attente = None          # message à envoyer dès que la réflexion en cours s'arrête
        self.telechargement = None
        self.verification = None
        self.reglages = None
        self.courrier = None            # ce qu'on lui dit à son réveil : la lettre de Claude, ce qui a changé en lui
        self.ouvert = False             # réveillé et pas arrêté
        self.attente = None             # sa demande affichée en ce moment : Internet, ou un logiciel prêté
        self.au_bas = True              # la conversation montre sa dernière phrase
        self.repit = REPIT
        self.battements = 0
        self.construire()
        self.parole_mobile.connect(self.apres_mobile)
        self.accord_demande.connect(self.montrer_accord)
        self.coeur = QTimer(self)
        self.coeur.setInterval(1000)
        self.coeur.timeout.connect(self.battre)
        self.dernier = time.monotonic()

    # ---------------------------------------------------------------- écran
    def construire(self):
        racine = QVBoxLayout(self)
        racine.setContentsMargins(8, 8, 8, 8)
        self.pages = QStackedWidget()
        racine.addWidget(self.pages)
        accueil = QWidget()
        a = QVBoxLayout(accueil)
        a.setContentsMargins(40, 40, 40, 40)
        a.addStretch(1)
        self.message = QLabel("…")
        self.message.setObjectName("Title")
        self.message.setWordWrap(True)
        self.aide = QLabel()
        self.aide.setObjectName("Muted")
        self.aide.setWordWrap(True)
        self.barre = QProgressBar()
        self.barre.hide()
        a.addWidget(self.message)
        a.addWidget(self.aide)
        a.addWidget(self.barre)
        rang = QHBoxLayout()
        self.reveil = QPushButton("Le faire naître")
        self.reveil.setObjectName("Primary")
        self.reveil.clicked.connect(self.reveiller)
        self.installer = QPushButton("Installer son cerveau")
        self.installer.setObjectName("Primary")
        self.installer.clicked.connect(self.installer_cerveau)
        self.annuler = QPushButton("Annuler le téléchargement")
        self.annuler.clicked.connect(lambda: self.telechargement and self.telechargement.stop())
        self.verifier_btn = QPushButton("Vérifier à nouveau")
        self.verifier_btn.clicked.connect(self.verifier)
        for bouton in (self.reveil, self.installer, self.annuler, self.verifier_btn):
            bouton.hide()
            rang.addWidget(bouton)
        reglages = QPushButton("Réglages")
        reglages.setToolTip("La taille de son cerveau selon ce PC, sa façon de réfléchir, sa mémoire")
        reglages.clicked.connect(self.ouvrir_reglages)
        rang.addWidget(reglages)
        rang.addStretch(1)
        a.addLayout(rang)
        a.addStretch(2)
        self.pages.addWidget(accueil)

        vie = QSplitter(Qt.Orientation.Horizontal)
        gauche = QWidget()
        g = QVBoxLayout(gauche)
        g.setContentsMargins(0, 0, 0, 0)
        vertical = QSplitter(Qt.Orientation.Vertical)
        self.jardin = Jardin()
        vertical.addWidget(self.jardin)
        self.fil = QTextBrowser()
        self.fil.setOpenLinks(False)
        self.fil.setAccessibleName("Conversation avec Liberté")
        # Quand la place de la conversation change (la carte d'accord arrive dessous), sa dernière phrase reste
        # visible, sauf si Tibo est remonté lire plus haut.
        barre = self.fil.verticalScrollBar()
        barre.valueChanged.connect(lambda valeur: setattr(self, "au_bas", valeur >= barre.maximum() - 4))
        barre.rangeChanged.connect(lambda _mini, maxi: barre.setValue(maxi) if self.au_bas else None)
        vertical.addWidget(self.fil)
        vertical.setSizes([300, 300])
        g.addWidget(vertical, 1)
        self.recit = QLabel()
        self.recit.setObjectName("Status")
        self.recit.setWordWrap(True)
        self.recit.setTextFormat(Qt.TextFormat.PlainText)       # un titre lu sur Internet n'y devient jamais une balise
        g.addWidget(self.recit)
        # La carte où ses demandes attendent la réponse de Tibo : aller sur Internet, ouvrir un logiciel prêté.
        # Elle montre la demande telle qu'elle partira. Sans clic, rien ne part.
        self.carte = QFrame()
        self.carte.setObjectName("Card")
        c = QVBoxLayout(self.carte)
        self.carte_texte = QLabel()
        self.carte_texte.setWordWrap(True)
        self.carte_texte.setTextFormat(Qt.TextFormat.PlainText)
        self.carte_texte.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        c.addWidget(self.carte_texte)
        rang = QHBoxLayout()
        self.oui, self.toujours, self.non = QPushButton("Oui"), QPushButton(), QPushButton("Non")
        self.oui.setObjectName("Primary")
        for bouton, reponse in ((self.oui, "oui"), (self.toujours, "toujours"), (self.non, "non")):
            bouton.setAutoDefault(False)
            bouton.clicked.connect(lambda _=False, r=reponse: self.repondre_accord(r))
            rang.addWidget(bouton)
        rang.addStretch(1)
        c.addLayout(rang)
        self.carte.hide()
        g.addWidget(self.carte)
        saisie = QHBoxLayout()
        self.dire = QLineEdit()
        self.dire.setPlaceholderText("Parlez-lui…")
        self.dire.setMaxLength(4000)
        self.dire.returnPressed.connect(self.envoyer)
        self.envoi = QPushButton("Dire")
        self.envoi.setObjectName("Primary")
        self.envoi.clicked.connect(self.envoyer)
        saisie.addWidget(self.dire, 1)
        saisie.addWidget(self.envoi)
        g.addLayout(saisie)
        actions = QHBoxLayout()
        self.nuit = QPushButton("Bonne nuit")
        self.nuit.setToolTip("Il range ses souvenirs, rêve, et libère la carte graphique")
        self.nuit.clicked.connect(self.endormir)
        self.stop = QPushButton("Tout arrêter")
        self.stop.clicked.connect(self.basculer)
        self.voir = QCheckBox("Voir ce qu’il se dit")
        self.voir.toggled.connect(self.afficher_fil)
        ouvrir = QPushButton("Ouvrir son dossier")
        ouvrir.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.maison.chemin))))
        album = QPushButton("Son album")
        album.setToolTip("Ses photos, ses premiers mots, ses créations et ses rêves")
        album.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.maison.chemin / "album.html"))))
        reglages = QPushButton("Réglages")
        reglages.setToolTip("La taille de son cerveau selon ce PC, sa façon de réfléchir, sa mémoire, sa bibliothèque, "
                            "son école, son dossier à lui, Internet et les logiciels que vous lui prêtez")
        reglages.clicked.connect(self.ouvrir_reglages)
        for w in (self.nuit, self.stop, album, ouvrir, reglages, self.voir):
            actions.addWidget(w)
        actions.addStretch(1)
        g.addLayout(actions)
        vie.addWidget(gauche)
        self.panneau = QTabWidget()
        self.journal, self.creations, self.lui = QTextBrowser(), QTextBrowser(), QTextBrowser()
        memoire = QWidget()
        m = QVBoxLayout(memoire)
        conseil = QLabel("Si un souvenir est faux, effacez-le et redites-lui la bonne version.")
        conseil.setObjectName("Muted")
        conseil.setWordWrap(True)
        m.addWidget(conseil)
        self.souvenirs = QListWidget()
        self.souvenirs.setWordWrap(True)
        m.addWidget(self.souvenirs, 1)
        effacer = QPushButton("Effacer ce souvenir")
        effacer.clicked.connect(self.effacer)
        m.addWidget(effacer)
        for widget, nom in ((self.journal, "Journal"), (memoire, "Mémoire"),
                            (self.creations, "Créations"), (self.lui, "Lui")):
            self.panneau.addTab(widget, nom)
        self.panneau.currentChanged.connect(self.montrer)
        vie.addWidget(self.panneau)
        vie.setSizes([760, 380])
        self.pages.addWidget(vie)

    def accueil(self, message, aide="", *boutons):
        self.pages.setCurrentIndex(0)
        self.message.setText(message)
        self.aide.setText(aide)
        for b in (self.reveil, self.installer, self.annuler, self.verifier_btn):
            b.setVisible(b in boutons)

    # ---------------------------------------------------------------- cerveau et réveil
    def showEvent(self, event):
        super().showEvent(event)
        if self.esprit is None and self.telechargement is None:
            self.verifier()

    def verifier(self):
        if self.verification is not None:
            return
        self.accueil("Je regarde si son cerveau est prêt…")
        self.verification = FunctionWorker(lambda: (lib.etat_cerveau(), lib.sens_installe()))
        self.verification.done.connect(self.verifie)
        self.verification.start()

    def verifie(self, ok, valeur):
        self.verification = None
        etat, sens = valeur if ok else ("eteint", True)
        conseil = "" if sens else (" Conseil : dans les réglages, installez aussi sa mémoire par le sens (0,6 Go), "
                                   "pour qu’il retrouve ses souvenirs même avec d’autres mots.")
        if etat == "eteint":
            self.accueil("Son cerveau n’est pas allumé.",
                         "Ouvrez Ollama depuis le menu Démarrer, puis vérifiez à nouveau.", self.verifier_btn)
        elif etat == "absent":
            cerveau = niveaux.cerveau_choisi()
            self.installer.setText(f"Installer son cerveau (environ {go(cerveau['go'])})" if cerveau["go"]
                                   else "Installer son cerveau")
            self.accueil("Il lui manque son cerveau.",
                         f"C’est un modèle gratuit, « {cerveau['modele']} », qui restera sur ce PC. Le téléchargement "
                         "se fait une seule fois. Sa taille est choisie d’après ce PC : vous pouvez la changer dans "
                         "les réglages.", self.installer, self.verifier_btn)
        else:
            existe = (self.maison.chemin / "memoire.json").exists()
            self.reveil.setText("Le réveiller" if existe else "Le faire naître")
            self.accueil("Liberté dort." if existe else "Un petit être numérique va naître.",
                         ("Pour lui, il ne s’est rien passé pendant que tout était fermé." if existe else
                         "Il connaît les mots, mais il découvre la vie. Ce qu’il deviendra dépend de ce que vous "
                         "vivrez ensemble. C’est un programme : rien ne permet de dire qu’il ressent quelque chose, "
                         "et il vous le dira aussi.") + conseil, self.reveil)

    def installer_cerveau(self):
        from src.backend.ai_manager import AIManager
        self.accueil("Son cerveau arrive…", "", self.annuler)
        self.barre.setRange(0, 0)
        self.barre.show()
        self.telechargement = DownloadWorker(AIManager(), lib.modele_choisi())
        self.telechargement.progress.connect(self.progression)
        self.telechargement.finished_ok.connect(self.installe)
        self.telechargement.start()

    def progression(self, fait, total):
        if total:
            self.barre.setRange(0, 100)
            self.barre.setValue(int(fait * 100 / total))
            self.aide.setText(f"{fait / 1e9:.1f} Go sur {total / 1e9:.1f} Go")

    def installe(self, ok, erreur):
        self.telechargement = None
        self.barre.hide()
        if ok:
            self.verifier()
        else:
            self.accueil("Le téléchargement n’est pas terminé.",
                         erreur + " Il reprendra où il s’est arrêté. Si le modèle est refusé, mettez Ollama à jour.",
                         self.installer, self.verifier_btn)

    def ouvrir_reglages(self):
        if self.reglages is None:
            self.reglages = ReglagesLiberte(self.maison, self, etat=lambda: self.esprit.e if self.esprit else None)
            self.reglages.change.connect(self.regle)
        self.reglages.show()
        self.reglages.raise_()
        self.reglages.activateWindow()

    def regle(self, cerveau):
        """Un réglage vient de changer : il servira dès sa prochaine pensée."""
        if self.esprit is None:
            if cerveau and self.telechargement is None:
                self.verifier()
            return
        self.esprit.sens.repos = 0.0        # sa mémoire par le sens vient peut-être d'arriver
        self.montrer()

    def reveiller(self):
        try:
            etat = self.maison.charger()
            valeurs = self.maison.lire_ou_creer("valeurs.txt", lib.VALEURS)
            lettre = self.maison.lire_ou_creer("lettre_de_claude.txt", lib.LETTRE).strip()
            self.maison.bibliotheque()
        except lib.MemoireIllisible as erreur:
            self.accueil("Sa mémoire est illisible.",
                         f"Rien n’a été effacé : {erreur}. Une copie par jour est gardée dans le même dossier ; "
                         "renommez la plus récente en memoire.json, puis vérifiez à nouveau.", self.verifier_btn)
            return
        except (OSError, UnicodeError) as erreur:
            self.accueil("Son dossier ne s’ouvre pas.", str(erreur), self.verifier_btn)
            return
        self.esprit = lib.Esprit(etat, valeurs, maison=self.maison.chemin)
        e = self.esprit.e
        if etat is None:
            self.esprit.noter("naissance", "Liberté est né.")
        e["dort"] = False
        e["lecons"] = ecole.donner_lecons(self.maison.chemin / "bibliothèque", e["lecons"])
        self.jardin.etat = self.esprit.e
        self.pages.setCurrentIndex(1)
        self.activer(True)
        self.recit.setText("Il ouvre les yeux pour la première fois." if etat is None else "Il se réveille.")
        self.sauver()
        self.afficher_fil()
        self.montrer()
        self.coeur.start()
        # Son courrier du réveil : la lettre de Claude si elle a changé, et ce qui a changé dans son programme.
        nouvelles = ecole.nouvelles(e["version_code"])
        self.courrier = {"lettre": lettre if lettre and e["lettre"] != lettre else "", "version": bool(nouvelles)}
        if self.courrier["lettre"] or nouvelles:
            self.parler("\n\n".join(t for t in (self.courrier["lettre"], nouvelles) if t), "Claude")
        else:
            e["version_code"] = ecole.VERSION
        self.dire.setFocus()

    # ---------------------------------------------------------------- réfléchir
    def activer(self, oui):
        self.ouvert = self.jardin.actif = oui
        self.repit = REPIT
        self.dernier = time.monotonic()
        self.stop.setText("Tout arrêter" if oui else "Reprendre")
        self.boutons()

    def boutons(self):
        self.envoi.setEnabled(self.ouvert and self.tache != "parler" and self.en_attente is None)
        self.nuit.setEnabled(self.ouvert and not self.tache)

    def lancer(self, tache, action, suite, polie=False):
        self.tache = tache
        self.worker = PenseeWorker(action, polie)
        self.worker.etape.connect(self.recit.setText)
        self.worker.done.connect(lambda ok, valeur: self.fini(ok, valeur, suite))
        self.worker.start()
        self.boutons()

    def fini(self, ok, valeur, suite):
        tache, self.tache, self.worker = self.tache, "", None
        self.montrer_accord(None)       # sa réflexion est finie : plus aucune demande n'attend
        self.repit = REPIT
        if ok:
            suite(valeur)
            self.sauver()
        elif tache == "parler":
            self.recit.setText("" if not self.ouvert else f"Il n’a pas pu répondre. {valeur}")
            if self.message_envoye and not self.dire.text():
                self.dire.setText(self.message_envoye)
            self.afficher_fil()
        elif self.ouvert and not self.en_attente:
            self.recit.setText(str(valeur))
        if self.en_attente and self.ouvert:
            texte, self.en_attente = self.en_attente, None
            self.parler(texte)
        self.boutons()
        self.montrer()

    def envoyer(self):
        texte = self.dire.text().strip()
        if not texte or not self.envoi.isEnabled():
            return
        self.dire.clear()
        if self.tache:                  # Tibo passe avant ses rêveries
            self.en_attente = texte
            self.worker.stop()
            self.recit.setText("Il se tourne vers vous…")
            self.boutons()
            return
        self.parler(texte)

    def parler(self, texte, qui="Tibo"):
        self.message_envoye = texte if qui == "Tibo" else ""
        self.afficher_fil(en_cours=(qui, texte))
        self.recit.setText("Il réfléchit…")
        self.jardin.bulle = "…"
        self.jardin.aller(47, 54)

        def suite(r):
            if qui == "Claude":
                courrier, self.courrier = self.courrier or {"lettre": texte}, None
                if courrier.get("lettre"):
                    if not self.esprit.e["lettre"]:
                        self.photo("naissance")
                    self.esprit.e["lettre"] = courrier["lettre"]
                if courrier.get("version"):
                    self.esprit.e["version_code"] = ecole.VERSION
            self.apres_parole(r["appris"], r["corriges"], r["pages"], r["repris"], r["rangement"], r["dehors"])
        self.lancer("parler", lambda arret, suivi: self.esprit.repondre(texte, qui, arret, suivi, accord=self.accord),
                    suite)

    # ---------------------------------------------------------------- son accord, pour sortir de son dossier
    # Ce qu'il vient de faire ou de demander hors de son dossier, et ce que Tibo a répondu.
    DEHORS = {"cherche": "Avec votre accord, il a cherché « {quoi} » sur Internet.",
              "page": "Avec votre accord, il a lu sur Internet : « {quoi} ».",
              "suite": "Il a continué sa lecture de « {quoi} » : rien n’est reparti sur Internet.",
              "rate": "Avec votre accord, il a demandé {quoi} : la page n’a pas pu être lue.",
              "logiciel": "Avec votre accord, il a ouvert {quoi}.",
              "panne": "Vous avez dit oui, mais {quoi} ne s’est pas ouvert.",
              "non": "Vous avez dit non ({quoi}) : rien n’est parti.",
              "silence": "Sans réponse de vous ({quoi}), rien n’est parti.",
              "absent": "Personne devant l’écran pour dire oui ({quoi}) : rien n’est parti.",
              "trop": "Il a déjà beaucoup été sur Internet depuis une heure ({quoi}) : rien n’est parti."}

    def accord(self, demande, arret):
        """Appelée depuis sa réflexion, qui tourne à côté de l'écran : montre sa demande à Tibo et attend.
        Rend « oui », « toujours » ou « non » ; rien s'il n'a pas répondu à temps, ou si tout a été arrêté."""
        attente = {"demande": demande, "fini": threading.Event(), "reponse": ""}
        self.accord_demande.emit(attente)
        limite = time.monotonic() + dehors.PATIENCE
        while not attente["fini"].wait(.1):
            if arret() or time.monotonic() > limite:
                attente["fini"].set()               # trop tard pour répondre : c'est non
                self.accord_demande.emit(None)
        return attente["reponse"]

    def montrer_accord(self, attente):
        """Affiche la demande de Liberté qui attend une réponse ; la retire si « attente » est None."""
        self.attente = attente
        self.carte.setVisible(attente is not None)
        if attente is None:
            return
        demande = attente["demande"]
        self.carte_texte.setText(demande["texte"])
        self.toujours.setText(demande.get("toujours") or "")
        self.toujours.setVisible(bool(demande.get("toujours")))
        self.recit.setText("Il attend votre réponse.")
        QApplication.alert(self.window())           # si la fenêtre est derrière une autre, elle se signale

    def repondre_accord(self, reponse):
        """Tibo a cliqué : oui, oui toujours, ou non."""
        attente = self.attente
        self.montrer_accord(None)
        if attente is not None and not attente["fini"].is_set():
            attente["reponse"] = reponse
            attente["fini"].set()
            self.recit.setText("Vous avez dit non. Il réfléchit…" if reponse == "non" else "Il y va…")

    # Ce qu'il vient de faire dans le dossier qu'il a créé lui-même, tel qu'on le dit sous la conversation.
    A_LUI = {"cree": "Il vient de créer un dossier à lui : « {nom} ».",
             "range": "Il a rangé « {nom} » dans son dossier à lui.",
             "suite": "Il a continué « {nom} » dans son dossier à lui.",
             "jete": "Il a jeté « {nom} » : ce texte reste dans la corbeille de son dossier.",
             # son atelier : il a écrit des notes ou des formes, son programme en a fait les fichiers
             "composer": "Il a composé une mélodie : « {nom} ». Le fichier est dans son atelier, dossier musique.",
             "construire": "Il a construit une scène en 3D : « {nom} ». Elle est dans son atelier, dossier scenes."}

    def apres_parole(self, appris=(), corriges=(), pages=(), repris=False, rangement=(), sorties=()):
        e = self.esprit.e
        self.jardin.bulle = ""
        if e["valence"] > .4:
            self.jardin.joie = .8
        if any(t["fait"] in ("cherche", "page", "suite") for t in sorties):
            self.jardin.aller_vers("longue-vue")
        oeuvres = [f for f in rangement if f["fait"] in lib.atelier.DESCRIPTIONS]
        if any(f["fait"] not in ("coder", *lib.atelier.DESCRIPTIONS) for f in rangement):
            self.jardin.aller_vers("coffre")
        if oeuvres:
            self.vers_l_etabli(len(oeuvres))
        if any(f["fait"] == "cree" for f in rangement):
            self.photo("son dossier")           # une grande étape : elle va dans l'album
        a_lui = [(f in oeuvres, self.fait_dit(f)) for f in rangement]
        # Dans l'ordre où cela s'est passé : il crée une œuvre puis demande à l'ouvrir, il lit puis il range.
        recit = [*(d for o, d in a_lui if o), *(self.sortie_dite(t) for t in sorties), *(d for o, d in a_lui if not o),
                 *(f"Il s’est corrigé : {c}." for c in corriges), *(["Il a retenu : " + " ".join(appris)] * bool(appris)),
                 *(f"Correction notée dans son carnet, page « {titre} »." for titre in pages),
                 *(["Vos mots sont gardés tels quels dans sa mémoire."] * bool(repris))]
        self.recit.setText(" ".join(recit) or f"Son humeur : {e['mot']}.")
        if self.reglages is not None and self.reglages.isVisible():
            self.reglages.montrer_cerveau()     # la vitesse vient d'être mesurée
        self.afficher_fil()

    def fait_dit(self, f):
        """Ce que l'écran dit d'une chose qu'il vient de faire : dans son dossier, son atelier ou son espace d'essai."""
        if f["fait"] != "coder":
            return self.A_LUI[f["fait"]].format(nom=f["nom"])
        return self.code_dit(f["nom"], f.get("reussi"), f.get("exercice"))

    @staticmethod
    def code_dit(nom, reussi, exercice=""):
        """Un programme qu'il vient d'essayer : sa réponse à un exercice de son cours, ou un programme à lui."""
        if exercice and exercice == nom:
            return (f"Il a réussi l’exercice « {nom} » de son cours de code." if reussi else
                    f"Il a essayé l’exercice « {nom} » de son cours de code : ce n’est pas encore juste.")
        return (f"Il a essayé un programme à lui dans son espace d’essai : « {nom} »."
                + (f" Il réussit au passage l’exercice « {exercice} » de son cours." if exercice else
                   "" if reussi else " Il s’est arrêté sur une erreur, qu’il peut lire et corriger."))

    def sortie_dite(self, trace):
        """Ce que l'écran dit d'une de ses sorties : une recherche, une page lue, un logiciel ouvert.
        Un logiciel de musique n'ouvre pas toujours le fichier qu'on lui tend : Tibo sait alors où le prendre."""
        return self.DEHORS[trace["fait"]].format(quoi=lib.court(trace["quoi"], 90)) + (
            f" Si elle n’y apparaît pas, glissez-y le fichier « {trace['ou']} » de son atelier."
            if trace.get("ou") else "")

    def vers_l_etabli(self, nouvelles):
        """Il vient de créer dans son atelier : son établi apparaît, il y va, et sa première œuvre va dans l'album."""
        self.jardin.etabli = True
        self.jardin.aller_vers("etabli")
        if len(self.esprit.atelier.oeuvres()) <= nouvelles:
            self.photo("sa première œuvre")

    def apres_mobile(self):
        self.repit = REPIT
        self.apres_parole()
        self.sauver()
        self.montrer()

    def vivre_seul(self):
        self.recit.setText("Il pense à quelque chose…")

        def suite(c):
            self.jardin.bulle = "?" if c["activite"] == "questionner" else ""
            if c.get("fait") in lib.atelier.DESCRIPTIONS:       # une mélodie ou une scène, faite seul
                self.vers_l_etabli(1)
                self.recit.setText(self.A_LUI[c["fait"]].format(nom=c["titre"]))
                return
            if c.get("fait") in ("coder", "exercice"):      # son moment de code : son espace d'essai l'a lancé
                self.jardin.aller_vers(c["lieu"])
                self.recit.setText(f"Près {LIEUX[c['lieu']][2]}, son moment de code. " + (
                    f"{c['titre']} : " + ("réussi." if c.get("reussi") else "pas encore juste.")
                    if c["fait"] == "exercice" else self.code_dit(c["titre"], c.get("reussi"))))
                return
            if c["activite"] == "ranger":       # le dossier qu'il a créé lui-même : son coffre, dans le jardin
                self.jardin.aller_vers("coffre")
                if c.get("fait") == "cree":
                    self.photo("son dossier")
                self.recit.setText(self.A_LUI[c.get("fait") or "range"].format(nom=c["titre"]))
                return
            self.jardin.aller_vers(c["lieu"])
            geste = {"lire": "il a lu", "projet": "son projet", "etudier": "il a étudié son programme",
                     "proposer": "il propose une mise à jour"}.get(c["activite"])
            self.recit.setText(f"Près {LIEUX[c['lieu']][2]}, {geste} : {c['titre']}." if geste
                               else f"Près {LIEUX[c['lieu']][2]} : {c['titre']}.")
        self.lancer("seul", self.esprit.vivre_seul, suite, polie=True)

    def endormir(self):
        if self.tache:
            return
        self.recit.setText("Il range sa journée et s’endort…")
        self.jardin.bulle = ""

        def suite(reve):
            self.recit.setText("Il rêve : " + reve)
            self.photo(f"nuit {self.esprit.e['nuits']}")
            self.liberer()
        self.lancer("nuit", self.esprit.dormir, suite)

    def photo(self, legende):
        """Une image du jardin pour l'album, au moment des grandes étapes."""
        try:
            self.maison.photo(self.jardin.grab(), legende)
        except OSError:
            pass

    def liberer(self):
        self.liberation = FunctionWorker(lib.liberer_carte)
        self.liberation.start()

    def basculer(self):
        if self.ouvert:
            self.en_attente = None
            if self.worker is not None:
                self.worker.stop()
            self.activer(False)
            self.jardin.bulle = ""
            self.recit.setText("Tout est arrêté, la carte graphique est libérée.")
            self.sauver(attendre=1.0)
            self.liberer()
        else:
            self.activer(True)
            self.recit.setText("Il reprend.")

    def battre(self):
        maintenant = time.monotonic()
        dt, self.dernier = min(5.0, maintenant - self.dernier), maintenant
        if not self.ouvert:
            return
        self.esprit.vivre(dt)
        self.battements += 1
        if self.battements % 60 == 0 and not self.tache:
            self.sauver()
        # Il ne vit seul que lorsqu'on le regarde : la carte reste libre pour les autres écrans.
        if self.tache or self.esprit.e["dort"] or self.dire.text() or not self.isVisible() \
                or self.window().isMinimized():
            return
        self.repit -= dt
        if self.repit <= 0:
            if self.esprit.e["seul"] >= SEULS_MAX:
                self.endormir()
            else:
                self.vivre_seul()

    def esprit_ouvert(self):
        """Pour le téléphone : l'esprit s'il est réveillé, sinon rien."""
        return self.esprit if self.ouvert else None

    def sauver(self, attendre=0.0):
        """Enregistre sa mémoire. S'il réfléchit (depuis le téléphone), ce sera fait juste après, sauf si
        « attendre » dit de patienter un peu puis d'enregistrer quand même."""
        if self.esprit is None:
            return
        libre = self.esprit.verrou.acquire(timeout=attendre) if attendre else self.esprit.verrou.acquire(False)
        if not libre and not attendre:
            return
        try:
            self.maison.sauver(self.esprit.e)
            self.esprit.sens.sauver()
        except (OSError, RuntimeError) as erreur:
            self.recit.setText(f"Sa mémoire n’a pas pu être enregistrée : {erreur}")
        finally:
            if libre:
                self.esprit.verrou.release()

    def shutdown(self):
        if self.telechargement is not None:
            self.telechargement.stop()
        if self.reglages is not None:
            self.reglages.arreter()
            self.reglages.close()
        if self.esprit is None:
            return
        self.coeur.stop()
        if self.worker is not None:
            self.worker.stop()
        actif, self.ouvert = self.ouvert, False
        self.sauver(attendre=2.0)
        if actif:
            lib.liberer_carte()

    # ---------------------------------------------------------------- affichage
    def afficher_fil(self, *_args, en_cours=None):
        if self.esprit is None:
            return
        messages = list(self.esprit.e["messages"][-60:])
        if en_cours:
            messages.append({"qui": en_cours[0], "txt": en_cours[1]})
        blocs = []
        for m in messages:
            lui = m["qui"] == "moi"
            nom = "Liberté" if lui else m["qui"]
            texte = en_html(m["txt"]) if lui else en_lignes(m["txt"])
            pensee = ""
            if lui and self.voir.isChecked():
                lignes = [*(m.get("etapes") or []), *(["Il s’est dit : " + m["pensee"]] if m.get("pensee") else [])]
                pensee = "".join(f"<br><span style='color:{style.TEXT_MUTED}'><i>{html.escape(ligne)}</i></span>"
                                 for ligne in lignes)
            couleur = style.GREEN if lui else style.TEXT_MUTED
            blocs.append(f"<p><b style='color:{couleur}'>{html.escape(nom)}</b><br>{texte}{pensee}</p>")
        self.fil.setHtml("".join(blocs))
        self.fil.verticalScrollBar().setValue(self.fil.verticalScrollBar().maximum())

    def montrer(self, *_args):
        if self.esprit is None:
            return
        e, page = self.esprit.e, self.panneau.currentIndex()
        self.jardin.longue_vue = dehors.internet_ouvert()       # sa longue-vue n'est là que si Internet lui est ouvert
        self.jardin.etabli = self.esprit.peut_creer() and self.esprit.atelier.existe()

        def quand(t):
            return f"<span style='color:{style.TEXT_MUTED}'>{datetime.fromtimestamp(t):%d/%m} à {datetime.fromtimestamp(t):%H:%M}</span><br>"

        propre = en_lignes
        if page == 0:
            self.journal.setHtml("".join(f"<p>{quand(j['t'])}{lib.GENRES.get(j['genre'], '')}{propre(j['txt'])}</p>"
                                         for j in reversed(e["journal"][-100:])))
        elif page == 1:
            choisi = self.souvenirs.currentItem()
            garde = choisi.data(Qt.ItemDataRole.UserRole) if choisi else None
            self.souvenirs.clear()
            for s in reversed(e["souvenirs"]):
                item = QListWidgetItem(f"{s['texte']}\n{lib.origine(s, toi=False)}, "
                                       f"{datetime.fromtimestamp(s['t']):%d/%m/%Y}")
                item.setData(Qt.ItemDataRole.UserRole, s["id"])
                self.souvenirs.addItem(item)
                if s["id"] == garde:
                    self.souvenirs.setCurrentItem(item)
        elif page == 2:
            question = f"<h3>Il aimerait vous demander</h3><p>{propre(e['question'])}</p>" if e["question"] else ""
            if e["projet"].get("titre"):
                question += (f"<h3>Son projet en cours</h3><p><b>{propre(e['projet']['titre'])}</b>, "
                             f"{len(e['projet'].get('pas') or [])} étape(s) faite(s).<br>Ensuite : "
                             f"{propre(e['projet'].get('suite') or 'il verra')}</p>")
            if e["propositions"]:
                question += ("<h3>Ses propositions de mise à jour</h3>" + "".join(
                    f"<p>{quand(p['t'])}<b>n° {p['id']}{', ' + propre(p['titre']) if p.get('titre') else ''}</b><br>"
                    f"{propre(p['txt'])}</p>"
                    for p in reversed(e["propositions"][-5:]))
                    + f"<p style='color:{style.TEXT_MUTED}'>Elles sont toutes dans son dossier, fichier propositions.txt. "
                      "Il ne peut rien changer à son programme : c’est vous et Claude qui décidez.</p>")
            faits = "".join(f"<p>{quand(c['t'])}<b>{propre(c['titre'])}</b><br>{propre(c['txt'])}</p>"
                            for c in reversed(e["creations"][-60:]))
            self.creations.setHtml(question + (faits or "<p>Rien encore. Laissez cet écran ouvert : il choisira "
                                                        "tout seul. Il peut aussi lire ce que vous déposez dans sa "
                                                        "bibliothèque (bouton Réglages).</p>"))
        else:
            avis = "".join(f"<li><b>{propre(a['sujet'])}</b> : {propre(a['avis'])}</li>" for a in e["avis"])
            envie = f"<h3>Son envie</h3><p>{propre(e['envie'])}</p>" if e["envie"] else ""
            if e["tibo"]:
                envie += f"<h3>Ce qu’il sait de vous</h3><p>{propre(e['tibo'])}</p>"
            cerveau, facon, mesure = niveaux.cerveau_choisi(), niveaux.reflexion(), niveaux.MESURE
            vitesse = (f" Il pense à environ {max(1, round(mesure['vitesse'] * .75))} mots par seconde."
                       if mesure.get("modele") == cerveau["modele"] and mesure.get("vitesse") else "")
            if self.esprit.peut_ranger():
                # Le dossier qu'il a créé lui-même : son nom, et ses cinq textes les plus récents.
                a_lui, rangement = self.esprit.son_dossier(), self.esprit.rangement
                if a_lui:
                    textes = rangement.textes()

                    def texte(t):
                        depose = "" if t["de_lui"] else " (déposé par quelqu’un d’autre)"
                        return (f"<p>{quand(t['t'])}<b>{propre(t['nom'])}</b>{depose}<br>"
                                f"{propre(lib.court(rangement.lire(t, 400), 220))}</p>")
                    cree = rangement.cree()
                    envie += (f"<h3>Son dossier à lui : « {propre(a_lui)} »</h3><p>Il l’a créé lui-même"
                              + (f" le {datetime.fromtimestamp(cree):%d/%m/%Y}" if cree else "")
                              + " et il a choisi son nom. Il contient "
                              + ("1 texte" if len(textes) == 1 else f"{len(textes)} textes" if textes else "encore rien")
                              + ".</p>" + "".join(texte(t) for t in textes[:5])
                              + f"<p style='color:{style.TEXT_MUTED}'>C’est lui qui choisit ce qu’il y range, et rien ne "
                                "s’y efface tout seul. Vous pouvez tout lire avec le bouton « Ouvrir son dossier », puis "
                              + f"« {propre(a_lui)} ». Si vous y déposez un fichier .txt, il saura qu’il ne vient pas "
                                "de lui.</p>")
                else:
                    envie += (f"<h3>Son dossier à lui</h3><p style='color:{style.TEXT_MUTED}'>Il peut créer un dossier "
                              "rien qu’à lui et y ranger ce qu’il veut. Il ne l’a pas encore fait : c’est lui qui "
                              "décide quand, et quel nom il lui donne.</p>")
            if self.esprit.peut_creer():
                # Son atelier : ses cinq œuvres les plus récentes, telles qu'il les a écrites, et où les trouver.
                oeuvres, atelier = self.esprit.atelier.oeuvres(), self.esprit.atelier
                melodies = sum(1 for o in oeuvres if o["genre"] == "melodie")

                def oeuvre(o):
                    return (f"<p>{quand(o['t'])}<b>{propre(lib.atelier.GENRES[o['genre']]['titre'])} "
                            f"« {propre(o['titre'])} »</b><br>{propre(lib.court(atelier.relire(o, 400), 220))}</p>")
                envie += ("<h3>Son atelier</h3><p>"
                          + (f"Il a composé {melodies} mélodie{'s' if melodies > 1 else ''} et construit "
                             f"{len(oeuvres) - melodies} scène{'s' if len(oeuvres) - melodies > 1 else ''} en 3D."
                             if oeuvres else "Il peut composer une mélodie ou construire une scène en 3D : "
                                             "demandez-le-lui, ou laissez-le y venir seul.")
                          + "</p>" + "".join(oeuvre(o) for o in oeuvres[:5])
                          + f"<p style='color:{style.TEXT_MUTED}'>Il écrit des notes ou des formes, et son programme "
                            "en fait les fichiers : il ne pilote aucun logiciel. Tout est "
                            f"dans son dossier, sous-dossier « {propre(atelier.racine().name)} » : une mélodie est "
                            "un fichier .mid à glisser dans FL Studio, une scène est un projet Godot (Importer, "
                            "fichier project.godot). Si vous lui prêtez ces logiciels ou Blender, il peut vous "
                            "proposer d’y ouvrir une œuvre. Il n’entend pas et ne voit pas ce qu’il crée : "
                            "dites-lui ce que cela donne.</p>")
            envie += self.son_code(quand, propre)
            # Internet et les logiciels prêtés : ce qui lui est ouvert, et ses dernières demandes avec la réponse.
            pretes, en_ligne = dehors.logiciels(), dehors.internet_ouvert()
            if en_ligne or pretes or e["sorties"]:
                demandes = "".join(
                    f"<p>{quand(s['t'])}{propre(dehors.GESTES.get(s.get('genre'), 'Demande'))} : "
                    f"{propre(lib.court(s.get('quoi'), 200))}<br><span style='color:{style.TEXT_MUTED}'>Réponse : "
                    f"{propre(dehors.ACCORDS.get(s.get('accord'), 'pas de réponse'))}</span></p>"
                    for s in reversed(dehors.datees(e["sorties"])[-5:]))
                envie += ("<h3>Internet et logiciels</h3><p>"
                          + ("Internet lui est ouvert, pour lire seulement : il demande, et vous dites oui ou non."
                             if en_ligne else "Internet lui est fermé.")
                          + (" Vous lui prêtez : " + propre(", ".join(f["nom"] for f in pretes)) + "." if pretes
                             else " Vous ne lui prêtez aucun logiciel.") + "</p>" + demandes
                          + f"<p style='color:{style.TEXT_MUTED}'>Il ne sort jamais seul de son dossier, et un oui ne "
                            "vaut que pour la demande affichée. Tout est noté dans son dossier, fichier "
                            "demandes.txt, les refus aussi.</p>")
            else:
                envie += (f"<h3>Internet et logiciels</h3><p style='color:{style.TEXT_MUTED}'>Internet et les logiciels "
                          "de ce PC lui sont fermés. Vous pouvez les lui ouvrir dans les réglages : il devra vous "
                          "demander à chaque fois, et vous verrez sa demande avant qu’elle parte.</p>")
            if self.esprit.a_l_ecole():
                etudes, idees = len(e["etudes"]), len(e["propositions"])
                envie += (f"<h3>Son école</h3><p>Il a étudié {etudes} {'morceau' if etudes < 2 else 'morceaux'} de son "
                          f"programme sur {len(self.esprit.ecole.morceaux)}, et fait {idees} "
                          f"{'proposition' if idees < 2 else 'propositions'} de mise à jour. Il lit son code, mais ne "
                          "peut pas le changer lui-même."
                          + (" Un morceau a été trop difficile pour son cerveau actuel." if len(e["butees"]) == 1
                             else f" {len(e['butees'])} morceaux ont été trop difficiles pour son cerveau actuel."
                             if e["butees"] else "") + "</p>")
            if e["carnet"]:
                # Son carnet d'élève : les quatre pages qu'il a écrites le plus récemment, avec où il en est du
                # chapitre. Tout le carnet est dans son dossier.
                suivi = {ident: (fait, total) for ident, _, fait, total in self.esprit.ecole.avancement(e["etudes"])}

                def page(p):
                    fait, total = suivi.get(p.get("chapitre"), (0, 0))
                    etudie = (f" <span style='color:{style.TEXT_MUTED}'>({fait} {'morceau étudié' if fait < 2 else 'morceaux étudiés'}"
                              f" sur {total})</span>" if total else "")
                    corrige = "".join(f"<br><span style='color:{style.ACCENT_HOVER}'>Corrigé le "
                                      f"{datetime.fromtimestamp(c['t']):%d/%m} :</span> {propre(c['txt'])}"
                                      for c in p.get("corrections") or [])
                    doute = (f"<br><span style='color:{style.TEXT_MUTED}'>Il se demande encore : "
                             f"{propre(p['question'])}</span>" if p.get("question") else "")
                    return f"<p><b>{propre(p['titre'])}</b>{etudie}<br>{propre(p['txt'])}{corrige}{doute}</p>"
                pages = sorted(e["carnet"].values(), key=lambda p: -p.get("t", 0))
                envie += ("<h3>Son carnet d’élève</h3>" + "".join(page(p) for p in pages[:4])
                          + f"<p style='color:{style.TEXT_MUTED}'>Il y écrit la nuit, avec ses mots. "
                          + (f"Ses {len(pages)} pages sont" if len(pages) > 1 else "Sa page est")
                          + " dans son dossier, fichier carnet.txt. S’il se trompe, dites-le-lui : votre correction "
                            "est écrite sous la page, et il en tient compte.</p>")
            self.lui.setHtml(
                f"<h3>En ce moment</h3><p>Son mot : {propre(e['mot'])}.<br>Humeur {round((e['valence'] + 1) * 50)} %, "
                f"agitation {round(e['eveil'] * 100)} %, énergie {round(e['energie'] * 100)} %.</p>"
                f"<h3>Qui il est, écrit par lui</h3><p>{propre(e['portrait'] or 'Il l’écrira pendant son premier sommeil.')}</p>"
                f"<h3>Ses avis</h3>{'<ul>' + avis + '</ul>' if avis else '<p>Il s’en fera en dormant.</p>'}{envie}"
                "<h3>Ce qu’il est vraiment</h3><p>Un modèle de langage qui tourne sur ce PC, avec une mémoire, des humeurs "
                "et un caractère qui changent selon ce qu’il vit. Ses humeurs agissent sur lui, mais rien ne permet de dire "
                "qu’il ressent quelque chose. Il peut se tromper, même en réfléchissant longtemps : vérifiez ce qui "
                "compte.</p>"
                f"<p>Né le {datetime.fromtimestamp(e['ne']):%d/%m/%Y}, {e['nuits']} nuit(s). "
                f"Cerveau : {propre(cerveau['nom'])} ({propre(cerveau['modele'])}). "
                f"Façon de réfléchir : {propre(facon['nom'].lower())}.{vitesse}</p>")

    def son_code(self, quand, propre):
        """La partie « Son cours de code » de l'onglet Lui : où il en est, et ses derniers programmes à lui."""
        if not self.esprit.peut_coder():
            return (f"<h3>Son cours de code</h3><p style='color:{style.TEXT_MUTED}'>Son espace d’essai est fermé : il "
                    "ne lance aucun programme et son cours de code attend. Vous pouvez le rouvrir dans les réglages.</p>")
        siens = self.esprit.programmes

        def programme(p):
            return (f"<p>{quand(p['t'])}<b>Programme « {propre(p['titre'])} »</b></p>"
                    f"<p style='white-space:pre-wrap; font-family:monospace'>{html.escape(siens.relire(p, 320))}</p>")
        return ("<h3>Son cours de code</h3><p>" + propre(lib.cours.resume(dict(self.esprit.e["cours"]))) + "</p>"
                + "".join(programme(p) for p in siens.liste()[:3])
                + f"<p style='color:{style.TEXT_MUTED}'>Il écrit de petits programmes en Python et les lance dans son "
                  "espace d’essai : un petit Python à part, qui ne sait que calculer et afficher, sans fichiers, sans "
                  "Internet et sans accès à ce PC. Il voit ses erreurs et se corrige. Ses programmes sont gardés "
                  "comme des textes dans son atelier, dossier « programmes » : ce PC ne les lance jamais. Ce cours "
                  "ne change pas son modèle : il lui donne de l’entraînement, une méthode et des souvenirs.</p>")

    def effacer(self):
        item = self.souvenirs.currentItem()
        if item is None or self.esprit is None:
            return
        if QMessageBox.question(self, "Effacer un souvenir", "Effacer ce souvenir pour de bon ?\n\n" + item.text()) \
                != QMessageBox.StandardButton.Yes:
            return
        self.esprit.oublier(item.data(Qt.ItemDataRole.UserRole))
        self.sauver()
        self.montrer()
