"""Le jardin de Liberté, dessiné avec QPainter. Aucune logique : il montre l'état de l'esprit."""
import math
import time
from datetime import datetime

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient
from PyQt6.QtWidgets import QSizePolicy, QWidget

LIEUX = {"caillou": (20, 47, "du caillou"), "mare": (74, 45, "de la mare"), "arbre": (13, 30, "de l'arbre"),
         "fleur": (39, 33, "de la fleur"), "balle": (53, 51, "de la balle"), "lanterne": (87, 31, "de la lanterne"),
         "coquillage": (63, 34, "du coquillage")}
# Le dossier qu'il crée lui-même : un petit coffre, qui n'apparaît dans le jardin que lorsque ce dossier existe.
COFFRE = (32, 51, "de son coffre")
# Sa longue-vue : elle n'est là que lorsque Tibo lui a ouvert Internet. Il y regarde le monde, il n'y va pas.
LONGUE_VUE = (50, 30, "de sa longue-vue")
# Son établi : il apparaît quand il a créé une première œuvre dans son atelier, une mélodie ou une scène en 3D.
ETABLI = (91, 52, "de son établi")
A_LUI = {"coffre": COFFRE, "longue-vue": LONGUE_VUE, "etabli": ETABLI}
HERBES = [((i * 37.7) % 100, 25 + (i * i * 7.3) % 35, .5 + (i % 5) * .16) for i in range(90)]
ETOILES = [((i * 61.8) % 100, (i * i * 3.7) % 19, .6 + (i % 3) * .4) for i in range(50)]


def melange(a, b, t):
    return QColor(*(round(x + (y - x) * t) for x, y in zip(a, b)))


class Jardin(QWidget):
    def __init__(self):
        super().__init__()
        self.etat = None
        self.but = None
        self.bulle = ""
        self.joie = 0.0
        self.actif = False
        self.longue_vue = False     # vrai quand Tibo lui a ouvert Internet
        self.etabli = False         # vrai quand il a déjà créé quelque chose dans son atelier
        self.setMinimumHeight(210)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAccessibleName("Le jardin de Liberté")
        self.dernier = time.monotonic()
        self.horloge = QTimer(self)
        self.horloge.setInterval(40)
        self.horloge.timeout.connect(self.avancer)

    def showEvent(self, event):
        self.dernier = time.monotonic()
        self.horloge.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self.horloge.stop()
        super().hideEvent(event)

    def aller(self, x, y):
        self.but = (x, y)

    def aller_vers(self, lieu):
        x, y, _ = A_LUI.get(lieu) or LIEUX[lieu]
        self.aller(x + (-7 if x > 50 else 7), y + 3)

    def a_un_coffre(self):
        """Vrai s'il a créé son dossier à lui."""
        return bool(self.etat and (self.etat.get("rangement") or {}).get("nom"))

    def avancer(self):
        maintenant = time.monotonic()
        dt, self.dernier = min(.5, maintenant - self.dernier), maintenant
        self.joie = max(0.0, self.joie - dt)
        e = self.etat
        if e and self.but and self.actif and not e["dort"]:
            dx, dy = self.but[0] - e["x"], self.but[1] - e["y"]
            distance, pas = math.hypot(dx, dy), dt * (8 + 8 * e["eveil"])
            if distance <= pas:
                e["x"], e["y"] = self.but
                self.but = None
            else:
                e["x"] += dx / distance * pas
                e["y"] += dy / distance * pas
        self.update()

    # ------------------------------------------------ dessin
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        self.sx, self.sy = w / 100, h / 60
        self.u = u = min(self.sx, self.sy * 1.05)
        heure = datetime.now()
        jour = max(0.0, min(1.0, math.sin((heure.hour + heure.minute / 60 - 6.5) / 13 * math.pi) * 2.2))
        s = time.monotonic() if self.actif else 0.0
        ciel = QLinearGradient(0, 0, 0, h * .42)
        ciel.setColorAt(0, melange((13, 27, 46), (126, 184, 201), jour))
        ciel.setColorAt(1, melange((45, 72, 82), (222, 226, 190), jour))
        p.fillRect(QRectF(0, 0, w, h * .45), ciel)
        if jour < .5:
            for x, y, r in ETOILES:
                p.setOpacity((1 - jour * 2) * (.55 + .35 * math.sin(s * .8 + x)))
                self.rond(p, x * self.sx, y * self.sy, r, r, QColor("#f4efd2"))
            p.setOpacity(1)
        self.rond(p, 24 * self.sx, 8 * self.sy, 2.6 * u, 2.6 * u, melange((236, 230, 200), (255, 239, 170), jour))
        collines = QPainterPath(QPointF(0, h * .5))
        for x in range(0, 101, 2):
            collines.lineTo(x * self.sx, (20 + 2.6 * math.sin(x * .09) + 1.4 * math.sin(x * .23)) * self.sy)
        collines.lineTo(w, h * .5)
        p.fillPath(collines, melange((27, 55, 55), (111, 155, 120), jour))
        sol = QLinearGradient(0, h * .38, 0, h)
        sol.setColorAt(0, melange((37, 74, 62), (139, 178, 105), jour))
        sol.setColorAt(1, melange((20, 43, 39), (88, 134, 78), jour))
        p.fillRect(QRectF(0, h * .4, w, h * .6 + 1), sol)
        for x, y, r in HERBES:
            self.trait(p, melange((56, 99, 76), (108, 153, 82), jour), .18 * u, (x * self.sx, y * self.sy),
                       (x * self.sx + math.sin(s + x) * .25 * u, y * self.sy - r * 2 * u))
        if jour < .8:
            lueur = QRadialGradient(87 * self.sx, 24 * self.sy, 26 * u)
            lueur.setColorAt(0, QColor(243, 194, 107, round(128 * (1 - jour))))
            lueur.setColorAt(1, QColor(243, 194, 107, 0))
            p.fillRect(self.rect(), lueur)
        choses = [(y, nom) for nom, (_, y, _) in LIEUX.items()]
        if self.a_un_coffre():
            choses.append((COFFRE[1], "coffre"))
        if self.longue_vue:
            choses.append((LONGUE_VUE[1], "longue-vue"))
        if self.etabli:
            choses.append((ETABLI[1], "etabli"))
        if self.etat:
            choses.append((self.etat["y"], ""))
        for _, nom in sorted(choses):
            p.save()
            if nom:
                x, y, _ = A_LUI.get(nom) or LIEUX[nom]
                p.translate(x * self.sx, y * self.sy)
                self.objet(p, nom, u, s, jour)
            else:
                p.translate(self.etat["x"] * self.sx, self.etat["y"] * self.sy)
                self.lui(p, u, s)
            p.restore()
        p.end()

    @staticmethod
    def rond(p, x, y, a, b, couleur):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(couleur))
        p.drawEllipse(QPointF(x, y), a, b)

    @staticmethod
    def trait(p, couleur, largeur, *points):
        p.setPen(QPen(couleur, largeur, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        for a, b in zip(points, points[1:]):
            p.drawLine(QPointF(*a), QPointF(*b))

    def objet(self, p, nom, u, s, jour):
        rond, trait, c = self.rond, self.trait, QColor
        if nom != "mare":
            rond(p, 0, .3 * u, (6 if nom == "arbre" else 3) * u, (1.6 if nom == "arbre" else .9) * u, c(8, 20, 18, 80))
        if nom == "caillou":
            forme = QPainterPath(QPointF(-3.4 * u, 0))
            forme.quadTo(-3.2 * u, -3 * u, -.6 * u, -3.5 * u)
            forme.quadTo(3 * u, -3.2 * u, 3.5 * u, 0)
            p.fillPath(forme, c("#8c9893"))
            trait(p, c("#b6beb6"), .35 * u, (-1.9 * u, -2.2 * u), (-.3 * u, -2.7 * u))
        elif nom == "mare":
            rond(p, 0, 0, 9 * u, 3.5 * u, c("#6e7f63"))
            rond(p, 0, 0, 8.3 * u, 3.1 * u, melange((44, 96, 117), (104, 172, 188), jour))
            p.setBrush(Qt.BrushStyle.NoBrush)
            for i in range(2):
                r = (s * .25 + i * .5) % 1
                p.setPen(QPen(QColor(197, 226, 221, round(255 * (1 - r))), .16 * u))
                p.drawEllipse(QPointF(-1.5 * u, 0), r * 5 * u, r * 1.8 * u)
            rond(p, 4.4 * u, .6 * u, 1.3 * u, .5 * u, c("#8fbd6d"))
        elif nom == "arbre":
            trait(p, c("#5a4433"), 2 * u, (0, 0), (.2 * u, -8 * u))
            b = math.sin(s * .7) * .2 * u
            for x, y, r in ((-3.4, -11, 4), (3.6, -11.5, 4), (0, -15, 4.7), (.2, -10.4, 3.8)):
                rond(p, x * u + b, y * u, r * u, r * .9 * u, melange((53, 99, 70), (96, 151, 76), jour))
            rond(p, -2 * u + b, -15.6 * u, 1.6 * u, 1.2 * u, melange((72, 122, 82), (129, 179, 94), jour))
        elif nom == "fleur":
            b = math.sin(s + 1) * .4 * u
            trait(p, c("#7bab5f"), .45 * u, (0, 0), (b, -5 * u))
            rond(p, 1.1 * u, -2 * u, 1.2 * u, .5 * u, c("#7bab5f"))
            for i in range(6):
                a = i * math.pi / 3
                rond(p, b + math.cos(a) * 1.3 * u, -5.4 * u + math.sin(a) * 1.3 * u, .95 * u, .95 * u, c("#e58fa3"))
            rond(p, b, -5.4 * u, .85 * u, .85 * u, c("#f3d27b"))
        elif nom == "balle":
            rond(p, 0, -2.1 * u, 2.4 * u, 2.4 * u, c("#d9654b"))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(c("#f6e7c8"), .5 * u))
            p.translate(0, -2.1 * u)
            p.rotate(23)
            p.drawEllipse(QPointF(0, 0), 2.2 * u, .9 * u)
        elif nom == "lanterne":
            bois, y = c("#3b302a"), -7.4 * u
            trait(p, bois, .7 * u, (0, 0), (0, -10 * u), (-2.6 * u, -10 * u))
            rond(p, -2.6 * u, y, 1.7 * u, 1.9 * u, c("#ffcd70"))
            rond(p, -2.6 * u, y + .3 * u, .6 * u, .9 * u, c("#fff4cf"))
            trait(p, bois, .5 * u, (-3.8 * u, y - 1.8 * u), (-1.4 * u, y - 1.8 * u))
            trait(p, bois, .5 * u, (-3.7 * u, y + 1.9 * u), (-1.5 * u, y + 1.9 * u))
        elif nom == "coffre":
            # Une petite malle de bois, cerclée, avec sa serrure. Un coin de papier dépasse quand il y a rangé un texte.
            if (self.etat.get("rangement") or {}).get("ecrits"):
                feuille = QPainterPath(QPointF(.7 * u, -3.4 * u))
                feuille.lineTo(1.5 * u, -5.7 * u)
                feuille.lineTo(3.0 * u, -5.1 * u)
                feuille.lineTo(2.3 * u, -3.0 * u)
                p.fillPath(feuille, c("#f6efd9"))
                trait(p, c("#b9ad8c"), .16 * u, (1.75 * u, -5.0 * u), (2.55 * u, -4.7 * u))
            caisse = QPainterPath()
            caisse.addRoundedRect(QRectF(-2.7 * u, -2.5 * u, 5.4 * u, 2.5 * u), .35 * u, .35 * u)
            p.fillPath(caisse, c("#8a5a3a"))
            couvercle = QPainterPath(QPointF(-2.9 * u, -2.4 * u))
            couvercle.quadTo(-2.8 * u, -4.2 * u, 0, -4.2 * u)
            couvercle.quadTo(2.8 * u, -4.2 * u, 2.9 * u, -2.4 * u)
            couvercle.closeSubpath()
            p.fillPath(couvercle, c("#a06a43"))
            for x in (-1.7, 1.7):
                trait(p, c("#d9b35c"), .45 * u, (x * u, -.15 * u), (x * u, -3.75 * u))
            trait(p, c("#5e3d28"), .28 * u, (-2.8 * u, -2.4 * u), (2.8 * u, -2.4 * u))
            rond(p, 0, -2.2 * u, .55 * u, .6 * u, c("#e8c66a"))
            rond(p, 0, -2.25 * u, .17 * u, .22 * u, c("#5e3d28"))
        elif nom == "longue-vue":
            # Un tube sombre sur trois pieds, tourné vers le ciel, avec une bague de laiton et sa lentille.
            for x in (-1.7, 0, 1.7):
                trait(p, c("#4a3a2c"), .4 * u, (0, -3.4 * u), (x * u, 0))
            trait(p, c("#3d4754"), 1.5 * u, (-2.1 * u, -2.6 * u), (2.0 * u, -5.2 * u))
            trait(p, c("#d9b35c"), 1.75 * u, (1.5 * u, -4.9 * u), (2.1 * u, -5.25 * u))
            rond(p, 2.55 * u, -5.55 * u, .5 * u, .72 * u, melange((150, 190, 205), (200, 232, 240), jour))
            trait(p, c("#d9b35c"), .95 * u, (-2.6 * u, -2.3 * u), (-2.1 * u, -2.6 * u))
        elif nom == "etabli":
            # Une petite table de bois. Dessus, ce qu'il y fait : deux formes, et une note de musique au-dessus.
            for x in (-2.3, 2.3):
                trait(p, c("#5e3d28"), .5 * u, (x * u, 0), (x * u, -2.6 * u))
            trait(p, c("#a06a43"), .8 * u, (-3.1 * u, -2.8 * u), (3.1 * u, -2.8 * u))
            cube = QPainterPath()
            cube.addRoundedRect(QRectF(-2.2 * u, -4.9 * u, 1.7 * u, 1.7 * u), .2 * u, .2 * u)
            p.fillPath(cube, c("#5b8fd6"))
            rond(p, 1.2 * u, -4.1 * u, .9 * u, .9 * u, c("#f2a03d"))
            trait(p, c("#f6efd9"), .28 * u, (.1 * u, -6.3 * u), (.1 * u, -8.3 * u), (1.2 * u, -7.9 * u))
            rond(p, -.35 * u, -6.3 * u, .55 * u, .42 * u, c("#f6efd9"))
        elif nom == "coquillage":
            forme = QPainterPath()
            forme.addEllipse(QPointF(0, -1.4 * u), 2.4 * u, 2.4 * u)
            p.setClipRect(QRectF(-4 * u, -5 * u, 8 * u, 5 * u))
            p.fillPath(forme, c("#ecd4bd"))
            for i in range(-2, 3):
                trait(p, c("#c28f7b"), .2 * u, (0, -.1 * u), (i * .85 * u, (-3.5 + abs(i) * .42) * u))

    def lui(self, p, u, s):
        e, encre = self.etat, QColor("#2a3330")
        saut = (abs(math.sin(self.joie * 7)) * self.joie * 3 + (abs(math.sin(s * 7)) * .7 if self.but and self.actif else 0)) * u
        self.rond(p, 0, .2 * u, 3.2 * u, .9 * u, QColor(8, 20, 18, 90))
        p.save()
        p.translate(0, -saut)
        souffle = 1 + math.sin(s * (1.1 if e["dort"] else 2)) * .025
        p.scale((1.12 if e["dort"] else 1) / souffle, (.78 if e["dort"] else 1) * souffle)
        v = (e["valence"] + 1) / 2
        halo = QRadialGradient(0, -3.5 * u, 9 * u)
        halo.setColorAt(0, QColor(255, 240, 190, round(30 + 50 * v)))
        halo.setColorAt(1, QColor(255, 240, 190, 0))
        p.fillRect(QRectF(-9 * u, -13 * u, 18 * u, 18 * u), halo)
        corps = QPainterPath(QPointF(0, -7.2 * u))
        corps.cubicTo(3 * u, -6.8 * u, 3.9 * u, -2.8 * u, 3 * u, -.6 * u)
        corps.quadTo(0, u, -3 * u, -.6 * u)
        corps.cubicTo(-3.9 * u, -2.8 * u, -3 * u, -6.8 * u, 0, -7.2 * u)
        p.fillPath(corps, melange((150, 176, 190), (250, 226, 164), v))
        # la pousse grandit avec ce qu'il a appris
        pousse, b = 1.3 + min(1.9, math.log1p(len(e["souvenirs"]) / 4) * .5), math.sin(s * 1.5) * .15 * u
        sommet = -(7 + pousse) * u
        self.trait(p, QColor("#7bab5f"), .38 * u, (0, -7 * u), (b, sommet))
        for cote in (-1, 1):
            p.save()
            p.translate(b, sommet)
            p.rotate(math.degrees(cote * (.35 + .35 * (1 - v))))
            self.rond(p, cote * pousse * .55 * u, 0, pousse * .6 * u, pousse * .28 * u, QColor("#9fce7c"))
            p.restore()
        regard = 0 if not self.but else math.copysign(.35 * u, self.but[0] - e["x"])
        ferme = e["dort"] or (self.actif and s % 4.3 < .12)
        for cote in (-1, 1):
            x, y = cote * 1.25 * u + regard, -3.9 * u
            if ferme:
                self.trait(p, encre, .3 * u, (x - .45 * u, y), (x, y + .22 * u), (x + .45 * u, y))
            else:
                self.rond(p, x, y, .48 * u, (.5 + .3 * e["eveil"]) * u, encre)
                self.rond(p, x + .15 * u, y - .25 * u, .16 * u, .16 * u, QColor("white"))
            self.rond(p, cote * 2.05 * u + regard * .6, -2.8 * u, .5 * u, .3 * u,
                      QColor(222, 120, 100, round(40 + 115 * e["lien"])))
        bouche = QPainterPath(QPointF(-.65 * u + regard, -2.6 * u))
        bouche.quadTo(regard, (-2.6 + max(-.7, min(.9, e["valence"] * 1.1))) * u, .65 * u + regard, -2.6 * u)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(encre, .26 * u, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPath(bouche)
        p.restore()
        texte = "z" if e["dort"] else self.bulle
        if texte:
            police = QFont("Georgia")
            police.setPixelSize(max(15, round(2.5 * u)))
            p.setFont(police)
            t = police.pixelSize()
            if e["dort"]:
                p.setPen(QColor("#eef0e2"))
                p.drawText(QPointF(3.6 * u, -7 * u), texte)
                return
            largeur = p.fontMetrics().horizontalAdvance(texte) + t * 1.4
            cadre = QRectF(-largeur / 2, -11.5 * u - t * 1.9 - saut, largeur, t * 1.9)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#fbf6e4"))
            p.drawRoundedRect(cadre, t * .85, t * .85)
            p.setPen(QColor("#23302d"))
            p.drawText(cadre, Qt.AlignmentFlag.AlignCenter, texte)
