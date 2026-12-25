"""Le projet Godot d'une scène de Liberté : deux fichiers de texte, sans aucun script.

liberte_scene.py a compris et posé ses formes. Ce fichier les écrit comme Godot les attend : « scene.tscn », des
nœuds et des ressources, et « project.godot », qui dit quelle scène ouvrir. Rien d'autre : ni script, ni fichier
venu d'ailleurs, ni extension. Les noms qu'il a donnés à ses formes sont mis entre guillemets et ne peuvent pas en
sortir. Une forme « mobile » devient un corps que la physique de Godot fait tomber et rouler.
"""
import math

from src.backend.liberte_scene import camera, cote_du_sol, nom_simple, rotation


def _n(valeur):
    """Un nombre tel que Godot l'écrit dans ses fichiers."""
    texte = f"{valeur:.5f}".rstrip("0").rstrip(".")
    return "0" if texte in ("", "-0") else texte


def _godot(v):
    """Un point de ses axes à lui (z vers le haut) dans ceux de Godot (y vers le haut, le fond vers -z)."""
    return (v[0], v[2], -v[1])


def _transform(base, origine):
    """Une place et une orientation écrites pour Godot : la base, ligne par ligne, puis le point."""
    return "Transform3D(" + ", ".join(_n(c) for ligne in base for c in ligne) + ", " + ", ".join(
        _n(c) for c in origine) + ")"


def _base_godot(r):
    """Une rotation de ses axes à lui, redite dans les axes de Godot."""
    p = ((1, 0, 0), (0, 0, 1), (0, -1, 0))
    pr = [[sum(p[i][k] * r[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return [[sum(pr[i][k] * p[j][k] for k in range(3)) for j in range(3)] for i in range(3)]


def _regard(place, vise):
    """La base d'une caméra ou d'un soleil de Godot placé en « place » et tourné vers « vise »."""
    z = [a - b for a, b in zip(place, vise)]
    long = math.sqrt(sum(c * c for c in z)) or 1.0
    z = [c / long for c in z]
    x = [z[2], 0.0, -z[0]]                              # la verticale de Godot (0, 1, 0) croisée avec z
    long = math.sqrt(sum(c * c for c in x)) or 1.0
    x = [c / long for c in x]
    y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
    return [[x[i], y[i], z[i]] for i in range(3)]


def _couleur(c, voile=1):
    """Une couleur telle que Godot l'écrit : rouge, vert, bleu, et ce qu'elle laisse voir à travers."""
    return f"Color({_n(c[0])}, {_n(c[1])}, {_n(c[2])}, {_n(voile)})"


def _points(points):
    """Une liste de points telle que Godot l'écrit."""
    return "PackedVector3Array(" + ", ".join(_n(c) for point in points for c in point) + ")"


def _anneau(rx, rz, y, combien=12):
    """Des points en rond à la hauteur y, pour dessiner le tour d'une forme."""
    return [(rx * math.cos(2 * math.pi * k / combien), y, rz * math.sin(2 * math.pi * k / combien))
            for k in range(combien)]


def contact(f):
    """La forme de contact d'une forme, pour la physique de Godot : (sa sorte, ses réglages).
    Les tailles sont écrites dedans, jamais obtenues en étirant : une forme de contact étirée se comporte mal."""
    (l, p, h), genre = f["taille"], f["genre"]
    rond = abs(l - p) < 1e-6
    if genre in ("cube", "plan"):
        return "BoxShape3D", f"size = Vector3({_n(l)}, {_n(h)}, {_n(p)})"
    if genre == "sphere" and rond and abs(l - h) < 1e-6:
        return "SphereShape3D", f"radius = {_n(l / 2)}"
    if genre == "cylindre" and rond:
        return "CylinderShape3D", f"height = {_n(h)}\nradius = {_n(l / 2)}"
    if genre == "sphere":
        points = [(0, h / 2, 0), (0, -h / 2, 0)] + [pt for lat in (-60, -30, 0, 30, 60) for pt in _anneau(
            l / 2 * math.cos(math.radians(lat)), p / 2 * math.cos(math.radians(lat)),
            h / 2 * math.sin(math.radians(lat)), 8)]
    elif genre == "cylindre":
        points = _anneau(l / 2, p / 2, h / 2) + _anneau(l / 2, p / 2, -h / 2)
    elif genre == "cone":
        points = [(0, h / 2, 0)] + _anneau(l / 2, p / 2, -h / 2)
    else:                                               # la pyramide : sa pointe et les quatre coins de sa base
        points = [(0, h / 2, 0)] + [(sx * l / 2, -h / 2, sz * p / 2) for sx in (-1, 1) for sz in (-1, 1)]
    return "ConvexPolygonShape3D", f"points = {_points(points)}"


def _matiere(f):
    """Les réglages de la matière d'une forme, pour Godot : sa couleur, et si elle brille, luit ou laisse voir."""
    lignes = [f"albedo_color = {_couleur(f['couleur'], .35 if f.get('verre') else 1)}"]
    if f.get("verre"):
        lignes.append("transparency = 1")
    if f.get("metal"):
        lignes += ["metallic = 1.0", "roughness = 0.25"]
    elif f.get("brillant"):
        lignes.append("roughness = 0.15")
    if f.get("lumineux"):
        lignes += ["emission_enabled = true", f"emission = {_couleur(f['couleur'])}", "emission_energy_multiplier = 1.5"]
    return "\n".join(lignes)


def _chaine(texte):
    """Un texte entre guillemets pour un fichier de Godot : ni guillemet ni barre ne peut en sortir."""
    return '"' + str(texte).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").replace("\r", " ") + '"'


class _Fichier:
    """Le fichier de scène de Godot en train de s'écrire : ses ressources d'abord, ses nœuds ensuite."""

    def __init__(self):
        self.ressources, self.noeuds, self.connues = [], [], {}

    def ressource(self, sorte, reglages=""):
        """Ajoute une ressource (maillage, matière, forme de contact) et rend de quoi la désigner.
        Deux ressources identiques n'en font qu'une."""
        cle = (sorte, reglages)
        if cle not in self.connues:
            self.connues[cle] = f"r{len(self.connues) + 1}"
            self.ressources.append(f'[sub_resource type="{sorte}" id="{self.connues[cle]}"]\n{reglages}'.rstrip())
        return f'SubResource("{self.connues[cle]}")'

    def noeud(self, nom, sorte, parent=None, *reglages):
        """Ajoute un nœud : son nom, sa sorte, le nœud qui le porte, et ses réglages."""
        tete = f"[node name={_chaine(nom)} type=\"{sorte}\"" + (f" parent={_chaine(parent)}]" if parent else "]")
        self.noeuds.append("\n".join([tete, *[r for r in reglages if r]]))

    def texte(self):
        """Le fichier entier, tel qu'il sera écrit."""
        return "[gd_scene format=3]\n\n" + "\n\n".join(self.ressources + self.noeuds) + "\n"


def _corps(fichier, f):
    """Écrit une forme dans le fichier de Godot : un corps (fixe ou mobile), ce qu'on en voit, ce qui est dur."""
    (l, p, h), genre, nom = f["taille"], f["genre"], f["nom"]
    matiere = fichier.ressource("StandardMaterial3D", _matiere(f))
    rebond = fichier.ressource("PhysicsMaterial", "bounce = 0.6") if f.get("rebond") else ""
    place = _transform(_base_godot(rotation(f["penche"], f["tourne"])), _godot(f["centre"]))
    fichier.noeud(nom, "RigidBody3D" if f["mobile"] else "StaticBody3D", ".", f"transform = {place}",
                  f"physics_material_override = {rebond}" if rebond else "")
    etire = _transform(((l, 0, 0), (0, h, 0), (0, 0, p)), (0, 0, 0))
    if genre == "pyramide":                             # quatre faces plates : un cône à quatre côtés, tourné d'un huitième
        c = math.sqrt(.5)
        fichier.noeud("Forme", "CSGCylinder3D", nom,
                      f"transform = {_transform(((l * c, 0, l * c), (0, h, 0), (-p * c, 0, p * c)), (0, 0, 0))}",
                      f"radius = {_n(c)}", "height = 1.0", "sides = 4", "cone = true", "smooth_faces = false",
                      f"material = {matiere}")
    elif genre == "tore":
        maillage = fichier.ressource("TorusMesh", f"inner_radius = {_n(l / 2 - h)}\nouter_radius = {_n(l / 2)}")
        fichier.noeud("Forme", "MeshInstance3D", nom, f"mesh = {maillage}", f"surface_material_override/0 = {matiere}")
    else:
        maillage = fichier.ressource(*{"cube": ("BoxMesh",), "plan": ("BoxMesh",), "sphere": ("SphereMesh",),
                                       "cylindre": ("CylinderMesh", "height = 1.0"),
                                       "cone": ("CylinderMesh", "top_radius = 0.0\nheight = 1.0")}[genre])
        fichier.noeud("Forme", "MeshInstance3D", nom, f"transform = {etire}", f"mesh = {maillage}",
                      f"surface_material_override/0 = {matiere}")
    if genre == "tore":                                 # un anneau est creux : douze petites boules le long du boudin
        boule = fichier.ressource("SphereShape3D", f"radius = {_n(h / 2)}")
        for k, point in enumerate(_anneau((l - h) / 2, (l - h) / 2, 0), 1):
            fichier.noeud(f"Contact {k}", "CollisionShape3D", nom,
                          f"transform = {_transform(((1, 0, 0), (0, 1, 0), (0, 0, 1)), point)}", f"shape = {boule}")
    else:
        fichier.noeud("Contact", "CollisionShape3D", nom, f"shape = {fichier.ressource(*contact(f))}")


def projet(scene, titre):
    """Le projet Godot d'une scène : (le texte de project.godot, le texte de scene.tscn).
    Des nœuds et des ressources seulement : ni script, ni fichier venu d'ailleurs, ni extension."""
    fichier = _Fichier()
    # Un vrai ciel plutôt qu'un fond uni : il éclaire la scène de partout, et le métal a quelque chose à refléter.
    # Le ciel continue sous l'horizon : au-delà du sol, on ne voit pas un mur sombre.
    haut, horizon = _couleur(scene["ciel"]), _couleur([min(1.0, c * 1.35 + .1) for c in scene["ciel"]])
    nuit = max(scene["ciel"]) < .3
    autour = _couleur((.45, .5, .75) if nuit else [c + (1 - c) * .5 for c in scene["ciel"]])
    ciel = fichier.ressource("ProceduralSkyMaterial", f"sky_top_color = {haut}\nsky_horizon_color = {horizon}\n"
                                                      f"ground_bottom_color = {haut}\nground_horizon_color = {horizon}")
    ciel = fichier.ressource("Sky", f"sky_material = {ciel}")
    ciel = fichier.ressource("Environment", (
        f"background_mode = 2\nsky = {ciel}\nambient_light_source = 2\nambient_light_color = {autour}\n"
        f"ambient_light_energy = {'0.5' if nuit else '0.3'}"
        + ("\nglow_enabled = true" if any(f.get("lumineux") for f in scene["formes"]) else "")))
    place, vise, angle = camera(scene)
    fichier.noeud(nom_simple(titre, 40) or "Scène", "Node3D")
    fichier.noeud("Ciel", "WorldEnvironment", ".", f"environment = {ciel}")
    fichier.noeud("Lumière du jour", "DirectionalLight3D", ".",
                  f"transform = {_transform(_regard((-5, 10, 6), (0, 0, 0)), (0, 10, 0))}", "shadow_enabled = true",
                  "light_color = Color(0.75, 0.82, 1, 1)\nlight_energy = 0.45" if nuit else "light_energy = 0.75")
    fichier.noeud("Camera", "Camera3D", ".",
                  f"transform = {_transform(_regard(_godot(place), _godot(vise)), _godot(place))}",
                  f"fov = {_n(angle)}", "current = true")
    if scene["sol"]:
        cote = cote_du_sol(scene)
        sol = {"nom": "Sol", "genre": "cube", "taille": [cote, cote, .2], "centre": [0.0, 0.0, -.1], "penche": 0.0,
               "tourne": 0.0, "couleur": scene["sol"], "mobile": False}
        _corps(fichier, sol)
    for f in scene["formes"]:
        _corps(fichier, f)
    reglages = ("; Engine configuration file.\n; Fait par l'atelier de Liberté, dans IA Manager : des formes, aucun script."
              f"\n\nconfig_version=5\n\n[application]\n\nconfig/name={_chaine(titre)}\n"
              'config/description="Une scène décrite par Liberté et bâtie par son programme."\n'
              'run/main_scene="res://scene.tscn"\n\n[physics]\n\n3d/physics_engine="Jolt Physics"\n')
    return reglages, fichier.texte()
