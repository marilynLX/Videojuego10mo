"""Persecución: un muro de lava o de niebla avanza desde la izquierda y hay que huir de él.

  lava .... mortal: si te alcanza pierdes una vida al instante.
  niebla .. tóxica: dentro de ella pierdes 1 de vida por segundo y vas más lento; sal corriendo.

Propiedades del MAPA en Tiled:
  persecucion ..... lava | niebla      (si falta, el nivel no tiene persecución)
  pers_vel ........ velocidad del muro en tiles por segundo (la dificultad la multiplica)
  pers_retraso .... segundos de ventaja antes de que el muro empiece a moverse
  pers_inicio ..... columna (en tiles) donde empieza el frente del muro (por defecto -3)

Reglas:
  - El jugador corre a 5.5 tiles/s, así que pers_vel = 2 a 3 deja poco margen en cuanto
    hay obstáculos (compuertas, palancas, plataformas móviles, enemigos, la llave).
  - "Estás dentro" cuando el CENTRO del jugador queda a la izquierda del frente del muro.
  - Si mueres, reapareces en el último checkpoint y el muro se echa atrás unos tiles
    (si no hay checkpoint, el nivel vuelve a empezar con todo su retraso).
"""
import math
import random
import pygame
from settings import WIDTH, HEIGHT, TILE
from config import config

INTERVALO_NIEBLA = 1.0          # segundos entre cada punto de daño dentro de la niebla
LENTITUD_NIEBLA = 0.8           # multiplicador de velocidad del jugador dentro de la niebla
MARGEN_TILES = {"lava": 11, "niebla": 9}    # ventaja al reaparecer en un checkpoint
RESPIRO = 1.5                   # segundos quieto tras reaparecer en un checkpoint
DISTANCIA_AVISO = 9             # tiles: desde aquí se ilumina el borde izquierdo de la pantalla
HALO = 300                      # px de bruma que la niebla adelanta a su frente
ALFA_NIEBLA = 215

COLORES_NIEBLA = {              # según el escenario del nivel
    "selva": (196, 214, 202),
    "cumbre": (228, 236, 248),
    "cueva": (150, 160, 178),
}
COLOR_NIEBLA_DEFECTO = (205, 210, 220)

LAVA_BASE = (186, 44, 8)
LAVA_COSTRA = (112, 24, 8)
LAVA_NARANJA = (238, 108, 22)
LAVA_AMARILLO = (255, 196, 62)

_cache = {}                     # superficies de degradado ya construidas


def _gradiente(color, ancho, alto, alfa_max, curva=1.6):
    """Franja con degradado horizontal: opaca a la izquierda y transparente a la derecha."""
    clave = ("g", color, ancho, alto, alfa_max, curva)
    s = _cache.get(clave)
    if s is None:
        s = pygame.Surface((ancho, alto), pygame.SRCALPHA)
        for x in range(ancho):
            a = int(alfa_max * (1 - x / ancho) ** curva)
            pygame.draw.line(s, tuple(color) + (a,), (x, 0), (x, alto))
        _cache[clave] = s
    return s


def _mota(color, radio, alfa):
    """Círculo suave (opaco en el centro y transparente en el borde), para las volutas de niebla."""
    clave = ("m", color, radio, alfa)
    s = _cache.get(clave)
    if s is None:
        s = pygame.Surface((radio * 2, radio * 2), pygame.SRCALPHA)
        for r in range(radio, 0, -2):
            a = int(alfa * (1 - r / radio) ** 1.2)
            pygame.draw.circle(s, tuple(color) + (a,), (radio, radio), r)
        _cache[clave] = s
    return s


class Persecucion:
    def __init__(self, tipo, tema="", vel=2.0, retraso=4.0, inicio=-3):
        self.tipo = tipo if tipo in MARGEN_TILES else "lava"
        self.mortal = self.tipo == "lava"
        self.nombre = "LAVA" if self.mortal else "NIEBLA"
        self.aviso_inicio = ("¡Corre! La lava te pisa los talones" if self.mortal
                             else "¡Corre! La niebla tóxica avanza")
        mult = config.mult["vel"]                       # fácil 0.8 / normal 1 / difícil 1.2
        self.vel = vel * TILE * mult                    # px/s
        self.retraso = retraso / mult
        self.inicio_x = inicio * TILE
        self.color = COLORES_NIEBLA.get(tema, COLOR_NIEBLA_DEFECTO)
        self.eventos = []                               # sonidos pendientes, los lee main.py
        self.t = 0.0
        self._t_rumor = 0.0
        self._t_alarma = 0.0
        self._t_dano = 0.0
        self._capa = None
        self.brasas = []                                # [x, y, vx, vy, vida, vida_max]

        rng = random.Random(5)
        self._rng = rng
        manchas = []
        for _ in range(26):                             # lava: manchas que burbujean tras el frente
            r = rng.choice((16, 22, 30, 40))
            clara = rng.choice((0, 0, 1, 1, 2))
            if clara == 2:
                r = rng.choice((8, 12))
            manchas.append((rng.uniform(r + 14, 560), rng.uniform(20, HEIGHT - 20), r,
                            rng.uniform(0, 6.28), clara))
        self.manchas = sorted(manchas, key=lambda m: m[4])
        self.volutas = [(rng.uniform(-40, 60), (i + 0.5) * HEIGHT / 12 + rng.uniform(-25, 25),
                         rng.uniform(0, 6.28)) for i in range(12)]
        self.reiniciar()

    @classmethod
    def desde_nivel(cls, level):
        """Crea la persecución que pide el mapa, o None si el nivel no tiene."""
        if not level.persecucion:
            return None
        return cls(level.persecucion, level.tema, level.pers_vel, level.pers_retraso,
                   level.pers_inicio)

    # ------------------------------------------------------------------
    def reiniciar(self):
        self.x = self.inicio_x          # el frente del muro (coordenada x del mundo, en px)
        self.espera = self.retraso
        self._t_dano = 0.0

    def reaparecer(self, punto_x, en_checkpoint):
        """El jugador acaba de reaparecer en `punto_x`. El muro se echa atrás para darle una oportunidad."""
        self._t_dano = 0.0
        self.brasas.clear()
        if not en_checkpoint:
            self.reiniciar()
            return
        margen = MARGEN_TILES[self.tipo] * TILE * (1.3 if config.dificultad == "facil" else 1.0)
        self.x = min(self.x, punto_x - margen)
        self.espera = max(self.espera, RESPIRO)

    def distancia_tiles(self, jugador):
        """Tiles entre el frente del muro y el jugador (negativo = el jugador ya está dentro)."""
        return (jugador.rect.centerx - self.x) / TILE

    # ------------------------------------------------------------------
    def update(self, dt, jugador):
        self.t += dt
        if self.espera > 0:
            self.espera = max(0.0, self.espera - dt)
        else:
            self.x += self.vel * dt
        if self.mortal:
            self._mover_brasas(dt)

        # Sonidos: retumbo cuando está cerca y alarma cuando está muy cerca
        self._t_rumor -= dt
        self._t_alarma -= dt
        dist = self.distancia_tiles(jugador)
        if not jugador.dead and self.espera <= 0:
            if dist < 14 and self._t_rumor <= 0:
                self.eventos.append("rumor_lava" if self.mortal else "rumor_niebla")
                self._t_rumor = 2.6
            if dist < 3 and self._t_alarma <= 0:
                self.eventos.append("alarma")
                self._t_alarma = 0.7

        # Contacto con el jugador
        if jugador.dead:
            self._t_dano = 0.0
            return
        dentro = jugador.rect.centerx < self.x
        if dentro and self.mortal:
            jugador.hp = 0                      # la lava mata aunque estés invulnerable
            jugador.morir()
            return
        jugador.vel_mult = LENTITUD_NIEBLA if dentro else 1.0
        if dentro:
            self._t_dano += dt
            if self._t_dano >= INTERVALO_NIEBLA:
                self._t_dano = 0.0
                jugador.dano_ambiental(1)
        else:
            self._t_dano = max(0.0, self._t_dano - dt)

    def _mover_brasas(self, dt):
        rng = self._rng
        if rng.random() < dt * 18 and len(self.brasas) < 60:
            v = rng.uniform(0.7, 1.5)
            self.brasas.append([self.x + rng.uniform(-4, 6), rng.uniform(0, HEIGHT),
                                rng.uniform(30, 110), rng.uniform(-110, -25), v, v])
        for b in self.brasas:
            b[0] += b[2] * dt
            b[1] += b[3] * dt
            b[4] -= dt
        self.brasas = [b for b in self.brasas if b[4] > 0]

    # ------------------------------------------------------------------
    # Dibujo
    def draw(self, surface, cam):
        sx = self.x - cam[0]
        if self.mortal:
            self._dibujar_lava(surface, sx, cam)
        else:
            self._dibujar_niebla(surface, sx)

    def _dibujar_lava(self, surface, sx, cam):
        if sx < -30:
            return
        t = self.t
        borde = []
        for y in range(-6, HEIGHT + 13, 6):             # frente ondulado
            ox = math.sin(y * 0.045 + t * 2.6) * 7 + math.sin(y * 0.11 - t * 1.7) * 4
            borde.append((sx + ox, y))
        pygame.draw.polygon(surface, LAVA_BASE, [(-20, -10)] + borde + [(-20, HEIGHT + 12)])

        colores = (LAVA_COSTRA, LAVA_NARANJA, LAVA_AMARILLO)
        for off, y, r, fase, clara in self.manchas:     # burbujas y costras tras el frente
            x = sx - off - 8 + math.sin(t * 0.8 + fase) * 12
            if x + r < 0 or x - r > WIDTH:
                continue
            yy = y + math.sin(t * 1.3 + fase * 2) * 10
            rr = max(2, int(r * (0.85 + 0.15 * math.sin(t * 2 + fase))))
            pygame.draw.circle(surface, colores[clara], (int(x), int(yy)), rr)

        pygame.draw.lines(surface, (255, 150, 30), False, borde, 9)
        pygame.draw.lines(surface, (255, 236, 150), False, borde, 4)
        surface.blit(_gradiente((255, 120, 30), 120, HEIGHT, 150, 1.8), (int(sx) + 2, 0))

        for b in self.brasas:                            # chispas que salen disparadas
            r = max(1, int(3 * b[4] / b[5]))
            pygame.draw.circle(surface, (255, 200, 90), (int(b[0] - cam[0]), int(b[1])), r)

    def _dibujar_niebla(self, surface, sx):
        if sx < -(HALO + 150):
            return
        if self._capa is None:
            self._capa = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        capa = self._capa
        capa.fill((0, 0, 0, 0))
        x0 = int(sx)
        if x0 > 0:
            capa.fill(tuple(self.color) + (ALFA_NIEBLA,), (0, 0, min(x0, WIDTH), HEIGHT))
        capa.blit(_gradiente(self.color, HALO, HEIGHT, ALFA_NIEBLA, 1.6), (x0, 0))
        mota = _mota(self.color, 110, 150)
        for fx, fy, fase in self.volutas:                # volutas que se mueven en el borde
            bx = sx + fx + math.sin(self.t * 0.35 + fase) * 150
            by = fy + math.sin(self.t * 0.5 + fase * 1.3) * 45
            capa.blit(mota, (int(bx) - 110, int(by) - 110))
        surface.blit(capa, (0, 0))

    def draw_aviso(self, surface, jugador):
        """Resplandor en el borde izquierdo de la pantalla cuando el muro está cerca."""
        if jugador.dead or self.espera > 0:
            return
        dist = self.distancia_tiles(jugador)
        if dist > DISTANCIA_AVISO:
            return
        k = min(1.0, (DISTANCIA_AVISO - dist) / DISTANCIA_AVISO)
        pulso = 0.75 + 0.25 * math.sin(self.t * 9)
        color = (255, 70, 25) if self.mortal else (225, 232, 245)
        franja = _gradiente(color, 170, HEIGHT, 200, 1.5)
        franja.set_alpha(int(255 * k * pulso))
        surface.blit(franja, (0, 0))

    def luces(self, cam):
        """La lava ilumina la cueva (coordenadas de pantalla)."""
        if not self.mortal:
            return []
        sx = self.x - cam[0]
        return [(sx, y, 240) for y in (60, 200, 340, 480)]

    def draw_debug(self, surface, cam):
        x = int(self.x - cam[0])
        pygame.draw.line(surface, (255, 0, 255), (x, 0), (x, HEIGHT), 2)
