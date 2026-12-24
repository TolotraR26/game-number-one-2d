"""Entites du jeu : joueur, ennemis, boss, balles, bonus."""

import math
import random

import pygame

from .settings import (
    VW, VH, TILE, GRAVITY, JUMP_SPEED, RUN_SPEED, MAX_FALL, COYOTE_TIME,
    JUMP_BUFFER, DROP_TIME, PLAYER_W, PLAYER_H, PLAYER_PRONE_H, WEAPONS,
    ENEMY_BULLET_SPEED,
)
from .tilemap import Actor, move_actor, rects_overlap, SOLID, PLATFORM
from . import art

BULLET_SIZE = {
    "rifle": (7, 3), "mg": (6, 3), "spread": (5, 5), "laser": (12, 3),
    "ebullet": (4, 4), "eorb": (5, 5), "emortar": (5, 5),
}
BULLET_COLOR = {
    "rifle": (255, 240, 140), "mg": (255, 206, 100), "spread": (255, 150, 80),
    "laser": (120, 240, 255), "ebullet": (255, 96, 70), "eorb": (255, 150, 80),
    "emortar": (255, 210, 100),
}


class Bullet:
    __slots__ = ("x", "y", "vx", "vy", "dmg", "friendly", "kind", "w", "h", "life",
                 "pierce", "gravity", "dead", "hits", "color")

    def __init__(self, x, y, vx, vy, dmg=1, kind="rifle", friendly=True,
                 gravity=0.0, pierce=False, life=2.4):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.dmg = dmg
        self.friendly = friendly
        self.kind = kind
        self.w, self.h = BULLET_SIZE.get(kind, (4, 4))
        self.life = life
        self.pierce = pierce
        self.gravity = gravity
        self.dead = False
        self.hits = None
        self.color = BULLET_COLOR.get(kind, (255, 255, 255))

    @property
    def left(self):
        return self.x - self.w * 0.5

    @property
    def top(self):
        return self.y - self.h * 0.5

    def update(self, dt, cam_x):
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.gravity:
            self.vy += self.gravity * dt
        self.life -= dt
        if (self.life <= 0 or self.x < cam_x - 40 or self.x > cam_x + VW + 40
                or self.y < -48 or self.y > VH + 24):
            self.dead = True

    def hits_rect(self, rx, ry, rw, rh):
        return rects_overlap(self.left, self.top, self.w, self.h, rx, ry, rw, rh)

    def draw(self, surf, ox, oy):
        x = int(round(self.x - ox))
        y = int(round(self.y - oy))
        col = self.color
        kind = self.kind
        if kind == "laser":
            dx = 1 if self.vx >= 0 else -1
            pygame.draw.line(surf, (30, 90, 140), (x - dx * 7, y), (x + dx * 7, y), 5)
            pygame.draw.line(surf, col, (x - dx * 7, y), (x + dx * 7, y), 3)
            pygame.draw.line(surf, (240, 252, 255), (x - dx * 4, y), (x + dx * 5, y), 1)
        elif kind in ("spread", "eorb"):
            pygame.draw.circle(surf, (60, 24, 24) if not self.friendly else (120, 60, 24), (x, y), 3)
            pygame.draw.circle(surf, col, (x, y), 2)
            surf.set_at((x, y), (255, 250, 220))
        elif kind in ("ebullet", "emortar"):
            pygame.draw.rect(surf, (70, 20, 20), (x - 3, y - 3, 6, 6))
            pygame.draw.rect(surf, col, (x - 2, y - 2, 4, 4))
            pygame.draw.rect(surf, (255, 244, 200), (x - 1, y - 1, 2, 2))
        else:
            pygame.draw.rect(surf, (90, 66, 24), (x - self.w // 2 - 1, y - self.h // 2 - 1, self.w + 2, self.h + 2))
            pygame.draw.rect(surf, col, (x - self.w // 2, y - self.h // 2, self.w, self.h))
            pygame.draw.rect(surf, (255, 252, 230), (x - 1, y - 1, 3, 2))


# ==========================================================================
# Joueur
# ==========================================================================

class Player(Actor):
    def __init__(self, x, bottom):
        super().__init__(x - PLAYER_W * 0.5, bottom - PLAYER_H, PLAYER_W, PLAYER_H)
        self.weapon = "RIFLE"
        self.cooldown = 0.0
        self.invuln = 0.0
        self.prone = False
        self.drop_timer = 0.0
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.dead = False
        self.death_timer = 0.0
        self.run_phase = 0.0
        self.shoot_anim = 0.0
        self.aim = (1, 0)
        self.moving = False

    def reset(self, x, bottom, weapon="RIFLE", invuln=0.0):
        self.x = x - PLAYER_W * 0.5
        self.y = bottom - PLAYER_H
        self.w = PLAYER_W
        self.h = PLAYER_H
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.facing = 1
        self.weapon = weapon
        self.cooldown = 0.0
        self.invuln = invuln
        self.prone = False
        self.drop_timer = 0.0
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.dead = False
        self.death_timer = 0.0
        self.shoot_anim = 0.0
        self.aim = (1, 0)
        self.moving = False

    def _on_platform_only(self, tmap):
        r = int((self.y + self.h + 0.5) // TILE)
        c0 = int((self.x + 0.5) // TILE)
        c1 = int((self.x + self.w - 0.5) // TILE)
        plat = False
        for c in range(c0, c1 + 1):
            if tmap.solid_at(c, r):
                return False
            if tmap.platform_at(c, r):
                plat = True
        return plat

    def muzzle(self):
        cx = self.x + self.w * 0.5
        cy = self.y + self.h * 0.42
        ax, ay = self.aim
        if self.prone:
            cy = self.y + self.h - 4
        mx = cx + ax * 12 + (self.facing * 3 if ax == 0 else 0)
        my = cy + ay * 11
        return mx, my

    def update(self, dt, inp, scene):
        if self.dead:
            self.death_timer -= dt
            return
        self.invuln = max(0.0, self.invuln - dt)
        self.cooldown = max(0.0, self.cooldown - dt)
        self.shoot_anim = max(0.0, self.shoot_anim - dt)
        self.drop_timer = max(0.0, self.drop_timer - dt)

        was_on_ground = self.on_ground
        move_dir = (1 if inp.right else 0) - (1 if inp.left else 0)

        # posture : accroupi (a plat ventre) si BAS est tenu au sol
        new_h = PLAYER_PRONE_H if (inp.down and was_on_ground) else PLAYER_H
        if new_h != self.h:
            self.y += self.h - new_h
            self.h = new_h
        self.prone = self.h == PLAYER_PRONE_H

        if self.prone:
            if move_dir != 0:
                self.facing = move_dir
            self.vx = 0.0
            self.moving = False
        else:
            self.vx = move_dir * RUN_SPEED
            if move_dir != 0:
                self.facing = move_dir
            self.moving = move_dir != 0 and was_on_ground
        if self.moving:
            self.run_phase += dt * 11.0

        # saut (avec tolerance de bord et tampon d'entree)
        if was_on_ground:
            self.coyote = COYOTE_TIME
        else:
            self.coyote = max(0.0, self.coyote - dt)
        if inp.jump_pressed:
            self.jump_buffer = JUMP_BUFFER
        else:
            self.jump_buffer = max(0.0, self.jump_buffer - dt)
        if self.jump_buffer > 0:
            if inp.down and was_on_ground and self._on_platform_only(scene.tmap):
                self.jump_buffer = 0.0
                self.drop_timer = DROP_TIME
                self.y += 2
                self.vy = 30.0
                self.on_ground = False
            elif self.coyote > 0:
                self.vy = JUMP_SPEED
                self.on_ground = False
                self.coyote = 0.0
                self.jump_buffer = 0.0
                self.aim = (self.facing, 0)
                scene.audio.play("jump")

        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL)
        move_actor(self, scene.tmap, dt, drop=self.drop_timer > 0)

        # bornes de l'ecran
        if self.x < scene.left_bound:
            self.x = scene.left_bound
            self.vx = 0.0
        if self.x + self.w > scene.right_bound:
            self.x = scene.right_bound - self.w
            self.vx = 0.0
        # chute dans une fosse
        if self.y > VH + 6:
            scene.kill_player(fall=True)
            return

        # visee 8 directions
        up, down = inp.up, inp.down
        if up:
            self.aim = (self.facing, -1) if move_dir != 0 else (0, -1)
        elif down:
            if self.on_ground:
                self.aim = (self.facing, 0)
            elif move_dir != 0:
                self.aim = (self.facing, 1)
            else:
                self.aim = (0, 1)
        else:
            self.aim = (self.facing, 0)

        if inp.fire_held and self.cooldown <= 0:
            self._fire(scene)

    def _fire(self, scene):
        spec = WEAPONS[self.weapon]
        if len(scene.player_bullets) >= spec["max"]:
            self.cooldown = 0.03
            return
        ox, oy = self.muzzle()
        ax, ay = self.aim
        pattern = spec["pattern"]
        speed = spec["speed"]
        if pattern == "single":
            kind = "rifle" if self.weapon == "RIFLE" else "mg"
            scene.player_bullets.append(Bullet(ox, oy, ax * speed, ay * speed, dmg=spec["dmg"], kind=kind))
        elif pattern == "spread":
            base = math.atan2(ay, ax) if (ax or ay) else 0.0
            for off in (-0.34, -0.17, 0.0, 0.17, 0.34):
                a = base + off
                scene.player_bullets.append(
                    Bullet(ox, oy, math.cos(a) * speed, math.sin(a) * speed, dmg=1, kind="spread"))
        elif pattern == "laser":
            scene.player_bullets.append(
                Bullet(ox, oy, ax * speed, ay * speed, dmg=spec["dmg"], kind="laser",
                       pierce=True, life=0.6))
        self.cooldown = spec["cooldown"]
        self.shoot_anim = 0.12
        scene.on_player_shoot(self)

    def hit(self, scene, force=False):
        if self.dead:
            return False
        if self.invuln > 0 and not force:
            return False
        self.dead = True
        self.death_timer = 1.1
        self.weapon = "RIFLE"
        self.vx = 0.0
        self.vy = -140.0
        scene.on_player_died()
        return True


# ==========================================================================
# Ennemis
# ==========================================================================

class Enemy:
    kind = "enemy"

    def __init__(self, x, bottom, w, h, hp, score, harmful=True):
        self.x = x
        self.y = bottom - h
        self.w = w
        self.h = h
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.facing = -1
        self.hp = hp
        self.max_hp = hp
        self.score = score
        self.harmful = harmful
        self.active = False
        self.dead = False
        self.hit_flash = 0.0
        self.shoot_anim = 0.0
        self.t = 0.0
        self.seed = int(abs(x) * 7 + bottom * 13) % 997

    @property
    def cx(self):
        return self.x + self.w * 0.5

    @property
    def cy(self):
        return self.y + self.h * 0.5

    @property
    def bottom(self):
        return self.y + self.h

    def activate(self, scene):
        self.active = True

    def hurt_by(self, dmg, scene):
        if self.dead or not self.active:
            return False
        self.hp -= dmg
        self.hit_flash = 0.09
        if self.hp <= 0:
            self.kill(scene)
            return True
        scene.audio.play("hit")
        return False

    def kill(self, scene):
        if self.dead:
            return
        self.dead = True
        scene.on_enemy_killed(self)

    def tick_timers(self, dt):
        self.t += dt
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.shoot_anim > 0:
            self.shoot_anim = max(0.0, self.shoot_anim - dt)

    def _gap_or_wall_ahead(self, tmap, extra=3):
        if self.on_ground:
            probe = self.x + self.w + extra if self.facing > 0 else self.x - extra
            c = int(probe) // TILE
            r = int((self.bottom + 1) // TILE)
            support = tmap.solid_at(c, r) or tmap.platform_at(c, r)
            blocked = tmap.solid_at(c, r - 1)
            return (not support) or blocked
        return False


class Soldier(Enemy):
    kind = "soldier"

    def __init__(self, x, bottom):
        super().__init__(x, bottom, 10, 22, hp=1, score=100)
        self.rng = random.Random(self.seed)
        self.shoot_cd = 0.5 + self.rng.random() * 0.9
        self.phase = self.rng.random() * 6.28
        self.moving = False

    def update(self, dt, scene):
        if self.dead:
            return
        self.tick_timers(dt)
        p = scene.player
        dx = p.cx - self.cx
        self.facing = 1 if dx >= 0 else -1
        dist = abs(dx)
        self.moving = False
        self.vx = 0.0
        if not p.dead and 60 < dist < 280 and not self._gap_or_wall_ahead(scene.tmap):
            self.vx = self.facing * 34.0
            self.moving = True
            self.phase += dt * 8.5
        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL)
        move_actor(self, scene.tmap, dt)
        self.shoot_cd -= dt
        if self.shoot_cd <= 0 and not p.dead and dist < 190 and abs(p.cy - self.cy) < 48:
            self.shoot_cd = 1.6 + (self.seed % 5) * 0.13
            sx = self.cx + self.facing * 9
            sy = self.y + 9
            ang = math.atan2(p.cy - sy, p.cx - sx)
            scene.enemy_shoot(sx, sy, ang, ENEMY_BULLET_SPEED, "ebullet")
            self.shoot_anim = 0.12

    def draw(self, surf, ox, oy, t):
        art.draw_trooper(surf, self, ox, oy, "soldier", self.phase, self.moving, self.hit_flash)


class Rusher(Enemy):
    kind = "rusher"

    def __init__(self, x, bottom):
        super().__init__(x, bottom, 10, 22, hp=1, score=150)
        self.rng = random.Random(self.seed)
        self.phase = self.rng.random() * 6.28
        self.moving = False
        self.jump_cd = self.rng.random() * 0.8
        self.shoot_anim = 0.0

    def update(self, dt, scene):
        if self.dead:
            return
        self.tick_timers(dt)
        p = scene.player
        dx = p.cx - self.cx
        self.facing = 1 if dx >= 0 else -1
        dist = abs(dx)
        self.moving = False
        self.vx = 0.0
        if not p.dead and dist < 300:
            self.vx = self.facing * 78.0
            self.moving = True
            self.phase += dt * 15.0
            self.jump_cd -= dt
            if self.on_ground and self.jump_cd <= 0:
                blocked = self._gap_or_wall_ahead(scene.tmap, extra=2)
                if blocked or dist < 46:
                    self.vy = JUMP_SPEED * (0.95 if blocked else 0.82)
                    self.on_ground = False
                    self.jump_cd = 0.9 if blocked else 1.3
        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL)
        move_actor(self, scene.tmap, dt)
        if self.y > VH + 30:
            self.dead = True

    def draw(self, surf, ox, oy, t):
        art.draw_trooper(surf, self, ox, oy, "rusher", self.phase, self.moving, self.hit_flash)


class Gunner(Enemy):
    kind = "gunner"

    def __init__(self, x, bottom):
        super().__init__(x, bottom, 12, 18, hp=3, score=250)
        self.rng = random.Random(self.seed)
        self.burst_cd = 0.8 + self.rng.random() * 1.0
        self.burst_left = 0
        self.burst_t = 0.0
        self.moving = False

    def update(self, dt, scene):
        if self.dead:
            return
        self.tick_timers(dt)
        p = scene.player
        dx = p.cx - self.cx
        self.facing = 1 if dx >= 0 else -1
        dist = abs(dx)
        if p.dead or dist > 240:
            self.burst_left = 0
            return
        if self.burst_left <= 0:
            self.burst_cd -= dt
            if self.burst_cd <= 0:
                self.burst_cd = 2.3
                self.burst_left = 3
                self.burst_t = 0.0
        if self.burst_left > 0:
            self.burst_t -= dt
            if self.burst_t <= 0:
                self.burst_t = 0.16
                self.burst_left -= 1
                sx = self.cx + self.facing * 9
                sy = self.y + 7
                ang = math.atan2(p.cy - sy, p.cx - sx)
                scene.enemy_shoot(sx, sy, ang, ENEMY_BULLET_SPEED * 1.05, "ebullet")
                self.shoot_anim = 0.11

    def draw(self, surf, ox, oy, t):
        art.draw_trooper(surf, self, ox, oy, "gunner", 0.0, False, self.hit_flash)


class Turret(Enemy):
    kind = "turret"

    def __init__(self, x, bottom):
        super().__init__(x, bottom, 16, 14, hp=4, score=300)
        self.angle = math.pi
        self.shoot_cd = 0.9 + (self.seed % 4) * 0.15

    def update(self, dt, scene):
        if self.dead:
            return
        self.tick_timers(dt)
        p = scene.player
        sx, sy = self.cx, self.y + 9
        ang = math.atan2(p.cy - sy, p.cx - sx)
        self.angle = ang
        dist = math.hypot(p.cx - sx, p.cy - sy)
        self.shoot_cd -= dt
        if self.shoot_cd <= 0 and not p.dead and dist < 280:
            self.shoot_cd = 1.5
            scene.enemy_shoot(sx + math.cos(ang) * 14, sy + math.sin(ang) * 14, ang,
                              ENEMY_BULLET_SPEED * 1.1, "ebullet")
            self.shoot_anim = 0.12

    def draw(self, surf, ox, oy, t):
        art.draw_turret(surf, self, ox, oy, self.hit_flash)


class Drone(Enemy):
    kind = "drone"

    def __init__(self, x, y):
        super().__init__(x - 8, y - 5, 16, 10, hp=2, score=200)
        self.base_x = self.x
        self.base_y = self.y
        self.phase = (self.seed % 63) * 0.1
        self.shoot_cd = 0.9 + (self.seed % 5) * 0.15

    def update(self, dt, scene):
        if self.dead:
            return
        self.tick_timers(dt)
        p = scene.player
        dx = p.cx - self.cx
        self.facing = 1 if dx >= 0 else -1
        # derive lente vers le joueur
        if abs(dx) > 24 and not p.dead:
            self.x += max(-1.0, min(1.0, dx / 60.0)) * 14.0 * dt
        self.y = self.base_y + math.sin(self.t * 2.4 + self.phase) * 7.0
        self.shoot_cd -= dt
        dist = math.hypot(dx, p.cy - self.cy)
        if self.shoot_cd <= 0 and not p.dead and dist < 235:
            self.shoot_cd = 1.9
            ang = math.atan2(p.cy - self.cy, p.cx - self.cx)
            scene.enemy_shoot(self.cx, self.cy + 3, ang, ENEMY_BULLET_SPEED * 1.04, "ebullet")
            self.shoot_anim = 0.12

    def draw(self, surf, ox, oy, t):
        art.draw_drone(surf, self, ox, oy, self.t, self.hit_flash)


class Pod(Enemy):
    kind = "pod"

    def __init__(self, x, y, weapon="SPREAD"):
        super().__init__(x - 9, y - 6, 18, 12, hp=2, score=300, harmful=False)
        self.weapon = weapon or "SPREAD"
        self.facing = -1
        self.base_y = self.y
        self.phase = (self.seed % 50) * 0.1

    def activate(self, scene):
        self.active = True
        self.facing = -1 if scene.player.cx < self.cx else 1

    def update(self, dt, scene):
        if self.dead:
            return
        self.tick_timers(dt)
        self.x += self.facing * 56.0 * dt
        self.y = self.base_y + math.sin(self.t * 3.0 + self.phase) * 9.0
        if self.x + self.w < scene.cam_x - 24 or self.x > scene.cam_x + VW + 80:
            self.dead = True

    def kill(self, scene):
        if self.dead:
            return
        self.dead = True
        scene.on_enemy_killed(self)
        scene.add_pickup(self.cx, self.cy, self.weapon)

    def draw(self, surf, ox, oy, t):
        art.draw_pod(surf, self, ox, oy, self.t, self.hit_flash)


def create_enemy(sp):
    kind = sp["kind"]
    x, y = sp["x"], sp["y"]
    if kind == "soldier":
        return Soldier(x - 5, y)
    if kind == "rusher":
        return Rusher(x - 5, y)
    if kind == "gunner":
        return Gunner(x - 6, y)
    if kind == "turret":
        return Turret(x - 8, y)
    if kind == "drone":
        return Drone(x, y)
    if kind == "pod":
        return Pod(x, y, sp.get("weapon"))
    return None


# ==========================================================================
# Bonus (arme)
# ==========================================================================

class Pickup:
    def __init__(self, x, y, weapon, falling=True):
        self.weapon = weapon or "MACHINE"
        self.letter = WEAPONS[self.weapon]["letter"]
        self.w, self.h = 14, 12
        self.x = x - 7
        self.y = y - 6
        self.vy = 0.0 if not falling else 36.0
        self.falling = falling
        self.t = 0.0
        self.life = 16.0
        self.dead = False

    @property
    def cx(self):
        return self.x + self.w * 0.5

    @property
    def cy(self):
        return self.y + self.h * 0.5

    def update(self, dt, scene):
        self.t += dt
        self.life -= dt
        if self.life <= 0:
            self.dead = True
            return
        if self.falling:
            ny = self.y + self.vy * dt
            r = int((ny + self.h) // TILE)
            c0 = int((self.x + 1) // TILE)
            c1 = int((self.x + self.w - 1) // TILE)
            landed = False
            for c in range(c0, c1 + 1):
                if scene.tmap.solid_at(c, r) or scene.tmap.platform_at(c, r):
                    if ny + self.h >= r * TILE:
                        self.y = r * TILE - self.h
                        landed = True
                        break
            if landed:
                self.falling = False
                self.vy = 0.0
            else:
                self.y = ny
            if self.y > VH + 20:
                self.dead = True

    def draw(self, surf, ox, oy, t):
        art.draw_pickup(surf, self, ox, oy, self.t)


# ==========================================================================
# Boss
# ==========================================================================

class Boss:
    NAMES = {"tank": "CHAR DE FER", "falcon": "FAUCON DE FER", "core": "NOYAU OMEGA"}
    HP = {"tank": 70, "falcon": 85, "core": 110}

    def __init__(self, kind, level_w, floor_y):
        self.kind = kind
        self.name = self.NAMES[kind]
        if kind == "tank":
            self.w, self.h = 84, 54
            self.x = level_w - 20 - self.w
            self.y = floor_y - self.h
        elif kind == "falcon":
            self.w, self.h = 88, 46
            self.x = level_w - 14 - self.w
            self.y = 128
        else:
            self.w, self.h = 76, 84
            self.x = level_w - 22 - self.w
            self.y = 100
        self.max_hp = self.HP[kind]
        self.hp = self.max_hp
        self.t = 0.0
        self.hit_flash = 0.0
        self.dying = False
        self.dead = False
        self.die_t = 0.0
        self.active = False
        self.phase = 1
        self.aim_x = -1.0
        self.aim_y = 0.0
        self.t_shot = 1.3
        self.t_special = 2.8
        self.t_small = 1.0
        self.t_spawn = 3.0
        self.spiral_t = 0.4
        self.spiral_ang = 0.0
        self.floor_y = floor_y
        self.rng = random.Random(99)

    @property
    def cx(self):
        return self.x + self.w * 0.5

    @property
    def cy(self):
        return self.y + self.h * 0.5

    def rect(self):
        return (self.x, self.y, self.w, self.h)

    def update(self, dt, scene):
        self.t += dt
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.dead:
            return
        if self.dying:
            self.die_t -= dt
            if self.rng.random() < 0.5:
                ex = self.x + self.rng.random() * self.w
                ey = self.y + self.rng.random() * self.h
                scene.add_explosion(ex, ey, 12 + self.rng.random() * 8, quiet=True)
            if self.die_t <= 0:
                self.dead = True
            return
        p = scene.player
        self.aim_x = p.cx - self.cx
        self.aim_y = p.cy - self.cy
        if self.kind == "falcon":
            self.y = 126 + math.sin(self.t * 1.3) * 24
        if self.phase == 1 and self.hp <= self.max_hp * 0.5:
            self.phase = 2
            scene.on_boss_phase()
        if not self.active:
            return
        mul = 1.0 if self.phase == 1 else 1.4
        if self.kind == "tank":
            self._tank(dt, scene, p, mul)
        elif self.kind == "falcon":
            self._falcon(dt, scene, p, mul)
        else:
            self._core(dt, scene, p, mul)

    def _tank(self, dt, scene, p, mul):
        self.t_shot -= dt
        if self.t_shot <= 0 and not p.dead:
            self.t_shot = 1.7 / mul
            px, py = self.x + self.w - 40, self.y + 14
            ang = math.atan2(p.cy - py, p.cx - px)
            mx, my = px + math.cos(ang) * 34, py + math.sin(ang) * 34
            for off in (-0.15, 0.0, 0.15):
                scene.enemy_shoot(mx, my, ang + off, 112, "eorb")
            self.hit_flash = 0.0
        self.t_special -= dt
        if self.t_special <= 0 and not p.dead:
            self.t_special = 3.4 / mul
            sx, sy = self.cx, self.y + 6
            T = 1.15
            g = 260.0
            for tx in (p.cx - 44, p.cx, p.cx + 44):
                vx = max(-210.0, min(210.0, (tx - sx) / T))
                vy = (p.cy - 22 - sy - 0.5 * g * T * T) / T
                b = Bullet(sx, sy, vx, vy, dmg=1, kind="emortar", friendly=False, gravity=g, life=3.2)
                scene.enemy_bullets.append(b)
        if self.phase == 2:
            self.t_spawn -= dt
            if self.t_spawn <= 0:
                self.t_spawn = 5.2
                scene.spawn_enemy_at("rusher", self.x - 26, self.floor_y)

    def _falcon(self, dt, scene, p, mul):
        self.t_shot -= dt
        if self.t_shot <= 0 and not p.dead:
            self.t_shot = 2.0 / mul
            sx, sy = self.x + 14, self.y + 34
            ang = math.atan2(p.cy - sy, p.cx - sx)
            for off in (-0.36, -0.18, 0.0, 0.18, 0.36):
                scene.enemy_shoot(sx, sy, ang + off, 105, "eorb")
        self.t_small -= dt
        if self.t_small <= 0 and not p.dead:
            self.t_small = 1.15 / mul
            sx, sy = self.x + 12, self.y + 22
            ang = math.atan2(p.cy - sy, p.cx - sx)
            offs = (0.0,) if self.phase == 1 else (-0.1, 0.1)
            for off in offs:
                scene.enemy_shoot(sx, sy, ang + off, 122, "ebullet")

    def _core(self, dt, scene, p, mul):
        self.t_shot -= dt
        if self.t_shot <= 0 and not p.dead:
            self.t_shot = 2.3 / mul
            n = 10
            base = self.t * 0.7
            for i in range(n):
                a = base + i * (2.0 * math.pi / n)
                scene.enemy_shoot(self.cx, self.cy, a, 92, "eorb")
        self.t_small -= dt
        if self.t_small <= 0 and not p.dead:
            self.t_small = 1.2 / mul
            for sy in (self.y + 20, self.y + self.h - 20):
                sx = self.x + 4
                ang = math.atan2(p.cy - sy, p.cx - sx)
                scene.enemy_shoot(sx, sy, ang, 120, "ebullet")
        if self.phase == 2:
            self.spiral_t -= dt
            if self.spiral_t <= 0 and not p.dead:
                self.spiral_t = 0.17
                self.spiral_ang += 0.55
                for off in (0.0, math.pi):
                    scene.enemy_shoot(self.cx, self.cy, self.spiral_ang + off, 100, "eorb")

    def take_hit(self, dmg, scene):
        if not self.active or self.dying or self.dead:
            return False
        self.hp -= dmg
        self.hit_flash = 0.08
        scene.audio.play("boss_hit")
        if self.hp <= 0:
            self.hp = 0
            self.dying = True
            self.die_t = 1.9
            scene.on_boss_dying()
        return True

    def draw(self, surf, ox, oy):
        art.draw_boss(surf, self, ox, oy, self.t)
