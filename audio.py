"""Música de fondo y efectos de sonido. Si no hay tarjeta de sonido, el juego sigue en silencio."""
import pygame
from settings import MUSICA, SFX, VOLUMEN_MUSICA, VOLUMEN_SFX


class Audio:
    def __init__(self):
        self.activo = True
        try:
            pygame.mixer.init()
        except pygame.error:
            self.activo = False
        self.vol_musica = VOLUMEN_MUSICA
        self.vol_sfx = VOLUMEN_SFX
        self.sonidos = {}
        self.musica_actual = None
        if self.activo:
            for archivo in SFX.glob("*.wav"):
                try:
                    self.sonidos[archivo.stem] = pygame.mixer.Sound(str(archivo))
                except pygame.error:
                    pass

    def sfx(self, nombre):
        s = self.sonidos.get(nombre)
        if s:
            s.set_volume(self.vol_sfx)
            s.play()

    def musica(self, nombre):
        """Reproduce en bucle la pista `nombre` (archivo dentro de assets/audio/musica)."""
        if not self.activo or not nombre or nombre == self.musica_actual:
            return
        ruta = MUSICA / nombre
        if not ruta.exists():
            return
        try:
            pygame.mixer.music.load(str(ruta))
            pygame.mixer.music.set_volume(self.vol_musica)
            pygame.mixer.music.play(-1)
            self.musica_actual = nombre
        except pygame.error:
            pass

    def detener_musica(self):
        if self.activo:
            pygame.mixer.music.stop()
        self.musica_actual = None

    def set_vol_musica(self, v):
        self.vol_musica = max(0.0, min(1.0, v))
        if self.activo:
            pygame.mixer.music.set_volume(self.vol_musica)

    def set_vol_sfx(self, v):
        self.vol_sfx = max(0.0, min(1.0, v))
