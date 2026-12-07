"""Configuración del jugador (se guarda en config.json junto a main.py).

Volumen de música y efectos, resolución / pantalla completa, dificultad y controles.
"""
import json
import pygame
from settings import BASE_DIR, CONTROLES, VOLUMEN_MUSICA, VOLUMEN_SFX

ARCHIVO = BASE_DIR / "config.json"

RESOLUCIONES = [(960, 540), (1280, 720), (1600, 900), (1920, 1080)]

# Multiplicadores que se aplican a los enemigos cuando se crean (al iniciar o reiniciar un nivel)
DIFICULTADES = {
    "facil": dict(nombre="Fácil", vidas=5, hp=0.75, dano=0.5, vel=0.8),
    "normal": dict(nombre="Normal", vidas=3, hp=1.0, dano=1.0, vel=1.0),
    "dificil": dict(nombre="Difícil", vidas=2, hp=1.5, dano=1.5, vel=1.2),
}
ORDEN_DIFICULTAD = ["facil", "normal", "dificil"]

ACCIONES = [("izquierda", "Mover izquierda"), ("derecha", "Mover derecha"),
            ("saltar", "Saltar"), ("atacar", "Atacar"), ("interactuar", "Interactuar"),
            ("pausa", "Pausa")]

NOMBRES_TECLA = {"space": "ESPACIO", "left": "FLECHA IZQ", "right": "FLECHA DER", "up": "FLECHA ARRIBA",
                 "down": "FLECHA ABAJO", "escape": "ESC", "return": "ENTER"}


def nombre_tecla(tecla):
    """Nombre legible de una tecla para mostrar en pantalla."""
    n = pygame.key.name(tecla)
    return NOMBRES_TECLA.get(n, n.upper())

# Copia de los controles originales (para "restablecer")
CONTROLES_DEFECTO = {accion: list(teclas) for accion, teclas in CONTROLES.items()}


class Config:
    def __init__(self):
        self.vol_musica = VOLUMEN_MUSICA
        self.vol_sfx = VOLUMEN_SFX
        self.res_i = 0
        self.pantalla_completa = False
        self.dificultad = "normal"

    @property
    def mult(self):
        return DIFICULTADES[self.dificultad]

    @property
    def resolucion(self):
        return RESOLUCIONES[self.res_i]

    # ------------------------------------------------------------------
    def restablecer_controles(self):
        for accion, teclas in CONTROLES_DEFECTO.items():
            CONTROLES[accion] = list(teclas)      # se modifica el mismo dict que usa el juego

    def asignar_tecla(self, accion, tecla):
        """Asigna `tecla` como tecla principal de `accion`. Si otra acción la usaba, se intercambian."""
        anterior = CONTROLES[accion][0]
        for otra, teclas in CONTROLES.items():
            if otra != accion and tecla in teclas:
                CONTROLES[otra] = [anterior if k == tecla else k for k in teclas]
        CONTROLES[accion] = [tecla]

    # ------------------------------------------------------------------
    def guardar(self):
        datos = {
            "vol_musica": self.vol_musica, "vol_sfx": self.vol_sfx, "res_i": self.res_i,
            "pantalla_completa": self.pantalla_completa, "dificultad": self.dificultad,
            "controles": {a: [pygame.key.name(k) for k in teclas] for a, teclas in CONTROLES.items()},
        }
        try:
            ARCHIVO.write_text(json.dumps(datos, indent=2), encoding="utf-8")
        except OSError:
            pass

    def cargar(self):
        """Lee config.json si existe. Cualquier dato dañado se ignora y queda el valor por defecto."""
        try:
            datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        try:
            self.vol_musica = min(1.0, max(0.0, float(datos.get("vol_musica", self.vol_musica))))
            self.vol_sfx = min(1.0, max(0.0, float(datos.get("vol_sfx", self.vol_sfx))))
            res_i = int(datos.get("res_i", 0))
            self.res_i = res_i if 0 <= res_i < len(RESOLUCIONES) else 0
            self.pantalla_completa = bool(datos.get("pantalla_completa", False))
            if datos.get("dificultad") in DIFICULTADES:
                self.dificultad = datos["dificultad"]
            for accion, nombres in datos.get("controles", {}).items():
                if accion in CONTROLES and nombres:
                    teclas = []
                    for nombre in nombres:
                        try:
                            teclas.append(pygame.key.key_code(nombre))
                        except ValueError:
                            pass
                    if teclas:
                        CONTROLES[accion] = teclas
        except (TypeError, ValueError):
            pass


config = Config()
