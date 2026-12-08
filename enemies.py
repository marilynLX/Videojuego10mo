"""Enemigos del juego.

Tipos (hojas de Tiny Enemies Vol.1):
  hongo ........ patrulla A <-> B, da saltitos
  arana ........ patrulla A <-> B, rápida, da saltitos
  fantasma ..... patrulla por WAYPOINTS (vuela, atraviesa paredes)
  oso .......... patrulla con MÁQUINA DE ESTADOS: patrulla -> persigue -> ataca
  nigromante ... MÁQUINA DE ESTADOS a distancia: patrulla -> alerta -> dispara (jefe)

Cada objeto de la capa `enemigos` en Tiled puede traer estas propiedades:
  tipo        hongo | arana | fantasma | oso | nigromante
  patrulla    AB | waypoints | estados   (si no se pone, usa la del tipo)
  distancia   largo de la patrulla A->B en tiles (por defecto 5)
  ruta        nombre de la ruta de waypoints (capa `waypoints`)
  color       variante de color de la hoja (0, 1, 2...)
  hp          vida (si no se pone, usa la del tipo)
  jefe        true para mostrar barra de vida de jefe

La dificultad elegida en el menú de configuración multiplica vida, daño y velocidad.
"""
import math
import random
import pygame
from settings import IMG, SCALE, TILE, GRAVITY, MAX_FALL
from config import config
from animation import Animation, cortar_tira, escalar
from physics import mover_colisionar

HOJAS = IMG / "enemies"

# Las hojas tienen una cabecera de 16 px y luego 4 filas por cada color:
#   fila 0 = de frente, fila 1 y 3 = de lado (mirando a un lado u otro), fila 2 = de espalda.
# anims: nombre -> (columna inicial, cantidad de frames)
CONFIG = {
    "hongo": dict(
        hoja="Mushrooms_16x16.png", fila=0, mira_derecha=True,
        anims=dict(idle=(0, 4), walk=(4, 4), attack=(8, 4), hurt=(12, 2), die=(16, 4)),
        hp=2, dano=1, vel=55, puntos=100, patrulla="AB", salta=3.0, nombre="Hongo",
        rango=1.8, alcance=10, cd_ataque=2.0,
    ),
    "arana": dict(
        hoja="Spider_16x16.png", fila=1, mira_derecha=True,
        anims=dict(idle=(0, 4), walk=(4, 4), attack=(8, 4), hurt=(12, 1), die=(12, 4)),
        hp=2, dano=1, vel=95, puntos=150, patrulla="AB", salta=2.2, nombre="Araña",
        rango=2.0, alcance=10, cd_ataque=1.6,
    ),
    "fantasma": dict(
        hoja="Ghost_16x16.png", fila=3, mira_derecha=True, volador=True,
        anims=dict(idle=(0, 4), walk=(4, 4), attack=(8, 4), hurt=(12, 1), die=(12, 4)),
        hp=3, dano=1, vel=85, puntos=200, patrulla="waypoints", nombre="Fantasma",
        rango=2.6, alcance=12, cd_ataque=2.2,
    ),
    "oso": dict(
        hoja="Bear_16x16.png", fila=1, mira_derecha=True,
        anims=dict(idle=(0, 4), walk=(4, 4), attack=(8, 4), hurt=(12, 1), die=(12, 4)),
        hp=4, dano=1, dano_ataque=2, vel=50, vel_persigue=130, puntos=300, patrulla="estados",
        vision=6, alcance=13, cd_ataque=1.1, nombre="Oso",
    ),
    "nigromante": dict(
        hoja="Necromancer_16x16.png", fila=1, mira_derecha=True,
        anims=dict(idle=(0, 4), walk=(0, 4), attack=(4, 4), hurt=(12, 1), die=(12, 4)),
        proyectil=(8, 4),
        hp=8, dano=1, dano_ataque=1, vel=45, vel_persigue=90, puntos=1000, patrulla="estados",
        ranged=True, vision=9, cd_ataque=1.5, nombre="Nigromante",
    ),
}
FPS = dict(idle=6, walk=9, attack=10, hurt=10, die=8, jump=8)

_cache = {}   # (tipo, color) -> (frames por animación en px de arte, geometría)


def _num_colores(hoja):
    return max(1, (hoja.get_height() - 16) // 64)


def _cargar_tipo(tipo, color):
    """Devuelve (frames, geometria, frames_proyectil) para un tipo y color. Usa caché."""
    clave = (tipo, color)
    if clave in _cache:
        return _cache[clave]
    cfg = CONFIG[tipo]
    hoja = pygame.image.load(str(HOJAS / cfg["hoja"])).convert_alpha()
    color %= _num_colores(hoja)
    y = 16 + (color * 4 + cfg["fila"]) * 16
    espejar = not cfg["mira_derecha"]          # normalizamos para que el arte mire a la derecha
    frames = {}
    for nombre, (col, n) in cfg["anims"].items():
        frames[nombre] = cortar_tira(hoja, col * 16, y, n, espejar=espejar)
    frames["jump"] = [frames["walk"][min(1, len(frames["walk"]) - 1)]]
    # Geometría a partir del primer frame de idle (hitbox y punto de apoyo)
    caja = frames["idle"][0].get_bounding_rect()
    geo = dict(ancho=max(8, caja.width - 2), alto=max(6, caja.height),
               pie_y=caja.bottom, centro_x=caja.centerx)
    proy = None
    if "proyectil" in cfg:
        col, n = cfg["proyectil"]
        proy = cortar_tira(hoja, col * 16, y, n, espejar=False)
    _cache[clave] = (frames, geo, proy)
    return _cache[clave]


# ---------------------------------------------------------------------------
class Proyectil:
    """Bola de energía del nigromante."""

    def __init__(self, centro, direccion, frames, dano=1, vel=270, alcance=TILE * 12):
        self.dir = direccion
        self.frames = escalar(frames)
        self.rect = pygame.Rect(0, 0, 8 * SCALE, 8 * SCALE)
        self.rect.center = centro
        self.x = float(self.rect.x)
        self.vel, self.alcance, self.dano = vel, alcance, dano
        self.recorrido = 0.0
        self.t = 0.0
        self.vivo = True

    def update(self, dt, solidos):
        paso = self.dir * self.vel * dt
        self.x += paso
        self.rect.x = round(self.x)
        self.recorrido += abs(paso)
        self.t += dt
        if self.recorrido > self.alcance or any(self.rect.colliderect(s) for s in solidos):
            self.vivo = False

    def draw(self, surface, cam):
        img = self.frames[int(self.t * 14) % len(self.frames)]
        r = img.get_rect(center=self.rect.center)
        surface.blit(img, (r.x - cam[0], r.y - cam[1]))


# ---------------------------------------------------------------------------
class Enemigo:
    def __init__(self, tipo, pos, props, nivel):
        """pos = (x, y) de los pies (punto de Tiled). nivel = Level (sólidos y waypoints)."""
        self.tipo = tipo
        self.cfg = CONFIG[tipo]
        self.nivel = nivel
        color = int(props.get("color", 0))
        frames, geo, frames_proy = _cargar_tipo(tipo, color)
        self.frames_proy = frames_proy
        self.pie_y, self.centro_x = geo["pie_y"], geo["centro_x"]
        self.anims = {n: Animation(escalar(f), fps=FPS[n], loop=n in ("idle", "walk", "jump"))
                      for n, f in frames.items()}

        self.rect = pygame.Rect(0, 0, geo["ancho"] * SCALE, geo["alto"] * SCALE)
        self.rect.midbottom = pos
        self.pos = pygame.Vector2(self.rect.topleft)
        self.vel = pygame.Vector2()
        self.en_suelo = False
        self.volador = self.cfg.get("volador", False)

        # Estadísticas
        m = config.mult                       # multiplicadores de la dificultad elegida
        self.max_hp = self.hp = max(1, int(int(props.get("hp", self.cfg["hp"])) * m["hp"] + 0.5))
        self.dano = max(1, int(self.cfg["dano"] * m["dano"] + 0.5))
        self.dano_ataque = max(1, int(self.cfg.get("dano_ataque", self.cfg["dano"]) * m["dano"] + 0.5))
        self.puntos = self.cfg["puntos"]
        self.velocidad = self.cfg["vel"] * m["vel"]
        self.vel_persigue = self.cfg.get("vel_persigue", self.cfg["vel"]) * m["vel"]
        self.es_jefe = str(props.get("jefe", "false")).lower() == "true"
        self.nombre = self.cfg["nombre"]

        # Patrullaje
        self.modo = str(props.get("patrulla", self.cfg["patrulla"]))
        distancia = float(props.get("distancia", 5)) * TILE
        self.xa = pos[0]
        self.xb = pos[0] + distancia
        self.dir = 1
        self.facing_right = True
        self.waypoints = []
        self.wp_i = 0
        if self.modo == "waypoints":
            ruta = nivel.waypoints.get(str(props.get("ruta", "")), [])
            self.waypoints = list(ruta)
            if self.waypoints:
                self.rect.center = self.waypoints[0]
                self.pos = pygame.Vector2(self.rect.topleft)
                self.wp_i = 1 % len(self.waypoints)

        # Estado
        self.ia = "patrulla"
        self.cd = 0.0
        self.hurt_t = 0.0
        self.inv = 0.0
        self.muriendo = False
        self.t_muerte = 0.0
        self.golpe_dado = False
        self.disparo_hecho = False
        self.ultimo_golpe = -1          # id del ataque del jugador que ya me golpeó
        self.t_salto = random.uniform(1.0, 3.0)
        self.estado = "idle"
        self.eventos = []
        self.t_aviso = 0.0

    # ------------------------------------------------------------------
    @property
    def vivo(self):
        return not self.muriendo

    @property
    def terminado(self):
        return self.muriendo and self.anims["die"].finished and self.t_muerte > 0.6

    @property
    def ataque_rect(self):
        """Zona de daño del ataque cuerpo a cuerpo (solo en los frames activos)."""
        if (self.ia != "ataque" or self.cfg.get("ranged") or self.golpe_dado
                or self.anims["attack"].index < 2 or self.muriendo):
            return None
        alcance = self.cfg.get("alcance", 12) * SCALE
        left = self.rect.right if self.facing_right else self.rect.left - alcance
        return pygame.Rect(left, self.rect.top, alcance, self.rect.height)

    # ------------------------------------------------------------------
    def recibir_dano(self, cantidad, origen_x):
        """Devuelve True si el golpe cuenta."""
        if self.muriendo or self.inv > 0:
            return False
        self.hp -= cantidad
        self.inv = 0.35
        self.hurt_t = 0.3
        empuje = 1 if self.rect.centerx >= origen_x else -1
        self.vel.x = 220 * empuje
        if not self.volador:
            self.vel.y = -200
        if self.ia == "ataque":
            self.ia = "persigue"
        if self.hp <= 0:
            self.hp = 0
            self.muriendo = True
            self.t_muerte = 0.0
        return True

    # ------------------------------------------------------------------
    def update(self, dt, jugador, proyectiles):
        self.eventos = []
        
           # Sonido al acercarte (hongo, fantasma, oso)
        self.t_aviso = max(0.0, self.t_aviso - dt)
        if self.vivo and self.t_aviso <= 0 and self.tipo in ("hongo", "fantasma", "oso"):
            dx = jugador.rect.centerx - self.rect.centerx
            dy = jugador.rect.centery - self.rect.centery
            if (dx * dx + dy * dy) ** 0.5 < 5 * TILE:      # distancia en tiles
                self.eventos.append("cerca_" + self.tipo)
                self.t_aviso = 6.0   
        
        self.cd = max(0.0, self.cd - dt)
        self.hurt_t = max(0.0, self.hurt_t - dt)
        self.inv = max(0.0, self.inv - dt)

        if self.muriendo:
            self.t_muerte += dt
            self.vel.x *= 1 - min(1.0, 6 * dt)
        elif self.hurt_t > 0:
            self.vel.x *= 1 - min(1.0, 6 * dt)
        else:
            self._ia(dt, jugador, proyectiles)

        # Física
        if self.volador:
            self.pos += self.vel * dt
            self.rect.topleft = (round(self.pos.x), round(self.pos.y))
            choco = False
            self.en_suelo = False
        else:
            self.vel.y = min(self.vel.y + GRAVITY * dt, MAX_FALL)
            self.en_suelo, choco = mover_colisionar(self.rect, self.pos, self.vel, dt, self.nivel.solidos)
            if choco and not self.muriendo and self.hurt_t <= 0:
                self.dir *= -1
                self.vel.x = 0

        self._elegir_estado()
        self._animar(dt)

    # --- inteligencia artificial ---------------------------------------
    def _ia(self, dt, jugador, proyectiles):
        if self.modo == "estados":
            self._ia_estados(dt, jugador, proyectiles)
        elif self.ia == "ataque":
            self._ia_ataque_simple()
        else:
            if self.modo == "waypoints":
                self._ia_waypoints()
            else:
                self._patrullar_ab()
            self._intentar_ataque(jugador)
        self._saltitos(dt)

    def _intentar_ataque(self, jugador):
        """Hongo, araña y fantasma: si el jugador está muy cerca, se detienen y atacan."""
        rango = self.cfg.get("rango")
        if not rango or self.cd > 0 or jugador.dead:
            return
        dx = jugador.rect.centerx - self.rect.centerx
        dy = jugador.rect.centery - self.rect.centery
        if abs(dx) < rango * TILE and abs(dy) < TILE * 1.2:
            self._cambiar_ia("ataque", jugador)

    def _ia_ataque_simple(self):
        self.vel.x = 0
        if self.volador:
            self.vel.y = 0
        if self.anims["attack"].finished:
            self.cd = self.cfg["cd_ataque"]
            self.ia = "patrulla"

    def _hay_suelo_adelante(self, direccion):
        x = self.rect.right + 6 if direccion > 0 else self.rect.left - 6
        punto = (x, self.rect.bottom + 6)
        return any(s.collidepoint(punto) for s in self.nivel.solidos)

    def _patrullar_ab(self, velocidad=None):
        """Patrulla A <-> B: da la vuelta en los extremos, en paredes y en bordes de foso."""
        velocidad = velocidad or self.velocidad
        x = self.rect.centerx
        if self.dir > 0 and x >= self.xb:
            self.dir = -1
        elif self.dir < 0 and x <= self.xa:
            self.dir = 1
        if not self.volador and self.en_suelo and not self._hay_suelo_adelante(self.dir):
            self.dir *= -1
        self.vel.x = self.dir * velocidad
        if self.volador:
            self.vel.y = 0
        self.facing_right = self.dir > 0

    def _ia_waypoints(self):
        """Patrulla por waypoints: recorre los puntos de la ruta en orden y vuelve al primero."""
        if not self.waypoints:
            self._patrullar_ab()
            return
        objetivo = pygame.Vector2(self.waypoints[self.wp_i])
        vec = objetivo - pygame.Vector2(self.rect.center)
        if vec.length() < 8:
            self.wp_i = (self.wp_i + 1) % len(self.waypoints)
            objetivo = pygame.Vector2(self.waypoints[self.wp_i])
            vec = objetivo - pygame.Vector2(self.rect.center)
        self.vel = vec.normalize() * self.velocidad if vec.length() > 0 else pygame.Vector2()
        if abs(self.vel.x) > 5:
            self.facing_right = self.vel.x > 0

    def _mirar(self, jugador):
        self.facing_right = jugador.rect.centerx >= self.rect.centerx

    def _cambiar_ia(self, nueva, jugador=None):
        self.ia = nueva
        if nueva == "ataque":
            self.anims["attack"].reset()
            self.golpe_dado = False
            self.disparo_hecho = False
            self.vel.x = 0
            if not self.cfg.get("ranged"):
                self.eventos.append("ataque_enemigo")       # sonido del zarpazo / embestida
            if jugador is not None:
                self._mirar(jugador)

    def _ia_estados(self, dt, jugador, proyectiles):
        """Máquina de estados.

        Cuerpo a cuerpo (oso):  patrulla -> persigue -> ataque -> persigue ... -> patrulla
        A distancia (nigromante): patrulla -> alerta -> ataque (dispara) -> alerta ... -> patrulla
        """
        cfg = self.cfg
        ranged = cfg.get("ranged", False)
        vision = cfg.get("vision", 6) * TILE
        dx = jugador.rect.centerx - self.rect.centerx
        dist = abs(dx)
        ve = (dist < vision and abs(jugador.rect.centery - self.rect.centery) < TILE * 2.5
              and not jugador.dead)
        direccion = 1 if dx >= 0 else -1

        if self.ia == "patrulla":
            self._patrullar_ab()
            if ve:
                self._cambiar_ia("alerta" if ranged else "persigue")

        elif self.ia == "persigue":                       # solo cuerpo a cuerpo
            self._mirar(jugador)
            alcance = cfg.get("alcance", 12) * SCALE
            if not ve and dist > vision * 1.4:
                self._cambiar_ia("patrulla")
            elif dist < alcance and self.cd <= 0:
                self._cambiar_ia("ataque", jugador)
            elif dist < alcance:
                self.vel.x = 0                            # espera a que termine el enfriamiento
            elif self._hay_suelo_adelante(direccion):
                self.vel.x = direccion * self.vel_persigue
            else:
                self.vel.x = 0

        elif self.ia == "alerta":                         # solo a distancia
            self._mirar(jugador)
            self.vel.x = 0
            if not ve:
                self._cambiar_ia("patrulla")
            elif dist < TILE * 3 and self._hay_suelo_adelante(-direccion):
                self.vel.x = -direccion * self.vel_persigue      # se aleja del jugador
            if ve and self.cd <= 0:
                self._cambiar_ia("ataque", jugador)

        elif self.ia == "ataque":
            self.vel.x = 0
            if ranged and not self.disparo_hecho and self.anims["attack"].index >= 2:
                self.disparo_hecho = True
                d = 1 if self.facing_right else -1
                centro = (self.rect.centerx + d * 22, self.rect.centery - 6)
                proyectiles.append(Proyectil(centro, d, self.frames_proy, cfg["dano_ataque"]))
                self.eventos.append("disparo")
            if self.anims["attack"].finished:
                self.cd = cfg["cd_ataque"]
                self._cambiar_ia("alerta" if ranged else "persigue")

    def _saltitos(self, dt):
        periodo = self.cfg.get("salta")
        if not periodo or self.volador or self.ia == "ataque":
            return
        self.t_salto -= dt
        if self.t_salto <= 0 and self.en_suelo:
            self.vel.y = -430
            self.t_salto = random.uniform(periodo * 0.7, periodo * 1.5)

    # --- animación -----------------------------------------------------
    def _elegir_estado(self):
        if self.muriendo:
            nuevo = "die"
        elif self.hurt_t > 0:
            nuevo = "hurt"
        elif self.ia == "ataque":
            nuevo = "attack"
        elif not self.volador and not self.en_suelo:
            nuevo = "jump"
        elif self.vel.length() > 5:
            nuevo = "walk"
        else:
            nuevo = "idle"
        if nuevo != self.estado:
            self.estado = nuevo
            if nuevo not in ("attack",):          # el ataque se reinicia en _cambiar_ia
                self.anims[nuevo].reset()

    def _animar(self, dt):
        self.anims[self.estado].update(dt)

    # ------------------------------------------------------------------
    def draw(self, surface, cam):
        img = self.anims[self.estado].image(self.facing_right)
        if self.hurt_t > 0:
            img = img.copy()
            img.fill((110, 110, 110), special_flags=pygame.BLEND_RGB_ADD)    # destello blanco
        centro = self.centro_x if self.facing_right else 16 - self.centro_x
        x = self.rect.centerx - centro * SCALE - cam[0]
        y = self.rect.bottom - self.pie_y * SCALE - cam[1]
        surface.blit(img, (x, y))
        if not self.muriendo and not self.es_jefe and self.hp < self.max_hp:
            ancho = self.rect.width
            barra = pygame.Rect(self.rect.centerx - ancho // 2 - cam[0], self.rect.top - 10 - cam[1], ancho, 5)
            pygame.draw.rect(surface, (40, 0, 0), barra)
            pygame.draw.rect(surface, (230, 60, 60),
                             (barra.x, barra.y, round(ancho * self.hp / self.max_hp), 5))

    def draw_debug(self, surface, cam):
        pygame.draw.rect(surface, (255, 0, 255), self.rect.move(-cam[0], -cam[1]), 1)
        if self.ataque_rect:
            pygame.draw.rect(surface, (255, 120, 0), self.ataque_rect.move(-cam[0], -cam[1]), 2)
        if self.modo == "waypoints":
            for p in self.waypoints:
                pygame.draw.circle(surface, (255, 0, 255), (p[0] - cam[0], p[1] - cam[1]), 5)
        else:
            for x in (self.xa, self.xb):
                pygame.draw.line(surface, (255, 0, 255), (x - cam[0], self.rect.bottom - cam[1]),
                                 (x - cam[0], self.rect.bottom - 20 - cam[1]), 2)
