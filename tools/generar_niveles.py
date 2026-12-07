"""Genera los 5 niveles (assets/maps/nivel1.tmx ... nivel5.tmx) con la convención de capas
del proyecto. Sirven como punto de partida: ábrelos en Tiled para moverlos, añadir enemigos,
cambiar tiles o crear tus propios niveles.

Cada nivel trae una `persecucion` (lava o niebla): un muro que avanza desde la izquierda.
  tipo ...... "lava" (mata al tocarte) o "niebla" (te quita 1 de vida por segundo)
  vel ....... tiles por segundo (el jugador corre a 5.5; con 2 a 3 ya queda poco margen)
  retraso ... segundos de ventaja antes de que el muro empiece a moverse
  inicio .... columna donde empieza el frente (negativa = detrás del borde del mapa)

Uso (desde la carpeta del proyecto):   python tools/generar_niveles.py
"""
from html import escape
from pathlib import Path

MAPS = Path(__file__).resolve().parent.parent / "assets" / "maps"
T = 18            # tamaño de tile en px de arte
ALTO = 10         # filas (10 x 54 px = 540 px = alto de la ventana)
FILA_SUELO = 8    # fila del pasto; debajo va la tierra
TILESHEET = "tilemap_packed.png"

# Índices locales del tileset (gid = índice + 1). Ver tools/ayuda_tiles.txt
TEMAS = {
    "pasto": dict(top=dict(solo=20, izq=21, med=22, der=23), plat=dict(solo=0, izq=1, med=2, der=3),
                  deco=dict(pino=126, brote=124, brote2=125, hongo=128, cartel=85)),
    "arena": dict(top=dict(solo=60, izq=61, med=62, der=63), plat=dict(solo=40, izq=41, med=42, der=43),
                  deco=dict(cactus=127, brote=124, hongo=128, cartel=85)),
    "nieve": dict(top=dict(solo=100, izq=101, med=102, der=103), plat=dict(solo=80, izq=81, med=82, der=83),
                  deco=dict(muneco=145, pino=126, cartel=85)),
}
TIERRA = dict(solo=120, izq=121, med=122, der=123)
PUERTA_ARRIBA, PUERTA_ABAJO, PINCHOS = 130, 150, 68

def mec(tipo, col, fila=FILA_SUELO, **props):
    """Mecanismo puntual (pies sobre la fila `fila`)."""
    return dict(tipo=tipo, col=col, fila=fila, props=props)


def compuerta(id, col, alto=5, abierta=False):
    """Barrera sólida de `alto` tiles apoyada en el suelo. 5 de alto = no se puede saltar por encima."""
    return dict(tipo="compuerta", col=col, alto=alto, props=dict(clave=id, abierta=abierta))


def plataforma(col, fila=FILA_SUELO, ancho=3, eje="h", distancia=3, velocidad=90):
    return dict(tipo="plataforma", col=col, fila=fila, ancho=ancho,
                props=dict(eje=eje, distancia=distancia, velocidad=velocidad))


NIVELES = {
    "nivel1.tmx": dict(
        nombre="Selva", ancho=60, tema="pasto", escenario="selva", musica="selva.wav", meta="libre",
        persecucion=dict(tipo="niebla", vel=2.0, retraso=7, inicio=-3),
        fosos=[(22, 24), (41, 43)],
        plataformas=[(12, 5, 3), (30, 5, 4), (46, 5, 3), (36, 2, 4)],      # (columna, fila, largo)
        decoracion=[(6, "pino"), (9, "brote"), (16, "hongo"), (19, "pino"),
                    (27, "brote2"), (38, "hongo"), (51, "pino"), (53, "brote")],
        puerta=57,
        enemigos=[("hongo", 15, dict(distancia=5)), ("hongo", 28, dict(distancia=5)),
                  ("hongo", 47, dict(distancia=6))],
        mecanismos=[
            mec("cartel", 3, texto="Mover: {izquierda} y {derecha}  |  Saltar: {saltar}"),
            mec("cartel", 6, texto="La niebla tóxica avanza: ¡no te detengas!|Dentro de ella pierdes vida y vas más lento"),
            mec("cartel", 10, texto="Los hongos estorban: salta sobre ellos|o ataca con {atacar}"),
            mec("cartel", 19, texto="Cuidado con los fosos: ¡salta a tiempo!"),
            mec("checkpoint", 27),
            mec("cartel", 31, texto="Los resortes te lanzan muy alto|¡Salta sobre uno para llegar al tesoro!"),
            mec("resorte", 34),
            mec("cartel", 45, texto="Junto a la palanca presiona {interactuar}|para abrir la compuerta"),
            mec("palanca", 49, objetivo="g1"),
            compuerta("g1", 54),
        ],
        items=[("moneda", 8, 7), ("moneda", 9, 7), ("moneda", 10, 7), ("moneda", 13, 4),
               ("corazon", 31, 4), ("moneda", 37, 1), ("moneda", 38, 1), ("moneda", 39, 1),
               ("moneda", 47, 4), ("moneda", 52, 7), ("moneda", 53, 7)],
    ),
    "nivel2.tmx": dict(
        nombre="Ruinas", ancho=80, tema="pasto", escenario="ruinas", musica="ruinas.wav", meta="llave",
        persecucion=dict(tipo="lava", vel=2.4, retraso=5, inicio=-3),
        fosos=[(16, 18), (30, 32), (50, 55), (62, 64)],
        plataformas=[(8, 5, 3), (12, 4, 3), (24, 5, 3), (36, 5, 2), (39, 4, 2),
                     (42, 5, 3), (56, 5, 4), (68, 5, 3)],
        decoracion=[(5, "pino"), (14, "brote"), (22, "pino"), (27, "hongo"),
                    (34, "brote2"), (46, "pino"), (60, "hongo"), (72, "pino")],
        puerta=77,
        enemigos=[("hongo", 4, dict(distancia=4)), ("arana", 20, dict(distancia=6)),
                  ("arana", 36, dict(distancia=6)), ("hongo", 58, dict(distancia=3, color=1)),
                  ("arana", 68, dict(distancia=6, color=2))],
        mecanismos=[
            mec("cartel", 2, texto="¡La lava avanza: corre!|Y coge la llave de camino: abre la puerta"),
            mec("cartel", 19, texto="Pisa el botón azul: la compuerta|se abre unos segundos. ¡Corre!"),
            mec("boton", 22, objetivo="g1", tiempo=7),
            compuerta("g1", 28),
            mec("checkpoint", 46),
            mec("cartel", 47, texto="Sube a la plataforma móvil para cruzar el abismo"),
            plataforma(50, ancho=3, eje="h", distancia=3, velocidad=85),
        ],
        items=[("moneda", 6, 7), ("moneda", 7, 7), ("moneda", 9, 4), ("llave", 13, 3),
               ("moneda", 25, 4), ("corazon", 40, 7), ("moneda", 43, 4), ("moneda", 44, 4),
               ("moneda", 51, 6), ("moneda", 52, 6), ("moneda", 53, 6),
               ("moneda", 57, 4), ("moneda", 58, 4), ("moneda", 69, 4)],
    ),
    "nivel3.tmx": dict(
        nombre="Cueva", ancho=90, tema="arena", escenario="cueva", musica="cueva.wav", meta="llave",
        persecucion=dict(tipo="lava", vel=2.4, retraso=5, inicio=-3),
        fosos=[(14, 16), (28, 30), (45, 47), (60, 64), (74, 76)],
        plataformas=[(8, 5, 3), (18, 5, 3), (22, 4, 3), (34, 5, 4), (39, 4, 3), (50, 5, 3),
                     (54, 4, 3), (66, 5, 4), (70, 4, 2), (80, 5, 3), (9, 2, 4)],
        decoracion=[(11, "hongo"), (24, "cactus"), (35, "brote"), (48, "cactus"),
                    (64, "hongo"), (72, "cactus"), (79, "brote")],
        puerta=87,
        enemigos=[("arana", 4, dict(distancia=5, color=1)), ("hongo", 18, dict(distancia=6, color=1)),
                  ("fantasma", 0, dict(patrulla="waypoints", ruta="ruta1")),
                  ("arana", 33, dict(distancia=6, color=1)),
                  ("fantasma", 0, dict(patrulla="waypoints", ruta="ruta2", color=1)),
                  ("hongo", 66, dict(distancia=6, color=2)), ("arana", 79, dict(distancia=5, color=3))],
        waypoints={"ruta1": [(20, 3), (26, 3), (26, 6), (20, 6)],
                   "ruta2": [(50, 3), (57, 3), (57, 6), (50, 6)]},
        peligros=[(40, 41), (56, 57), (86, 86)],
        mecanismos=[
            mec("cartel", 2, texto="La lava ilumina la cueva: ¡no te pares!|Cuidado con los pinchos"),
            mec("resorte", 6),
            mec("cartel", 9, texto="Un resorte te lleva a un tesoro escondido"),
            mec("cartel", 21, texto="La palanca ({interactuar}) abre la compuerta"),
            mec("palanca", 19, objetivo="g1"),
            compuerta("g1", 26),
            mec("checkpoint", 43),
            plataforma(60, ancho=3, eje="h", distancia=2, velocidad=80),
            mec("checkpoint", 71),
        ],
        items=[("moneda", 3, 7), ("moneda", 4, 7), ("corazon", 10, 1), ("moneda", 11, 1), ("moneda", 12, 1),
               ("moneda", 19, 4), ("gema", 23, 3),
               ("corazon", 33, 7), ("llave", 40, 3), ("moneda", 55, 3), ("moneda", 56, 3),
               ("moneda", 61, 6), ("moneda", 62, 6), ("moneda", 68, 4), ("corazon", 78, 7)],
    ),
    "nivel4.tmx": dict(
        nombre="Cumbre", ancho=100, tema="nieve", escenario="cumbre", musica="cumbre.wav", meta="llave",
        persecucion=dict(tipo="niebla", vel=2.6, retraso=5, inicio=-3),
        fosos=[(18, 20), (35, 37), (52, 57), (70, 72), (88, 93)],
        plataformas=[(10, 5, 3), (24, 5, 3), (28, 4, 2), (40, 5, 3), (44, 4, 3), (58, 5, 3),
                     (62, 4, 3), (66, 5, 2), (78, 5, 4), (17, 2, 4)],
        decoracion=[(4, "pino"), (22, "pino"), (32, "muneco"), (42, "pino"),
                    (60, "muneco"), (68, "pino"), (76, "muneco")],
        puerta=97,
        enemigos=[("oso", 8, dict(distancia=7)), ("arana", 22, dict(distancia=6, color=2)),
                  ("fantasma", 0, dict(patrulla="waypoints", ruta="ruta1", color=2)),
                  ("oso", 40, dict(distancia=8, color=1)),
                  ("fantasma", 0, dict(patrulla="waypoints", ruta="ruta2", color=3)),
                  ("hongo", 59, dict(distancia=4, color=3)), ("oso", 75, dict(distancia=8, color=2)),
                  ("arana", 94, dict(distancia=2, color=4))],
        waypoints={"ruta1": [(24, 3), (31, 3), (31, 6), (24, 6)],
                   "ruta2": [(44, 3), (50, 3), (50, 6), (44, 6)]},
        peligros=[(30, 31), (64, 65), (85, 86)],
        mecanismos=[
            mec("cartel", 2, texto="Una ventisca de niebla te persigue|Los osos golpean fuerte: ¡esquívalos!"),
            mec("cartel", 13, texto="Resorte: ¡salta hasta la plataforma alta!"),
            mec("resorte", 16),
            mec("palanca", 27, objetivo="g1"),
            compuerta("g1", 33),
            mec("checkpoint", 50),
            mec("cartel", 49, texto="Cruza los abismos con las plataformas móviles"),
            plataforma(52, ancho=3, eje="h", distancia=3, velocidad=90),
            mec("checkpoint", 74),
            plataforma(88, ancho=3, eje="h", distancia=3, velocidad=90),
        ],
        items=[("moneda", 11, 4), ("moneda", 12, 4), ("corazon", 18, 1), ("moneda", 19, 1), ("moneda", 20, 1),
               ("gema", 29, 3), ("corazon", 32, 7),
               ("llave", 45, 3), ("moneda", 53, 6), ("moneda", 54, 6), ("moneda", 63, 3), ("moneda", 64, 3),
               ("corazon", 68, 7), ("moneda", 79, 4), ("moneda", 80, 4), ("moneda", 89, 6), ("moneda", 90, 6)],
    ),
    "nivel5.tmx": dict(
        nombre="Templo", ancho=70, tema="arena", escenario="templo", musica="epic_cinema_trailer.mp3",
        meta="libre",
        persecucion=dict(tipo="lava", vel=2.8, retraso=4, inicio=-3),
        fosos=[(20, 22), (34, 39)],
        plataformas=[(10, 5, 3), (26, 5, 3), (30, 4, 3), (42, 5, 3), (46, 4, 4), (54, 5, 3)],
        decoracion=[(5, "cactus"), (14, "hongo"), (24, "cactus"), (51, "hongo"), (60, "cactus")],
        puerta=67,
        enemigos=[("hongo", 4, dict(distancia=4, color=4)), ("arana", 25, dict(distancia=5, color=4)),
                  ("fantasma", 0, dict(patrulla="waypoints", ruta="ruta1", color=4)),
                  ("hongo", 41, dict(distancia=4, color=5)),
                  ("nigromante", 54, dict(distancia=9))],
        waypoints={"ruta1": [(10, 3), (16, 3), (16, 6), (10, 6)]},
        peligros=[],
        mecanismos=[
            mec("cartel", 2, texto="El Templo se derrumba: ¡la lava es más rápida!|Llega a la puerta antes de que te alcance"),
            mec("palanca", 12, objetivo="g1"),
            mec("cartel", 14, texto="Acciona la palanca para abrir la compuerta"),
            compuerta("g1", 17),
            mec("cartel", 30, texto="La plataforma móvil te lleva a la puerta|¡Cuidado con las bolas del Nigromante!"),
            mec("checkpoint", 32),
            plataforma(34, ancho=3, eje="h", distancia=3, velocidad=85),
            mec("checkpoint", 43),
        ],
        items=[("moneda", 11, 4), ("moneda", 27, 4), ("gema", 31, 3), ("corazon", 44, 7),
               ("corazon", 45, 7), ("moneda", 35, 6), ("moneda", 36, 6), ("moneda", 47, 3), ("moneda", 48, 3)],
    ),
}


def tiles_de_fila(cols, tipo, ancho_mapa):
    """Elige tile izquierdo / medio / derecho para columnas contiguas."""
    fila, inicio, fin = {}, cols[0], cols[-1]
    for c in cols:
        if c == inicio and inicio > 0:
            idx = tipo["izq"]
        elif c == fin and fin < ancho_mapa - 1:
            idx = tipo["der"]
        else:
            idx = tipo["med"]
        fila[c] = idx + 1                      # gid = índice + 1
    return fila


def tramos(columnas):
    res, actual = [], []
    for c in sorted(columnas):
        if actual and c != actual[-1] + 1:
            res.append(actual)
            actual = []
        actual.append(c)
    if actual:
        res.append(actual)
    return res


def csv(matriz):
    return ",\n".join(",".join(str(v) for v in fila) for fila in matriz)


def propiedades(d, sangria="   "):
    if not d:
        return ""
    lineas = []
    for k, v in d.items():
        if isinstance(v, bool):
            lineas.append(f'{sangria} <property name="{k}" type="bool" value="{str(v).lower()}"/>')
        elif isinstance(v, int):
            lineas.append(f'{sangria} <property name="{k}" type="int" value="{v}"/>')
        elif isinstance(v, float):
            lineas.append(f'{sangria} <property name="{k}" type="float" value="{v}"/>')
        else:
            lineas.append(f'{sangria} <property name="{k}" value="{escape(str(v), quote=True)}"/>')
    return f"\n{sangria}<properties>\n" + "\n".join(lineas) + f"\n{sangria}</properties>\n{sangria}"


def generar(nombre_archivo, cfg):
    W = cfg["ancho"]
    tema = TEMAS[cfg["tema"]]
    suelo = [[0] * W for _ in range(ALTO)]
    deco = [[0] * W for _ in range(ALTO)]
    colisiones = []

    # Suelo con fosos
    foso = {c for a, b in cfg["fosos"] for c in range(a, b + 1)}
    for tramo in tramos([c for c in range(W) if c not in foso]):
        for c, gid in tiles_de_fila(tramo, {k: (tema["top"][k]) for k in tema["top"]}, W).items():
            suelo[FILA_SUELO][c] = gid
        for fila in range(FILA_SUELO + 1, ALTO):
            for c, gid in tiles_de_fila(tramo, TIERRA, W).items():
                suelo[fila][c] = gid
        colisiones.append((tramo[0] * T, FILA_SUELO * T, len(tramo) * T, (ALTO - FILA_SUELO) * T))

    # Plataformas flotantes
    for col, fila, largo in cfg["plataformas"]:
        if largo == 1:
            suelo[fila][col] = tema["plat"]["solo"] + 1
        else:
            suelo[fila][col] = tema["plat"]["izq"] + 1
            suelo[fila][col + largo - 1] = tema["plat"]["der"] + 1
            for c in range(col + 1, col + largo - 1):
                suelo[fila][c] = tema["plat"]["med"] + 1
        colisiones.append((col * T, fila * T, largo * T, T))

    # Paredes invisibles en los bordes
    colisiones.append((-T, 0, T, ALTO * T))
    colisiones.append((W * T, 0, T, ALTO * T))

    # Decoración, pinchos y puerta
    ocupadas = {m["col"] for m in cfg.get("mecanismos", [])}
    for col, clave in cfg["decoracion"]:
        if col not in foso and col not in ocupadas and clave in tema["deco"]:
            deco[FILA_SUELO - 1][col] = tema["deco"][clave] + 1
    peligros = []
    for a, b in cfg.get("peligros", []):
        for c in range(a, b + 1):
            deco[FILA_SUELO - 1][c] = PINCHOS + 1
        peligros.append((a * T + 2, (FILA_SUELO - 1) * T + 9, (b - a + 1) * T - 4, T - 9))
    p = cfg["puerta"]
    deco[FILA_SUELO - 2][p] = PUERTA_ARRIBA + 1
    deco[FILA_SUELO - 1][p] = PUERTA_ABAJO + 1

    n = 1
    def nuevo_id():
        nonlocal n
        n += 1
        return n - 1

    col_obj = [f'  <object id="{nuevo_id()}" x="{x}" y="{y}" width="{w}" height="{h}"/>'
               for x, y, w, h in colisiones]
    spawn = f'  <object id="{nuevo_id()}" x="{2 * T + T // 2}" y="{FILA_SUELO * T}"><point/></object>'
    meta = (f'  <object id="{nuevo_id()}" name="puerta" x="{p * T}" y="{(FILA_SUELO - 2) * T}" '
            f'width="{T}" height="{2 * T}"/>')

    en_obj = []
    for tipo, col, props in cfg["enemigos"]:
        props = dict(props)
        fila = props.pop("fila", FILA_SUELO)
        x, y = int((col + 0.5) * T), fila * T
        todas = {"tipo": tipo, **props}
        en_obj.append(f'  <object id="{nuevo_id()}" name="{tipo}" x="{x}" y="{y}">'
                      f'{propiedades(todas, " ")}<point/></object>')
    wp_obj = []
    for ruta, puntos in cfg.get("waypoints", {}).items():
        for i, (c, r) in enumerate(puntos, 1):
            wp_obj.append(f'  <object id="{nuevo_id()}" name="{ruta}_{i}" x="{int((c + .5) * T)}" '
                          f'y="{int((r + .5) * T)}">{propiedades({"ruta": ruta, "orden": i}, " ")}<point/></object>')
    it_obj = [f'  <object id="{nuevo_id()}" name="{tipo}" x="{int((c + .5) * T)}" y="{int((r + .5) * T)}">'
              f'{propiedades({"tipo": tipo}, " ")}<point/></object>' for tipo, c, r in cfg["items"]]
    pe_obj = [f'  <object id="{nuevo_id()}" x="{x}" y="{y}" width="{w}" height="{h}"/>'
              for x, y, w, h in peligros]

    me_obj = []
    for m in cfg.get("mecanismos", []):
        tipo, props = m["tipo"], dict(m["props"])
        todas = {"tipo": tipo, **props}
        if tipo == "compuerta":
            x, y, w, h = m["col"] * T, (FILA_SUELO - m["alto"]) * T, T, m["alto"] * T
            me_obj.append(f'  <object id="{nuevo_id()}" name="{tipo}" x="{x}" y="{y}" width="{w}" height="{h}">'
                          f'{propiedades(todas, " ")}</object>')
        elif tipo == "plataforma":
            x, y, w = m["col"] * T, m["fila"] * T, m["ancho"] * T
            me_obj.append(f'  <object id="{nuevo_id()}" name="{tipo}" x="{x}" y="{y}" width="{w}" height="{T}">'
                          f'{propiedades(todas, " ")}</object>')
        else:
            x, y = int((m["col"] + 0.5) * T), m["fila"] * T
            me_obj.append(f'  <object id="{nuevo_id()}" name="{tipo}" x="{x}" y="{y}">'
                          f'{propiedades(todas, " ")}<point/></object>')

    def grupo(gid, nombre, objs):
        if not objs:
            return f' <objectgroup id="{gid}" name="{nombre}"/>'
        return f' <objectgroup id="{gid}" name="{nombre}">\n' + "\n".join(objs) + "\n </objectgroup>"

    pers = cfg.get("persecucion")
    pers_xml = ""
    if pers:
        pers_xml = (f'  <property name="persecucion" value="{pers["tipo"]}"/>\n'
                    f'  <property name="pers_vel" type="float" value="{pers["vel"]}"/>\n'
                    f'  <property name="pers_retraso" type="float" value="{pers["retraso"]}"/>\n'
                    f'  <property name="pers_inicio" type="int" value="{pers.get("inicio", -3)}"/>\n')

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<map version="1.10" tiledversion="1.10.2" orientation="orthogonal" renderorder="right-down" width="{W}" height="{ALTO}" tilewidth="{T}" tileheight="{T}" infinite="0" nextlayerid="12" nextobjectid="{n}">
 <properties>
  <property name="meta" value="{cfg['meta']}"/>
  <property name="musica" value="{cfg['musica']}"/>
  <property name="nombre" value="{cfg['nombre']}"/>
  <property name="tema" value="{cfg['escenario']}"/>
{pers_xml} </properties>
 <tileset firstgid="1" source="tileset-tiles.tsx"/>
 <layer id="1" name="decoracion" width="{W}" height="{ALTO}">
  <data encoding="csv">
{csv(deco)}
</data>
 </layer>
 <layer id="2" name="suelo" width="{W}" height="{ALTO}">
  <data encoding="csv">
{csv(suelo)}
</data>
 </layer>
{grupo(3, "colisiones", col_obj)}
{grupo(4, "spawn_jugador", [spawn])}
{grupo(5, "meta", [meta])}
{grupo(6, "enemigos", en_obj)}
{grupo(7, "waypoints", wp_obj)}
{grupo(8, "items", it_obj)}
{grupo(9, "peligros", pe_obj)}
{grupo(10, "mecanismos", me_obj)}
</map>
"""
    (MAPS / nombre_archivo).write_text(xml, encoding="utf-8")
    print("creado:", nombre_archivo)


def escribir_tsx():
    (MAPS / "tileset-tiles.tsx").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<tileset version="1.10" tiledversion="1.10.2" name="tileset-tiles" tilewidth="18" '
        'tileheight="18" tilecount="180" columns="20">\n'
        f' <image source="../images/tiles/{TILESHEET}" width="360" height="162"/>\n</tileset>\n',
        encoding="utf-8")


if __name__ == "__main__":
    MAPS.mkdir(parents=True, exist_ok=True)
    escribir_tsx()
    for archivo, cfg in NIVELES.items():
        generar(archivo, cfg)
