"""Le script que Blender exécute pour rebâtir une scène de Liberté. Écrit par Claude : Liberté ne l'écrit jamais.

Quand Liberté demande à ouvrir une de ses scènes dans Blender et que Tibo dit oui, son programme lance :
    blender --python liberte_blender.py -- scene.json sortie.blend
Ce script relit scene.json (des formes, des tailles, des places, des couleurs, des noms : aucun code), revérifie
chaque nombre, bâtit la scène et l'enregistre à côté. Il n'ouvre aucun autre fichier, ne lance rien, ne va pas sur
Internet. Il ne tourne que dans Blender : IA Manager ne l'exécute jamais lui-même.
"""
import json
import math
import os
import sys

try:
    import bpy
except ImportError:             # hors de Blender, ce fichier se lit et s'étudie, il ne bâtit rien
    bpy = None

GENRES = ("cube", "plan", "sphere", "cylindre", "cone", "pyramide", "tore")
MATIERES = ("brillant", "metal", "lumineux", "verre")
MAX_FORMES, MAX_OCTETS = 60, 2_000_000
TOURS = 32                      # côtés d'un rond : assez pour qu'il ait l'air rond


def nombre(valeur, mini, maxi, defaut=0.0):
    """Un nombre lu dans le fichier, ramené entre deux bornes. Tout ce qui n'est pas un nombre devient « defaut »."""
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)) or valeur != valeur:
        return defaut
    return min(max(float(valeur), mini), maxi)


def trois(valeur, mini, maxi, defaut):
    """Trois nombres bornés (une taille, une place, une couleur). « defaut » si ce n'en est pas."""
    if not isinstance(valeur, (list, tuple)) or len(valeur) != 3:
        return list(defaut)
    return [nombre(v, mini, maxi, d) for v, d in zip(valeur, defaut)]


def nom_propre(texte, defaut="forme"):
    """Un nom d'objet : du texte court, sans caractère de commande."""
    texte = "".join(c for c in str(texte) if c.isprintable())[:40].strip() if isinstance(texte, str) else ""
    return texte or defaut


def relire(chemin):
    """Relit une scène écrite par l'atelier, et ne garde que ce qu'une scène peut contenir.
    C'est-à-dire des formes connues, des nombres bornés, des noms courts. Lève ValueError si ce n'est pas une scène
    de l'atelier."""
    if os.path.getsize(chemin) > MAX_OCTETS:
        raise ValueError("fichier trop gros pour être une scène")
    with open(chemin, encoding="utf-8") as fichier:
        brut = json.load(fichier)
    if not isinstance(brut, dict) or brut.get("atelier") != 1 or not isinstance(brut.get("formes"), list):
        raise ValueError("ce n'est pas une scène de l'atelier de Liberté")
    formes = []
    for f in brut["formes"][:MAX_FORMES]:
        if isinstance(f, dict) and f.get("genre") in GENRES:
            formes.append({
                "nom": nom_propre(f.get("nom")), "genre": f["genre"],
                "taille": trois(f.get("taille"), .01, 100.0, (1.0, 1.0, 1.0)),
                "centre": trois(f.get("centre"), -600.0, 600.0, (0.0, 0.0, 0.5)),
                "penche": nombre(f.get("penche"), -89.0, 89.0), "tourne": nombre(f.get("tourne"), -360.0, 360.0),
                "couleur": trois(f.get("couleur"), 0.0, 1.0, (.8, .8, .8)),
                "mobile": f.get("mobile") is True, "rebond": f.get("rebond") is True,
                "matiere": [m for m in MATIERES if isinstance(f.get("matiere"), list) and m in f["matiere"]]})
    camera = brut.get("camera") if isinstance(brut.get("camera"), dict) else {}
    return {"titre": nom_propre(brut.get("titre"), "Scène de Liberté"), "formes": formes,
            "ciel": trois(brut.get("ciel"), 0.0, 1.0, (.6, .78, .95)),
            "sol": trois(brut["sol"], 0.0, 1.0, (.42, .55, .4)) if brut.get("sol") is not None else None,
            "cote_du_sol": nombre(brut.get("cote_du_sol"), 1.0, 5000.0, 20.0),
            "camera": {"place": trois(camera.get("place"), -5000.0, 5000.0, (4.0, -8.0, 4.0)),
                       "vise": trois(camera.get("vise"), -600.0, 600.0, (0.0, 0.0, 0.5)),
                       "angle": nombre(camera.get("angle"), 20.0, 100.0, 50.0)}}


# ---------------------------------------------------------------- les formes : des points et des faces, sans Blender
def _rond(rayon, z, combien=TOURS):
    """Des points en rond à la hauteur z, pour dessiner le tour d'une forme."""
    return [(rayon * math.cos(2 * math.pi * k / combien), rayon * math.sin(2 * math.pi * k / combien), z)
            for k in range(combien)]


def _vers_dehors(points, faces):
    """Remet chaque face d'une forme bombée dans le sens qui regarde vers l'extérieur."""
    centre = [sum(p[i] for p in points) / len(points) for i in range(3)]
    bonnes = []
    for face in faces:
        a, b, c = (points[i] for i in face[:3])
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        normale = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        milieu = [sum(points[i][k] for i in face) / len(face) for k in range(3)]
        dehors = sum(normale[k] * (milieu[k] - centre[k]) for k in range(3)) >= 0
        bonnes.append(tuple(face) if dehors else tuple(reversed(face)))
    return bonnes


def geometrie(genre, taille=(1.0, 1.0, 1.0)):
    """Les points, les faces et les faces lisses d'une forme.
    Toutes tiennent dans un cube d'un mètre, que l'objet étire ensuite ; seul l'anneau est fait à sa vraie taille
    (étiré, son boudin serait écrasé)."""
    n = TOURS
    if genre in ("cube", "plan"):
        points = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        return points, _vers_dehors(points, faces), []
    if genre == "pyramide":
        points = [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, .5, -.5), (-.5, .5, -.5), (0.0, 0.0, .5)]
        faces = [(0, 1, 2, 3)] + [(k, (k + 1) % 4, 4) for k in range(4)]
        return points, _vers_dehors(points, faces), []
    if genre == "sphere":
        rangs = n // 2
        points = [(0.0, 0.0, .5)] + [p for i in range(1, rangs) for p in _rond(
            .5 * math.sin(math.pi * i / rangs), .5 * math.cos(math.pi * i / rangs))] + [(0.0, 0.0, -.5)]
        faces = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
        for i in range(rangs - 2):
            a, b = 1 + i * n, 1 + (i + 1) * n
            faces += [(a + k, b + k, b + (k + 1) % n, a + (k + 1) % n) for k in range(n)]
        dernier = len(points) - 1
        faces += [(dernier, dernier - n + (k + 1) % n, dernier - n + k) for k in range(n)]
        return points, _vers_dehors(points, faces), list(range(len(faces)))
    if genre in ("cylindre", "cone"):
        haut = _rond(.5, .5) if genre == "cylindre" else [(0.0, 0.0, .5)]
        # Le tour d'abord (lisse), puis les couvercles, avec leurs propres points : leur bord reste net.
        points = _rond(.5, -.5) + haut + _rond(.5, -.5) + (haut if genre == "cylindre" else [])
        if genre == "cylindre":
            faces = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
            faces += [tuple(range(2 * n, 3 * n)), tuple(range(3 * n, 4 * n))]
        else:
            faces = [(k, (k + 1) % n, n) for k in range(n)] + [tuple(range(n + 1, 2 * n + 1))]
        return points, _vers_dehors(points, faces), list(range(n))
    grand, petit = (taille[0] - taille[2]) / 2, taille[2] / 2            # l'anneau : rayon du cercle, rayon du boudin
    points = [((grand + petit * math.cos(2 * math.pi * j / 16)) * math.cos(2 * math.pi * i / 48),
               (grand + petit * math.cos(2 * math.pi * j / 16)) * math.sin(2 * math.pi * i / 48),
               petit * math.sin(2 * math.pi * j / 16)) for i in range(48) for j in range(16)]
    faces = [(i * 16 + j, ((i + 1) % 48) * 16 + j, ((i + 1) % 48) * 16 + (j + 1) % 16, i * 16 + (j + 1) % 16)
             for i in range(48) for j in range(16)]
    return points, faces, list(range(len(faces)))


def lineaire(couleur):
    """Une couleur d'écran, redite comme Blender compte la lumière."""
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in couleur]


# ---------------------------------------------------------------- dans Blender
def _avec_noeuds(chose):
    """Allume les réglages détaillés d'une matière ou d'un ciel, si cette version de Blender le demande.
    Les vieilles versions le demandent ; les récentes les ont toujours, et finiront par refuser qu'on le demande."""
    if getattr(chose, "node_tree", None) is None:
        try:
            chose.use_nodes = True
        except Exception:
            pass


def matiere(nom, couleur, sortes=()):
    """Une matière de Blender : sa couleur, et si elle brille, luit ou laisse voir à travers."""
    r, v, b = lineaire(couleur)
    m = bpy.data.materials.new(nom)
    m.diffuse_color = (r, v, b, .35 if "verre" in sortes else 1.0)
    m.metallic, m.roughness = (1.0 if "metal" in sortes else 0.0), (.2 if "metal" in sortes or "brillant" in sortes else .6)
    _avec_noeuds(m)
    arbre = getattr(m, "node_tree", None)
    noeud = next((n for n in arbre.nodes if n.type == "BSDF_PRINCIPLED"), None) if arbre else None
    reglages = {"Base Color": (r, v, b, 1.0), "Metallic": m.metallic, "Roughness": m.roughness}
    if "verre" in sortes:
        reglages["Alpha"] = .35
        for attribut, valeur in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED")):
            try:
                setattr(m, attribut, valeur)
            except Exception:
                pass
    if "lumineux" in sortes:
        reglages.update({"Emission Color": (r, v, b, 1.0), "Emission": (r, v, b, 1.0), "Emission Strength": 2.0})
    for entree, valeur in reglages.items():         # les noms des réglages changent d'une version de Blender à l'autre
        if noeud is not None and entree in noeud.inputs:
            noeud.inputs[entree].default_value = valeur
    return m


def objet(scene, f):
    """Bâtit une forme : son maillage, sa matière, sa place, son orientation. Rend l'objet de Blender."""
    points, faces, lisses = geometrie(f["genre"], f["taille"])
    maillage = bpy.data.meshes.new(f["nom"])
    maillage.from_pydata(points, [], faces)
    for i in lisses:
        maillage.polygons[i].use_smooth = True
    maillage.update()
    maillage.materials.append(matiere(f["nom"], f["couleur"], f.get("matiere", ())))
    o = bpy.data.objects.new(f["nom"], maillage)
    scene.collection.objects.link(o)
    o.location = f["centre"]
    o.rotation_euler = (0.0, math.radians(f["penche"]), math.radians(f["tourne"]))
    o.scale = (1.0, 1.0, 1.0) if f["genre"] == "tore" else f["taille"]
    return o


def contact(f):
    """La forme de contact que la physique de Blender donne à cette forme."""
    largeur, profondeur, hauteur = f["taille"]
    rond = abs(largeur - profondeur) < 1e-6
    if f["genre"] in ("cube", "plan"):
        return "BOX"
    if f["genre"] == "sphere" and rond and abs(largeur - hauteur) < 1e-6:
        return "SPHERE"
    return {"cylindre": "CYLINDER", "cone": "CONE"}.get(f["genre"] if rond else "", "MESH" if f["genre"] == "tore"
                                                           else "CONVEX_HULL")


def physique(scene, corps):
    """Donne un corps à chaque forme : ce qui est « mobile » tombe et roule, le reste ne bouge pas.
    Si cette version de Blender ne le permet pas ainsi, la scène reste bâtie, sans physique."""
    try:
        if scene.rigidbody_world is None:
            with bpy.context.temp_override(scene=scene):
                bpy.ops.rigidbody.world_add()
        for o, f in corps:
            with bpy.context.temp_override(scene=scene, object=o, active_object=o, selected_objects=[o]):
                bpy.ops.rigidbody.object_add(type="ACTIVE" if f["mobile"] else "PASSIVE")
            o.rigid_body.collision_shape = contact(f)
            # Blender multiplie les rebonds des deux corps qui se touchent : ce qui est fixe rend tout l'élan.
            o.rigid_body.restitution = (.6 if f.get("rebond") else .1) if f["mobile"] else 1.0
            o.rigid_body.friction = .6
        return True
    except Exception as erreur:
        print("Liberté : scène bâtie sans physique (", erreur, ")")
        return False


def decor(scene, description):
    """Le sol, le ciel, le soleil et la caméra. Rend le sol (ou None) pour qu'on lui donne un corps."""
    from mathutils import Vector
    nuit = max(description["ciel"]) < .3
    monde = scene.world or bpy.data.worlds.new("Ciel")
    scene.world = monde
    _avec_noeuds(monde)
    fond = next((n for n in monde.node_tree.nodes if n.type == "BACKGROUND"), None) if monde.node_tree else None
    if fond is not None:
        fond.inputs[0].default_value = (*lineaire(description["ciel"]), 1.0)
        fond.inputs[1].default_value = 1.0
    monde.color = lineaire(description["ciel"])
    lampe = bpy.data.lights.new("Lumière du jour", "SUN")
    lampe.energy, lampe.color = (1.0, (.75, .82, 1.0)) if nuit else (3.0, (1.0, 1.0, 1.0))
    soleil = bpy.data.objects.new("Lumière du jour", lampe)
    scene.collection.objects.link(soleil)
    soleil.location = (-5.0, -6.0, 10.0)
    soleil.rotation_euler = (Vector((0.0, 0.0, 0.0)) - Vector(soleil.location)).to_track_quat("-Z", "Y").to_euler()
    vue = bpy.data.cameras.new("Camera")
    vue.sensor_fit, vue.clip_end = "VERTICAL", 5000.0
    vue.angle_y = math.radians(description["camera"]["angle"])
    camera = bpy.data.objects.new("Camera", vue)
    scene.collection.objects.link(camera)
    camera.location = description["camera"]["place"]
    camera.rotation_euler = (Vector(description["camera"]["vise"]) - Vector(camera.location)).to_track_quat(
        "-Z", "Y").to_euler()
    scene.camera = camera
    if description["sol"] is None:
        return None
    cote = description["cote_du_sol"]
    sol = {"nom": "Sol", "genre": "cube", "taille": [cote, cote, .2], "centre": [0.0, 0.0, -.1], "penche": 0.0,
           "tourne": 0.0, "couleur": description["sol"], "mobile": False}
    return objet(scene, sol), sol


def montrer():
    """Met la vue de Blender dans l'œil de la caméra, avec les couleurs. Sans écran, il n'y a rien à régler."""
    try:
        for zone in bpy.context.screen.areas:
            if zone.type == "VIEW_3D":
                zone.spaces[0].region_3d.view_perspective = "CAMERA"
                zone.spaces[0].shading.type = "SOLID"
                zone.spaces[0].shading.color_type = "MATERIAL"
    except Exception:
        pass


def batir(description, sortie=""):
    """Vide la scène de départ de Blender, y bâtit celle de Liberté, et l'enregistre si « sortie » est donné.
    Rien n'est écrasé : si le fichier existe déjà, la scène reste ouverte sans être enregistrée."""
    scene = bpy.context.scene
    for ancien in list(bpy.data.objects):
        bpy.data.objects.remove(ancien, do_unlink=True)
    scene.name = description["titre"]
    corps = [(objet(scene, f), f) for f in description["formes"]]
    sol = decor(scene, description)
    physique(scene, corps + ([sol] if sol else []))
    scene.frame_start, scene.frame_end = 1, 250
    try:
        scene.view_settings.view_transform = "Standard"        # les couleurs telles qu'il les a dites
    except Exception:
        pass
    scene.frame_set(1)
    montrer()
    if sortie and not os.path.exists(sortie):
        bpy.ops.wm.save_as_mainfile(filepath=sortie)
    print(f"Liberté : scène « {description['titre']} » bâtie, {len(corps)} formes.")
    return scene


def principal(arguments):
    """Ce que fait le script quand Blender le lance : relire la scène donnée après « -- », la bâtir, l'enregistrer.
    Il n'écrit qu'un fichier .blend, dans le dossier même de la scène."""
    recus = arguments[arguments.index("--") + 1:] if "--" in arguments else []
    if bpy is None or len(recus) != 2:
        print("Liberté : ce script se lance depuis Blender, avec une scène et un fichier de sortie.")
        return None
    source, sortie = (os.path.abspath(chemin) for chemin in recus)
    try:
        if os.path.basename(source) != "scene.json" or not sortie.lower().endswith(".blend") \
                or os.path.dirname(sortie) != os.path.dirname(source):
            raise ValueError("la scène et sa sortie doivent être dans le même dossier de l'atelier")
        return batir(relire(source), sortie)
    except Exception as erreur:             # Blender reste ouvert, avec sa scène de départ
        print("Liberté : la scène n'a pas pu être bâtie :", erreur)
        return None


if __name__ == "__main__":
    principal(sys.argv)
