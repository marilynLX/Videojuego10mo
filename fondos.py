"""Escenario visual de cada nivel (propiedad `tema` del mapa en Tiled).

Cada tema combina: cielo con gradiente, un astro (sol / luna), siluetas dibujadas por código,
las capas del bosque (j1-j4) teñidas de otro color, partículas y, en la cueva, oscuridad con
luz alrededor del jugador. Para crear un tema nuevo, agrega una entrada a TEMAS.
"""
import math
import random
import pygame
from settings import IMG, WIDTH, HEIGHT

ANCHO_CAPA = 1920            # ancho de las capas procedurales (se repiten en horizontal)
_cache_j = {}                # imágenes j1-j4 ya escaladas al alto de la ventana

# ---------------------------------------------------------------------------
# Definición de los temas
TEMAS = {
    "selva": dict(                                   # nivel 1: bosque de día (capas originales)
        cielo=None, astro=None, siluetas=[],
        capas_j=[("j4.png", 0.0, None), ("j3.png", 0.12, None),
                 ("j2.png", 0.25, None), ("j1.png", 0.45, None)],
        particulas=("hojas", 38, (150, 205, 95)), tinte=None, oscuridad=None,
    ),
    "ruinas": dict(                                  # nivel 2: atardecer entre ruinas
        cielo=((255, 196, 128), (118, 52, 104)),
        astro=dict(pos=(0.72, 0.36), radio=66, color=(255, 236, 178), halo=(255, 150, 90)),
        siluetas=[dict(tipo="ruinas", color=(166, 98, 112), base=392, factor=0.06, seed=3, alto=0.85),
                  dict(tipo="ruinas", color=(112, 58, 92), base=420, factor=0.14, seed=8),
                  dict(tipo="ruinas", color=(66, 32, 62), base=452, factor=0.28, seed=11, alto=1.3)],
        capas_j=[],
        particulas=("polvo", 44, (255, 215, 160)), tinte=(255, 232, 208), oscuridad=None,
    ),
    "cueva": dict(                                   # nivel 3: cueva oscura con cristales
        cielo=((16, 18, 44), (46, 30, 80)), astro=None,
        siluetas=[dict(tipo="estalactitas", color=(30, 26, 62), base=0, factor=0.05, seed=5),
                  dict(tipo="cristales", color=(90, 215, 255), base=300, factor=0.14, seed=12),
                  dict(tipo="estalagmitas", color=(24, 20, 52), base=540, factor=0.20, seed=14),
                  dict(tipo="estalactitas", color=(10, 9, 28), base=0, factor=0.34, seed=9, alto=1.5),
                  dict(tipo="estalagmitas", color=(8, 7, 24), base=540, factor=0.42, seed=21)],
        capas_j=[],
        particulas=("esporas", 46, (110, 225, 255)), tinte=(175, 185, 232),
        oscuridad=dict(ambiente=200, radio=300),
    ),
    "cumbre": dict(                                  # nivel 4: montañas nevadas
        cielo=((140, 192, 242), (236, 245, 255)),
        astro=dict(pos=(0.24, 0.27), radio=42, color=(255, 255, 246), halo=(255, 255, 255)),
        siluetas=[dict(tipo="montanas", color=(184, 204, 232), base=392, amp=215, factor=0.04, seed=2, nieve=True),
                  dict(tipo="montanas", color=(138, 162, 200), base=440, amp=160, factor=0.11, seed=7, nieve=True),
                  dict(tipo="pinos", color=(94, 124, 164), base=470, factor=0.22, seed=4),
                  dict(tipo="pinos", color=(58, 86, 128), base=490, factor=0.38, seed=10, alto=1.35)],
        capas_j=[],
        particulas=("nieve", 70, (255, 255, 255)), tinte=(222, 238, 255), oscuridad=None,
    ),
    "templo": dict(                                  # nivel 5: templo del nigromante
        cielo=((28, 4, 18), (128, 26, 36)),
        astro=dict(pos=(0.5, 0.34), radio=96, color=(26, 5, 12), halo=(235, 55, 55)),
        siluetas=[dict(tipo="templo", color=(74, 14, 34), base=410, factor=0.07, seed=4, alto=0.8),
                  dict(tipo="templo", color=(42, 8, 22), base=440, factor=0.17, seed=6),
                  dict(tipo="templo", color=(20, 3, 11), base=470, factor=0.32, seed=13, alto=1.3)],
        capas_j=[],
        particulas=("brasas", 58, (255, 140, 60)), tinte=(255, 186, 178), oscuridad=None,
    ),
}


# ---------------------------------------------------------------------------
# Utilidades de dibujo
def _teñir(superficie, color):
    """Devuelve una copia multiplicada por `color` (conserva la transparencia)."""
    copia = superficie.copy()
    copia.fill(tuple(color) + (255,), special_flags=pygame.BLEND_RGBA_MULT)
    return copia


def _cargar_j(nombre):
    if nombre not in _cache_j:
        img = pygame.image.load(str(IMG / "backgrounds" / nombre)).convert_alpha()
        k = HEIGHT / img.get_height()
        _cache_j[nombre] = pygame.transform.scale(img, (max(WIDTH, int(img.get_width() * k)), HEIGHT))
    return _cache_j[nombre]


def _gradiente(arriba, abajo):
    sup = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        pygame.draw.line(sup, tuple(int(a + (b - a) * t) for a, b in zip(arriba, abajo)), (0, y), (WIDTH, y))
    return sup


def _dibujar_astro(sup, astro):
    cx, cy = int(WIDTH * astro["pos"][0]), int(HEIGHT * astro["pos"][1])
    halo = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    r = astro["radio"]
    for i in range(10, 0, -1):
        pygame.draw.circle(halo, tuple(astro["halo"]) + (int(10 + 7 * (10 - i)),), (cx, cy), int(r * (1 + i * 0.28)))
    sup.blit(halo, (0, 0))
    pygame.draw.circle(sup, astro["color"], (cx, cy), r)


def _poligono_envolvente(sup, color, puntos):
    """Dibuja el polígono y una copia desplazada, para que la capa se repita sin cortes."""
    for dx in (0, -ANCHO_CAPA, ANCHO_CAPA):
        pygame.draw.polygon(sup, color, [(x + dx, y) for x, y in puntos])


def _rect_envolvente(sup, color, rect):
    for dx in (0, -ANCHO_CAPA, ANCHO_CAPA):
        pygame.draw.rect(sup, color, rect.move(dx, 0))


# ---------------------------------------------------------------------------
# Siluetas procedurales (todas se repiten en horizontal sin costuras)
def _sil_montanas(cfg, rng):
    sup = pygame.Surface((ANCHO_CAPA, HEIGHT), pygame.SRCALPHA)
    amp, base, color = cfg["amp"], cfg["base"], cfg["color"]
    armonicos = [(2, 1.0), (5, 0.5), (11, 0.22)]
    fases = [rng.uniform(0, 2 * math.pi) for _ in armonicos]
    total = sum(a for _, a in armonicos)

    def altura(x):
        y = sum(a * math.sin(2 * math.pi * k * x / ANCHO_CAPA + f) for (k, a), f in zip(armonicos, fases))
        return base - amp + amp * abs(y) / total * 1.0        # picos puntiagudos

    puntos = [(0, HEIGHT)] + [(x, altura(x)) for x in range(0, ANCHO_CAPA + 1, 6)] + [(ANCHO_CAPA, HEIGHT)]
    pygame.draw.polygon(sup, color, puntos)
    if cfg.get("nieve"):
        corte = base - amp * 0.55
        for x in range(0, ANCHO_CAPA, 2):
            y = altura(x)
            if y < corte:
                pygame.draw.line(sup, (245, 250, 255), (x, y), (x, y + (corte - y) * 0.55), 2)
    return sup


def _sil_estalactitas(cfg, rng):
    sup = pygame.Surface((ANCHO_CAPA, HEIGHT), pygame.SRCALPHA)
    k = cfg.get("alto", 1.0)
    _rect_envolvente(sup, cfg["color"], pygame.Rect(0, 0, ANCHO_CAPA, int(30 * k)))
    x = 0
    while x < ANCHO_CAPA:
        w = rng.randint(34, 100)
        h = int(rng.randint(70, 210) * k)
        punta = x + w // 2 + rng.randint(-8, 8)
        _poligono_envolvente(sup, cfg["color"], [(x, 0), (x + w, 0), (punta, h)])
        x += w - rng.randint(0, 24)
    return sup


def _sil_estalagmitas(cfg, rng):
    sup = pygame.Surface((ANCHO_CAPA, HEIGHT), pygame.SRCALPHA)
    k = cfg.get("alto", 1.0)
    x = 0
    while x < ANCHO_CAPA:
        w = rng.randint(50, 130)
        h = int(rng.randint(150, 330) * k)
        punta = x + w // 2 + rng.randint(-10, 10)
        _poligono_envolvente(sup, cfg["color"], [(x, HEIGHT), (x + w, HEIGHT), (punta, HEIGHT - h)])
        x += w + rng.randint(10, 110)
    return sup


def _sil_pinos(cfg, rng):
    sup = pygame.Surface((ANCHO_CAPA, HEIGHT), pygame.SRCALPHA)
    color, base, k = cfg["color"], cfg["base"], cfg.get("alto", 1.0)
    x = 20
    while x < ANCHO_CAPA - 60:
        h = int(rng.randint(130, 250) * k)
        ancho = int(h * 0.42)
        cx = x + ancho // 2
        pygame.draw.rect(sup, color, (cx - 4, base - 16, 8, 16))
        for i in range(4):                                   # cuatro pisos de ramas
            y0 = base - 14 - h * i // 4 * 0.78
            y1 = y0 - h * 0.42
            a = ancho * (1 - i * 0.2)
            pygame.draw.polygon(sup, color, [(cx - a / 2, y0), (cx + a / 2, y0), (cx, y1)])
        x += ancho + rng.randint(-10, 60)
    pygame.draw.rect(sup, color, (0, base, ANCHO_CAPA, HEIGHT - base))
    return sup


def _sil_cristales(cfg, rng):
    sup = pygame.Surface((ANCHO_CAPA, HEIGHT), pygame.SRCALPHA)
    color = cfg["color"]
    for _ in range(34):
        x, y = rng.randint(0, ANCHO_CAPA), rng.randint(60, 420)
        t = rng.randint(7, 16)
        brillo = pygame.Surface((t * 6, t * 6), pygame.SRCALPHA)
        for i in range(5, 0, -1):
            pygame.draw.circle(brillo, color + (12 + 10 * (5 - i),), (t * 3, t * 3), t * i // 2 + 3)
        for dx in (0, -ANCHO_CAPA, ANCHO_CAPA):
            sup.blit(brillo, (x + dx - t * 3, y - t * 3))
        _poligono_envolvente(sup, color, [(x, y - t), (x + t * 0.6, y), (x, y + t * 1.4), (x - t * 0.6, y)])
    return sup


def _sil_ruinas(cfg, rng):
    sup = pygame.Surface((ANCHO_CAPA, HEIGHT), pygame.SRCALPHA)
    color, base, k = cfg["color"], cfg["base"], cfg.get("alto", 1.0)
    x = 70
    while x < ANCHO_CAPA - 330:
        tipo = rng.choice(["columna", "rota", "arco", "muro", "columna"])
        h = int(rng.randint(110, 230) * k)
        if tipo == "columna":
            pygame.draw.rect(sup, color, (x, base - h, 28, h))
            pygame.draw.rect(sup, color, (x - 7, base - h - 11, 42, 13))
            pygame.draw.rect(sup, color, (x - 7, base - 11, 42, 11))
            x += rng.randint(120, 200)
        elif tipo == "rota":
            pygame.draw.polygon(sup, color, [(x, base), (x, base - h), (x + 10, base - h + 18), (x + 18, base - h - 6),
                                             (x + 28, base - h + 26), (x + 28, base)])
            x += rng.randint(110, 180)
        elif tipo == "arco":
            sep = 112
            for cx in (x, x + sep):
                pygame.draw.rect(sup, color, (cx, base - h, 28, h))
            pygame.draw.rect(sup, color, (x - 8, base - h - 22, sep + 44, 26))
            pygame.draw.ellipse(sup, (0, 0, 0, 0), (x + 24, base - h - 4, sep - 20, 70))
            x += sep + rng.randint(120, 190)
        else:
            w = rng.randint(90, 170)
            pygame.draw.rect(sup, color, (x, base - h * 0.55, w, h * 0.55))
            for i in range(0, w, 30):
                pygame.draw.rect(sup, color, (x + i, base - h * 0.55 - 16, 18, 18))
            x += w + rng.randint(90, 160)
    pygame.draw.rect(sup, color, (0, base, ANCHO_CAPA, HEIGHT - base))
    return sup


def _sil_templo(cfg, rng):
    sup = pygame.Surface((ANCHO_CAPA, HEIGHT), pygame.SRCALPHA)
    color, base, k = cfg["color"], cfg["base"], cfg.get("alto", 1.0)
    x = 40
    while x < ANCHO_CAPA - 200:
        w = rng.randint(46, 78)
        h = int(rng.randint(260, 420) * k)
        pygame.draw.rect(sup, color, (x, base - h, w, h))
        pygame.draw.rect(sup, color, (x - 12, base - h - 14, w + 24, 18))     # capitel
        pygame.draw.rect(sup, color, (x - 12, base - 16, w + 24, 16))         # base
        for i in range(2):                                                    # peldaños
            pygame.draw.rect(sup, color, (x - 20 - i * 12, base - 16 - (i + 1) * 12, w + 40 + i * 24, 14))
        x += w + rng.randint(110, 220)
    pygame.draw.rect(sup, color, (0, base, ANCHO_CAPA, HEIGHT - base))
    return sup


CONSTRUCTORES = {"montanas": _sil_montanas, "estalactitas": _sil_estalactitas, "cristales": _sil_cristales,
                 "estalagmitas": _sil_estalagmitas, "pinos": _sil_pinos, "ruinas": _sil_ruinas,
                 "templo": _sil_templo}


# ---------------------------------------------------------------------------
class Particulas:
    """Partículas de ambiente en pantalla (hojas, polvo, esporas, nieve, brasas)."""

    def __init__(self, tipo, cantidad, color, seed=1):
        rng = random.Random(seed)
        self.tipo, self.color = tipo, color
        self.t = 0.0
        self.p = [dict(x=rng.uniform(0, WIDTH), y=rng.uniform(0, HEIGHT), z=rng.uniform(0.35, 1.0),
                       fase=rng.uniform(0, 6.28), v=rng.uniform(0.7, 1.3)) for _ in range(cantidad)]
        self.rng = rng

    def update(self, dt):
        self.t += dt
        for q in self.p:
            z, v = q["z"], q["v"]
            if self.tipo == "hojas":
                q["y"] += 38 * z * v * dt
                q["x"] += math.sin(self.t * 1.6 + q["fase"]) * 34 * dt
            elif self.tipo == "polvo":
                q["x"] += 18 * z * v * dt
                q["y"] += math.sin(self.t * 0.8 + q["fase"]) * 8 * dt
            elif self.tipo == "esporas":
                q["y"] += math.sin(self.t * 0.7 + q["fase"]) * 14 * dt - 5 * dt
                q["x"] += math.cos(self.t * 0.5 + q["fase"]) * 8 * dt
            elif self.tipo == "nieve":
                q["y"] += 70 * z * v * dt
                q["x"] += (26 + math.sin(self.t + q["fase"]) * 14) * z * dt
            elif self.tipo == "brasas":
                q["y"] -= 55 * z * v * dt
                q["x"] += math.sin(self.t * 1.3 + q["fase"]) * 22 * dt
            if q["y"] > HEIGHT + 8:
                q["y"], q["x"] = -8, self.rng.uniform(0, WIDTH)
            elif q["y"] < -8:
                q["y"], q["x"] = HEIGHT + 8, self.rng.uniform(0, WIDTH)

    def draw(self, surface, cam_x):
        for q in self.p:
            lado = 2 + int(q["z"] * 2.4)
            x = (q["x"] - cam_x * 0.5 * q["z"]) % WIDTH
            color = self.color
            if self.tipo == "esporas":
                f = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(self.t * 2.4 + q["fase"]))
                color = tuple(int(c * f) for c in self.color)
            elif self.tipo == "brasas":
                f = 0.6 + 0.4 * math.sin(self.t * 5 + q["fase"])
                color = (255, int(110 + 90 * f), int(40 * f))
            elif self.tipo == "hojas":
                color = self.color if q["fase"] < 3.3 else (205, 150, 70)
            surface.fill(color, (int(x), int(q["y"]), lado, lado))


class Oscuridad:
    """Capa oscura con círculos de luz (para la cueva). Las luces se pasan en coordenadas de pantalla."""

    def __init__(self, ambiente=205, radio=300, color=(4, 6, 22)):
        self.ambiente, self.radio, self.color = ambiente, radio, color
        self.capa = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self._mascaras = {}

    def _mascara(self, r):
        if r not in self._mascaras:
            m = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
            m.fill(self.color + (self.ambiente,))
            for rr in range(r, 0, -3):
                a = int(self.ambiente * (rr / r) ** 1.7)
                pygame.draw.circle(m, self.color + (a,), (r, r), rr)
            self._mascaras[r] = m
        return self._mascaras[r]

    def draw(self, surface, luces):
        self.capa.fill(self.color + (self.ambiente,))
        for x, y, r in luces:
            self.capa.blit(self._mascara(r), (x - r, y - r), special_flags=pygame.BLEND_RGBA_MIN)
        surface.blit(self.capa, (0, 0))


# ---------------------------------------------------------------------------
class Fondo:
    def __init__(self, tema):
        cfg = TEMAS.get(tema, TEMAS["selva"])
        self.tema = tema if tema in TEMAS else "selva"
        self.tinte = cfg["tinte"]
        self.cielo = None
        if cfg["cielo"]:
            self.cielo = _gradiente(*cfg["cielo"])
            if cfg["astro"]:
                _dibujar_astro(self.cielo, cfg["astro"])
        capas = []
        for s in cfg["siluetas"]:
            rng = random.Random(s["seed"])
            capas.append((CONSTRUCTORES[s["tipo"]](s, rng), s["factor"]))
        for archivo, factor, tinte in cfg["capas_j"]:
            img = _cargar_j(archivo)
            capas.append((_teñir(img, tinte) if tinte else img, factor))
        self.capas = sorted(capas, key=lambda c: c[1])        # de lejos a cerca
        self.particulas = Particulas(*cfg["particulas"]) if cfg["particulas"] else None
        self.oscuridad = Oscuridad(**cfg["oscuridad"]) if cfg["oscuridad"] else None

    def update(self, dt):
        if self.particulas:
            self.particulas.update(dt)

    def draw(self, surface, cam_x):
        if self.cielo:
            surface.blit(self.cielo, (0, 0))
        else:
            surface.fill((135, 169, 140))
        for img, factor in self.capas:
            w = img.get_width()
            inicio = -(int(cam_x * factor) % w)
            while inicio < WIDTH:
                surface.blit(img, (inicio, 0))
                inicio += w

    def draw_frente(self, surface, cam_x, luces=None):
        """Partículas y (si el tema la tiene) oscuridad. Se dibuja encima del mundo y debajo del HUD."""
        if self.particulas:
            self.particulas.draw(surface, cam_x)
        if self.oscuridad:
            self.oscuridad.draw(surface, luces or [])
