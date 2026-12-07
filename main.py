"""Punto de entrada. Ejecuta:  python main.py

Estados: menu -> playing <-> paused -> (game_over | victoria) -> menu

En los niveles con `persecucion` (lava o niebla) un muro avanza desde la izquierda: hay que huir (persecucion.py).
"""
import sys
import pygame
from settings import (
    WIDTH, HEIGHT, FPS, TITLE, MAPS, LEVEL_FILES, CONTROLES, TILE, AMARILLO, ROJO,
)
from game_state import GameState
from animation import cargar_animaciones_jugador
from player import Player
from level import Level, Camera
from fondos import Fondo
from mecanismos import Mecanismos
from persecucion import Persecucion
from enemies import Enemigo, CONFIG
from items import Item, cargar_imagenes_items, POWERUP_SEGUNDOS
from audio import Audio
from ui import UI
from config import config, nombre_tecla
from menus import MenuConfig

OPCIONES_MENU = ["Jugar", "Configuración", "Salir"]
BONO_NIVEL = 500
PUNTOS_MONEDA = 50
PUNTOS_POR_METRO = 10      # bono de escape: por cada tile de ventaja sobre la lava / niebla
MAX_METROS_BONO = 30


class Game:
    def __init__(self):
        pygame.init()
        config.cargar()
        self.audio = Audio()
        self.audio.vol_musica, self.audio.vol_sfx = config.vol_musica, config.vol_sfx
        self.ventana = None
        self.aplicar_video()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.Surface((WIDTH, HEIGHT)).convert()   # todo se dibuja aquí (960x540)
        self.clock = pygame.time.Clock()

        self.ui = UI()
        self.fondos = {}                 # temas ya construidos (se reutilizan al reiniciar un nivel)
        self.fondo = self._fondo("selva")
        self.anims = cargar_animaciones_jugador()
        self.imgs_items = cargar_imagenes_items()
        self.gs = GameState()

        self.estado = "menu"
        self.menu_idx = 0
        self.menu_config = MenuConfig(self)
        self.level = None
        self.camera = None
        self.player = None
        self.enemigos = []
        self.items = []
        self.proyectiles = []
        self.mec = None
        self.pers = None                 # Persecucion del nivel (lava o niebla) o None
        self.llaves_en_mano = []         # llaves recogidas: si mueres, vuelven a su lugar
        self.debug = False
        self.corriendo = True
        self.t_anim = 0.0
        self.msg_texto = ""
        self.msg_t = 0.0

    # ------------------------------------------------------------------
    # Video y configuración
    def aplicar_video(self):
        """Crea la ventana según la configuración (resolución o pantalla completa)."""
        try:
            if config.pantalla_completa:
                self.ventana = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED | pygame.FULLSCREEN)
            else:
                self.ventana = pygame.display.set_mode(config.resolucion)
        except pygame.error:
            config.pantalla_completa = False
            self.ventana = pygame.display.set_mode(config.resolucion)

    def abrir_config(self, volver_a):
        self.menu_config.abrir(volver_a)
        self.estado = "config"

    def cerrar_config(self):
        self.estado = self.menu_config.volver_a

    def _fondo(self, tema):
        if tema not in self.fondos:
            self.fondos[tema] = Fondo(tema)
        return self.fondos[tema]

    # ------------------------------------------------------------------
    # Niveles y entidades
    def iniciar_partida(self):
        self.gs.reset()
        self.player = None
        self.cargar_nivel(1)
        self.estado = "playing"

    def cargar_nivel(self, n):
        """Carga el nivel n. Devuelve False si no existe (= ya no hay más niveles)."""
        if n < 1 or n > len(LEVEL_FILES):
            return False
        ruta = MAPS / LEVEL_FILES[n - 1]
        if not ruta.exists():
            return False
        self.level = Level(ruta)
        self.fondo = self._fondo(self.level.tema)      # escenario propio de este nivel
        self.level.teñir(self.fondo.tinte)
        self.camera = Camera(self.level.ancho, self.level.alto)
        if self.player is None:
            self.player = Player(self.anims, self.level.spawn)
        else:
            self.player.respawn(self.level.spawn, curar=False)
        self.gs.nivel_actual = n
        self.crear_entidades()
        self.camera.centrar(self.player.rect)
        self.audio.musica(self.level.musica)
        return True

    def crear_entidades(self):
        """(Re)crea enemigos, items y proyectiles del nivel actual."""
        self.enemigos = []
        for d in self.level.enemigos:
            if d["tipo"] not in CONFIG:
                print(f"[aviso] tipo de enemigo desconocido en Tiled: {d['tipo']!r}")
                continue
            self.enemigos.append(Enemigo(d["tipo"], d["pos"], d["props"], self.level))
        self.items = []
        for i, d in enumerate(self.level.items):
            img = self.imgs_items.get(d["tipo"])
            if img is None:
                print(f"[aviso] tipo de item desconocido en Tiled: {d['tipo']!r}")
                continue
            self.items.append(Item(d["tipo"], d["pos"], img, fase=i))
        self.proyectiles = []
        self.mec = Mecanismos(self.level.mecanismos)
        self.level.solidos[:] = self.level.solidos_base + self.mec.solidos()
        self.llaves_en_mano = []
        self.gs.llaves = 0                       # las llaves no pasan de un nivel a otro
        self.gs.enemigos_restantes = len(self.enemigos)
        self.pers = Persecucion.desde_nivel(self.level)
        if self.pers:
            self.mostrar_mensaje(self.pers.aviso_inicio, 3.0)

    def mostrar_mensaje(self, texto, segundos=2.0):
        self.msg_texto, self.msg_t = texto, segundos

    # ------------------------------------------------------------------
    # Eventos
    def procesar_eventos(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.corriendo = False
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_F1:
                self.debug = not self.debug
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11 and self.estado != "config":
                config.pantalla_completa = not config.pantalla_completa
                self.aplicar_video()
                config.guardar()
            elif self.estado == "config":
                self.menu_config.evento(e)
            elif self.estado == "menu":
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_UP:
                        self.menu_idx = (self.menu_idx - 1) % len(OPCIONES_MENU)
                    elif e.key == pygame.K_DOWN:
                        self.menu_idx = (self.menu_idx + 1) % len(OPCIONES_MENU)
                    elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                        self.audio.sfx("menu")
                        if self.menu_idx == 0:
                            self.iniciar_partida()
                        elif self.menu_idx == 1:
                            self.abrir_config("menu")
                        else:
                            self.corriendo = False
            elif self.estado == "playing":
                if e.type == pygame.KEYDOWN and e.key in CONTROLES["pausa"]:
                    self.estado = "paused"
                else:
                    if e.type == pygame.KEYDOWN and e.key in CONTROLES["interactuar"] and not self.player.dead:
                        self.mec.interactuar(self.player)
                    self.player.handle_event(e)
            elif self.estado == "paused":
                if e.type == pygame.KEYDOWN:
                    if e.key in CONTROLES["pausa"]:
                        self.estado = "playing"
                    elif e.key == pygame.K_c:
                        self.abrir_config("paused")
                    elif e.key == pygame.K_q:
                        self.volver_al_menu()
            elif self.estado in ("game_over", "victoria"):
                if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.volver_al_menu()

    def volver_al_menu(self):
        self.audio.detener_musica()
        self.fondo = self._fondo("selva")
        self.estado = "menu"

    # ------------------------------------------------------------------
    # Lógica
    def actualizar(self, dt):
        if self.estado != "playing":
            return
        self.t_anim += dt
        self.msg_t = max(0.0, self.msg_t - dt)
        self.gs.actualizar_tiempo(dt * 1000)
        j = self.player

        # Mecanismos: mueven plataformas (arrastran al jugador) y abren/cierran compuertas
        self.mec.antes_del_jugador(dt, j)
        self.level.solidos[:] = self.level.solidos_base + self.mec.solidos()
        solidos = self.level.solidos

        j.update(dt, pygame.key.get_pressed(), solidos)
        self.mec.despues_del_jugador(dt, j)
        for ev in self.mec.eventos:
            self.audio.sfx(ev)
            if ev == "checkpoint":
                self.mostrar_mensaje("Checkpoint guardado")
        self.mec.eventos.clear()
        for e in self.enemigos:
            e.update(dt, j, self.proyectiles)
            for ev in e.eventos:
                self.audio.sfx(ev)
        self._colisiones(dt)
        self._recoger_items()
        self.enemigos = [e for e in self.enemigos if not e.terminado]
        if self.pers:
            self.pers.update(dt, j)
            for ev in self.pers.eventos:
                self.audio.sfx(ev)
            self.pers.eventos.clear()

        # Caída al vacío
        if not j.dead and j.rect.top > self.level.alto + TILE * 2:
            j.hp = 0
            j.morir()

        # Sonidos pendientes del jugador
        for ev in j.eventos:
            self.audio.sfx(ev)
        j.eventos.clear()

        if j.muerte_terminada:
            self._jugador_murio()
        elif not j.dead and self.level.meta and j.rect.colliderect(self.level.meta):
            self._intentar_meta()

        self.camera.seguir(j.rect, dt)

    def _colisiones(self, dt):
        j = self.player
        ataque = j.attack_rect
        for e in self.enemigos:
            if not e.vivo:
                continue
            # Jugador -> enemigo (cada golpe daña una sola vez a cada enemigo)
            if ataque and e.rect.colliderect(ataque) and e.ultimo_golpe != j.attack_id:
                e.ultimo_golpe = j.attack_id
                if e.recibir_dano(j.dano_ataque, j.rect.centerx):
                    if e.vivo:
                        self.audio.sfx("golpe")
                    else:
                        self.audio.sfx("muerte_enemigo")
                        self.gs.enemigo_eliminado(e.puntos)
            # Enemigo -> jugador (ataque activo o contacto)
            if j.dead or not e.vivo:
                continue
            zona = e.ataque_rect
            if zona and zona.colliderect(j.rect):
                e.golpe_dado = True
                j.recibir_dano(e.dano_ataque, e.rect.centerx)
            elif e.hurt_t <= 0 and e.rect.colliderect(j.rect):
                j.recibir_dano(e.dano, e.rect.centerx)

        # Proyectiles enemigos
        for p in self.proyectiles:
            p.update(dt, self.level.solidos)
            if p.vivo and not j.dead and p.rect.colliderect(j.rect):
                j.recibir_dano(p.dano, p.rect.centerx)
                p.vivo = False
        self.proyectiles = [p for p in self.proyectiles if p.vivo]

        # Pinchos
        if not j.dead:
            for zona in self.level.peligros:
                if j.rect.colliderect(zona):
                    j.recibir_dano(1, zona.centerx)
                    break

    def _recoger_items(self):
        j = self.player
        if j.dead:
            return
        for it in self.items[:]:
            if not j.rect.colliderect(it.rect):
                continue
            if it.tipo == "moneda":
                self.gs.sumar_puntos(PUNTOS_MONEDA)
                self.audio.sfx("moneda")
            elif it.tipo == "corazon":
                if not j.curar(1):
                    continue                      # vida llena: se queda para después
                self.audio.sfx("curar")
            elif it.tipo == "llave":
                self.gs.llaves += 1
                self.llaves_en_mano.append(it)
                self.audio.sfx("llave")
                self.mostrar_mensaje("¡Conseguiste la llave!")
            elif it.tipo == "gema":
                j.dar_powerup(POWERUP_SEGUNDOS)
                self.audio.sfx("powerup")
                self.mostrar_mensaje("¡Espada potenciada!")
            self.items.remove(it)

    def _intentar_meta(self):
        req = self.level.requisito_meta
        if req == "llave" and self.gs.llaves <= 0:
            self._puerta_bloqueada("La puerta está cerrada: necesitas la llave")
        elif req == "enemigos" and self.gs.enemigos_restantes > 0:
            self._puerta_bloqueada(f"Derrota a todos los enemigos ({self.gs.enemigos_restantes})")
        else:
            if req == "llave":
                self.gs.llaves -= 1               # la llave se gasta
                if self.llaves_en_mano:
                    self.llaves_en_mano.pop()
            self.audio.sfx("puerta")
            self._siguiente_nivel()

    def _puerta_bloqueada(self, texto):
        if self.msg_t <= 0:
            self.audio.sfx("bloqueado")
        self.mostrar_mensaje(texto, 1.5)

    def _jugador_murio(self):
        if self.gs.registrar_muerte():
            self.estado = "game_over"
            self.audio.detener_musica()
            self.audio.sfx("game_over")
        else:
            # Las llaves que llevabas vuelven a su lugar (pérdida de objetos)
            self.items.extend(self.llaves_en_mano)
            self.llaves_en_mano = []
            self.gs.llaves = 0
            punto = self.mec.checkpoint_actual or self.level.spawn
            self.player.respawn(punto)                   # reaparece con la vida completa
            if self.pers:                                # el muro se echa atrás
                self.pers.reaparecer(punto[0], bool(self.mec.checkpoint_actual))
            self.player.invuln = 2000                    # 2 s de invulnerabilidad al reaparecer
            self.proyectiles = []
            self.camera.centrar(self.player.rect)
            self.mostrar_mensaje("Has perdido una vida" +
                                 (": vuelves al checkpoint" if self.mec.checkpoint_actual else ""))

    def _siguiente_nivel(self):
        self.gs.sumar_puntos(BONO_NIVEL)
        bono_txt = ""
        if self.pers:
            metros = int(max(0, min(MAX_METROS_BONO, self.pers.distancia_tiles(self.player))))
            bono = metros * PUNTOS_POR_METRO
            self.gs.sumar_puntos(bono)
            bono_txt = f"¡Escapaste con {metros} m de ventaja!  +{bono}"
        if self.cargar_nivel(self.gs.nivel_actual + 1):
            if bono_txt:
                self.mostrar_mensaje(bono_txt, 2.5)
        else:
            self.estado = "victoria"
            self.audio.detener_musica()
            self.audio.sfx("victoria")

    # ------------------------------------------------------------------
    # Dibujo
    def dibujar(self):
        # Si el menú de configuración está abierto, dibujamos debajo la pantalla desde la que se abrió
        vista = self.menu_config.volver_a if self.estado == "config" else self.estado
        cam = self.camera.offset if self.camera else (0, 0)
        self.fondo.draw(self.screen, cam[0])
        if vista == "menu":
            self.fondo.draw_frente(self.screen, 0)
            if self.estado == "menu":
                self.ui.menu(self.screen, OPCIONES_MENU, self.menu_idx)
        else:
            self.level.draw(self.screen, cam)
            self.mec.draw(self.screen, cam, self.t_anim)
            for it in self.items:
                it.draw(self.screen, self.t_anim, cam)
            for e in self.enemigos:
                e.draw(self.screen, cam)
            for p in self.proyectiles:
                p.draw(self.screen, cam)
            self.player.draw(self.screen, cam)
            self._dibujar_pistas(cam)
            if self.pers:
                self.pers.draw(self.screen, cam)
            self.fondo.draw_frente(self.screen, cam[0], self._luces(cam))
            if self.debug:
                self.level.draw_debug(self.screen, cam)
                self.mec.draw_debug(self.screen, cam)
                if self.pers:
                    self.pers.draw_debug(self.screen, cam)
                for e in self.enemigos:
                    e.draw_debug(self.screen, cam)
                pygame.draw.rect(self.screen, (0, 200, 255), self.player.rect.move(-cam[0], -cam[1]), 1)
                if self.player.attack_rect:
                    pygame.draw.rect(self.screen, (255, 80, 80),
                                     self.player.attack_rect.move(-cam[0], -cam[1]), 2)
            if self.pers:
                self.pers.draw_aviso(self.screen, self.player)
            self.ui.hud(self.screen, self.player, self.gs, self.level.nombre,
                        mostrar_enemigos=self.level.requisito_meta == "enemigos")
            if self.pers:
                self.ui.alerta(self.screen, self.pers.nombre, self.pers.distancia_tiles(self.player),
                               self.pers.espera, self.t_anim, self.pers.mortal)
            for e in self.enemigos:
                if e.es_jefe and e.vivo:
                    self.ui.barra_jefe(self.screen, e.nombre, e.hp, e.max_hp)
            if self.msg_t > 0:
                self.ui.mensaje(self.screen, self.msg_texto)
            if self.estado == "playing":
                texto = self.mec.cartel_cercano(self.player)
                if texto:
                    self.ui.cartel(self.screen, texto)
            if self.estado == "paused":
                self.ui.tablero(self.screen, self.gs, "PAUSA",
                                pie="ESC continuar  -  C configuracion  -  Q menu")
            elif self.estado == "game_over":
                self.ui.tablero(self.screen, self.gs, "GAME OVER", ROJO, "ENTER para volver al menu")
            elif self.estado == "victoria":
                self.ui.tablero(self.screen, self.gs, "VICTORIA", AMARILLO, "ENTER para volver al menu")
        if self.estado == "config":
            self.menu_config.dibujar(self.screen)
        self._presentar()

    def _dibujar_pistas(self, cam):
        """Muestra la tecla de interactuar sobre las palancas cercanas."""
        if self.player.dead:
            return
        tecla = nombre_tecla(CONTROLES["interactuar"][0])
        for p in self.mec.palancas:
            if p.zona.colliderect(self.player.rect):
                self.ui.pista(self.screen, tecla, (p.celda.centerx - cam[0], p.celda.top - 14 - cam[1]))

    def _luces(self, cam):
        """Luces de la cueva (coordenadas de pantalla). Solo se calculan si el tema tiene oscuridad."""
        if not self.fondo.oscuridad:
            return []
        j = self.player
        luces = [(j.rect.centerx - cam[0], j.rect.centery - cam[1], 270)]
        for x, y, r in self.mec.luces():
            luces.append((x - cam[0], y - cam[1], r))
        for it in self.items:
            luces.append((it.rect.centerx - cam[0], it.rect.centery - cam[1], 70))
        for e in self.enemigos:
            if e.tipo == "fantasma" and e.vivo:
                luces.append((e.rect.centerx - cam[0], e.rect.centery - cam[1], 95))
        for p in self.proyectiles:
            luces.append((p.rect.centerx - cam[0], p.rect.centery - cam[1], 80))
        if self.pers:
            luces += self.pers.luces(cam)
        return luces

    def _presentar(self):
        """Pasa el lienzo de 960x540 a la ventana, escalándolo si la resolución es mayor."""
        if self.ventana.get_size() == (WIDTH, HEIGHT):
            self.ventana.blit(self.screen, (0, 0))
        else:
            pygame.transform.scale(self.screen, self.ventana.get_size(), self.ventana)
        pygame.display.flip()

    # ------------------------------------------------------------------
    def paso(self, dt):
        self.procesar_eventos()
        if self.estado in ("menu", "playing"):
            self.fondo.update(dt)
        self.actualizar(dt)
        self.dibujar()

    def run(self):
        while self.corriendo:
            dt = min(self.clock.tick(FPS) / 1000, 1 / 30)
            self.paso(dt)
        config.guardar()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
