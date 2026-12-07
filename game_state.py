"""Estado global de la partida: vidas, muertes, enemigos, puntaje, tiempo y nivel."""
from config import config


class GameState:
    def __init__(self):
        self.reset()

    def reset(self):
        self.vidas = config.mult["vidas"]       # depende de la dificultad elegida
        self.muertes = 0
        self.enemigos_restantes = 0
        self.enemigos_eliminados = 0
        self.puntaje = 0
        self.tiempo_ms = 0
        self.nivel_actual = 1
        self.llaves = 0

    # --- Acciones ---
    def sumar_puntos(self, cantidad):
        self.puntaje += cantidad

    def enemigo_eliminado(self, puntos=100):
        self.enemigos_restantes = max(0, self.enemigos_restantes - 1)
        self.enemigos_eliminados += 1
        self.sumar_puntos(puntos)

    def registrar_muerte(self):
        """Suma una muerte y quita una vida. Devuelve True si ya es game over."""
        self.muertes += 1
        self.vidas -= 1
        return self.vidas <= 0

    def actualizar_tiempo(self, dt_ms):
        self.tiempo_ms += dt_ms

    # --- Presentación ---
    @property
    def tiempo_texto(self):
        total = int(self.tiempo_ms // 1000)
        return f"{total // 60:02d}:{total % 60:02d}"

    def filas_tablero(self):
        """Lista (etiqueta, valor) para el tablero de pausa / game over / victoria."""
        return [
            ("Nivel", f"{self.nivel_actual}"),
            ("Puntaje", f"{self.puntaje}"),
            ("Tiempo", self.tiempo_texto),
            ("Vidas", f"{max(self.vidas, 0)}"),
            ("Muertes", f"{self.muertes}"),
            ("Enemigos eliminados", f"{self.enemigos_eliminados}"),
        ]
