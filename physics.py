"""Colisión compartida: mueve un rect contra los sólidos del nivel (ejes separados)."""


def mover_colisionar(rect, pos, vel, dt, solidos):
    """Avanza rect según vel. `pos` es un Vector2 con la posición real (decimales).

    Devuelve (en_suelo, choco_pared).
    """
    choco = False
    pos.x += vel.x * dt
    rect.x = round(pos.x)
    for s in solidos:
        if rect.colliderect(s):
            if vel.x > 0:
                rect.right = s.left
            elif vel.x < 0:
                rect.left = s.right
            pos.x = rect.x
            choco = True
    pos.y += vel.y * dt
    rect.y = round(pos.y)
    suelo = False
    for s in solidos:
        if rect.colliderect(s):
            if vel.y > 0:
                rect.bottom = s.top
                suelo = True
            elif vel.y < 0:
                rect.top = s.bottom
            vel.y = 0
            pos.y = rect.y
    return suelo, choco
