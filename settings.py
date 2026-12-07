"""Constantes globales del juego. Todo lo "ajustable" vive aquí."""
from pathlib import Path
import pygame

# --- Rutas -------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
ASSETS = BASE_DIR / "assets"
IMG = ASSETS / "images"
MAPS = ASSETS / "maps"
MUSICA = ASSETS / "audio" / "musica"
SFX = ASSETS / "audio" / "sfx"


def _buscar_tilesheet():
    """Busca tilemap_packed*.png (por si Windows le agregó "(1)" al nombre al descargarlo)."""
    candidatos = sorted((IMG / "tiles").glob("tilemap_packed*.png"))
    return candidatos[0] if candidatos else IMG / "tiles" / "tilemap_packed.png"


TILESHEET = _buscar_tilesheet()

# --- Ventana -----------------------------------------------------------
TITLE = "Escape de las Ruinas"
WIDTH, HEIGHT = 960, 540
FPS = 60

# --- Escala del pixel art ----------------------------------------------
# Tiles 18px, jugador 48x32, enemigos 16px  ->  todo se multiplica por SCALE
SCALE = 3
TILE_SRC = 18
TILE = TILE_SRC * SCALE  # 54 px en pantalla

# --- Física (px de pantalla / segundo) ---------------------------------
GRAVITY = 2400
MAX_FALL = 1100
PLAYER_SPEED = 300
PLAYER_JUMP = 1000
COYOTE_TIME = 0.10  # margen para saltar justo después de salir de una plataforma

# --- Jugador -----------------------------------------------------------
FRAME_W, FRAME_H = 48, 32            # tamaño real (en px de arte) de cada frame
FRAME_ANCHOR = (16, 30)              # punto de los pies dentro del frame
PLAYER_HIT_W, PLAYER_HIT_H = 13, 27  # hitbox en px de arte
PLAYER_MAX_HP = 5
INVULN_MS = 1200                     # invulnerabilidad tras recibir daño
HURT_MS = 350
ATTACK_REACH = 17                    # alcance de la espada (px de arte)

# --- Partida -----------------------------------------------------------
VIDAS_INICIALES = 3
LEVEL_FILES = ["nivel1.tmx", "nivel2.tmx", "nivel3.tmx", "nivel4.tmx", "nivel5.tmx"]

# --- Audio (se podrán cambiar desde el menú de configuración) ----------
VOLUMEN_MUSICA = 0.5
VOLUMEN_SFX = 0.7

# --- Controles (listas para poder remapearlos después) -----------------
CONTROLES = {
    "izquierda": [pygame.K_LEFT, pygame.K_a],
    "derecha": [pygame.K_RIGHT, pygame.K_d],
    "saltar": [pygame.K_SPACE, pygame.K_UP, pygame.K_w],
    "atacar": [pygame.K_j, pygame.K_x],
    "interactuar": [pygame.K_e],
    "pausa": [pygame.K_ESCAPE, pygame.K_p],
}

# --- Colores -----------------------------------------------------------
BLANCO = (255, 255, 255)
NEGRO = (0, 0, 0)
AMARILLO = (255, 220, 90)
ROJO = (230, 70, 70)
