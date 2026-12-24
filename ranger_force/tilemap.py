"""Carte de tuiles et physique des personnages."""

from .settings import TILE, ROWS

EMPTY, SOLID, PLATFORM = 0, 1, 2


class TileMap:
    def __init__(self, cols, rows=ROWS):
        self.cols, self.rows = cols, rows
        self.cells = [[EMPTY] * rows for _ in range(cols)]

    def get(self, c, r):
        if 0 <= c < self.cols and 0 <= r < self.rows:
            return self.cells[c][r]
        return EMPTY

    def set(self, c, r, v):
        if 0 <= c < self.cols and 0 <= r < self.rows:
            self.cells[c][r] = v

    def solid_at(self, c, r):
        return self.get(c, r) == SOLID

    def platform_at(self, c, r):
        return self.get(c, r) == PLATFORM

    def surface_row(self, c, r0=0, r1=None):
        """Premiere ligne pleine (sol ou plateforme) d'une colonne."""
        r1 = self.rows if r1 is None else r1
        for r in range(r0, r1):
            if self.cells[c][r] in (SOLID, PLATFORM):
                return r
        return None

    def solid_in_rect(self, x, y, w, h):
        c0 = int(x) // TILE
        c1 = int(x + w - 0.001) // TILE
        r0 = int(y) // TILE
        r1 = int(y + h - 0.001) // TILE
        for c in range(c0, c1 + 1):
            for r in range(r0, r1 + 1):
                if self.solid_at(c, r):
                    return True
        return False


def move_actor(a, tmap, dt, drop=False):
    """Deplace un acteur (x, y, w, h, vx, vy) et resout les collisions.

    Les plateformes sont traversables par le bas ; `drop=True` les ignore.
    Met a jour a.on_ground.
    """
    a.on_ground = False

    # --- axe X
    dx = a.vx * dt
    if dx != 0.0:
        a.x += dx
        r0 = int(a.y) // TILE
        r1 = int(a.y + a.h - 0.001) // TILE
        if dx > 0:
            c = int(a.x + a.w - 0.001) // TILE
            for r in range(r0, r1 + 1):
                if tmap.solid_at(c, r):
                    a.x = c * TILE - a.w
                    a.vx = 0.0
                    break
        else:
            c = int(a.x) // TILE
            for r in range(r0, r1 + 1):
                if tmap.solid_at(c, r):
                    a.x = (c + 1) * TILE
                    a.vx = 0.0
                    break

    # --- axe Y
    prev_bottom = a.y + a.h
    dy = a.vy * dt
    a.y += dy
    c0 = int(a.x + 0.001) // TILE
    c1 = int(a.x + a.w - 0.001) // TILE
    if dy >= 0:
        r = int(a.y + a.h - 0.001) // TILE
        landed = False
        for c in range(c0, c1 + 1):
            if tmap.solid_at(c, r):
                a.y = r * TILE - a.h
                a.vy = 0.0
                landed = True
                break
        if not landed and not drop:
            top = r * TILE
            if prev_bottom <= top + 0.01:
                for c in range(c0, c1 + 1):
                    if tmap.platform_at(c, r):
                        a.y = top - a.h
                        a.vy = 0.0
                        landed = True
                        break
        a.on_ground = landed
    else:
        r = int(a.y) // TILE
        for c in range(c0, c1 + 1):
            if tmap.solid_at(c, r):
                a.y = (r + 1) * TILE
                a.vy = 0.0
                break


class Actor:
    __slots__ = ("x", "y", "w", "h", "vx", "vy", "on_ground", "facing")

    def __init__(self, x, y, w, h):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.facing = 1

    @property
    def cx(self):
        return self.x + self.w * 0.5

    @property
    def cy(self):
        return self.y + self.h * 0.5

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def rect(self):
        return (self.x, self.y, self.w, self.h)


def overlaps(a, b):
    """a et b : objets avec .x .y .w .h"""
    return (a.x < b.x + b.w and a.x + a.w > b.x and
            a.y < b.y + b.h and a.y + a.h > b.y)


def rects_overlap(ax, ay, aw, ah, bx, by, bw, bh):
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by
