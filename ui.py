"""HUD en pantalla y tablero de estadísticas (pausa, game over, victoria)."""
import pygame
from settings import WIDTH, HEIGHT, BLANCO, AMARILLO, ROJO, TILESHEET, TITLE


class UI:
    def __init__(self):
        self.f_peq = pygame.font.Font(None, 26)
        self.f_med = pygame.font.Font(None, 36)
        self.f_gran = pygame.font.Font(None, 72)
        hoja = pygame.image.load(str(TILESHEET)).convert_alpha()
        self.corazon_lleno = self._tile(hoja, 44)
        self.corazon_vacio = self._tile(hoja, 46)
        self.icono_llave = self._tile(hoja, 27, 32)
        self.icono_gema = self._tile(hoja, 67, 32)

    @staticmethod
    def _tile(hoja, indice, tam=36):
        col, fila = indice % 20, indice // 20
        t = hoja.subsurface(pygame.Rect(col * 18, fila * 18, 18, 18)).copy()
        return pygame.transform.scale(t, (tam, tam))

    # ------------------------------------------------------------------
    def texto(self, surface, txt, pos, fuente=None, color=BLANCO, centrado=False, derecha=False):
        fuente = fuente or self.f_peq
        sombra = fuente.render(txt, True, (0, 0, 0))
        img = fuente.render(txt, True, color)
        rect = img.get_rect()
        if centrado:
            rect.center = pos
        elif derecha:
            rect.topright = pos
        else:
            rect.topleft = pos
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)):      # contorno
            surface.blit(sombra, rect.move(dx, dy))
        surface.blit(img, rect)

    # ------------------------------------------------------------------
    def hud(self, surface, jugador, gs, nombre_nivel="", mostrar_enemigos=False):
        for i in range(jugador.max_hp):
            img = self.corazon_lleno if i < jugador.hp else self.corazon_vacio
            surface.blit(img, (12 + i * 38, 10))
        self.texto(surface, f"Vidas x{max(gs.vidas, 0)}", (14, 52))
        y = 78
        if gs.llaves > 0:
            surface.blit(self.icono_llave, (12, y))
            self.texto(surface, f"x{gs.llaves}", (48, y + 6), self.f_med, AMARILLO)
            y += 36
        if jugador.powerup_t > 0:
            surface.blit(self.icono_gema, (12, y))
            self.texto(surface, f"{jugador.powerup_t:.0f}s", (48, y + 6), self.f_med, (120, 220, 255))

        titulo = f"Nivel {gs.nivel_actual}" + (f" - {nombre_nivel}" if nombre_nivel else "")
        self.texto(surface, titulo, (WIDTH - 14, 10), self.f_med, AMARILLO, derecha=True)
        self.texto(surface, f"Puntaje {gs.puntaje}", (WIDTH - 14, 44), derecha=True)
        self.texto(surface, f"Tiempo {gs.tiempo_texto}", (WIDTH - 14, 66), derecha=True)
        if mostrar_enemigos:
            self.texto(surface, f"Enemigos {gs.enemigos_restantes}", (WIDTH - 14, 88), derecha=True)

    def alerta(self, surface, nombre, metros, espera, t, mortal=True):
        """Medidor de la persecución (arriba al centro): a cuántos metros viene el muro."""
        ancho, alto = 300, 14
        barra = pygame.Rect(0, 0, ancho, alto)
        barra.midtop = (WIDTH // 2, 36)
        if espera > 0:
            texto, fraccion, color = f"{nombre} despierta en {espera:.0f} s", 1.0, (150, 220, 150)
        else:
            metros = max(0.0, metros)
            fraccion = min(1.0, metros / 14)
            texto = f"{nombre} a {metros:.0f} m"
            color = BLANCO if metros > 9 else (AMARILLO if metros > 4 else ROJO)
            if metros <= 3 and int(t * 6) % 2:
                color = BLANCO                              # parpadea cuando está encima
        self.texto(surface, texto, (barra.centerx, barra.top - 14), self.f_peq, color, centrado=True)
        pygame.draw.rect(surface, (20, 20, 28), barra, border_radius=5)
        if fraccion > 0:
            pygame.draw.rect(surface, color, (barra.x, barra.y, round(ancho * fraccion), alto), border_radius=5)
        pygame.draw.rect(surface, BLANCO, barra, 2, border_radius=5)

    def barra_jefe(self, surface, nombre, hp, hp_max):
        ancho, alto = 420, 18
        r = pygame.Rect(0, 0, ancho, alto)
        r.midtop = (WIDTH // 2, HEIGHT - 44)
        self.texto(surface, nombre, (r.centerx, r.top - 14), self.f_peq, centrado=True)
        pygame.draw.rect(surface, (30, 0, 0), r, border_radius=4)
        pygame.draw.rect(surface, (200, 50, 70),
                         (r.x, r.y, round(ancho * hp / max(1, hp_max)), alto), border_radius=4)
        pygame.draw.rect(surface, BLANCO, r, 2, border_radius=4)

    def mensaje(self, surface, texto):
        self.texto(surface, texto, (WIDTH // 2, 150), self.f_med, AMARILLO, centrado=True)

    def cartel(self, surface, texto):
        """Globo de texto de un cartel (tutorial contextual). `|` separa las líneas."""
        lineas = texto.split("|")
        ancho = max(self.f_med.size(l)[0] for l in lineas) + 48
        alto = 22 + 34 * len(lineas)
        r = pygame.Rect(0, 0, ancho, alto)
        r.midbottom = (WIDTH // 2, HEIGHT - 20)
        fondo = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.rect(fondo, (20, 26, 38, 215), fondo.get_rect(), border_radius=10)
        pygame.draw.rect(fondo, (255, 220, 90, 255), fondo.get_rect(), 2, border_radius=10)
        surface.blit(fondo, r)
        for i, linea in enumerate(lineas):
            self.texto(surface, linea.strip(), (r.centerx, r.top + 28 + i * 34), self.f_med, centrado=True)

    def pista(self, surface, texto, pos):
        """Texto corto flotando sobre un objeto (por ejemplo "E" sobre una palanca)."""
        self.texto(surface, texto, pos, self.f_med, AMARILLO, centrado=True)

    # ------------------------------------------------------------------
    def tablero(self, surface, gs, titulo, color_titulo=BLANCO, pie=""):
        velo = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        velo.fill((0, 0, 0, 170))
        surface.blit(velo, (0, 0))

        panel = pygame.Rect(0, 0, 520, 400)
        panel.center = (WIDTH // 2, HEIGHT // 2)
        pygame.draw.rect(surface, (28, 34, 44), panel, border_radius=12)
        pygame.draw.rect(surface, (120, 150, 170), panel, 3, border_radius=12)

        self.texto(surface, titulo, (panel.centerx, panel.top + 48), self.f_gran,
                   color_titulo, centrado=True)
        y = panel.top + 100
        for etiqueta, valor in gs.filas_tablero():
            self.texto(surface, etiqueta, (panel.left + 40, y), self.f_med)
            self.texto(surface, valor, (panel.right - 40, y), self.f_med, AMARILLO, derecha=True)
            y += 38
        if pie:
            self.texto(surface, pie, (panel.centerx, panel.bottom - 28), self.f_peq,
                       (190, 200, 210), centrado=True)

    def menu(self, surface, opciones, indice):
        velo = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        velo.fill((0, 0, 0, 90))
        surface.blit(velo, (0, 0))
        self.texto(surface, TITLE.upper(), (WIDTH // 2, 130), self.f_gran, AMARILLO, centrado=True)
        for i, opcion in enumerate(opciones):
            activa = i == indice
            texto = f"> {opcion} <" if activa else opcion
            self.texto(surface, texto, (WIDTH // 2, 255 + i * 46), self.f_med,
                       AMARILLO if activa else BLANCO, centrado=True)
        ayuda = [
            "Flechas arriba/abajo y ENTER para elegir",
            "En partida: mover con flechas o A/D - saltar con ESPACIO - atacar con J o X - pausa con ESC",
        ]
        for i, linea in enumerate(ayuda):
            self.texto(surface, linea, (WIDTH // 2, 430 + i * 26), centrado=True)

    def lista(self, surface, titulo, filas, indice, pie="", aviso=""):
        """Panel con filas (etiqueta, valor, tipo). tipo 'sel' muestra flechas < valor >."""
        velo = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        velo.fill((0, 0, 0, 180))
        surface.blit(velo, (0, 0))
        panel = pygame.Rect(0, 0, 680, min(HEIGHT - 20, 150 + 42 * len(filas)))
        panel.center = (WIDTH // 2, HEIGHT // 2)
        pygame.draw.rect(surface, (28, 34, 44), panel, border_radius=12)
        pygame.draw.rect(surface, (120, 150, 170), panel, 3, border_radius=12)
        self.texto(surface, titulo, (panel.centerx, panel.top + 42), self.f_gran, centrado=True)
        y = panel.top + 88
        for i, (etiqueta, valor, tipo) in enumerate(filas):
            fila = pygame.Rect(panel.left + 24, y, panel.width - 48, 38)
            if i == indice:
                pygame.draw.rect(surface, (60, 84, 116), fila, border_radius=8)
            color = AMARILLO if i == indice else BLANCO
            self.texto(surface, etiqueta, (fila.left + 14, fila.top + 8), self.f_med, color)
            if valor:
                txt = f"<  {valor}  >" if (tipo == "sel" and i == indice) else valor
                self.texto(surface, txt, (fila.right - 14, fila.top + 8), self.f_med, color, derecha=True)
            y += 42
        if aviso:
            self.texto(surface, aviso, (panel.centerx, panel.bottom - 56), self.f_peq,
                       (255, 200, 120), centrado=True)
        if pie:
            self.texto(surface, pie, (panel.centerx, panel.bottom - 26), self.f_peq,
                       (190, 200, 210), centrado=True)
