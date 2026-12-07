"""Menú de configuración (se abre desde el menú principal y desde la pausa).

Navegación: flechas arriba/abajo para elegir, izquierda/derecha para cambiar el valor,
ENTER para activar y ESC para volver. Estas teclas son fijas (no se remapean).
"""
import pygame
from settings import CONTROLES
from config import config, RESOLUCIONES, DIFICULTADES, ORDEN_DIFICULTAD, ACCIONES, nombre_tecla


def _teclas_texto(accion):
    return " / ".join(nombre_tecla(k) for k in CONTROLES[accion])


class MenuConfig:
    def __init__(self, juego):
        self.juego = juego
        self.volver_a = "menu"
        self.modo = "principal"            # "principal" | "controles"
        self.idx = 0
        self.esperando = None              # acción que espera una tecla nueva
        self.aviso = ""

    def abrir(self, volver_a):
        self.volver_a = volver_a
        self.modo = "principal"
        self.idx = 0
        self.esperando = None
        self.aviso = ""

    # ------------------------------------------------------------------
    def filas(self):
        if self.modo == "controles":
            filas = []
            for accion, nombre in ACCIONES:
                valor = "presiona una tecla..." if self.esperando == accion else _teclas_texto(accion)
                filas.append((nombre, valor, "accion"))
            filas.append(("Restablecer controles", "", "accion"))
            filas.append(("Volver", "", "accion"))
            return filas
        w, h = config.resolucion
        return [
            ("Volumen de música", f"{round(config.vol_musica * 100)}%", "sel"),
            ("Volumen de efectos", f"{round(config.vol_sfx * 100)}%", "sel"),
            ("Resolución", "pantalla completa" if config.pantalla_completa else f"{w} x {h}", "sel"),
            ("Pantalla completa", "Sí" if config.pantalla_completa else "No", "sel"),
            ("Dificultad", DIFICULTADES[config.dificultad]["nombre"], "sel"),
            ("Controles", "", "accion"),
            ("Volver", "", "accion"),
        ]

    # ------------------------------------------------------------------
    def evento(self, e):
        if e.type != pygame.KEYDOWN:
            return
        if self.esperando:                                   # capturando una tecla nueva
            if e.key != pygame.K_ESCAPE:
                config.asignar_tecla(self.esperando, e.key)
                config.guardar()
            self.esperando = None
            return
        n = len(self.filas())
        if e.key == pygame.K_UP:
            self.idx = (self.idx - 1) % n
        elif e.key == pygame.K_DOWN:
            self.idx = (self.idx + 1) % n
        elif e.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self._cambiar(1 if e.key == pygame.K_RIGHT else -1)
        elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._activar()
        elif e.key == pygame.K_ESCAPE:
            self._volver()

    def _cambiar(self, paso):
        if self.modo != "principal":
            return
        j = self.juego
        self.aviso = ""
        if self.idx == 0:
            config.vol_musica = min(1.0, max(0.0, round(config.vol_musica + 0.1 * paso, 1)))
            j.audio.set_vol_musica(config.vol_musica)
        elif self.idx == 1:
            config.vol_sfx = min(1.0, max(0.0, round(config.vol_sfx + 0.1 * paso, 1)))
            j.audio.set_vol_sfx(config.vol_sfx)
            j.audio.sfx("moneda")                           # sonido de prueba
        elif self.idx == 2:
            if config.pantalla_completa:
                self.aviso = "Desactiva la pantalla completa para cambiar la resolución"
            else:
                config.res_i = (config.res_i + paso) % len(RESOLUCIONES)
                j.aplicar_video()
        elif self.idx == 3:
            config.pantalla_completa = not config.pantalla_completa
            j.aplicar_video()
        elif self.idx == 4:
            i = (ORDEN_DIFICULTAD.index(config.dificultad) + paso) % len(ORDEN_DIFICULTAD)
            config.dificultad = ORDEN_DIFICULTAD[i]
            self.aviso = "La dificultad se aplica al iniciar o reiniciar un nivel"
        config.guardar()

    def _activar(self):
        if self.modo == "controles":
            if self.idx < len(ACCIONES):
                self.esperando = ACCIONES[self.idx][0]
            elif self.idx == len(ACCIONES):
                config.restablecer_controles()
                config.guardar()
                self.aviso = "Controles restablecidos"
            else:
                self.modo, self.idx = "principal", 5
            return
        if self.idx == 5:
            self.modo, self.idx, self.aviso = "controles", 0, "ENTER sobre una acción y luego la tecla nueva (ESC cancela)"
        elif self.idx == 6:
            self._volver()
        else:
            self._cambiar(1)

    def _volver(self):
        if self.modo == "controles":
            self.modo, self.idx, self.aviso = "principal", 5, ""
        else:
            config.guardar()
            self.juego.cerrar_config()

    # ------------------------------------------------------------------
    def dibujar(self, surface):
        titulo = "CONTROLES" if self.modo == "controles" else "CONFIGURACION"
        pie = "Arriba/Abajo elegir   Izq/Der cambiar   ENTER aceptar   ESC volver"
        self.juego.ui.lista(surface, titulo, self.filas(), self.idx, pie, self.aviso)
