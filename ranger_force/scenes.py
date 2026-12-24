"""Scenes du jeu : titre, commandes, intro de niveau, jeu, victoire."""

import math
import random
from types import SimpleNamespace

import pygame

from .settings import (
    VW, VH, TILE, START_LIVES, MAX_LIVES, INVULN_TIME, WEAPONS, TITLE, VERSION,
)
from .pixelfont import draw_text, text_size
from .tilemap import rects_overlap
from . import art
from .entities import (
    Player, Bullet, Pickup, Boss, create_enemy, ENEMY_BULLET_SPEED,
)
from .levels import get_level, stage_count


def _dim(surf, alpha, color=(6, 6, 16)):
    ov = pygame.Surface((VW, VH), pygame.SRCALPHA)
    ov.fill((color[0], color[1], color[2], alpha))
    surf.blit(ov, (0, 0))


class Menu:
    """Menu vertical : clavier (haut/bas + entree) ou toucher direct."""

    def __init__(self, game, labels, y0, spacing=18, scale=1):
        self.game = game
        self.labels = list(labels)
        self.y0 = y0
        self.spacing = spacing
        self.scale = scale
        self.sel = 0
        self.rects = []

    def reset(self, labels=None, sel=0):
        if labels is not None:
            self.labels = list(labels)
        self.sel = sel

    def update(self, inp):
        n = len(self.labels)
        if inp.up_pressed:
            self.sel = (self.sel - 1) % n
            self.game.audio.play("select")
        elif inp.down_pressed:
            self.sel = (self.sel + 1) % n
            self.game.audio.play("select")
        if inp.tap_pos is not None:
            vx, vy = self.game.virtual_from_window(inp.tap_pos)
            for i, r in enumerate(self.rects):
                if r.collidepoint(vx, vy):
                    self.sel = i
                    self.game.audio.play("select")
                    return i
            return self.sel
        if inp.start_pressed:
            self.game.audio.play("select")
            return self.sel
        return None

    def draw(self, surf, cx=VW // 2):
        self.rects = []
        for i, label in enumerate(self.labels):
            y = self.y0 + i * self.spacing
            selected = i == self.sel
            col = (255, 232, 110) if selected else (184, 190, 214)
            txt = ("> " + label + " <") if selected else label
            r = draw_text(surf, txt, cx, y, col, self.scale, anchor="midtop")
            hit = pygame.Rect(0, 0, r.w + 30, r.h + 10)
            hit.center = r.center
            self.rects.append(hit)


class Scene:
    show_touch = False

    def __init__(self, game):
        self.game = game
        self.audio = game.audio

    def enter(self):
        pass

    def update(self, dt, inp):
        pass

    def draw(self, surf):
        pass


# ==========================================================================
# TITRE
# ==========================================================================

class TitleScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.t = 0.0
        self.cam = 0.0
        self.theme = art.get_theme("jungle")
        self.menu = Menu(game, ["JOUER", "COMMANDES"], 176, 18, 1)

    def enter(self):
        self.audio.play_music("title")

    def update(self, dt, inp):
        self.t += dt
        self.cam += dt * 14.0
        choice = self.menu.update(inp)
        if choice == 0:
            self.audio.play("start")
            self.game.change_scene(IntroScene(self.game, 0, 0, START_LIVES))
        elif choice == 1:
            self.game.change_scene(ControlsScene(self.game))

    def draw(self, surf):
        art.draw_background(surf, self.theme, self.cam)
        ground_y = VH - 34
        st = self.theme["style"]
        surf.fill(st["ground"], (0, ground_y, VW, VH - ground_y))
        surf.fill(st["top"], (0, ground_y, VW, 4))
        surf.fill(st["top_hi"], (0, ground_y, VW, 1))
        surf.fill(st["top_dark"], (0, ground_y + 4, VW, 1))
        rng = random.Random(4)
        for _ in range(40):
            surf.fill(st["ground_dark"], (rng.randrange(0, VW), rng.randrange(ground_y + 7, VH), 2, 1))

        # logo
        pulse = 0.5 + 0.5 * math.sin(self.t * 2.2)
        draw_text(surf, "RANGER", VW // 2, 34, (255, 246, 224), 5, anchor="midtop", shadow=(150, 36, 34))
        col2 = (255, int(206 + 36 * pulse), 90)
        draw_text(surf, "FORCE", VW // 2, 78, col2, 5, anchor="midtop", shadow=(150, 36, 34))
        pygame.draw.rect(surf, (255, 220, 100), (VW // 2 - 120, 122, 240, 1))
        draw_text(surf, "OPERATION TONNERRE", VW // 2, 128, (255, 240, 210), 1, anchor="midtop")

        # petits rangers de demonstration
        firing = (self.t % 1.4) < 0.16
        for cx, facing in ((58, 1), (VW - 58, -1)):
            r = SimpleNamespace(x=cx - 5, y=ground_y - 22, w=10, h=22, facing=facing, aim=(facing, 0),
                                on_ground=True, moving=False, run_phase=0.0,
                                shoot_anim=0.1 if firing else 0.0, prone=False, dead=False, invuln=0.0)
            art.draw_ranger(surf, r, 0, 0)
            if firing:
                mx = cx + facing * 14
                art.draw_muzzle_flash(surf, mx, ground_y - 14, facing, 0)

        if self.game.high_score > 0:
            draw_text(surf, "MEILLEUR SCORE " + f"{self.game.high_score:06d}", VW // 2, 152,
                      (255, 232, 130), 1, anchor="midtop")
        self.menu.draw(surf)

        if self.touch_active():
            draw_text(surf, "TOUCHEZ L'ECRAN POUR JOUER", VW // 2, VH - 44, (255, 255, 255), 1,
                      anchor="midtop")
        draw_text(surf, "ENTREE: VALIDER   HAUT/BAS: CHOISIR", VW // 2, VH - 14, (232, 236, 250), 1,
                  anchor="midtop")
        draw_text(surf, "V" + VERSION, VW - 6, VH - 12, (220, 226, 244), 1, anchor="topright")

    def touch_active(self):
        return self.game.input.touch.active


class ControlsScene(Scene):
    LINES = (
        ("DEPLACER / VISER", "FLECHES OU ZQSD / WASD"),
        ("SAUT", "ESPACE, K, C"),
        ("TIR (MAINTENIR)", "X, J, CTRL"),
        ("A PLAT VENTRE / VISER BAS", "BAS"),
        ("DESCENDRE D'UNE PLATEFORME", "BAS + SAUT"),
        ("PAUSE", "ENTREE OU P"),
        ("MANETTE", "CROIX + A SAUT + X TIR"),
        ("MOBILE", "JOYSTICK + TIR + SAUT"),
    )

    def __init__(self, game):
        super().__init__(game)
        self.theme = art.get_theme("jungle")

    def update(self, dt, inp):
        if inp.back_pressed or inp.confirm_pressed or inp.jump_pressed:
            self.game.change_scene(TitleScene(self.game))

    def draw(self, surf):
        art.draw_background(surf, self.theme, 120)
        _dim(surf, 185)
        draw_text(surf, "COMMANDES", VW // 2, 24, (255, 232, 110), 3, anchor="midtop")
        pygame.draw.rect(surf, (255, 220, 100), (VW // 2 - 110, 56, 220, 1))
        y = 76
        for left, right in self.LINES:
            draw_text(surf, left, 26, y, (236, 240, 255), 1)
            draw_text(surf, right, VW - 26, y, (255, 214, 120), 1, anchor="topright")
            y += 17
        draw_text(surf, "APPUYEZ SUR ENTREE POUR REVENIR", VW // 2, VH - 20, (200, 206, 228), 1,
                  anchor="midtop")


# ==========================================================================
# INTRO DE NIVEAU
# ==========================================================================

class IntroScene(Scene):
    def __init__(self, game, stage, score, lives):
        super().__init__(game)
        self.stage = stage
        self.score = score
        self.lives = lives
        self.level = get_level(stage)
        self.t = 0.0
        self._go = False

    def enter(self):
        self.audio.stop_music(200)

    def update(self, dt, inp):
        self.t += dt
        if self._go:
            return
        if self.t > 2.3 or (self.t > 0.25 and (inp.confirm_pressed or inp.jump_pressed)):
            self._go = True
            self.audio.play("start")
            self.game.change_scene(PlayScene(self.game, self.stage, self.score, self.lives))

    def draw(self, surf):
        surf.fill((8, 8, 18))
        for i in range(0, VW, 16):
            surf.fill((14, 14, 30), (i, 0, 8, VH))
        pygame.draw.rect(surf, (230, 54, 44), (0, 44, VW, 2))
        pygame.draw.rect(surf, (230, 54, 44), (0, 106, VW, 2))
        draw_text(surf, f"NIVEAU {self.stage + 1}", VW // 2, 56, (255, 232, 110), 4, anchor="midtop")
        draw_text(surf, self.level.name, VW // 2, 118, (255, 255, 255), 2, anchor="midtop")
        draw_text(surf, f"SCORE {self.score:06d}    VIES x{self.lives}", VW // 2, 152,
                  (190, 198, 226), 1, anchor="midtop")
        if (self.t * 2.5) % 1.0 < 0.65:
            draw_text(surf, "PRET ?", VW // 2, 204, (255, 214, 120), 2, anchor="midtop")


# ==========================================================================
# JEU
# ==========================================================================

BOSS_SCORE = {0: 3000, 1: 5000, 2: 8000}


class PlayScene(Scene):
    show_touch = True

    def __init__(self, game, stage, score=0, lives=START_LIVES):
        super().__init__(game)
        self.stage = stage
        self.start_score = score
        self.score = score
        self.lives = lives
        self.level = get_level(stage)
        self.theme = art.get_theme(self.level.theme)
        if getattr(self.level, "tile_surf", None) is None:
            self.level.tile_surf = art.render_tiles(self.level.tmap, self.theme["style"], seed=stage + 5)
        self.tile_surf = self.level.tile_surf
        self.tmap = self.level.tmap
        self.t = 0.0
        self.rng = random.Random(1234)
        self.cam_x = 0.0
        self.left_bound = 0.0
        self.right_bound = float(self.level.width_px)
        self.state = "play"
        self.warn_t = 0.0
        self.clear_t = 0.0
        self.overlay_t = 0.0
        self.bonus = 0
        self.boss = None
        self.shake_t = 0.0
        self.shake_mag = 0.0
        self.msg = ""
        self.msg_col = (255, 236, 130)
        self.msg_t = 0.0
        self.pause_menu = Menu(game, ["REPRENDRE", "RECOMMENCER", "QUITTER"], 128, 18, 1)
        self.overlay_menu = Menu(game, ["REESSAYER", "MENU"], 170, 18, 1)
        self._leaving = False
        self._reset_runtime()

    def _reset_runtime(self):
        lv = self.level
        self.player = Player(*lv.player_spawn)
        self.player.invuln = 1.4
        self.safe_pos = lv.player_spawn
        self.enemies = []
        self.pickups = []
        for sp in lv.spawns:
            if sp["kind"] == "capsule":
                self.pickups.append(Pickup(sp["x"], sp["y"], sp.get("weapon"), falling=True))
            else:
                e = create_enemy(sp)
                if e is not None:
                    self.enemies.append(e)
        self.player_bullets = []
        self.enemy_bullets = []
        self.particles = []
        lock = lv.width_px - VW
        self.cam_x = max(0.0, min(lock, self.player.cx - VW * 0.38))

    def enter(self):
        self.audio.play_music(self.level.music)

    # --- helpers -------------------------------------------------------
    def shake(self, mag, dur):
        self.shake_mag = max(self.shake_mag, mag)
        self.shake_t = max(self.shake_t, dur)

    def message(self, text, col=(255, 236, 130), dur=1.6):
        self.msg = text
        self.msg_col = col
        self.msg_t = dur

    def enemy_shoot(self, x, y, ang, speed, kind="ebullet", dmg=1, gravity=0.0):
        b = Bullet(x, y, math.cos(ang) * speed, math.sin(ang) * speed, dmg=dmg,
                   kind=kind, friendly=False, gravity=gravity)
        self.enemy_bullets.append(b)
        if self.cam_x - 24 < x < self.cam_x + VW + 24:
            self.audio.play("enemy_shot")

    def add_explosion(self, x, y, radius=12, quiet=False):
        radius = int(radius)
        cols = ((255, 236, 150), (255, 176, 70), (240, 90, 50), (130, 64, 44), (90, 90, 104))
        n = int(radius) + 6
        for _ in range(n):
            a = self.rng.random() * 6.283
            sp = self.rng.uniform(18.0, 20.0 + radius * 5.0)
            life = self.rng.uniform(0.25, 0.62)
            self.particles.append([x, y, math.cos(a) * sp, math.sin(a) * sp - 24.0, life, life,
                                   self.rng.choice(cols), self.rng.choice((1, 2, 2, 3))])
        for _ in range(max(2, radius // 5)):
            life = self.rng.uniform(0.4, 0.9)
            a = self.rng.random() * 6.283
            self.particles.append([x, y, math.cos(a) * 14.0, -self.rng.uniform(12.0, 34.0), life, life,
                                   (86, 86, 100), 2])

    def add_pickup(self, x, y, weapon):
        self.pickups.append(Pickup(x, y, weapon, falling=False))

    def spawn_enemy_at(self, kind, cx, bottom):
        e = create_enemy({"kind": kind, "x": cx, "y": bottom, "weapon": None})
        if e is not None:
            e.activate(self)
            self.enemies.append(e)

    def on_player_shoot(self, p):
        snd = {"RIFLE": "shoot", "MACHINE": "shoot_mg", "SPREAD": "shoot_spread", "LASER": "shoot_laser"}[p.weapon]
        self.audio.play(snd)

    def on_player_died(self):
        self.lives = max(0, self.lives - 1)
        p = self.player
        self.audio.play("player_die")
        self.add_explosion(p.cx, p.cy, 14)
        self.shake(2.4, 0.45)

    def kill_player(self, fall=False):
        p = self.player
        if p.dead:
            return
        if fall:
            p.invuln = 0.0
            p.hit(self, force=True)
            if p.dead:
                p.x = max(self.cam_x + 8, min(p.x, self.cam_x + VW - 18))
                p.y = VH - 30
                p.vy = 0.0
        else:
            p.hit(self)

    def on_enemy_killed(self, e):
        self.score += e.score
        self.add_explosion(e.cx, e.cy, 14 if e.kind == "turret" else 11)
        self.audio.play("explode")
        self.shake(1.0, 0.10)

    def on_boss_phase(self):
        self.audio.play("warning")
        self.shake(2.0, 0.5)
        self.message("PHASE 2 !", (255, 120, 90), 1.4)

    def on_boss_dying(self):
        self.audio.play("big_explode")
        self.shake(3.2, 1.4)
        self.score += BOSS_SCORE.get(self.stage, 3000)

    def _start_boss(self):
        self.boss = Boss(self.level.boss_kind, self.level.width_px, self.level.floor_y)
        # les ennemis restes derriere l'ecran verrouille sont retires
        lock_px = self.level.width_px - VW
        self.enemies = [e for e in self.enemies if not e.dead and e.x >= lock_px]
        self.enemy_bullets = []
        self.warn_t = 1.9
        self.audio.play("warning")
        self.audio.play_music("boss")
        self.shake(2.0, 0.5)

    def _boss_defeated(self):
        self.state = "clear"
        self.clear_t = 0.0
        self._leaving = False
        self.bonus = 1000 * (self.stage + 1) + self.lives * 250
        self.score += self.bonus
        self.game.submit_score(self.score)
        self.audio.play("clear")
        self.audio.stop_music(350)
        self.shake(3.0, 1.0)

    def _respawn(self):
        p = self.player
        sx, sb = self.safe_pos
        if self.boss is not None:
            sx = max(self.cam_x + 24.0, min(sx, self.level.width_px - 130.0))
        p.reset(sx, sb, weapon="RIFLE", invuln=INVULN_TIME)
        # nettoyer les balles proches du point de reapparition
        self.enemy_bullets = [b for b in self.enemy_bullets
                              if math.hypot(b.x - sx, b.y - (sb - 12)) > 56.0]
        self.add_explosion(sx, sb - 12, 6, quiet=True)

    def _game_over(self):
        self.state = "gameover"
        self.overlay_t = 0.0
        self.game.submit_score(self.score)
        self.audio.stop_music(300)
        self.overlay_menu.reset(["REESSAYER", "MENU"], 0)

    # --- boucle --------------------------------------------------------
    def update(self, dt, inp):
        if self.shake_t > 0:
            self.shake_t = max(0.0, self.shake_t - dt)
            if self.shake_t == 0:
                self.shake_mag = 0.0
        if self.msg_t > 0:
            self.msg_t = max(0.0, self.msg_t - dt)

        if self.state == "paused":
            if inp.back_pressed or inp.pause_pressed:
                self.state = "play"
                return
            choice = self.pause_menu.update(inp)
            if choice == 0:
                self.state = "play"
            elif choice == 1:
                self.game.change_scene(PlayScene(self.game, self.stage, self.start_score, START_LIVES))
            elif choice == 2:
                self.game.change_scene(TitleScene(self.game))
            return

        if self.state == "gameover":
            self.overlay_t += dt
            choice = self.overlay_menu.update(inp)
            if inp.back_pressed:
                choice = 1
            if choice == 0 and self.overlay_t > 0.5:
                self.game.change_scene(PlayScene(self.game, self.stage, self.start_score, START_LIVES))
            elif choice == 1 and self.overlay_t > 0.3:
                self.game.change_scene(TitleScene(self.game))
            return

        if self.state == "clear":
            self.clear_t += dt
            self._update_particles(dt)
            if self.clear_t > 3.4 or (self.clear_t > 0.8 and inp.confirm_pressed):
                if not self._leaving:
                    self._leaving = True
                    if self.stage + 1 >= stage_count():
                        self.game.change_scene(VictoryScene(self.game, self.score, self.lives))
                    else:
                        self.game.change_scene(IntroScene(self.game, self.stage + 1, self.score,
                                                          min(MAX_LIVES, self.lives + 1)))
            return

        # --- etat "play"
        if inp.start_pressed or inp.pause_pressed:
            self.state = "paused"
            self.pause_menu.reset(None, 0)
            self.audio.play("select")
            return

        self.t += dt
        lv = self.level
        p = self.player

        if self.warn_t > 0:
            self.warn_t -= dt
            if self.warn_t <= 0 and self.boss is not None:
                self.boss.active = True

        # camera
        lock = lv.width_px - VW
        if self.boss is not None:
            if self.cam_x < lock:
                self.cam_x = min(float(lock), self.cam_x + 360.0 * dt)
        else:
            target = p.cx - VW * 0.38
            if target > self.cam_x:
                self.cam_x = min(target, float(lock))
            if p.cx > lv.arena_col * TILE and p.x + p.w > self.cam_x + 8:
                self._start_boss()
        self.left_bound = self.cam_x + 2.0
        self.right_bound = float(lv.width_px) - 6.0

        # joueur
        if p.dead:
            p.update(dt, inp, self)
            if p.death_timer <= 0:
                if self.lives > 0:
                    self._respawn()
                else:
                    self._game_over()
                    return
        else:
            p.update(dt, inp, self)
            if not p.dead and p.on_ground and not p.prone:
                self.safe_pos = (p.cx, p.bottom)

        # ennemis
        act_x = self.cam_x + VW + 24.0
        for e in self.enemies:
            if e.dead:
                continue
            if not e.active:
                if e.x < act_x:
                    e.activate(self)
            else:
                e.update(dt, self)
                if e.kind in ("rusher", "soldier") and e.t > 60.0:
                    pass

        # contact ennemis -> joueur
        if not p.dead:
            for e in self.enemies:
                if e.active and not e.dead and e.harmful:
                    if rects_overlap(p.x + 1, p.y + 1, p.w - 2, p.h - 2, e.x + 1, e.y + 1, e.w - 2, e.h - 2):
                        if p.hit(self):
                            break

        # balles du joueur
        for b in self.player_bullets:
            b.update(dt, self.cam_x)
            if b.dead:
                continue
            for e in self.enemies:
                if not e.active or e.dead:
                    continue
                if b.hits_rect(e.x, e.y, e.w, e.h):
                    if b.pierce:
                        if b.hits is None:
                            b.hits = set()
                        if id(e) in b.hits:
                            continue
                        b.hits.add(id(e))
                    else:
                        b.dead = True
                    e.hurt_by(b.dmg, self)
                    if b.dead:
                        break
            boss = self.boss
            if not b.dead and boss is not None and boss.active and not boss.dead and not boss.dying:
                if b.hits_rect(boss.x, boss.y, boss.w, boss.h):
                    if b.pierce:
                        if b.hits is None:
                            b.hits = set()
                        if "boss" not in b.hits:
                            b.hits.add("boss")
                            boss.take_hit(b.dmg, self)
                    else:
                        b.dead = True
                        boss.take_hit(b.dmg, self)

        # balles ennemies
        for b in self.enemy_bullets:
            b.update(dt, self.cam_x)
            if b.dead or p.dead:
                continue
            if b.hits_rect(p.x + 1.5, p.y + 1.5, p.w - 3.0, p.h - 3.0):
                b.dead = True
                p.hit(self)

        # boss
        boss = self.boss
        if boss is not None:
            boss.update(dt, self)
            if (boss.kind == "tank" and boss.active and not boss.dying and not boss.dead and not p.dead):
                if rects_overlap(p.x + 1, p.y + 1, p.w - 2, p.h - 2, boss.x, boss.y, boss.w, boss.h):
                    p.hit(self)
            if boss.dead and self.state == "play":
                self._boss_defeated()

        # bonus
        if not p.dead:
            for pk in self.pickups:
                if pk.dead:
                    continue
                if rects_overlap(pk.x, pk.y, pk.w, pk.h, p.x - 1, p.y - 1, p.w + 2, p.h + 2):
                    pk.dead = True
                    p.weapon = pk.weapon
                    self.score += 50
                    self.audio.play("powerup")
                    spec = WEAPONS[pk.weapon]
                    self.message(spec["label"] + " !", spec["color"], 1.5)
        for pk in self.pickups:
            if not pk.dead:
                pk.update(dt, self)

        # particules + nettoyage
        self._update_particles(dt)
        if self.player_bullets:
            self.player_bullets = [b for b in self.player_bullets if not b.dead]
        if self.enemy_bullets:
            self.enemy_bullets = [b for b in self.enemy_bullets if not b.dead]
        if any(e.dead for e in self.enemies):
            self.enemies = [e for e in self.enemies if not e.dead]
        if any(pk.dead for pk in self.pickups):
            self.pickups = [pk for pk in self.pickups if not pk.dead]

    def _update_particles(self, dt):
        if not self.particles:
            return
        keep = []
        for part in self.particles:
            part[4] -= dt
            if part[4] <= 0:
                continue
            part[0] += part[2] * dt
            part[1] += part[3] * dt
            part[3] += 150.0 * dt
            part[2] *= (1.0 - 1.6 * dt)
            keep.append(part)
        self.particles = keep

    # --- rendu ---------------------------------------------------------
    def draw(self, surf):
        ox = int(self.cam_x)
        oy = 0
        if self.shake_t > 0 and self.shake_mag > 0:
            ox += int((self.rng.random() * 2 - 1) * self.shake_mag * 1.8)
            oy += int((self.rng.random() * 2 - 1) * self.shake_mag)

        art.draw_background(surf, self.theme, self.cam_x)
        surf.blit(self.tile_surf, (-ox, -oy))

        for pk in self.pickups:
            pk.draw(surf, ox, oy, self.t)
        for e in self.enemies:
            if e.active and not e.dead and -48 < e.x - ox < VW + 48:
                e.draw(surf, ox, oy, self.t)
        if self.boss is not None and not self.boss.dead:
            self.boss.draw(surf, ox, oy)
        art.draw_ranger(surf, self.player, ox, oy)
        for b in self.player_bullets:
            b.draw(surf, ox, oy)
        for b in self.enemy_bullets:
            b.draw(surf, ox, oy)
        for part in self.particles:
            x = int(part[0] - ox)
            y = int(part[1] - oy)
            f = max(0.0, part[4] / part[5])
            col = (int(part[6][0] * f), int(part[6][1] * f), int(part[6][2] * f))
            s = part[7]
            pygame.draw.rect(surf, col, (x, y, s, s))

        self._draw_hud(surf)
        if self.state == "paused":
            self._draw_pause(surf)
        elif self.state == "gameover":
            self._draw_gameover(surf)
        elif self.state == "clear":
            self._draw_clear(surf)

    def _draw_hud(self, surf):
        # vies
        for i in range(self.lives):
            x = 8 + i * 11
            y = 7
            pygame.draw.rect(surf, (22, 20, 32), (x, y, 8, 9))
            pygame.draw.rect(surf, (244, 192, 142), (x + 1, y + 3, 6, 5))
            pygame.draw.rect(surf, (230, 54, 44), (x + 1, y + 2, 6, 2))
            pygame.draw.rect(surf, (255, 255, 255), (x + (5 if i == 0 else 5), y + 5, 1, 1))
        # arme
        spec = WEAPONS[self.player.weapon]
        col = spec["color"]
        label = spec["letter"] + " " + spec["label"]
        tw, th = text_size(label, 1)
        pygame.draw.rect(surf, (12, 12, 24), (6, 19, tw + 8, 11))
        pygame.draw.rect(surf, col, (6, 19, tw + 8, 11), 1)
        draw_text(surf, label, 10, 21, col, 1)
        # score (decale a gauche quand le bouton pause tactile occupe le coin)
        sx = VW - 8 - (18 if self.game.input.touch.active else 0)
        draw_text(surf, "SCORE " + f"{self.score:06d}", sx, 7, (255, 255, 255), 1, anchor="topright")
        # nom du niveau au debut
        if self.t < 2.8 and self.state == "play" and self.boss is None:
            draw_text(surf, f"NIVEAU {self.stage + 1} - {self.level.name}", VW // 2, 7,
                      (255, 236, 150), 1, anchor="midtop")
        # message (arme)
        if self.msg_t > 0 and self.state == "play":
            draw_text(surf, self.msg, VW // 2, 30, self.msg_col, 2, anchor="midtop")
        # barre de vie du boss
        boss = self.boss
        if boss is not None and boss.active and not boss.dead:
            bw = 170
            bx = VW // 2 - bw // 2
            by = VH - 17
            draw_text(surf, boss.name + ("  -  PHASE 2" if boss.phase == 2 else ""), VW // 2, by - 11,
                      (255, 236, 160), 1, anchor="midtop")
            pygame.draw.rect(surf, (12, 10, 20), (bx - 2, by - 2, bw + 4, 10))
            pygame.draw.rect(surf, (232, 230, 240), (bx - 1, by - 1, bw + 2, 8), 1)
            ratio = max(0.0, boss.hp / boss.max_hp)
            fill_col = (255, 84, 70) if boss.phase == 2 else (255, 176, 70)
            if ratio > 0:
                pygame.draw.rect(surf, fill_col, (bx, by, int(bw * ratio), 6))
                pygame.draw.rect(surf, (255, 236, 190), (bx, by, int(bw * ratio), 2))
        elif boss is None and self.warn_t > 0:
            pass
        # avertissement boss
        if self.warn_t > 0 and self.boss is not None and (self.warn_t * 5) % 1.0 < 0.62:
            tw2, th2 = text_size("ATTENTION", 3)
            band = pygame.Surface((VW, th2 + 14), pygame.SRCALPHA)
            band.fill((140, 16, 16, 170))
            surf.blit(band, (0, 100))
            draw_text(surf, "ATTENTION", VW // 2, 107, (255, 226, 120), 3, anchor="midtop")
            draw_text(surf, self.boss.name + " APPROCHE", VW // 2, 100 + th2 + 16, (255, 255, 255), 1,
                      anchor="midtop")

    def _draw_pause(self, surf):
        _dim(surf, 185)
        draw_text(surf, "PAUSE", VW // 2, 62, (255, 236, 120), 4, anchor="midtop")
        self.pause_menu.draw(surf)
        draw_text(surf, "HAUT/BAS: CHOISIR   ENTREE: VALIDER", VW // 2, VH - 22, (170, 176, 200), 1,
                  anchor="midtop")

    def _draw_gameover(self, surf):
        _dim(surf, 195, (10, 4, 10))
        draw_text(surf, "GAME OVER", VW // 2, 66, (255, 84, 70), 4, anchor="midtop", shadow=(60, 10, 10))
        draw_text(surf, f"SCORE {self.score:06d}", VW // 2, 122, (255, 255, 255), 2, anchor="midtop")
        draw_text(surf, "MEILLEUR SCORE " + f"{self.game.high_score:06d}", VW // 2, 148,
                  (255, 232, 130), 1, anchor="midtop")
        self.overlay_menu.draw(surf)
        draw_text(surf, "ECHAP: MENU", VW // 2, VH - 20, (170, 176, 200), 1, anchor="midtop")

    def _draw_clear(self, surf):
        _dim(surf, 150)
        last = self.stage + 1 >= stage_count()
        title = "MISSION ACCOMPLIE" if last else "NIVEAU TERMINE"
        draw_text(surf, title, VW // 2, 64, (255, 232, 110), 3, anchor="midtop", shadow=(120, 40, 20))
        draw_text(surf, f"SCORE {self.score:06d}", VW // 2, 108, (255, 255, 255), 2, anchor="midtop")
        draw_text(surf, f"BONUS +{self.bonus}    VIES x{self.lives}", VW // 2, 136, (200, 208, 236), 1,
                  anchor="midtop")
        if (self.clear_t * 2.5) % 1.0 < 0.65:
            draw_text(surf, "ENTREE: CONTINUER", VW // 2, 190, (255, 236, 150), 1, anchor="midtop")


# ==========================================================================
# VICTOIRE
# ==========================================================================

class VictoryScene(Scene):
    def __init__(self, game, score, lives):
        super().__init__(game)
        self.score = score
        self.lives = lives
        self.t = 0.0
        self.theme = art.get_theme("omega")

    def enter(self):
        self.audio.play_music("title")

    def update(self, dt, inp):
        self.t += dt
        if self.t > 0.9 and (inp.confirm_pressed or inp.back_pressed or inp.jump_pressed):
            self.audio.play("select")
            self.game.change_scene(TitleScene(self.game))

    def draw(self, surf):
        art.draw_background(surf, self.theme, self.t * 20.0)
        _dim(surf, 175)
        draw_text(surf, "MISSION ACCOMPLIE", VW // 2, 44, (255, 232, 110), 4, anchor="midtop", shadow=(120, 40, 20))
        draw_text(surf, "LE NOYAU OMEGA EST DETRUIT", VW // 2, 92, (255, 255, 255), 1, anchor="midtop")
        draw_text(surf, "RANGER FORCE", VW // 2, 118, (255, 246, 224), 2, anchor="midtop", shadow=(150, 36, 34))
        draw_text(surf, f"SCORE FINAL {self.score:06d}", VW // 2, 150, (255, 255, 255), 2, anchor="midtop")
        draw_text(surf, "MEILLEUR SCORE " + f"{self.game.high_score:06d}", VW // 2, 176,
                  (255, 232, 130), 1, anchor="midtop")
        if (self.t * 2.5) % 1.0 < 0.65:
            draw_text(surf, "ENTREE: RETOUR AU MENU", VW // 2, 214, (255, 236, 150), 1, anchor="midtop")
