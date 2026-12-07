"""Genera efectos de sonido (assets/audio/sfx) y 4 pistas de música provisionales
(assets/audio/musica) sin necesidad de descargar nada.

Son sonidos sintetizados estilo retro. Cuando encuentres música y efectos que te gusten
más, solo reemplaza los archivos con el MISMO nombre (o cambia la propiedad `musica`
del mapa en Tiled).

Uso (desde la carpeta del proyecto):   python tools/generar_sonidos.py
Requiere numpy:                        pip install numpy
"""
import wave
from pathlib import Path
import numpy as np

SR = 22050
RAIZ = Path(__file__).resolve().parent.parent / "assets" / "audio"
rng = np.random.default_rng(7)


# --------------------------------------------------------------------- síntesis
def _fase(freq):
    return 2 * np.pi * np.cumsum(freq) / SR


def onda(forma, f0, f1=None, dur=0.2, vol=0.5, ataque=0.005, caida=3.0):
    """Tono con barrido de frecuencia f0 -> f1 y envolvente que decae."""
    n = int(SR * dur)
    f1 = f0 if f1 is None else f1
    if forma == "ruido":
        s = rng.uniform(-1, 1, n)
    else:
        fase = _fase(np.linspace(f0, f1, n))
        if forma == "seno":
            s = np.sin(fase)
        elif forma == "cuadrada":
            s = np.sign(np.sin(fase)) * 0.6
        elif forma == "sierra":
            s = 2 * ((fase / (2 * np.pi)) % 1) - 1
        else:  # triangular
            s = 2 * np.abs(2 * ((fase / (2 * np.pi)) % 1) - 1) - 1
    t = np.linspace(0, 1, n)
    env = np.exp(-caida * t)
    na = max(1, int(SR * ataque))
    env[:na] *= np.linspace(0, 1, na)
    return s * env * vol


def silencio(dur):
    return np.zeros(int(SR * dur))


def mezclar(*pistas):
    n = max(len(p) for p in pistas)
    out = np.zeros(n)
    for p in pistas:
        out[: len(p)] += p
    return out


def guardar(ruta, datos):
    datos = np.clip(datos, -1, 1)
    pcm = (datos * 32767 * 0.9).astype(np.int16)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


# --------------------------------------------------------------------- efectos
def viento(dur, vol):
    """Ruido suavizado que sube y baja (soplo de niebla)."""
    n = int(SR * dur)
    r = np.convolve(rng.uniform(-1, 1, n), np.ones(60) / 60, mode="same") * 6
    return r * np.sin(np.linspace(0, np.pi, n)) ** 2 * vol


def efectos(solo=None):
    """Escribe los efectos. Con `solo` (un conjunto de nombres) escribe únicamente esos."""
    cat = np.concatenate
    fx = {
        "salto": onda("cuadrada", 280, 620, 0.13, 0.35, caida=4),
        "ataque": mezclar(onda("ruido", 0, 0, 0.14, 0.25, caida=9),
                          onda("seno", 900, 250, 0.14, 0.3, caida=6)),
        "ataque_enemigo": mezclar(onda("ruido", 0, 0, 0.18, 0.3, caida=7),
                                  onda("sierra", 300, 120, 0.2, 0.3, caida=5)),
        "palanca": cat([onda("cuadrada", 220, 220, 0.05, 0.4, caida=2), onda("cuadrada", 330, 330, 0.09, 0.4, caida=5)]),
        "boton": cat([onda("seno", 500, 500, 0.05, 0.5, caida=1), onda("seno", 760, 760, 0.1, 0.5, caida=5)]),
        "compuerta": mezclar(onda("ruido", 0, 0, 0.55, 0.28, caida=2.5), onda("seno", 90, 60, 0.55, 0.5, caida=2)),
        "resorte": onda("seno", 220, 900, 0.3, 0.55, caida=3),
        "checkpoint": cat([onda("triangular", midi(n), midi(n), d, 0.5, caida=2.5)
                           for n, d in ((72, .09), (79, .09), (84, .28))]),
        "golpe": mezclar(onda("ruido", 0, 0, 0.12, 0.45, caida=10),
                         onda("seno", 160, 70, 0.14, 0.6, caida=7)),
        "dano_jugador": onda("cuadrada", 420, 110, 0.32, 0.45, caida=3),
        "muerte_jugador": onda("sierra", 520, 55, 0.9, 0.45, caida=2.2),
        "muerte_enemigo": mezclar(onda("cuadrada", 440, 90, 0.35, 0.4, caida=4),
                                  onda("ruido", 0, 0, 0.25, 0.25, caida=8)),
        "moneda": cat([onda("cuadrada", 988, 988, 0.07, 0.35, caida=2),
                       onda("cuadrada", 1319, 1319, 0.16, 0.35, caida=5)]),
        "curar": cat([onda("triangular", midi(n), midi(n), 0.09, 0.5, caida=2)
                      for n in (72, 76, 79, 84)]),
        "llave": cat([onda("triangular", midi(n), midi(n), 0.1, 0.5, caida=2)
                      for n in (79, 83, 86)] + [onda("seno", midi(91), midi(91), 0.3, 0.4, caida=5)]),
        "powerup": cat([onda("cuadrada", midi(60 + 3 * i), midi(63 + 3 * i), 0.06, 0.3, caida=1.5)
                        for i in range(8)]),
        "puerta": cat([onda("seno", 110, 55, 0.25, 0.7, caida=5),
                       onda("triangular", midi(72), midi(72), 0.12, 0.4, caida=3),
                       onda("triangular", midi(79), midi(79), 0.25, 0.4, caida=4)]),
        "bloqueado": cat([onda("cuadrada", 160, 160, 0.1, 0.35, caida=2), silencio(0.05),
                          onda("cuadrada", 130, 130, 0.18, 0.35, caida=3)]),
        "disparo": onda("sierra", 900, 280, 0.28, 0.35, caida=4),
        "victoria": cat([onda("cuadrada", midi(n), midi(n), d, 0.35, caida=2.2)
                         for n, d in ((72, .14), (76, .14), (79, .14), (84, .5))]),
        "game_over": cat([onda("sierra", midi(n), midi(n), d, 0.4, caida=2)
                          for n, d in ((67, .3), (63, .3), (60, .3), (55, .9))]),
        "menu": onda("cuadrada", 660, 880, 0.08, 0.3, caida=3),
        # Persecución (lava / niebla)
        "rumor_lava": mezclar(onda("seno", 62, 42, 1.0, 0.7, caida=1.4),
                              onda("ruido", 0, 0, 1.0, 0.10, caida=2.2)),
        "rumor_niebla": viento(1.2, 0.6),
        "alarma": cat([onda("cuadrada", 880, 880, 0.08, 0.3, caida=2), silencio(0.05),
                       onda("cuadrada", 880, 880, 0.08, 0.3, caida=2)]),
    }
    n = 0
    for nombre, datos in fx.items():
        if solo and nombre not in solo:
            continue
        guardar(RAIZ / "sfx" / f"{nombre}.wav", datos)
        n += 1
    print(f"{n} efectos de sonido creados")


# ---------------------------------------------------------------------- música
ESCALAS = {
    "menor": [0, 2, 3, 5, 7, 8, 10],
    "mayor": [0, 2, 4, 5, 7, 9, 11],
    "frigia": [0, 1, 3, 5, 7, 8, 10],
    "pentatonica": [0, 3, 5, 7, 10],
}


def nota_escala(raiz, escala, grado):
    e = ESCALAS[escala]
    return raiz + e[grado % len(e)] + 12 * (grado // len(e))


def pista(nombre, bpm, raiz, escala, progresion, semilla, compases=8):
    r = np.random.default_rng(semilla)
    pulso = 60.0 / bpm
    corchea = pulso / 2
    total = int(SR * pulso * 4 * compases)
    mix = np.zeros(total)

    def poner(snd, t):
        i = int(SR * t)
        j = min(total, i + len(snd))
        mix[i:j] += snd[: j - i]

    melodia = r.integers(0, 7, 8 * compases).tolist()
    grado = 3
    for c in range(compases):
        acorde = progresion[c % len(progresion)]
        t0 = c * pulso * 4
        # bajo (una nota por pulso)
        for b in range(4):
            f = midi(nota_escala(raiz - 12, escala, acorde))
            poner(onda("triangular", f, f, pulso * 0.9, 0.38, caida=2.5), t0 + b * pulso)
        # arpegio rápido con la tríada
        for k in range(8):
            g = acorde + (0, 2, 4, 2)[k % 4]
            f = midi(nota_escala(raiz + 12, escala, g))
            poner(onda("cuadrada", f, f, corchea * 0.8, 0.11, caida=4), t0 + k * corchea)
        # melodía (caminata aleatoria sobre la escala)
        for k in range(8):
            if r.random() < 0.65:
                grado = int(np.clip(grado + r.integers(-2, 3), 0, 9))
                f = midi(nota_escala(raiz + 24, escala, grado))
                poner(onda("seno", f, f, corchea * 1.6, 0.2, caida=3), t0 + k * corchea)
        # hi-hat en contratiempos
        for k in range(8):
            if k % 2 == 1:
                poner(onda("ruido", 0, 0, 0.05, 0.07, caida=14), t0 + k * corchea)
    mix /= max(1.0, np.max(np.abs(mix)) / 0.8)
    guardar(RAIZ / "musica" / f"{nombre}.wav", mix)
    print(f"música: {nombre}.wav  ({len(mix) / SR:.1f} s)")


def musica():
    pista("selva", 96, 57, "pentatonica", [0, 2, 3, 2], 11)
    pista("ruinas", 108, 55, "frigia", [0, 1, 0, 4], 22)
    pista("cueva", 84, 52, "menor", [0, 5, 3, 4], 33)
    pista("cumbre", 120, 59, "mayor", [0, 4, 5, 3], 44)


if __name__ == "__main__":
    efectos()
    musica()
