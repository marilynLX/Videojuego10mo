"""Carga de niveles de Tiled con pytmx, cámara y fondo parallax.

Convención de capas en Tiled (misma para los 5 niveles):
  Capas de tiles ........ cualquier nombre (se dibujan en el orden del archivo)
  colisiones ............ objetos rectángulo = suelo / plataformas sólidas
  spawn_jugador ......... un objeto punto (donde aparecen los pies del jugador)
  meta .................. rectángulo; al tocarlo se pasa al siguiente nivel
  enemigos .............. objetos punto (pies del enemigo) con propiedades `tipo`, `patrulla`,
                          `distancia`, `ruta`, `color`, `hp`, `jefe`  (ver enemies.py)
  waypoints ............. puntos de las rutas; propiedades `ruta` (nombre) y `orden` (1, 2, 3...)
  items ................. objetos punto (centro del objeto) con propiedad `tipo`
  peligros .............. rectángulos que dañan al jugador (pinchos)
  mecanismos ............ palancas, botones, compuertas, plataformas móviles, resortes, checkpoints
                          y carteles (ver mecanismos.py)
Propiedades del mapa:
  nombre ... título del nivel      musica ... archivo en assets/audio/musica
  meta ..... qué pide la puerta: libre | llave | enemigos
  tema ..... escenario: selva | ruinas | cueva | cumbre | templo (ver fondos.py)
  persecucion ... lava | niebla: un muro avanza desde la izquierda y hay que huir (ver persecucion.py)
  pers_vel / pers_retraso / pers_inicio ... velocidad (tiles/s), segundos de ventaja y columna de inicio
"""
import pygame
import pytmx
from settings import SCALE, TILE, WIDTH, HEIGHT


class Level:
    def __init__(self, ruta_tmx):
        self.tmx = pytmx.load_pygame(str(ruta_tmx))
        self.ancho = self.tmx.width * TILE
        self.alto = self.tmx.height * TILE
        self.nombre = self.tmx.properties.get("nombre", "")
        self.musica = self.tmx.properties.get("musica")
        self.requisito_meta = str(self.tmx.properties.get("meta", "libre"))
        self.tema = str(self.tmx.properties.get("tema", "selva"))
        pers = str(self.tmx.properties.get("persecucion", "")).strip().lower()
        self.persecucion = pers if pers in ("lava", "niebla") else None     # ver persecucion.py
        self.pers_vel = float(self.tmx.properties.get("pers_vel", 2.0))        # tiles por segundo
        self.pers_retraso = float(self.tmx.properties.get("pers_retraso", 4.0))  # segundos
        self.pers_inicio = float(self.tmx.properties.get("pers_inicio", -3))     # columna del frente

        self.solidos_base = []                  # rects fijos de la capa `colisiones`
        self.solidos = []                       # fijos + dinámicos (compuertas, plataformas); lo actualiza main
        self.mecanismos = []                    # definiciones leídas de Tiled
        self.spawn = (TILE * 2, TILE * 2)       # midbottom del jugador
        self.meta = None                        # pygame.Rect | None
        self.enemigos = []                      # definiciones (dict) leídas de Tiled
        self.items = []
        self.peligros = []                      # list[pygame.Rect]
        self.waypoints = {}                     # ruta -> [(x, y), ...] ya ordenados

        self._leer_objetos()
        self.solidos = list(self.solidos_base)
        self.superficie = self._pintar_tiles()

    def teñir(self, color):
        """Multiplica los colores del mapa por `color` (ambiente de cada tema)."""
        if color:
            self.superficie.fill(tuple(color) + (255,), special_flags=pygame.BLEND_RGBA_MULT)

    # ------------------------------------------------------------------
    def _leer_objetos(self):
        rutas = {}
        for capa in self.tmx.layers:
            if not isinstance(capa, pytmx.TiledObjectGroup):
                continue
            for obj in capa:
                rect = pygame.Rect(
                    round(obj.x * SCALE), round(obj.y * SCALE),
                    round((obj.width or 0) * SCALE), round((obj.height or 0) * SCALE),
                )
                if capa.name == "colisiones":
                    self.solidos_base.append(rect)
                elif capa.name == "spawn_jugador":
                    self.spawn = (rect.x, rect.y)
                elif capa.name == "meta":
                    self.meta = rect
                elif capa.name == "enemigos":
                    props = dict(obj.properties)
                    self.enemigos.append({"tipo": str(props.get("tipo", obj.name)),
                                          "pos": (rect.x, rect.y), "props": props})
                elif capa.name == "items":
                    props = dict(obj.properties)
                    self.items.append({"tipo": str(props.get("tipo", obj.name)),
                                       "pos": (rect.x, rect.y)})
                elif capa.name == "waypoints":
                    props = dict(obj.properties)
                    ruta = str(props.get("ruta", obj.name.split("_")[0]))
                    rutas.setdefault(ruta, []).append((int(props.get("orden", 0)), (rect.x, rect.y)))
                elif capa.name == "peligros":
                    self.peligros.append(rect)
                elif capa.name == "mecanismos":
                    props = dict(obj.properties)
                    self.mecanismos.append({"tipo": str(props.get("tipo", obj.name)),
                                            "rect": rect, "props": props})
        for ruta, puntos in rutas.items():
            self.waypoints[ruta] = [p for _, p in sorted(puntos)]

    def _pintar_tiles(self):
        """Dibuja todas las capas de tiles una sola vez en una superficie grande."""
        superficie = pygame.Surface((self.ancho, self.alto), pygame.SRCALPHA)
        cache = {}
        for capa in self.tmx.visible_layers:
            if not isinstance(capa, pytmx.TiledTileLayer):
                continue
            for x, y, imagen in capa.tiles():
                if imagen is None:
                    continue
                escalada = cache.get(id(imagen))
                if escalada is None:
                    escalada = pygame.transform.scale(imagen, (TILE, TILE))
                    cache[id(imagen)] = escalada
                superficie.blit(escalada, (x * TILE, y * TILE))
        return superficie

    # ------------------------------------------------------------------
    def draw(self, surface, cam):
        surface.blit(self.superficie, (-cam[0], -cam[1]))

    def draw_debug(self, surface, cam):
        """F1: muestra colisiones y meta."""
        for s in self.solidos:
            pygame.draw.rect(surface, (0, 255, 0), s.move(-cam[0], -cam[1]), 1)
        for p in self.peligros:
            pygame.draw.rect(surface, (255, 0, 0), p.move(-cam[0], -cam[1]), 2)
        if self.meta:
            pygame.draw.rect(surface, (255, 255, 0), self.meta.move(-cam[0], -cam[1]), 2)


class Camera:
    """Sigue al jugador con suavizado y no sale de los límites del mapa."""

    def __init__(self, ancho_mapa, alto_mapa):
        self.ancho, self.alto = ancho_mapa, alto_mapa
        self.x = self.y = 0.0

    @staticmethod
    def _limitar(valor, tam_mapa, tam_pantalla):
        if tam_mapa <= tam_pantalla:                 # mapa más chico que la ventana: centrar
            return (tam_mapa - tam_pantalla) / 2
        return max(0, min(valor, tam_mapa - tam_pantalla))

    def _objetivo(self, rect):
        return (self._limitar(rect.centerx - WIDTH / 2, self.ancho, WIDTH),
                self._limitar(rect.centery - HEIGHT / 2, self.alto, HEIGHT))

    def centrar(self, rect):
        self.x, self.y = self._objetivo(rect)

    def seguir(self, rect, dt):
        ox, oy = self._objetivo(rect)
        k = min(1.0, 8 * dt)
        self.x += (ox - self.x) * k
        self.y += (oy - self.y) * k

    @property
    def offset(self):
        return int(self.x), int(self.y)
