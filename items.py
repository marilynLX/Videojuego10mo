"""Objetos recolectables.

  moneda ... +50 puntos
  corazon .. botiquín: recupera 1 de vida (solo se recoge si te falta vida)
  llave .... se acumula; abre la puerta de los niveles que la piden (se gasta al usarla)
  gema ..... power-up: espada con doble daño y más alcance durante unos segundos

En Tiled: capa `items`, objetos punto con la propiedad `tipo`.
"""
import math
import pygame
from settings import IMG, SCALE, TILE, TILESHEET

TILES = {"moneda": 151, "corazon": 44, "llave": 27, "gema": 67}
POWERUP_SEGUNDOS = 10


def cargar_imagenes_items():
    hoja = pygame.image.load(str(TILESHEET)).convert_alpha()
    imgs = {}
    for tipo, indice in TILES.items():
        col, fila = indice % 20, indice // 20
        t = hoja.subsurface(pygame.Rect(col * 18, fila * 18, 18, 18)).copy()
        imgs[tipo] = pygame.transform.scale(t, (TILE, TILE))
    return imgs


class Item:
    def __init__(self, tipo, centro, imagen, fase=0.0):
        self.tipo = tipo
        self.img = imagen
        self.rect = pygame.Rect(0, 0, TILE - 14, TILE - 14)
        self.rect.center = centro
        self.fase = fase

    def draw(self, surface, t, cam):
        flota = math.sin(t * 3 + self.fase) * 4
        r = self.img.get_rect(center=(self.rect.centerx, self.rect.centery + flota))
        surface.blit(self.img, (r.x - cam[0], r.y - cam[1]))
