"""Animaciones por frames. Sirve igual para el jugador y para los enemigos."""
import re
import pygame
from settings import IMG, SCALE


class Animation:
    """Secuencia de frames con versión espejada para mirar a la izquierda."""

    def __init__(self, frames, fps=10, loop=True):
        self.right = frames
        self.left = [pygame.transform.flip(f, True, False) for f in frames]
        self.frame_time = 1.0 / fps
        self.loop = loop
        self.reset()

    def reset(self):
        self.t = 0.0
        self.index = 0
        self.finished = False

    def update(self, dt):
        if self.finished or len(self.right) <= 1:
            return
        self.t += dt
        while self.t >= self.frame_time:
            self.t -= self.frame_time
            self.index += 1
            if self.index >= len(self.right):
                if self.loop:
                    self.index = 0
                else:
                    self.index = len(self.right) - 1
                    self.finished = True
                    break

    def image(self, facing_right=True):
        return (self.right if facing_right else self.left)[self.index]


def _numero(path):
    return int(re.findall(r"(\d+)", path.stem)[0])


def cargar_frames(carpeta, escala=SCALE):
    """Carga todos los PNG de una carpeta (0.png, 1.png...) escalados con vecino más cercano."""
    archivos = sorted(carpeta.glob("*.png"), key=_numero)
    frames = []
    for archivo in archivos:
        img = pygame.image.load(str(archivo)).convert_alpha()
        w, h = img.get_size()
        frames.append(pygame.transform.scale(img, (w * escala, h * escala)))
    return frames


def cortar_tira(hoja, x_px, y_px, cantidad, tam=16, escala=SCALE, espejar=False):
    """Recorta `cantidad` frames cuadrados de una hoja (en px de arte) y los escala."""
    frames = []
    for i in range(cantidad):
        sub = hoja.subsurface(pygame.Rect(x_px + i * tam, y_px, tam, tam)).copy()
        if espejar:
            sub = pygame.transform.flip(sub, True, False)
        frames.append(sub)
    return frames


def escalar(frames, escala=SCALE):
    return [pygame.transform.scale(f, (f.get_width() * escala, f.get_height() * escala))
            for f in frames]


def cargar_animaciones_jugador():
    """Devuelve un dict estado -> Animation para la heroína."""
    base = IMG / "player"
    die = cargar_frames(base / "die")
    return {
        "idle": Animation(cargar_frames(base / "idle"), fps=8, loop=True),
        "run": Animation(cargar_frames(base / "run"), fps=14, loop=True),
        # 3 frames: subiendo / punto más alto / cayendo (se elige por velocidad)
        "jump": Animation(cargar_frames(base / "jump"), fps=1, loop=False),
        "attack": Animation(cargar_frames(base / "attack1"), fps=16, loop=False),
        # El pack no trae "hurt": usamos la primera pose de muerte + parpadeo rojo
        "hurt": Animation(die[:1], fps=1, loop=False),
        "die": Animation(die, fps=5, loop=False),
    }
