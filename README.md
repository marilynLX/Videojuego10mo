# Escape de las Ruinas

Plataformas de **escape**: en cada nivel un muro de **lava** o de **niebla** avanza desde la izquierda y hay que llegar a la puerta antes de que te alcance.

## Ejecutar
    pip install -r requirements.txt
    python main.py

## Controles
| Acción | Teclas |
|---|---|
| Mover | Flechas o A / D |
| Saltar | Espacio, W o flecha arriba (suelta antes = salto corto) |
| Atacar | J o X |
| Interactuar (palancas) | E |
| Pausa / tablero | ESC o P  (C = configuración, Q = volver al menú) |
| Pantalla completa | F11 |
| Depurar (colisiones, hitboxes, rutas) | F1 |

Los controles de la tabla son los de fábrica: se pueden cambiar en **Configuración > Controles**.

## Cómo se juega
- 5 niveles, todos con persecución (ver abajo). Los niveles 2, 3 y 4 piden **llave** para abrir la puerta (cógela de camino, sin pararte); los niveles 1 y 5 tienen la puerta libre.
- **Lava** (niveles 2, 3 y 5): si te toca pierdes una vida al instante. **Niebla** (niveles 1 y 4): dentro de ella pierdes 1 de vida por segundo y vas más lento; sal corriendo.
- Arriba al centro hay un **medidor** con los metros (tiles) que te separan del muro; cuando está cerca el borde izquierdo de la pantalla se ilumina y suena una alarma.
- Al llegar a la puerta ganas **+10 puntos por cada metro de ventaja** (máximo 30 m), además del bono del nivel.
- **Moneda** +50 puntos. **Corazón** (botiquín) +1 vida, solo se recoge si te falta vida. **Gema**: espada con doble daño y más alcance 10 s. **Pinchos** y enemigos quitan vida.
- Si mueres, pierdes una vida y reapareces en el **último checkpoint** (la bandera que tocaste) o en el inicio, con 2 s de invulnerabilidad. **El muro se echa atrás** (9 a 11 tiles de ventaja, más en Fácil) para que no te atrape de nuevo al instante; sin checkpoint, el nivel empieza de cero con todo su retraso inicial. El nivel conserva su progreso, pero **la llave que llevabas vuelve a su lugar**. Sin vidas = game over.

## La persecución
| Nivel | Muro | Velocidad (tiles/s) | Ventaja inicial |
|---|---|---|---|
| 1 Selva | Niebla | 2.0 | 7 s |
| 2 Ruinas | Lava | 2.4 | 5 s |
| 3 Cueva | Lava (ilumina la cueva) | 2.4 | 5 s |
| 4 Cumbre | Niebla | 2.6 | 5 s |
| 5 Templo | Lava | 2.8 | 4 s |

Tú corres a 5.5 tiles/s, así que el muro nunca te gana en recta: te alcanza cuando te frenas (compuertas, palancas, plataformas móviles, enemigos, saltos fallidos). La dificultad multiplica la velocidad del muro (Fácil x0.8, Difícil x1.2) y divide su ventaja inicial.
Para ajustar un nivel cambia `persecucion` en `tools/generar_niveles.py` (o las propiedades del mapa en Tiled, ver abajo). Los enemigos siguen ahí como obstáculos: ya no hace falta derrotarlos.

## Escenarios y mecanismos
Cada nivel tiene su propio escenario (propiedad `tema` del mapa): **Selva** (tus capas del bosque), **Ruinas** al atardecer, **Cueva** oscura donde la luz te sigue, **Cumbre** nevada y **Templo** con eclipse. Cada uno trae su cielo, siluetas, partículas (hojas, polvo, esporas, nieve, brasas) y color ambiente.

| Mecanismo | Cómo funciona |
|---|---|
| Palanca | Acércate y presiona E: abre o cierra una compuerta |
| Botón azul | Pisarlo abre una compuerta unos segundos; hay que correr |
| Compuerta | Barrera sólida de 5 tiles (no se puede saltar); no se cierra encima de ti |
| Plataforma móvil | Te arrastra mientras vas encima; sirve para cruzar abismos anchos |
| Resorte | Te lanza ~6.5 tiles de altura hacia tesoros escondidos |
| Checkpoint | Bandera: al tocarla guardas tu punto de reaparición |
| Cartel | Muestra instrucciones al acercarte (tutorial); usa tus teclas actuales |

## Menú de configuración
Se abre desde el menú principal y desde la pausa (tecla C). Se guarda en `config.json`; si lo borras, vuelve a los valores de fábrica.
- **Volumen** de música y de efectos.
- **Resolución** (960x540, 1280x720, 1600x900, 1920x1080) y **pantalla completa**.
- **Dificultad** (se aplica al iniciar o reiniciar un nivel):

| | Vidas | Vida enemigos | Daño enemigos | Velocidad enemigos |
|---|---|---|---|---|
| Fácil | 5 | x0.75 | x0.5 | x0.8 |
| Normal | 3 | x1 | x1 | x1 |
| Difícil | 2 | x1.5 | x1.5 | x1.2 |

- **Controles**: ENTER sobre una acción y luego la tecla nueva. Si repites una tecla, las dos acciones se intercambian. También hay "Restablecer controles".

## Enemigos y patrullajes
| Enemigo | Patrullaje | Notas |
|---|---|---|
| Hongo | A <-> B | da saltitos; ataca si te acercas |
| Araña | A <-> B | rápida, da saltitos; ataca si te acercas |
| Fantasma | Waypoints | vuela y atraviesa paredes; ataca si te acercas |
| Oso | Máquina de estados | patrulla -> persigue -> ataca |
| Nigromante (jefe) | Máquina de estados | patrulla -> alerta -> dispara; se aleja si te acercas |

## Archivos
| Archivo | Para qué sirve |
|---|---|
| `main.py` | Bucle principal, estados, colisiones, items, puertas |
| `settings.py` | Constantes: ventana, escala, física, controles, volumen |
| `game_state.py` | Estado global: vidas, muertes, enemigos, puntaje, tiempo, nivel |
| `player.py` | Jugador: movimiento, ataque, daño, power-up |
| `persecucion.py` | El muro de lava / niebla: avance, contacto, dibujo, reaparición y sonidos |
| `enemies.py` | Los 5 enemigos, sus patrullajes y el proyectil |
| `items.py` | Monedas, corazón, llave, gema |
| `level.py` | Carga de .tmx con pytmx y cámara |
| `fondos.py` | Escenarios por tema: cielo, siluetas, partículas y oscuridad de la cueva |
| `mecanismos.py` | Palancas, botones, compuertas, plataformas móviles, resortes, checkpoints y carteles |
| `animation.py` / `physics.py` | Animaciones y colisión compartida |
| `audio.py` / `ui.py` | Música y sonidos / HUD, tablero y menús |
| `config.py` / `menus.py` | Configuración guardada en config.json / menú de configuración |
| `tools/generar_niveles.py` | Crea nivel1.tmx a nivel5.tmx |
| `tools/generar_sonidos.py` | Crea efectos y música provisional |
| `tools/ayuda_tiles.txt` | Índices de tiles útiles para Tiled |

## Convención de capas en Tiled (igual en los 5 niveles)
- Capas de tiles: cualquier nombre (se dibujan en orden).
- `colisiones`: rectángulos sólidos.  `spawn_jugador`: punto (pies del jugador).  `meta`: rectángulo de la puerta.
- `enemigos`: puntos (pies del enemigo) con propiedades `tipo` (hongo, arana, fantasma, oso, nigromante), `patrulla` (AB, waypoints, estados), `distancia` (tiles), `ruta`, `color`, `hp`, `jefe`.
- `waypoints`: puntos con propiedades `ruta` y `orden` (1, 2, 3...).
- `items`: puntos con propiedad `tipo` (moneda, corazon, llave, gema).
- `peligros`: rectángulos que dañan (pinchos).
- `mecanismos`: objetos con propiedad `tipo`:
  - `palanca` (punto): `objetivo` = clave de la compuerta.
  - `boton` (punto): `objetivo` y `tiempo` (segundos que sigue abierta).
  - `compuerta` (rectángulo, 1 tile de ancho): `clave` y `abierta`.
  - `plataforma` (rectángulo): `eje` (h o v), `distancia` (tiles) y `velocidad` (px/s).
  - `resorte`, `checkpoint` (punto).
  - `cartel` (punto): `texto` (usa `|` para saltos de línea y `{saltar}`, `{atacar}`, `{interactuar}`... para mostrar tus teclas).
- Propiedades del mapa: `nombre`, `musica` (archivo en assets/audio/musica), `meta` (libre, llave, enemigos) y `tema` (selva, ruinas, cueva, cumbre, templo).
- Persecución (propiedades del mapa, opcionales): `persecucion` (`lava` o `niebla`; si falta, el nivel no tiene), `pers_vel` (tiles por segundo), `pers_retraso` (segundos antes de que empiece) y `pers_inicio` (columna donde empieza el frente, por defecto -3).
- Mapas de 10 filas de alto (10 x 54 px = 540 px = alto de la ventana).

## Puntos extra incluidos
- Menú de configuración.
- Cámara que sigue al jugador (mapas de 60 a 100 tiles de ancho).
- Puzzles y mecanismos interactivos: palancas, botones, compuertas y plataformas móviles.
- Tutorial interactivo: carteles contextuales en los primeros niveles.
