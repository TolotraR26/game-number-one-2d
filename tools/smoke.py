#!/usr/bin/env python3
"""Test automatique de Ranger Force (sans affichage).

Pilote le vrai jeu : menu, intro, traversee des 3 niveaux par un bot,
combat de boss, victoire, pause, game over, commandes tactiles, audio.
Ecrit des captures d'ecran dans screenshots/.

    python tools/smoke.py
"""

import math
import os
import sys
import time

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
os.environ["RANGER_TOUCH"] = "0"

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

from ranger_force.game import Game  # noqa: E402
from ranger_force import scenes  # noqa: E402
from ranger_force.settings import TILE, VW, VH, START_LIVES  # noqa: E402
from ranger_force.input import InputState  # noqa: E402

DT = 1.0 / 60.0
SHOTS = os.path.join(ROOT, "screenshots")
os.makedirs(SHOTS, exist_ok=True)


def neutral():
    return InputState()


def press(**kw):
    inp = InputState()
    for k, v in kw.items():
        setattr(inp, k, v)
    return inp


def shot(game, name):
    game.scene.draw(game.canvas)
    game.present()
    path = os.path.join(SHOTS, name + ".png")
    pygame.image.save(game.canvas, path)
    return path


def shot_window(game, name):
    """Capture la fenetre complete (avec les commandes tactiles)."""
    game.scene.draw(game.canvas)
    game.present()
    path = os.path.join(SHOTS, name + ".png")
    pygame.image.save(game.screen, path)
    return path


def skip_to_play(game, max_frames=400):
    """Depuis une IntroScene, avance jusqu'a la PlayScene."""
    for i in range(max_frames):
        if isinstance(game.scene, scenes.PlayScene):
            return game.scene
        if isinstance(game.scene, scenes.IntroScene):
            game.step(DT, press(confirm_pressed=True), render=False)
        else:
            raise AssertionError("scene inattendue: %r" % game.scene)
    raise AssertionError("intro bloquee")


def traverse_stage(game, max_frames=8000, shot_at=None, shot_name=None):
    """Bot : court a droite, saute les murs et les fosses, tire en continu."""
    scene = game.scene
    assert isinstance(scene, scenes.PlayScene), scene
    for i in range(max_frames):
        assert game.scene is scene, "changement de scene pendant la traversee"
        p = scene.player
        p.invuln = 999.0
        inp = neutral()
        inp.right = True
        inp.fire_held = True
        if p.on_ground:
            foot_row = int((p.y + p.h + 1) // TILE)
            ahead_c = int((p.x + p.w + 6) // TILE)
            sup = any(scene.tmap.get(ahead_c, r) in (1, 2) for r in range(foot_row, scene.tmap.rows))
            blocked = scene.tmap.solid_at(ahead_c, foot_row - 1)
            if (not sup) or blocked:
                inp.jump_pressed = True
                inp.jump_held = True
        if shot_at is not None and i == shot_at:
            game.step(DT, inp, render=True)
            shot(game, shot_name)
        else:
            game.step(DT, inp, render=False)
        if scene.boss is not None:
            return i
    raise AssertionError("bot bloque : x=%.0f (col %.1f) apres %d images"
                         % (scene.player.x, scene.player.x / TILE, max_frames))


def fight_boss(game, max_frames=7000, shot_name=None, shot_ratio=0.55):
    """Bot : se place et tire sur le boss jusqu'a la victoire."""
    scene = game.scene
    boss = scene.boss
    assert boss is not None
    kind = boss.kind
    took_shot = False
    for i in range(max_frames):
        p = scene.player
        p.invuln = 999.0
        inp = neutral()
        inp.fire_held = True
        if kind == "tank":
            if p.cx < boss.x - 30:
                inp.right = True
            elif boss.cx > p.cx:
                inp.right = True
            else:
                inp.left = True
        else:
            target = boss.cx - 6
            if p.cx < target - 3:
                inp.right = True
            elif p.cx > target + 3:
                inp.left = True
            else:
                inp.up = True
        if shot_name and not took_shot and boss.active and boss.hp <= boss.max_hp * shot_ratio:
            took_shot = True
            game.step(DT, inp, render=True)
            shot(game, shot_name)
        else:
            game.step(DT, inp, render=False)
        if scene.state == "clear":
            return i
    raise AssertionError("boss %s non vaincu : hp=%s etat=%s" % (kind, boss.hp, scene.state))


def finish_clear(game, shot_name=None):
    scene = game.scene
    assert scene.state == "clear"
    for _ in range(34):
        game.step(DT, neutral(), render=False)
    if shot_name:
        game.step(DT, neutral(), render=True)
        shot(game, shot_name)
    for _ in range(400):
        game.step(DT, press(confirm_pressed=True), render=False)
        if not isinstance(game.scene, scenes.PlayScene):
            return
    raise AssertionError("ecran de fin de niveau bloque")


def main():
    t0 = time.time()
    game = Game(window=(1024, 576), audio=False, touch=False, headless=True)
    save_file = "/tmp/ranger_force_smoke_score.json"
    if os.path.exists(save_file):
        os.remove(save_file)
    game._save_path = lambda: save_file

    # --- 1. titre -----------------------------------------------------
    for _ in range(30):
        game.step(DT, neutral(), render=False)
    assert isinstance(game.scene, scenes.TitleScene)
    shot(game, "01_title")
    print("[ok] titre")

    # --- 2. commandes ------------------------------------------------
    game.change_scene(scenes.ControlsScene(game))
    game.step(DT, neutral(), render=False)
    shot(game, "02_controls")
    game.step(DT, press(confirm_pressed=True), render=False)
    assert isinstance(game.scene, scenes.TitleScene)
    print("[ok] commandes")

    # --- 3. partie : intro -------------------------------------------
    game.step(DT, press(start_pressed=True), render=False)
    assert isinstance(game.scene, scenes.IntroScene)
    for _ in range(20):
        game.step(DT, neutral(), render=False)
    shot(game, "03_intro")
    scene = skip_to_play(game)
    assert scene.stage == 0
    assert scene.lives == START_LIVES and scene.score == 0
    print("[ok] intro -> niveau 1")

    # --- 4. les trois niveaux ----------------------------------------
    names = ("stage1", "stage2", "stage3")
    for stage in range(3):
        scene = game.scene
        assert isinstance(scene, scenes.PlayScene) and scene.stage == stage, (type(scene), stage)
        n = traverse_stage(game, shot_at=260, shot_name="0%d_%s" % (4 + stage * 2, names[stage]))
        assert scene.boss is not None
        # petit ecran d'avertissement
        for _ in range(45):
            p = scene.player
            p.invuln = 999.0
            game.step(DT, neutral(), render=False)
        if stage == 0:
            shot(game, "05_boss_warning")
        shot_name = "0%d_%s_boss" % (5 + stage * 2, names[stage])
        nb = fight_boss(game, shot_name=shot_name)
        bal = scene.bonus
        print("[ok] niveau %d : traverse en %d images, boss vaincu en %d images, score=%d bonus=%d"
              % (stage + 1, n, nb, scene.score, bal))
        assert scene.score > 0 and bal > 0
        if stage == 0:
            shot(game, "11_stage_clear")
        finish_clear(game)
        if stage < 2:
            assert isinstance(game.scene, scenes.IntroScene), game.scene
            for _ in range(10):
                game.step(DT, neutral(), render=False)
            if stage == 0:
                shot(game, "12_intro2")
            skip_to_play(game)
        else:
            assert isinstance(game.scene, scenes.VictoryScene), game.scene

    # --- 5. victoire -------------------------------------------------
    for _ in range(70):
        game.step(DT, neutral(), render=False)
    shot(game, "10_victory")
    final_score = game.scene.score
    assert game.high_score == final_score and final_score > 0
    assert os.path.exists(save_file), "high score non sauvegarde"
    game.step(DT, press(confirm_pressed=True), render=False)
    assert isinstance(game.scene, scenes.TitleScene)
    print("[ok] victoire, score final %d, meilleur score sauvegarde" % final_score)

    # --- 6. chute dans une fosse -------------------------------------
    game.change_scene(scenes.PlayScene(game, 0, 0, START_LIVES))
    game.step(DT, neutral(), render=False)
    scene = game.scene
    scene.player.x = 23 * TILE
    scene.player.y = 100.0
    scene.player.vy = 0.0
    scene.player.on_ground = False
    for _ in range(90):
        game.step(DT, neutral(), render=False)
        if scene.lives < START_LIVES:
            break
    assert scene.lives == START_LIVES - 1, scene.lives
    for _ in range(160):
        game.step(DT, neutral(), render=False)
        if not scene.player.dead:
            break
    assert not scene.player.dead, "pas de reapparition apres une chute"
    print("[ok] chute dans une fosse -> perte d'une vie -> reapparition")

    # --- 7. pause ----------------------------------------------------
    inp = press(start_pressed=True)
    game.step(DT, inp, render=False)
    assert scene.state == "paused"
    for _ in range(3):
        game.step(DT, neutral(), render=False)
    shot(game, "13_pause")
    game.step(DT, press(back_pressed=True), render=False)
    assert scene.state == "play"
    print("[ok] pause / reprise")

    # --- 8. game over ------------------------------------------------
    guard = 0
    while scene.state == "play" and guard < 10:
        guard += 1
        if not scene.player.dead:
            scene.player.invuln = 0.0
            assert scene.player.hit(scene), "hit refuse (essai %d)" % guard
        for _ in range(200):
            game.step(DT, neutral(), render=False)
            if scene.state == "gameover" or not scene.player.dead:
                break
    assert scene.state == "gameover", (scene.state, scene.lives)
    assert scene.lives == 0
    for _ in range(45):
        game.step(DT, neutral(), render=False)
    shot(game, "14_gameover")
    by = press(back_pressed=True)
    game.step(DT, by, render=False)
    assert isinstance(game.scene, scenes.TitleScene)
    # game over -> reessayer
    game.step(DT, press(start_pressed=True), render=False)
    scene = skip_to_play(game)
    guard = 0
    while scene.state == "play" and guard < 10:
        guard += 1
        if not scene.player.dead:
            scene.player.invuln = 0.0
            scene.player.hit(scene)
        for _ in range(200):
            game.step(DT, neutral(), render=False)
            if scene.state == "gameover" or not scene.player.dead:
                break
    assert scene.state == "gameover"
    for _ in range(36):
        game.step(DT, neutral(), render=False)
    game.step(DT, press(start_pressed=True), render=False)
    assert isinstance(game.scene, scenes.PlayScene) and game.scene is not scene
    assert game.scene.lives == START_LIVES
    print("[ok] game over -> menu / reessayer")

    # --- 9. commandes tactiles ---------------------------------------
    game.input.enable_touch(True)
    game.change_scene(scenes.PlayScene(game, 1, 0, START_LIVES))
    game.step(DT, neutral(), render=False)
    scene = game.scene
    tw = game.input.touch
    w, h = game.window_size

    def finger(kind, fid, pos):
        ev = pygame.event.Event(kind, {"touch_id": 1, "finger_id": fid, "x": pos[0] / w, "y": pos[1] / h,
                                       "dx": 0.0, "dy": 0.0, "pressure": 1.0})
        tw.feed(ev)

    sx, sy = tw.stick_c
    finger(pygame.FINGERDOWN, 1, (sx + 30, sy))
    finger(pygame.FINGERMOTION, 1, (sx + 70, sy - 4))
    finger(pygame.FINGERDOWN, 2, tw.fire_c)
    finger(pygame.FINGERDOWN, 3, tw.jump_c)
    inp = game.input.snapshot()
    assert inp.right and not inp.left, "joystick droit"
    assert inp.fire_held and inp.jump_held and inp.jump_pressed, "tir + saut"
    scene.player.invuln = 999.0
    for _ in range(24):
        game.step(DT, render=False)
    shot_window(game, "15_touch")
    assert scene.player.x > 60, "le joueur doit avancer avec le joystick"
    # saut maintenu : pas de nouveau saut
    inp = game.input.snapshot()
    assert not inp.jump_pressed
    # pause tactile
    pr = tw.pause_rect
    finger(pygame.FINGERDOWN, 4, pr.center)
    inp = game.input.snapshot()
    assert inp.pause_pressed, "bouton pause tactile"
    finger(pygame.FINGERUP, 4, pr.center)
    finger(pygame.FINGERUP, 2, tw.fire_c)
    finger(pygame.FINGERUP, 3, tw.jump_c)
    finger(pygame.FINGERUP, 1, (sx + 70, sy))
    game.step(DT, press(pause_pressed=True), render=False)   # mettre en pause
    assert scene.state == "paused", scene.state
    game.step(DT, press(pause_pressed=True), render=False)   # reprendre
    assert scene.state == "play", scene.state
    # tap simple -> confirmation (menu)
    finger(pygame.FINGERDOWN, 5, (w * 0.5, h * 0.4))
    finger(pygame.FINGERUP, 5, (w * 0.5 + 1, h * 0.4))
    inp = game.input.snapshot()
    assert inp.confirm_pressed and inp.tap_pos is not None, "tap"
    game.input.enable_touch(False)
    print("[ok] commandes tactiles (joystick, tir, saut, pause, tap)")

    # --- 10. audio ---------------------------------------------------
    from ranger_force.audio import Audio, SONGS, render_song, RATE
    aud = Audio(enabled=True)
    assert aud.enabled, "audio indisponible"
    for nm in ("shoot", "shoot_mg", "shoot_spread", "shoot_laser", "jump", "hit", "enemy_shot",
               "explode", "big_explode", "powerup", "player_die", "clear", "select", "start",
               "boss_hit", "warning", "oneup"):
        assert nm in aud.sounds, nm
        aud.play(nm)
    for nm, spec in SONGS.items():
        buf = render_song(spec)
        sample = buf[::5]
        rms = math.sqrt(sum(v * v for v in sample) / len(sample))
        peak = max(abs(v) for v in sample)
        assert 0.02 < rms < 0.9 and peak <= 2.0, (nm, rms, peak)
        print("    musique %-7s %5.1fs  rms=%.2f  peak=%.2f" % (nm, len(buf) / RATE, rms, peak))
    aud.play_music("title")
    assert aud.current == "title"
    aud.play_music("stage1")
    assert aud.current == "stage1"
    aud.stop_music()
    print("[ok] audio (17 effets + %d musiques)" % len(SONGS))

    print("TERMINE en %.1fs - captures dans screenshots/" % (time.time() - t0))


if __name__ == "__main__":
    main()
