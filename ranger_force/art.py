"""Graphismes procéduraux : thèmes, fonds parallaxe, tuiles et personnages.

Tout est dessiné par code (aucune image externe). Résolution virtuelle 512x288.
"""

import math
import random

import pygame

from .settings import TILE, VW, VH
from .pixelfont import draw_text
from .tilemap import SOLID, PLATFORM

THEMES = {
    "jungle": {
        "sky": [(24, 18, 64), (92, 42, 104), (212, 98, 84), (250, 172, 92)],
        "ground": (104, 72, 44), "ground_dark": (76, 50, 30), "ground_hi": (130, 94, 58),
        "top": (86, 176, 70), "top_hi": (156, 224, 104), "top_dark": (46, 112, 50), "grass": True,
        "platform": (168, 122, 62), "platform_dark": (108, 72, 36), "platform_hi": (214, 172, 102),
    },
    "base": {
        "sky": [(6, 10, 30), (14, 24, 58), (30, 48, 94), (76, 100, 142)],
        "ground": (44, 56, 78), "ground_dark": (28, 36, 54), "ground_hi": (66, 84, 110),
        "top": (132, 144, 164), "top_hi": (196, 206, 222), "top_dark": (70, 82, 102), "grass": False,
        "platform": (104, 118, 142), "platform_dark": (52, 62, 82), "platform_hi": (172, 184, 204),
    },
    "omega": {
        "sky": [(16, 6, 16), (60, 12, 26), (140, 32, 30), (226, 96, 40)],
        "ground": (52, 38, 54), "ground_dark": (32, 22, 36), "ground_hi": (84, 60, 76),
        "top": (206, 70, 52), "top_hi": (255, 150, 90), "top_dark": (120, 34, 34), "grass": False,
        "platform": (150, 62, 62), "platform_dark": (84, 30, 38), "platform_hi": (236, 120, 92),
    },
}

_theme_cache = {}


# --------------------------------------------------------------------------
# Fonds
# --------------------------------------------------------------------------

def _vgrad(surf, colors):
    h = surf.get_height()
    w = surf.get_width()
    n = len(colors) - 1
    for y in range(h):
        t = y / (h - 1) * n
        i = min(n - 1, int(t))
        f = t - i
        c0, c1 = colors[i], colors[i + 1]
        col = (int(c0[0] + (c1[0] - c0[0]) * f), int(c0[1] + (c1[1] - c0[1]) * f),
               int(c0[2] + (c1[2] - c0[2]) * f))
        pygame.draw.line(surf, col, (0, y), (w, y))


def _ridge(surf, rng, base, amp, color, step=24, jag=0.0):
    w = surf.get_width()
    pts = []
    n = w // step
    hs = [rng.uniform(0.0, 1.0) for _ in range(n + 1)]
    hs[-1] = hs[0]
    for i in range(n + 1):
        x = i * step
        y = base - hs[i] * amp
        if jag and i < n:
            y += rng.uniform(-jag, jag)
        pts.append((x, y))
    pts += [(w, surf.get_height()), (0, surf.get_height())]
    pygame.draw.polygon(surf, color, pts)


def _make_sky(name, t):
    sky = pygame.Surface((VW, VH))
    _vgrad(sky, t["sky"])
    rng = random.Random(101)
    if name == "jungle":
        for _ in range(26):
            x, y = rng.randrange(0, VW), rng.randrange(0, 110)
            sky.set_at((x, y), (255, 232, 200))
        pygame.draw.circle(sky, (255, 196, 110), (378, 152), 36)
        pygame.draw.circle(sky, (255, 228, 156), (378, 152), 28)
        for i in range(5):
            y = 120 + i * 16
            x = (i * 173) % VW
            pygame.draw.rect(sky, (255, 160, 110), (x, y, 110 - i * 8, 2))
        # oiseaux
        for bx, by in ((90, 60), (120, 48), (300, 40)):
            pygame.draw.lines(sky, (54, 30, 60), False, [(bx - 4, by), (bx, by - 2), (bx + 4, by)], 1)
    elif name == "base":
        for _ in range(90):
            x, y = rng.randrange(0, VW), rng.randrange(0, 170)
            c = rng.randint(170, 255)
            sky.set_at((x, y), (c, c, min(255, c + 10)))
        pygame.draw.circle(sky, (214, 222, 238), (404, 52), 20)
        pygame.draw.circle(sky, (176, 188, 214), (398, 46), 4)
        pygame.draw.circle(sky, (176, 188, 214), (410, 58), 3)
        pygame.draw.circle(sky, (176, 188, 214), (406, 42), 2)
    else:
        for _ in range(18):
            x, y = rng.randrange(0, VW), rng.randrange(0, 90)
            sky.set_at((x, y), (255, 180, 120))
        pygame.draw.circle(sky, (255, 110, 54), (128, 140), 30)
        pygame.draw.circle(sky, (255, 176, 90), (128, 140), 22)
        for i in range(4):
            x = (i * 151 + 30) % VW
            pygame.draw.rect(sky, (160, 46, 40), (x, 150 + i * 12, 130, 3))
    return sky


def _layer(w=1024, h=VH):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def _make_jungle_layers():
    rng = random.Random(7)
    far = _layer()
    _ridge(far, rng, 196, 56, (116, 84, 156), step=32, jag=6)
    _ridge(far, rng, 214, 40, (84, 64, 130), step=24, jag=4)
    mid = _layer()
    x = 0
    while x < 1040:
        tw = rng.randint(4, 8)
        th = rng.randint(46, 98)
        base = 252
        pygame.draw.rect(mid, (42, 62, 96), (x, base - th * 0.55, tw, th * 0.5))
        top_y = base - th
        for dx, dy, r in ((-14, 8, 18), (10, 2, 22), (30, 12, 16), (-2, -14, 16)):
            pygame.draw.circle(mid, (42, 62, 96), (x + dx + 4, top_y + dy + 12), r)
        x += rng.randint(34, 62)
    pygame.draw.rect(mid, (42, 62, 96), (0, 236, 1024, 60))
    near = _layer()
    x = -10
    while x < 1040:
        r = rng.randint(16, 30)
        pygame.draw.circle(near, (20, 46, 50), (x, 286), r)
        pygame.draw.circle(near, (16, 38, 44), (x + r, 296), r - 4)
        x += rng.randint(26, 54)
    for px in range(40, 1024, 120):
        pygame.draw.line(near, (20, 46, 50), (px, 288), (px - 16 + (px % 7), 246), 3)
        pygame.draw.line(near, (20, 46, 50), (px, 288), (px + 18, 250), 3)
    return [(far, 0.12), (mid, 0.30), (near, 0.55)]


def _make_base_layers():
    rng = random.Random(21)
    far = _layer()
    x = 0
    while x < 1030:
        bw = rng.randint(20, 46)
        bh = rng.randint(40, 130)
        pygame.draw.rect(far, (22, 34, 70), (x, 232 - bh, bw, bh + 56))
        if rng.random() < 0.4:
            pygame.draw.line(far, (22, 34, 70), (x + bw // 2, 232 - bh), (x + bw // 2, 232 - bh - 22), 2)
        x += bw + rng.randint(6, 20)
    mid = _layer()
    x = 0
    while x < 1040:
        bw = rng.randint(48, 86)
        bh = rng.randint(58, 128)
        top = 240 - bh
        pygame.draw.rect(mid, (16, 26, 52), (x, top, bw, bh + 48))
        pygame.draw.rect(mid, (26, 40, 74), (x, top, bw, 4))
        for wy in range(top + 12, top + bh - 8, 16):
            for wx in range(x + 8, x + bw - 8, 12):
                if rng.random() < 0.55:
                    col = (255, 206, 96) if rng.random() < 0.7 else (120, 190, 230)
                    mid.fill(col, (wx, wy, 4, 5))
        if rng.random() < 0.35:
            ax = x + bw - 12
            pygame.draw.line(mid, (16, 26, 52), (ax, top), (ax, top - 26), 2)
            pygame.draw.circle(mid, (255, 80, 70), (ax, top - 27), 2)
        x += bw + rng.randint(24, 56)
    # projecteurs
    for px in (150, 520, 840):
        pygame.draw.polygon(mid, (30, 46, 84), [(px, 250), (px + 90, 60), (px + 150, 60)])
    near = _layer()
    x = 0
    while x < 1040:
        for i in range(6):
            pygame.draw.rect(near, (10, 16, 34), (x + i * 14, 246, 3, 30))
        pygame.draw.rect(near, (10, 16, 34), (x, 250, 74, 3))
        pygame.draw.rect(near, (10, 16, 34), (x, 262, 74, 2))
        cw = rng.randint(14, 20)
        pygame.draw.rect(near, (12, 18, 38), (x + 30, 270 - cw, cw, cw + 8))
        x += 88
    return [(far, 0.12), (mid, 0.30), (near, 0.55)]


def _make_omega_layers():
    rng = random.Random(31)
    far = _layer()
    _ridge(far, rng, 204, 64, (92, 26, 40), step=28, jag=8)
    _ridge(far, rng, 222, 44, (62, 20, 34), step=20, jag=5)
    mid = _layer()
    x = 0
    while x < 1040:
        bw = rng.randint(36, 70)
        bh = rng.randint(40, 96)
        top = 244 - bh
        pygame.draw.rect(mid, (34, 16, 30), (x, top, bw, bh + 44))
        if rng.random() < 0.7:
            cx = x + rng.randint(6, bw - 10)
            ch = rng.randint(30, 64)
            pygame.draw.rect(mid, (34, 16, 30), (cx, top - ch, 8, ch))
            pygame.draw.rect(mid, (90, 30, 34), (cx, top - ch, 8, 3))
        for wy in range(top + 10, top + bh - 6, 14):
            for wx in range(x + 8, x + bw - 8, 14):
                if rng.random() < 0.3:
                    mid.fill((255, 96, 60), (wx, wy, 5, 3))
        pygame.draw.rect(mid, (72, 24, 36), (x, top + bh - 10, bw, 3))
        x += bw + rng.randint(10, 30)
    near = _layer()
    for px in range(0, 1040, 96):
        pygame.draw.rect(near, (18, 10, 22), (px, 262, 96, 8))
        pygame.draw.rect(near, (40, 20, 34), (px + 8, 256, 10, 32))
        pygame.draw.rect(near, (18, 10, 22), (px + 8, 262, 10, 3))
        pygame.draw.circle(near, (18, 10, 22), (px + 60, 268), 18, 3)
        pygame.draw.circle(near, (18, 10, 22), (px + 60, 268), 5)
    return [(far, 0.12), (mid, 0.30), (near, 0.55)]


def get_theme(name):
    """Retourne {'sky', 'layers', 'style', 'label'} (mis en cache)."""
    cached = _theme_cache.get(name)
    if cached is not None:
        return cached
    t = THEMES[name]
    sky = _make_sky(name, t)
    if name == "jungle":
        layers = _make_jungle_layers()
    elif name == "base":
        layers = _make_base_layers()
    else:
        layers = _make_omega_layers()
    cached = {"sky": sky, "layers": layers, "style": t, "name": name}
    _theme_cache[name] = cached
    return cached


def draw_background(surf, theme, cam_x, cloud_fx=0.0):
    surf.blit(theme["sky"], (0, 0))
    for layer, factor in theme["layers"]:
        w = layer.get_width()
        off = int(cam_x * factor) % w
        surf.blit(layer, (-off, 0))
        if off > 0:
            surf.blit(layer, (w - off, 0))


def render_tiles(tmap, style, seed=5):
    """Dessine toute la carte de tuiles sur une surface (une fois par niveau)."""
    surf = pygame.Surface((tmap.cols * TILE, tmap.rows * TILE), pygame.SRCALPHA)
    for c in range(tmap.cols):
        for r in range(tmap.rows):
            v = tmap.cells[c][r]
            if v == 0:
                continue
            x, y = c * TILE, r * TILE
            rng = random.Random(c * 7919 + r * 104729 + seed)
            if v == SOLID:
                surf.fill(style["ground"], (x, y, TILE, TILE))
                for _ in range(3):
                    px = x + rng.randrange(0, TILE - 2)
                    py = y + rng.randrange(5, TILE - 1)
                    surf.fill(style["ground_dark"], (px, py, 2, 1))
                if rng.random() < 0.6:
                    surf.fill(style["ground_hi"], (x + rng.randrange(1, TILE - 3), y + rng.randrange(6, TILE - 2), 2, 1))
                if not tmap.solid_at(c, r - 1):
                    surf.fill(style["top"], (x, y, TILE, 4))
                    surf.fill(style["top_hi"], (x, y, TILE, 1))
                    surf.fill(style["top_dark"], (x, y + 4, TILE, 1))
                    if style.get("grass"):
                        for i in range(4):
                            gx = x + i * 4 + rng.randrange(0, 2)
                            surf.fill(style["top"], (gx, y - 1, 1, 1))
                            if rng.random() < 0.5:
                                surf.fill(style["top_hi"], (gx, y - 2, 1, 1))
                if not tmap.solid_at(c - 1, r):
                    surf.fill(style["ground_dark"], (x, y, 1, TILE))
                if not tmap.solid_at(c + 1, r) and tmap.solid_at(c, r - 1):
                    surf.fill(style["ground_dark"], (x + TILE - 1, y + 4, 1, TILE - 4))
            else:  # PLATFORM
                surf.fill(style["platform"], (x, y, TILE, 5))
                surf.fill(style["platform_hi"], (x, y, TILE, 1))
                surf.fill(style["platform_dark"], (x, y + 5, TILE, 1))
                if not tmap.platform_at(c - 1, r):
                    surf.fill(style["platform_dark"], (x, y, 1, 6))
                if not tmap.platform_at(c + 1, r):
                    surf.fill(style["platform_dark"], (x + TILE - 1, y, 1, 6))
    return surf


# --------------------------------------------------------------------------
# Personnages et objets
# --------------------------------------------------------------------------

DARK = (22, 20, 32)


def _flash_rect(surf, x, y, w, h, alpha=80):
    ov = pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA)
    ov.fill((255, 255, 255, alpha))
    surf.blit(ov, (int(x), int(y)))


def draw_muzzle_flash(surf, mx, my, dx, dy, big=False):
    mx, my = int(mx), int(my)
    r = 3 if big else 2
    px, py = mx + dx * 2, my + dy * 2
    pygame.draw.circle(surf, (255, 214, 90), (int(px), int(py)), r + 1)
    pygame.draw.circle(surf, (255, 250, 210), (int(px), int(py)), r)
    for i in range(4):
        if i == 0:
            ox, oy = dx, dy
        elif i == 1:
            ox, oy = -dy, dx
        elif i == 2:
            ox, oy = dy, -dx
        else:
            ox, oy = -dx, -dy
        pygame.draw.line(surf, (255, 230, 140), (px, py), (px + ox * 5, py + oy * 5), 1)


def _draw_ranger_legs(surf, cx, top, p, pants, pants_d, boot):
    if not p.on_ground:
        pygame.draw.rect(surf, pants, (cx - 4, top + 14, 4, 5))
        pygame.draw.rect(surf, boot, (cx - 4, top + 18, 5, 3))
        pygame.draw.rect(surf, pants_d, (cx + 1, top + 13, 4, 6))
        pygame.draw.rect(surf, boot, (cx + 1, top + 18, 5, 3))
    elif p.moving:
        s = math.sin(p.run_phase)
        s2 = math.sin(p.run_phase + math.pi)
        h1 = 6 + int(round(math.sin(p.run_phase * 2) * 1.0))
        h2 = 12 - h1
        l1x = cx - 4 + int(round(3 * s))
        l2x = cx - 1 + int(round(3 * s2))
        pygame.draw.rect(surf, pants_d, (l1x, top + 15, 4, h1))
        pygame.draw.rect(surf, boot, (l1x - (1 if s < 0 else 0), top + 15 + h1, 5, 22 - 15 - h1))
        pygame.draw.rect(surf, pants, (l2x, top + 15, 4, h2))
        pygame.draw.rect(surf, boot, (l2x, top + 15 + h2, 5, 22 - 15 - h2))
    else:
        pygame.draw.rect(surf, pants, (cx - 4, top + 15, 4, 5))
        pygame.draw.rect(surf, boot, (cx - 4, top + 20, 5, 2))
        pygame.draw.rect(surf, pants, (cx + 1, top + 15, 4, 5))
        pygame.draw.rect(surf, boot, (cx + 1, top + 20, 5, 2))


def draw_ranger(surf, p, ox, oy):
    """Dessine le joueur (ranger). p = objet Player."""
    if p.dead:
        return
    if p.invuln > 0 and int(p.invuln * 16) % 2 == 0:
        return
    x = int(round(p.x - ox))
    y = int(round(p.y - oy))
    cx = x + 5
    bottom = y + p.h
    f = p.facing
    skin = (244, 192, 142)
    band = (230, 54, 44)
    band_d = (158, 32, 32)
    hair = (58, 38, 28)
    vest = (64, 160, 78)
    vest_d = (38, 104, 56)
    vest_hi = (116, 206, 116)
    pants = (48, 62, 106)
    pants_d = (32, 42, 78)
    boot = (52, 36, 28)
    gun = (78, 84, 100)
    gun_hi = (168, 176, 196)
    ax, ay = p.aim

    if p.prone:
        top = bottom - 11
        cy = top + 4
        # jambes a l'oppose
        lx = cx - f * 7 - 3
        pygame.draw.rect(surf, DARK, (lx - 1, cy, 8, 8))
        pygame.draw.rect(surf, pants, (lx, cy + 1, 6, 6))
        pygame.draw.rect(surf, boot, (lx + (0 if f < 0 else 2), cy + 5, 4, 3))
        # torse
        pygame.draw.rect(surf, DARK, (cx - 6, cy - 1, 12, 9))
        pygame.draw.rect(surf, vest, (cx - 5, cy, 10, 7))
        pygame.draw.rect(surf, vest_d, (cx - 5, cy + 5, 10, 2))
        pygame.draw.rect(surf, vest_hi, (cx - 4, cy + 1, 3, 1))
        # tete
        hx = cx + f * 4 - 3
        pygame.draw.rect(surf, DARK, (hx - 1, cy - 5, 8, 8))
        pygame.draw.rect(surf, skin, (hx, cy - 4, 6, 6))
        pygame.draw.rect(surf, hair, (hx, cy - 4, 6, 1))
        pygame.draw.rect(surf, band, (hx, cy - 3, 6, 2))
        pygame.draw.rect(surf, band_d, (hx + (0 if f > 0 else 4), cy - 2, 2, 1))
        pygame.draw.rect(surf, DARK, (hx + (4 if f > 0 else 1), cy - 1, 1, 1))
        tx = hx - 3 if f > 0 else hx + 6
        pygame.draw.rect(surf, band, (tx, cy - 3, 2, 4))
        # bras + arme
        gy = cy + 2
        recoil = -1 if p.shoot_anim > 0.07 else 0
        gx0 = cx + recoil * f
        gx1 = cx + f * (14 + recoil)
        pygame.draw.line(surf, DARK, (gx0, gy), (gx1, gy), 4)
        pygame.draw.line(surf, gun, (gx0, gy), (gx1, gy), 2)
        pygame.draw.line(surf, gun_hi, (gx0, gy - 1), (gx1, gy - 1), 1)
        if p.shoot_anim > 0.05:
            draw_muzzle_flash(surf, gx1, gy, f, 0)
        return

    top = y
    _draw_ranger_legs(surf, cx, top, p, pants, pants_d, boot)
    # torse
    pygame.draw.rect(surf, DARK, (cx - 5, top + 5, 10, 11))
    pygame.draw.rect(surf, vest, (cx - 4, top + 6, 8, 8))
    pygame.draw.rect(surf, vest_d, (cx - 4, top + 11, 8, 2))
    pygame.draw.rect(surf, vest_hi, (cx - 4 + (0 if f > 0 else 5), top + 6, 3, 2))
    pygame.draw.rect(surf, (98, 68, 42), (cx - 4, top + 13, 8, 1))
    # tete
    pygame.draw.rect(surf, DARK, (cx - 4, top - 1, 8, 8))
    pygame.draw.rect(surf, skin, (cx - 3, top, 6, 6))
    pygame.draw.rect(surf, hair, (cx - 3, top, 6, 1))
    pygame.draw.rect(surf, band, (cx - 3, top + 1, 6, 2))
    pygame.draw.rect(surf, band_d, (cx - 2 + (2 if f > 0 else -2), top + 2, 2, 1))
    pygame.draw.rect(surf, DARK, (cx + (1 if f > 0 else -2), top + 4, 1, 1))
    tx = cx - 6 if f > 0 else cx + 4
    pygame.draw.rect(surf, band, (tx, top + 1, 2, 4))
    pygame.draw.rect(surf, band_d, (tx + (0 if f > 0 else 1), top + 4, 1, 2))
    # bras + arme
    al = 1.0 if (ax == 0 or ay == 0) else 0.7071
    dx, dy = ax * al, ay * al
    sx, sy = cx + f, top + 8
    recoil = -1.0 if p.shoot_anim > 0.07 else 0.0
    gx, gy = sx + dx * (4 + recoil), sy + dy * (4 + recoil)
    mx, my = sx + dx * (12 + recoil), sy + dy * (12 + recoil)
    pygame.draw.line(surf, DARK, (gx, gy), (mx, my), 4)
    pygame.draw.line(surf, gun, (gx, gy), (mx, my), 2)
    if ay == 0:
        pygame.draw.line(surf, gun_hi, (gx, gy - 1), (mx, my - 1), 1)
    elif ax == 0:
        pygame.draw.line(surf, gun_hi, (gx + 1, gy), (mx + 1, my), 1)
    pygame.draw.line(surf, DARK, (sx, sy), (gx, gy), 4)
    pygame.draw.line(surf, vest, (sx, sy), (gx, gy), 2)
    pygame.draw.circle(surf, skin, (int(gx), int(gy)), 2)
    if p.shoot_anim > 0.05:
        draw_muzzle_flash(surf, mx, my, dx, dy)


TROOPER_STYLES = {
    "soldier": {
        "skin": (232, 180, 130), "uni": (158, 72, 54), "uni_d": (104, 44, 36), "uni_hi": (204, 108, 80),
        "pants": (74, 58, 48), "pants_d": (52, 40, 34), "boot": (38, 28, 24),
        "helm": (96, 116, 64), "helm_hi": (140, 162, 96), "gun": True, "heavy": False,
    },
    "rusher": {
        "skin": (226, 128, 42), "uni": (226, 120, 40), "uni_d": (160, 76, 24), "uni_hi": (255, 170, 80),
        "pants": (70, 48, 56), "pants_d": (46, 32, 40), "boot": (30, 24, 30),
        "helm": (40, 36, 46), "helm_hi": (255, 80, 70), "gun": False, "heavy": False,
    },
    "gunner": {
        "skin": (224, 174, 128), "uni": (86, 106, 150), "uni_d": (54, 68, 102), "uni_hi": (130, 154, 200),
        "pants": (50, 56, 82), "pants_d": (34, 40, 60), "boot": (28, 28, 40),
        "helm": (50, 64, 94), "helm_hi": (96, 118, 160), "gun": True, "heavy": True,
    },
}


def draw_trooper(surf, e, ox, oy, kind="soldier", phase=0.0, moving=True, flash=0.0):
    """Soldat, assaillant ou mitrailleur. e = objet avec x,y,w,h,facing,on_ground."""
    st = TROOPER_STYLES[kind]
    x = int(round(e.x - ox))
    y = int(round(e.y - oy))
    w = e.w
    h = e.h
    cx = x + w // 2
    top = y
    bottom = y + h
    f = e.facing
    skin = st["skin"]
    uni, uni_d, uni_hi = st["uni"], st["uni_d"], st["uni_hi"]
    pants, pants_d, boot = st["pants"], st["pants_d"], st["boot"]
    helm, helm_hi = st["helm"], st["helm_hi"]

    # jambes (hauteur adaptee a h)
    leg_top = top + h - 7
    if not e.on_ground:
        pygame.draw.rect(surf, pants, (cx - 4, leg_top - 1, 4, 4))
        pygame.draw.rect(surf, boot, (cx - 4, leg_top + 2, 5, 3))
        pygame.draw.rect(surf, pants_d, (cx + 1, leg_top - 2, 4, 5))
        pygame.draw.rect(surf, boot, (cx + 1, leg_top + 2, 5, 3))
    elif moving:
        s = math.sin(phase)
        s2 = math.sin(phase + math.pi)
        h1 = 4 + int(round(math.sin(phase * 2)))
        h2 = 8 - h1
        l1x = cx - 4 + int(round(3 * s))
        l2x = cx - 1 + int(round(3 * s2))
        pygame.draw.rect(surf, pants_d, (l1x, leg_top, 4, h1))
        pygame.draw.rect(surf, boot, (l1x - (1 if s < 0 else 0), leg_top + h1, 5, 9 - h1))
        pygame.draw.rect(surf, pants, (l2x, leg_top, 4, h2))
        pygame.draw.rect(surf, boot, (l2x, leg_top + h2, 5, 9 - h2))
    else:
        pygame.draw.rect(surf, pants, (cx - 4, leg_top, 4, 5))
        pygame.draw.rect(surf, boot, (cx - 4, bottom - 2, 5, 2))
        pygame.draw.rect(surf, pants, (cx + 1, leg_top, 4, 5))
        pygame.draw.rect(surf, boot, (cx + 1, bottom - 2, 5, 2))

    # torse
    torso_top = top + 6
    torso_h = leg_top - torso_top + 1
    tw = 10 if st["heavy"] else 8
    pygame.draw.rect(surf, DARK, (cx - tw // 2 - 1, torso_top - 1, tw + 2, torso_h + 2))
    pygame.draw.rect(surf, uni, (cx - tw // 2, torso_top, tw, torso_h))
    pygame.draw.rect(surf, uni_d, (cx - tw // 2, torso_top + torso_h - 2, tw, 2))
    pygame.draw.rect(surf, uni_hi, (cx - tw // 2 + (0 if f > 0 else tw - 3), torso_top, 3, 2))

    # tete
    pygame.draw.rect(surf, DARK, (cx - 4, top - 1, 8, 8))
    pygame.draw.rect(surf, skin, (cx - 3, top, 6, 6))
    if kind == "rusher":
        # cagoule et yeux rouges
        pygame.draw.rect(surf, helm, (cx - 3, top, 6, 5))
        pygame.draw.rect(surf, helm_hi, (cx + (0 if f > 0 else -2), top + 2, 2, 1))
        pygame.draw.rect(surf, helm_hi, (cx + (2 if f > 0 else -3), top + 2, 1, 1))
    else:
        pygame.draw.rect(surf, helm, (cx - 3, top, 6, 3))
        pygame.draw.rect(surf, helm_hi, (cx - 3 + (0 if f > 0 else 3), top, 3, 1))
        pygame.draw.rect(surf, helm, (cx - 4 if f > 0 else cx + 3, top + 1, 1, 2))
        pygame.draw.rect(surf, DARK, (cx + (1 if f > 0 else -2), top + 4, 1, 1))

    # arme
    if st["gun"]:
        gy = torso_top + 3
        length = 14 if st["heavy"] else 11
        recoil = -2 if e.shoot_anim > 0.06 else 0
        gx0 = cx + f * (2 + recoil)
        gx1 = cx + f * (length + recoil)
        thick = 5 if st["heavy"] else 4
        pygame.draw.line(surf, DARK, (gx0, gy), (gx1, gy), thick)
        pygame.draw.line(surf, (92, 98, 112), (gx0, gy), (gx1, gy), thick - 2)
        pygame.draw.line(surf, (170, 176, 192), (gx0, gy - 1), (gx1, gy - 1), 1)
        if e.shoot_anim > 0.05:
            draw_muzzle_flash(surf, gx1, gy, f, 0, big=st["heavy"])
    elif kind == "rusher":
        # bras tendus vers l'avant
        gy = torso_top + 2
        pygame.draw.line(surf, skin, (cx, gy), (cx + f * 8, gy + 2), 3)
        pygame.draw.rect(surf, uni_d, (cx + f * 6 - 1, gy, 3, 4))

    if flash > 0:
        _flash_rect(surf, x - 3, top - 2, w + 6, h + 3, 90)


def draw_turret(surf, e, ox, oy, flash=0.0):
    x = int(round(e.x - ox))
    y = int(round(e.y - oy))
    cx = x + e.w // 2
    cy = y + 9
    # socle
    pygame.draw.polygon(surf, DARK, [(x - 1, y + e.h), (x + 3, cy), (x + e.w - 3, cy), (x + e.w + 1, y + e.h)])
    pygame.draw.polygon(surf, (96, 106, 132), [(x + 2, y + e.h - 1), (x + 5, cy + 1), (x + e.w - 5, cy + 1), (x + e.w - 2, y + e.h - 1)])
    pygame.draw.rect(surf, (150, 162, 190), (x + 5, cy + 1, 4, 2))
    # dôme
    pygame.draw.circle(surf, DARK, (cx, cy), 8)
    pygame.draw.circle(surf, (76, 86, 112), (cx, cy), 6)
    pygame.draw.circle(surf, (132, 146, 176), (cx - 2, cy - 2), 2)
    ang = getattr(e, "angle", math.pi)
    dx, dy = math.cos(ang), math.sin(ang)
    gx, gy = cx + dx * 3, cy + dy * 3
    mx, my = cx + dx * 16, cy + dy * 16
    pygame.draw.line(surf, DARK, (gx, gy), (mx, my), 6)
    pygame.draw.line(surf, (110, 120, 146), (gx, gy), (mx, my), 3)
    pygame.draw.line(surf, (190, 200, 220), (gx, gy), (mx, my), 1)
    # oeil
    pygame.draw.circle(surf, (255, 70, 60), (int(cx + dx * 5), int(cy + dy * 5)), 2)
    if getattr(e, "shoot_anim", 0.0) > 0.05:
        draw_muzzle_flash(surf, mx, my, dx, dy, big=True)
    if flash > 0:
        _flash_rect(surf, x - 4, cy - 10, e.w + 8, e.h - (cy - y - 10), 90)


def draw_drone(surf, e, ox, oy, t, flash=0.0):
    cx = int(round(e.x + e.w / 2 - ox))
    cy = int(round(e.y + e.h / 2 - oy))
    blink = int(t * 12) % 2 == 0
    # rotors
    pygame.draw.line(surf, (170, 182, 206), (cx - 9, cy - 6), (cx + 9, cy - 6), 1)
    if blink:
        pygame.draw.line(surf, (230, 240, 255), (cx - 9, cy - 7), (cx + 9, cy - 7), 1)
    pygame.draw.line(surf, DARK, (cx - 3, cy - 6), (cx - 3, cy - 3), 2)
    pygame.draw.line(surf, DARK, (cx + 2, cy - 6), (cx + 2, cy - 3), 2)
    # corps
    pygame.draw.ellipse(surf, DARK, (cx - 9, cy - 4, 18, 10))
    pygame.draw.ellipse(surf, (92, 104, 130), (cx - 8, cy - 3, 16, 8))
    pygame.draw.ellipse(surf, (160, 172, 198), (cx - 6, cy - 3, 8, 2))
    f = e.facing
    pygame.draw.circle(surf, (255, 70, 60), (cx + f * 4, cy), 2)
    if blink:
        pygame.draw.circle(surf, (255, 190, 90), (cx, cy + 5), 1)
    if flash > 0:
        _flash_rect(surf, cx - 11, cy - 9, 22, 19, 90)


def draw_pod(surf, e, ox, oy, t, flash=0.0):
    cx = int(round(e.x + e.w / 2 - ox))
    cy = int(round(e.y + e.h / 2 - oy))
    bob = int(round(math.sin(t * 6) * 1))
    cy += bob
    f = e.facing
    # ailes
    pygame.draw.polygon(surf, DARK, [(cx - 5, cy - 1), (cx + 3, cy - 9), (cx + 9, cy - 2)])
    pygame.draw.polygon(surf, (220, 170, 40), [(cx - 3, cy - 1), (cx + 3, cy - 8), (cx + 7, cy - 2)])
    pygame.draw.polygon(surf, DARK, [(cx - 5, cy + 1), (cx + 3, cy + 9), (cx + 9, cy + 2)])
    pygame.draw.polygon(surf, (206, 156, 34), [(cx - 3, cy + 1), (cx + 3, cy + 8), (cx + 7, cy + 2)])
    # corps
    pygame.draw.ellipse(surf, DARK, (cx - 10, cy - 6, 20, 12))
    pygame.draw.ellipse(surf, (246, 204, 66), (cx - 9, cy - 5, 18, 10))
    pygame.draw.ellipse(surf, (255, 238, 150), (cx - 6, cy - 4, 9, 3))
    # cockpit
    pygame.draw.circle(surf, (40, 70, 96), (cx + f * 4, cy - 1), 3)
    pygame.draw.circle(surf, (120, 220, 240), (cx + f * 4 - 1, cy - 2), 1)
    # reacteur
    fx = cx - f * 11
    if int(t * 20) % 2 == 0:
        pygame.draw.polygon(surf, (255, 150, 60), [(fx, cy - 2), (fx - f * 6, cy), (fx, cy + 2)])
        pygame.draw.polygon(surf, (255, 230, 140), [(fx, cy - 1), (fx - f * 3, cy), (fx, cy + 1)])
    if flash > 0:
        _flash_rect(surf, cx - 12, cy - 11, 24, 23, 90)


PICKUP_COLORS = {
    "MACHINE": (255, 190, 70),
    "SPREAD": (255, 110, 70),
    "LASER": (100, 220, 250),
    "RIFLE": (220, 220, 220),
}


def draw_pickup(surf, pk, ox, oy, t):
    x = int(round(pk.x - ox))
    y = int(round(pk.y - oy))
    col = PICKUP_COLORS.get(pk.weapon, (255, 255, 255))
    bob = int(round(math.sin(t * 5) * 1)) if not pk.falling else 0
    y += bob
    if pk.falling:
        # parachute
        px = x + 7
        py = y - 12
        pygame.draw.lines(surf, (230, 230, 240), False, [(px - 8, py), (x + 2, y), (x + 12, y), (px + 8, py)], 1)
        pygame.draw.polygon(surf, (240, 240, 250), [(px - 10, py), (px - 5, py - 6), (px + 5, py - 6), (px + 10, py)])
        pygame.draw.rect(surf, (220, 70, 60), (px - 3, py - 6, 6, 6))
        pygame.draw.line(surf, (200, 200, 214), (px - 10, py), (px + 10, py), 1)
    # caisse
    pygame.draw.rect(surf, DARK, (x - 1, y - 1, 16, 14))
    pygame.draw.rect(surf, (34, 38, 56), (x, y, 14, 12))
    pygame.draw.rect(surf, col, (x, y, 14, 12), 1)
    for cx0, cy0 in ((x, y), (x + 13, y), (x, y + 11), (x + 13, y + 11)):
        pygame.draw.rect(surf, col, (cx0, cy0, 1, 1))
    letter = PICKUP_COLORS and pk.letter
    draw_text(surf, letter, x + 7, y + 6, col, 1, anchor="center", shadow=None)


# --------------------------------------------------------------------------
# Boss
# --------------------------------------------------------------------------

def draw_boss(surf, boss, ox, oy, t):
    if boss.dying and int(t * 24) % 2 == 0:
        return
    x = int(round(boss.x - ox))
    y = int(round(boss.y - oy))
    w, h = boss.w, boss.h
    cx, cy = x + w // 2, y + h // 2
    kind = boss.kind
    if kind == "tank":
        # chenilles
        pygame.draw.rect(surf, DARK, (x - 2, y + h - 18, w + 4, 18), border_radius=5)
        pygame.draw.rect(surf, (54, 60, 80), (x, y + h - 15, w, 12), border_radius=4)
        for i in range(7):
            wx = x + 9 + i * (w - 18) // 6
            pygame.draw.circle(surf, (26, 30, 44), (wx, y + h - 9), 6)
            pygame.draw.circle(surf, (118, 128, 152), (wx, y + h - 9), 4)
            pygame.draw.circle(surf, (40, 46, 64), (wx, y + h - 9), 2)
        for i in range(0, w, 7):
            pygame.draw.line(surf, (26, 30, 44), (x + i, y + h - 16), (x + i + 2, y + h - 14), 1)
        # coque
        pygame.draw.rect(surf, DARK, (x + 2, y + h - 38, w - 4, 22))
        pygame.draw.rect(surf, (86, 98, 124), (x + 4, y + h - 36, w - 8, 18))
        pygame.draw.rect(surf, (128, 142, 170), (x + 4, y + h - 36, w - 8, 3))
        pygame.draw.rect(surf, (60, 70, 94), (x + 4, y + h - 22, w - 8, 4))
        for i in range(5):
            pygame.draw.circle(surf, (176, 188, 212), (x + 12 + i * 14, y + h - 28), 1)
        # tourelle
        px, py = x + w - 40, y + 14
        pygame.draw.rect(surf, DARK, (x + 12, y + 4, 50, 24), border_radius=8)
        pygame.draw.rect(surf, (104, 118, 146), (x + 14, y + 6, 46, 20), border_radius=7)
        pygame.draw.rect(surf, (150, 164, 190), (x + 16, y + 6, 42, 3), border_radius=1)
        pygame.draw.rect(surf, (64, 76, 100), (x + 14, y + 20, 46, 6), border_radius=2)
        # canon
        ang = math.atan2(boss.aim_y, boss.aim_x)
        dx, dy = math.cos(ang), math.sin(ang)
        ex, ey = px + dx * 34, py + dy * 34
        pygame.draw.line(surf, DARK, (px, py), (ex, ey), 10)
        pygame.draw.line(surf, (112, 126, 152), (px, py), (ex, ey), 6)
        pygame.draw.line(surf, (182, 194, 216), (px, py), (ex, ey), 2)
        pygame.draw.circle(surf, (30, 34, 48), (int(ex), int(ey)), 5)
        pygame.draw.circle(surf, (16, 18, 28), (int(ex), int(ey)), 3)
        # oeil
        glow = 1.0 if int(t * 8) % 2 == 0 else 0.6
        pygame.draw.circle(surf, (120, 20, 20), (x + w - 52, y + 12), 5)
        pygame.draw.circle(surf, (int(255 * glow), 70, 50), (x + w - 52, y + 12), 3)
        # antenne
        ax0 = x + 16
        pygame.draw.line(surf, DARK, (ax0, y + 4), (ax0, y - 14), 2)
        pygame.draw.circle(surf, (255, 80, 60) if int(t * 6) % 2 == 0 else (120, 40, 40), (ax0, y - 15), 2)
    elif kind == "falcon":
        bob = int(round(math.sin(t * 2.2) * 2))
        y += bob
        cy = y + h // 2
        fx = x + 6
        # rotor
        pygame.draw.ellipse(surf, (150, 170, 200), (x + 22, y - 6, w - 32, 8), 1)
        pygame.draw.line(surf, DARK, (cx - 8, y - 1), (cx - 6, y + 10), 3)
        pygame.draw.line(surf, DARK, (cx + 10, y - 1), (cx + 8, y + 10), 3)
        # ailes
        pygame.draw.polygon(surf, DARK, [(x + 30, y + 12), (x + 58, y), (x + w + 2, y + 6), (x + w - 6, y + 20), (x + 44, y + 24)])
        pygame.draw.polygon(surf, (64, 76, 102), [(x + 36, y + 14), (x + 58, y + 4), (x + w - 4, y + 9), (x + w - 10, y + 18), (x + 46, y + 21)])
        # queue
        pygame.draw.polygon(surf, DARK, [(x + w - 6, y + 8), (x + w + 2, y + 2), (x + w, y + 26), (x + w - 14, y + 26)])
        # fuselage
        pygame.draw.ellipse(surf, DARK, (x + 2, y + 8, w - 14, 32))
        pygame.draw.ellipse(surf, (96, 110, 138), (x + 4, y + 10, w - 18, 28))
        pygame.draw.ellipse(surf, (150, 164, 190), (x + 8, y + 11, w - 34, 5))
        pygame.draw.rect(surf, (60, 72, 96), (x + 10, y + 30, w - 30, 5), border_radius=2)
        # cockpit (nez vers la gauche)
        pygame.draw.ellipse(surf, DARK, (x + 4, y + 14, 24, 14))
        pygame.draw.ellipse(surf, (90, 200, 226), (x + 6, y + 16, 20, 10))
        pygame.draw.ellipse(surf, (190, 244, 252), (x + 9, y + 17, 8, 3))
        # canons
        for gy in (y + 30, y + 38):
            pygame.draw.rect(surf, DARK, (x + 10, gy, 22, 6))
            pygame.draw.rect(surf, (120, 134, 160), (x + 12, gy + 1, 18, 4))
        # reacteurs
        for rxp in (x + 42, x + 62):
            flick = 8 + (int(t * 24) % 4)
            pygame.draw.rect(surf, DARK, (rxp, y + 34, 12, 8), border_radius=2)
            pygame.draw.rect(surf, (255, 150, 60), (rxp + 2, y + 36, 8, 4))
            pygame.draw.polygon(surf, (255, 230, 150), [(rxp + 3, y + 42), (rxp + 5, y + 42 + flick), (rxp + 9, y + 42), (rxp + 6, y + 42 + flick)])
        # oeil
        pygame.draw.circle(surf, (255, 70, 60) if int(t * 8) % 2 == 0 else (150, 40, 40), (x + 26, y + 32), 3)
    else:  # core
        pulse = 0.5 + 0.5 * math.sin(t * 5)
        r_out = 38
        pygame.draw.circle(surf, DARK, (cx, cy), r_out + 3, 7)
        pygame.draw.circle(surf, (74, 66, 100), (cx, cy), r_out, 5)
        # segments rotatifs
        base = t * 1.6
        for i in range(3):
            a0 = base + i * 2.094
            rect = pygame.Rect(cx - r_out + 4, cy - r_out + 4, 2 * r_out - 8, 2 * r_out - 8)
            pygame.draw.arc(surf, (255, 120, 70), rect, a0, a0 + 1.0, 4)
            pygame.draw.arc(surf, (255, 210, 130), rect, a0 + 0.15, a0 + 0.5, 2)
        # sphere
        pygame.draw.circle(surf, DARK, (cx, cy), 27)
        pygame.draw.circle(surf, (52, 42, 72), (cx, cy), 25)
        pygame.draw.circle(surf, (int(150 + 80 * pulse), int(50 + 50 * pulse), 60), (cx, cy), 16)
        pygame.draw.circle(surf, (255, 190, 110), (cx, cy), int(6 + 4 * pulse))
        # oeil vers le joueur
        ex, ey = cx - 12, cy
        pygame.draw.circle(surf, DARK, (ex, ey), 9)
        pygame.draw.circle(surf, (240, 244, 255), (ex, ey), 7)
        pygame.draw.circle(surf, (220, 50, 50), (ex - 2, ey), 4)
        pygame.draw.circle(surf, DARK, (ex - 3, ey), 2)
        # emetteurs haut / bas
        for sy in (cy - 36, cy + 28):
            pygame.draw.rect(surf, DARK, (x - 2, sy, 22, 12), border_radius=3)
            pygame.draw.rect(surf, (104, 92, 140), (x, sy + 2, 18, 8), border_radius=2)
            pygame.draw.circle(surf, (255, 120, 70) if int(t * 10) % 2 == 0 else (130, 50, 50), (x + 2, sy + 6), 3)
    if boss.hit_flash > 0:
        _flash_rect(surf, x - 2, y - 2, w + 4, h + 4, 100)
