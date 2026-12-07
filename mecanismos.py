"""Mecanismos interactivos del nivel (capa `mecanismos` de Tiled).

Cada objeto de la capa tiene la propiedad `tipo`:

  palanca ...... punto (pies). Se activa con la tecla de interactuar. Props: objetivo (clave de la compuerta)
  boton ........ punto (pies). Se abre al pisarlo. Props: objetivo, tiempo (segundos que sigue abierta)
  compuerta .... rectángulo. Barrera sólida que se abre. Props: clave (nombre), abierta (bool)
  plataforma ... rectángulo. Plataforma móvil. Props: eje (h | v), distancia (tiles), velocidad (px/s)
  resorte ...... punto (pies). Lanza al jugador muy alto.
  checkpoint ... punto (pies). Al tocarlo, reapareces ahí si mueres.
  cartel ....... punto (pies). Muestra `texto` cuando te acercas (usa | para saltos de línea y
                 {saltar} {atacar} {interactuar} {izquierda} {derecha} {pausa} para mostrar tus teclas).
"""
import pygame
from settings import SCALE, TILE, TILESHEET, CONTROLES
from config import nombre_tecla

# Índices del tileset de Kenney
T_PALANCA_OFF, T_PALANCA_ON = 64, 66
T_BOTON, T_BOTON_PRESIONADO = 148, 149
T_RESORTE, T_RESORTE_ARRIBA = 107, 108
T_BANDERA, T_BANDERA_ACTIVA = 111, 112
T_COMPUERTA, T_CARTEL = 29, 86
T_PLATAFORMA = {"normal": 146, "metal": 147}

VELOCIDAD_RESORTE = 1300
VELOCIDAD_COMPUERTA = 2.2            # fracción que se abre por segundo


def _cargar_tiles(indices):
    hoja = pygame.image.load(str(TILESHEET)).convert_alpha()
    res = {}
    for i in indices:
        t = hoja.subsurface(pygame.Rect((i % 20) * 18, (i // 20) * 18, 18, 18)).copy()
        res[i] = pygame.transform.scale(t, (TILE, TILE))
    return res


def formatear_texto(texto):
    """Reemplaza {saltar}, {atacar}... por la tecla actual del jugador."""
    for accion, teclas in CONTROLES.items():
        texto = texto.replace("{" + accion + "}", nombre_tecla(teclas[0]))
    return texto


def _celda(pos_pies):
    """Celda de un tile que apoya sus pies en `pos_pies`."""
    return pygame.Rect(pos_pies[0] - TILE // 2, pos_pies[1] - TILE, TILE, TILE)


# ---------------------------------------------------------------------------
class Compuerta:
    def __init__(self, rect, props, tiles):
        self.id = str(props.get("clave", ""))
        self.rect = pygame.Rect(rect)
        self.img = tiles[T_COMPUERTA]
        abierta = str(props.get("abierta", "false")).lower() == "true"
        self.prog = 1.0 if abierta else 0.0       # 0 = cerrada, 1 = abierta
        self.objetivo = self.prog
        self.timer = 0.0
        self.evento = None

    @property
    def rect_solido(self):
        """Rect que bloquea el paso ahora mismo (None si ya está abierta)."""
        if self.prog >= 0.97:
            return None
        return pygame.Rect(self.rect.x, self.rect.y, self.rect.w, int(self.rect.h * (1 - self.prog)))

    def abrir(self):
        if self.objetivo < 1:
            self.evento = "compuerta"
        self.objetivo = 1.0
        self.timer = 0.0

    def cerrar(self):
        if self.objetivo > 0:
            self.evento = "compuerta"
        self.objetivo = 0.0

    def abrir_temporal(self, segundos):
        if self.objetivo < 1:
            self.evento = "compuerta"
        self.objetivo = 1.0
        self.timer = max(self.timer, segundos)

    def update(self, dt, jugador):
        if self.timer > 0:
            self.timer -= dt
            if self.timer <= 0:
                self.objetivo = 0.0
                self.evento = "compuerta"
        if self.prog < self.objetivo:
            self.prog = min(self.objetivo, self.prog + VELOCIDAD_COMPUERTA * dt)
        elif self.prog > self.objetivo:
            # No se cierra encima del jugador
            siguiente = max(self.objetivo, self.prog - VELOCIDAD_COMPUERTA * dt)
            futuro = pygame.Rect(self.rect.x, self.rect.y, self.rect.w, int(self.rect.h * (1 - siguiente)))
            if not futuro.colliderect(jugador.rect):
                self.prog = siguiente

    def draw(self, surface, cam):
        visible = int(self.rect.h * (1 - self.prog))
        if visible <= 0:
            return
        clip = pygame.Rect(self.rect.x - cam[0], self.rect.y - cam[1], self.rect.w, self.rect.h)
        previo = surface.get_clip()
        surface.set_clip(clip)
        desplazo = int(self.rect.h * self.prog)             # el bloque sube hacia el techo al abrirse
        for k in range(self.rect.h // TILE):
            y = self.rect.y + k * TILE - desplazo
            surface.blit(self.img, (self.rect.x - cam[0], y - cam[1]))
        surface.set_clip(previo)


class Palanca:
    def __init__(self, pos_pies, props, tiles):
        self.celda = _celda(pos_pies)
        self.zona = self.celda.inflate(46, 20)
        self.objetivo = str(props.get("objetivo", ""))
        self.activa = False
        self.tiles = tiles

    def draw(self, surface, cam):
        img = self.tiles[T_PALANCA_ON if self.activa else T_PALANCA_OFF]
        surface.blit(img, (self.celda.x - cam[0], self.celda.y - cam[1]))


class Boton:
    def __init__(self, pos_pies, props, tiles):
        self.celda = _celda(pos_pies)
        self.rect = pygame.Rect(self.celda.x + 6, self.celda.bottom - 20, TILE - 12, 20)
        self.objetivo = str(props.get("objetivo", ""))
        self.tiempo = float(props.get("tiempo", 5))
        self.presionado = False
        self.tiles = tiles

    def draw(self, surface, cam):
        img = self.tiles[T_BOTON_PRESIONADO if self.presionado else T_BOTON]
        surface.blit(img, (self.celda.x - cam[0], self.celda.y - cam[1]))


class Resorte:
    def __init__(self, pos_pies, tiles):
        self.celda = _celda(pos_pies)
        self.rect = pygame.Rect(self.celda.x + 4, self.celda.bottom - 26, TILE - 8, 26)
        self.t_activo = 0.0
        self.tiles = tiles

    def draw(self, surface, cam):
        img = self.tiles[T_RESORTE_ARRIBA if self.t_activo > 0 else T_RESORTE]
        surface.blit(img, (self.celda.x - cam[0], self.celda.y - cam[1]))


class Checkpoint:
    def __init__(self, pos_pies, tiles):
        self.celda = _celda(pos_pies)
        self.rect = self.celda.inflate(10, 0)
        self.activo = False
        gris = tiles[T_BANDERA].copy()
        gris.fill((120, 120, 130), special_flags=pygame.BLEND_RGB_MULT)       # bandera apagada
        self.img_apagada, self.img_activa = gris, tiles[T_BANDERA_ACTIVA]

    @property
    def punto_reaparicion(self):
        return self.celda.midbottom

    def draw(self, surface, cam, t):
        img = self.img_activa if self.activo else self.img_apagada
        surface.blit(img, (self.celda.x - cam[0], self.celda.y - cam[1]))


class Cartel:
    def __init__(self, pos_pies, props, tiles):
        self.celda = _celda(pos_pies)
        self.zona = self.celda.inflate(TILE * 2, TILE)
        self.texto = str(props.get("texto", ""))
        self.img = tiles[T_CARTEL]

    def draw(self, surface, cam):
        surface.blit(self.img, (self.celda.x - cam[0], self.celda.y - cam[1]))


class PlataformaMovil:
    def __init__(self, rect, props, tiles):
        self.rect = pygame.Rect(rect)
        self.rect.height = 36
        self.origen = pygame.Vector2(self.rect.topleft)
        self.eje = str(props.get("eje", "h")).lower()
        self.distancia = float(props.get("distancia", 3)) * TILE
        self.velocidad = float(props.get("velocidad", 90))
        self.pausa = 0.5
        self.avance = 0.0              # 0 .. distancia
        self.sentido = 1
        self.espera = 0.0
        self.img = tiles[T_PLATAFORMA["normal"]]
        self.delta = (0, 0)

    def mover(self, dt):
        """Mueve la plataforma y guarda cuánto se desplazó (para arrastrar al jugador)."""
        antes = self.rect.topleft
        if self.espera > 0:
            self.espera -= dt
        else:
            self.avance += self.sentido * self.velocidad * dt
            if self.avance >= self.distancia:
                self.avance, self.sentido, self.espera = self.distancia, -1, self.pausa
            elif self.avance <= 0:
                self.avance, self.sentido, self.espera = 0.0, 1, self.pausa
        if self.eje == "v":
            self.rect.topleft = (round(self.origen.x), round(self.origen.y - self.avance))
        else:
            self.rect.topleft = (round(self.origen.x + self.avance), round(self.origen.y))
        self.delta = (self.rect.x - antes[0], self.rect.y - antes[1])

    def lleva_a(self, jugador):
        return (jugador.on_ground and abs(jugador.rect.bottom - self.rect.top) <= 2
                and jugador.rect.right > self.rect.left and jugador.rect.left < self.rect.right)

    def draw(self, surface, cam):
        for k in range(max(1, self.rect.w // TILE)):
            surface.blit(self.img, (self.rect.x + k * TILE - cam[0], self.rect.y - cam[1]))


# ---------------------------------------------------------------------------
class Mecanismos:
    """Crea y actualiza todos los mecanismos de un nivel."""

    def __init__(self, definiciones):
        self.tiles = _cargar_tiles([T_PALANCA_OFF, T_PALANCA_ON, T_BOTON, T_BOTON_PRESIONADO, T_RESORTE,
                                    T_RESORTE_ARRIBA, T_BANDERA, T_BANDERA_ACTIVA, T_COMPUERTA, T_CARTEL,
                                    *T_PLATAFORMA.values()])
        self.compuertas, self.palancas, self.botones = {}, [], []
        self.resortes, self.checkpoints, self.carteles, self.plataformas = [], [], [], []
        self.checkpoint_actual = None
        self.eventos = []
        for d in definiciones:
            tipo, rect, props = d["tipo"], d["rect"], d["props"]
            pies = (rect.x, rect.y)
            if tipo == "compuerta":
                c = Compuerta(rect, props, self.tiles)
                self.compuertas[c.id] = c
            elif tipo == "palanca":
                self.palancas.append(Palanca(pies, props, self.tiles))
            elif tipo == "boton":
                self.botones.append(Boton(pies, props, self.tiles))
            elif tipo == "resorte":
                self.resortes.append(Resorte(pies, self.tiles))
            elif tipo == "checkpoint":
                self.checkpoints.append(Checkpoint(pies, self.tiles))
            elif tipo == "cartel":
                self.carteles.append(Cartel(pies, props, self.tiles))
            elif tipo == "plataforma":
                self.plataformas.append(PlataformaMovil(rect, props, self.tiles))
            else:
                print(f"[aviso] tipo de mecanismo desconocido en Tiled: {tipo!r}")

    # ------------------------------------------------------------------
    def solidos(self):
        """Rects sólidos dinámicos (compuertas cerradas y plataformas móviles)."""
        res = [c.rect_solido for c in self.compuertas.values() if c.rect_solido]
        res += [p.rect for p in self.plataformas]
        return res

    def antes_del_jugador(self, dt, jugador):
        """Mueve las plataformas (arrastrando al jugador si va encima) y abre/cierra compuertas."""
        for p in self.plataformas:
            lleva = p.lleva_a(jugador) and not jugador.dead
            p.mover(dt)
            if lleva:
                jugador.rect.move_ip(p.delta)
                jugador.pos += pygame.Vector2(p.delta)
        for c in self.compuertas.values():
            c.update(dt, jugador)
            if c.evento:
                self.eventos.append(c.evento)
                c.evento = None

    def despues_del_jugador(self, dt, jugador):
        if jugador.dead:
            return
        for b in self.botones:
            pisado = jugador.on_ground and jugador.rect.colliderect(b.rect)
            if pisado and not b.presionado:
                self.eventos.append("boton")
            b.presionado = pisado
            gate = self.compuertas.get(b.objetivo)
            if gate and pisado:
                gate.abrir_temporal(b.tiempo)
        for r in self.resortes:
            r.t_activo = max(0.0, r.t_activo - dt)
            if jugador.rect.colliderect(r.rect) and jugador.vel.y >= 0 and r.t_activo <= 0:
                jugador.vel.y = -VELOCIDAD_RESORTE
                jugador.on_ground = False
                jugador.coyote = 0.0
                r.t_activo = 0.35
                self.eventos.append("resorte")
        for cp in self.checkpoints:
            if not cp.activo and jugador.rect.colliderect(cp.rect):
                for otro in self.checkpoints:
                    otro.activo = False
                cp.activo = True
                self.checkpoint_actual = cp.punto_reaparicion
                self.eventos.append("checkpoint")

    def interactuar(self, jugador):
        """Acciona la palanca más cercana. Devuelve True si hubo alguna."""
        for p in self.palancas:
            if p.zona.colliderect(jugador.rect):
                p.activa = not p.activa
                gate = self.compuertas.get(p.objetivo)
                if gate:
                    gate.abrir() if p.activa else gate.cerrar()
                self.eventos.append("palanca")
                return True
        return False

    def cartel_cercano(self, jugador):
        for c in self.carteles:
            if c.zona.colliderect(jugador.rect):
                return formatear_texto(c.texto)
        return None

    def palanca_cercana(self, jugador):
        return any(p.zona.colliderect(jugador.rect) for p in self.palancas)

    def luces(self):
        """Puntos de luz (x, y, radio) en el mundo, para la oscuridad de la cueva."""
        res = [(cp.celda.centerx, cp.celda.centery, 150 if cp.activo else 80) for cp in self.checkpoints]
        res += [(p.celda.centerx, p.celda.centery, 70) for p in self.palancas]
        res += [(r.celda.centerx, r.celda.centery, 60) for r in self.resortes]
        return res

    # ------------------------------------------------------------------
    def draw(self, surface, cam, t):
        for c in self.carteles:
            c.draw(surface, cam)
        for cp in self.checkpoints:
            cp.draw(surface, cam, t)
        for r in self.resortes:
            r.draw(surface, cam)
        for b in self.botones:
            b.draw(surface, cam)
        for p in self.palancas:
            p.draw(surface, cam)
        for p in self.plataformas:
            p.draw(surface, cam)
        for c in self.compuertas.values():
            c.draw(surface, cam)

    def draw_debug(self, surface, cam):
        for p in self.plataformas:
            pygame.draw.rect(surface, (0, 255, 255), p.rect.move(-cam[0], -cam[1]), 2)
        for c in self.compuertas.values():
            pygame.draw.rect(surface, (255, 120, 0), c.rect.move(-cam[0], -cam[1]), 1)
        for p in self.palancas:
            pygame.draw.rect(surface, (255, 255, 0), p.zona.move(-cam[0], -cam[1]), 1)
        for r in self.resortes:
            pygame.draw.rect(surface, (0, 255, 0), r.rect.move(-cam[0], -cam[1]), 1)
