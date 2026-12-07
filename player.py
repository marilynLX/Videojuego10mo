"""Jugador: movimiento, salto, ataque con espada, daño y muerte.

Estados de animación: idle, run, jump, attack, hurt, die.
"""
import pygame
from settings import (
    CONTROLES, SCALE, GRAVITY, MAX_FALL, PLAYER_SPEED, PLAYER_JUMP, COYOTE_TIME,
    FRAME_W, FRAME_ANCHOR, PLAYER_HIT_W, PLAYER_HIT_H, PLAYER_MAX_HP,
    INVULN_MS, HURT_MS, ATTACK_REACH,
)


def _presionada(keys, accion):
    return any(keys[k] for k in CONTROLES[accion])


class Player:
    def __init__(self, animaciones, midbottom):
        self.anims = animaciones
        self.rect = pygame.Rect(0, 0, PLAYER_HIT_W * SCALE, PLAYER_HIT_H * SCALE)
        self.max_hp = PLAYER_MAX_HP
        self.attack_id = 0          # sube con cada golpe: un golpe daña a un enemigo una sola vez
        self.eventos = []           # sonidos pendientes ("salto", "ataque", ...) que lee main.py
        self.powerup_t = 0.0        # segundos restantes del power-up
        self.respawn(midbottom)

    # ------------------------------------------------------------------
    def respawn(self, midbottom, curar=True):
        """Coloca al jugador en un punto. curar=False conserva la vida (cambio de nivel)."""
        self.rect.midbottom = midbottom
        self.pos = pygame.Vector2(self.rect.topleft)
        self.vel = pygame.Vector2()
        self.on_ground = False
        self.coyote = 0.0
        self.vel_mult = 1.0    # la niebla lo baja (ver persecucion.py)
        self.facing_right = True
        if curar:
            self.hp = self.max_hp
            self.powerup_t = 0.0
        self.invuln = 0.0      # ms
        self.hurt_t = 0.0      # ms
        self.attacking = False
        self.attack_cd = 0.0
        self.dead = False
        self.dead_t = 0.0
        self.state = None
        self._set_state("idle")

    def _set_state(self, estado):
        if estado != self.state:
            self.state = estado
            self.anims[estado].reset()

    # ------------------------------------------------------------------
    # Entrada
    def handle_event(self, event):
        if self.dead:
            return
        if event.type == pygame.KEYDOWN:
            if event.key in CONTROLES["saltar"]:
                self._saltar()
            elif event.key in CONTROLES["atacar"]:
                self.atacar()
        elif event.type == pygame.KEYUP and event.key in CONTROLES["saltar"]:
            if self.vel.y < -200:          # soltar pronto = salto más corto
                self.vel.y *= 0.5

    def _saltar(self):
        if self.hurt_t > 0:
            return
        if self.on_ground or self.coyote > 0:
            self.vel.y = -PLAYER_JUMP
            self.on_ground = False
            self.coyote = 0.0
            self.eventos.append("salto")

    def atacar(self):
        if self.attacking or self.attack_cd > 0 or self.hurt_t > 0:
            return
        self.attacking = True
        self.attack_id += 1
        self.anims["attack"].reset()
        self.eventos.append("ataque")

    @property
    def attack_rect(self):
        """Zona de daño de la espada (solo en los frames activos del golpe)."""
        if not self.attacking or self.anims["attack"].index < 2:
            return None
        alcance = int(ATTACK_REACH * SCALE * (1.4 if self.powerup_t > 0 else 1.0))
        left = self.rect.right if self.facing_right else self.rect.left - alcance
        return pygame.Rect(left, self.rect.top + 3 * SCALE, alcance, 20 * SCALE)

    @property
    def dano_ataque(self):
        return 2 if self.powerup_t > 0 else 1

    def curar(self, cantidad=1):
        """Devuelve True si realmente recuperó vida."""
        if self.dead or self.hp >= self.max_hp:
            return False
        self.hp = min(self.max_hp, self.hp + cantidad)
        return True

    def dar_powerup(self, segundos):
        self.powerup_t = segundos

    # ------------------------------------------------------------------
    # Daño
    def recibir_dano(self, cantidad, origen_x):
        """Devuelve True si el golpe cuenta (no está invulnerable ni muerto)."""
        if self.invuln > 0 or self.dead:
            return False
        self.hp -= cantidad
        self.attacking = False
        self.invuln = INVULN_MS
        self.hurt_t = HURT_MS
        empuje = 1 if self.rect.centerx >= origen_x else -1
        self.vel.x = 380 * empuje
        self.vel.y = -420
        self.on_ground = False
        if self.hp <= 0:
            self.hp = 0
            self.morir()
        else:
            self.eventos.append("dano_jugador")
        return True

    def dano_ambiental(self, cantidad, invuln_ms=500):
        """Daño del entorno (niebla): sin empuje ni aturdimiento. Devuelve True si cuenta."""
        if self.invuln > 0 or self.dead:
            return False
        self.hp -= cantidad
        self.invuln = invuln_ms
        if self.hp <= 0:
            self.hp = 0
            self.morir()
        else:
            self.eventos.append("dano_jugador")
        return True

    def morir(self):
        self.dead = True
        self.attacking = False
        self.dead_t = 0.0
        self.vel.x = 0
        self.eventos.append("muerte_jugador")
        self._set_state("die")

    @property
    def muerte_terminada(self):
        return self.dead and self.anims["die"].finished and self.dead_t > 0.9

    # ------------------------------------------------------------------
    def update(self, dt, keys, solidos):
        # Temporizadores
        self.invuln = max(0.0, self.invuln - dt * 1000)
        self.hurt_t = max(0.0, self.hurt_t - dt * 1000)
        self.attack_cd = max(0.0, self.attack_cd - dt)
        self.powerup_t = max(0.0, self.powerup_t - dt)
        if self.dead:
            self.dead_t += dt

        # Movimiento horizontal
        if self.dead:
            self.vel.x = 0
        elif self.hurt_t > 0:
            self.vel.x -= self.vel.x * min(1.0, 8 * dt)   # el empuje se va frenando
        else:
            direccion = _presionada(keys, "derecha") - _presionada(keys, "izquierda")
            velocidad = PLAYER_SPEED * (0.5 if self.attacking else 1.0) * self.vel_mult
            self.vel.x = direccion * velocidad
            if direccion and not self.attacking:
                self.facing_right = direccion > 0

        # Gravedad
        self.vel.y = min(self.vel.y + GRAVITY * dt, MAX_FALL)

        self._mover_y_colisionar(dt, solidos)
        self.coyote = COYOTE_TIME if self.on_ground else max(0.0, self.coyote - dt)

        # Ataque: termina cuando acaba la animación
        if self.attacking and self.anims["attack"].finished:
            self.attacking = False
            self.attack_cd = 0.15

        self._elegir_estado()
        self._animar(dt)

    def _mover_y_colisionar(self, dt, solidos):
        # Eje X
        self.pos.x += self.vel.x * dt
        self.rect.x = round(self.pos.x)
        for s in solidos:
            if self.rect.colliderect(s):
                if self.vel.x > 0:
                    self.rect.right = s.left
                elif self.vel.x < 0:
                    self.rect.left = s.right
                self.pos.x = self.rect.x
        # Eje Y
        self.pos.y += self.vel.y * dt
        self.rect.y = round(self.pos.y)
        self.on_ground = False
        for s in solidos:
            if self.rect.colliderect(s):
                if self.vel.y > 0:
                    self.rect.bottom = s.top
                    self.on_ground = True
                elif self.vel.y < 0:
                    self.rect.top = s.bottom
                self.vel.y = 0
                self.pos.y = self.rect.y

    # ------------------------------------------------------------------
    def _elegir_estado(self):
        if self.dead:
            self._set_state("die")
        elif self.hurt_t > 0:
            self._set_state("hurt")
        elif self.attacking:
            self._set_state("attack")
        elif not self.on_ground:
            self._set_state("jump")
        elif abs(self.vel.x) > 10:
            self._set_state("run")
        else:
            self._set_state("idle")

    def _animar(self, dt):
        anim = self.anims[self.state]
        if self.state == "jump":
            # frame según la velocidad vertical: subiendo / cima / cayendo
            anim.index = 0 if self.vel.y < -250 else (1 if self.vel.y < 200 else 2)
        else:
            anim.update(dt)

    # ------------------------------------------------------------------
    def draw(self, surface, cam):
        anim = self.anims[self.state]
        img = anim.image(self.facing_right)
        if self.hurt_t > 0:
            img = img.copy()
            img.fill((200, 0, 0), special_flags=pygame.BLEND_RGB_ADD)   # destello rojo
        elif self.invuln > 0 and not self.dead and (int(self.invuln) // 100) % 2:
            return                                                       # parpadeo
        elif self.powerup_t > 0 and int(self.powerup_t * 6) % 2 == 0:
            img = img.copy()
            img.fill((70, 55, 0), special_flags=pygame.BLEND_RGB_ADD)    # brillo dorado
        ancla_x = FRAME_ANCHOR[0] if self.facing_right else FRAME_W - FRAME_ANCHOR[0]
        x = self.rect.centerx - ancla_x * SCALE - cam[0]
        y = self.rect.bottom - FRAME_ANCHOR[1] * SCALE - cam[1]
        surface.blit(img, (x, y))
