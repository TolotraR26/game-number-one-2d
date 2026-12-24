"""Boucle de jeu, fenetre, mise a l'echelle pixel-perfect et transitions."""

import json
import os

import pygame

from .settings import VW, VH, FPS, TITLE, DEFAULT_WINDOW, START_LIVES
from .input import InputManager
from .audio import Audio, RATE
from .scenes import TitleScene, PlayScene


class Game:
    def __init__(self, window=None, audio=True, touch=None, fullscreen=False, headless=False):
        if headless:
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        pygame.mixer.pre_init(RATE, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption(TITLE)
        size = window or DEFAULT_WINDOW
        flags = pygame.RESIZABLE
        if fullscreen:
            flags |= pygame.FULLSCREEN
        self.screen = pygame.display.set_mode(size, flags)
        self.canvas = pygame.Surface((VW, VH))
        self.clock = pygame.time.Clock()
        self.window_size = self.screen.get_size()
        self._compute_view()
        self.audio = Audio(audio)
        self.input = InputManager(self)
        if touch is None:
            touch = self._detect_touch()
        self.input.enable_touch(bool(touch))
        self.high_score = self._load_high_score()
        self.scene = None
        self._next_scene = None
        self.running = True
        self._transition(0.0)
        self._transition(0.0)
        self._set_scene(TitleScene(self))

    # --- fenetre -------------------------------------------------------
    @staticmethod
    def _detect_touch():
        if os.environ.get("RANGER_TOUCH") == "1":
            return True
        return "ANDROID_ARGUMENT" in os.environ or "P4A_BOOTSTRAP" in os.environ

    def _compute_view(self):
        w, h = self.window_size
        s = min(w / VW, h / VH)
        si = int(s)
        if si >= 1 and (VW * si) * (VH * si) >= 0.5 * w * h:
            s = float(si)
        dest_w = max(1, int(round(VW * s)))
        dest_h = max(1, int(round(VH * s)))
        self.view_scale = s
        self.view_rect = pygame.Rect((w - dest_w) // 2, (h - dest_h) // 2, dest_w, dest_h)

    def virtual_from_window(self, pos):
        return ((pos[0] - self.view_rect.x) / self.view_scale,
                (pos[1] - self.view_rect.y) / self.view_scale)

    def toggle_fullscreen(self):
        try:
            pygame.display.toggle_fullscreen()
        except Exception:
            return
        self.screen = pygame.display.get_surface()
        self.window_size = self.screen.get_size()
        self._compute_view()
        self.input.touch.layout(self.window_size)

    def _on_resize(self, w, h):
        self.screen = pygame.display.set_mode((max(320, w), max(180, h)), pygame.RESIZABLE)
        self.window_size = self.screen.get_size()
        self._compute_view()
        self.input.touch.layout(self.window_size)

    # --- sauvegarde ----------------------------------------------------
    @staticmethod
    def _save_path():
        return os.path.join(os.path.expanduser("~"), ".ranger_force.json")

    def _load_high_score(self):
        try:
            with open(self._save_path(), "r", encoding="utf-8") as f:
                return int(json.load(f).get("high_score", 0))
        except Exception:
            return 0

    def submit_score(self, score):
        if score > self.high_score:
            self.high_score = int(score)
            try:
                with open(self._save_path(), "w", encoding="utf-8") as f:
                    json.dump({"high_score": self.high_score}, f)
            except Exception:
                pass

    # --- scenes --------------------------------------------------------
    def _set_scene(self, scene):
        self.scene = scene
        scene.enter()

    def change_scene(self, scene):
        self._next_scene = scene

    def _transition(self, dt):
        if self._next_scene is not None:
            nxt = self._next_scene
            self._next_scene = None
            self._set_scene(nxt)

    # --- boucle --------------------------------------------------------
    def process_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.VIDEORESIZE:
                self._on_resize(event.w, event.h)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                self.toggle_fullscreen()
            else:
                self.input.feed(event)

    def step(self, dt, forced=None, render=True):
        """Avance d'une image. `forced` : InputState impose (tests automatiques)."""
        inp = forced if forced is not None else self.input.snapshot()
        self.scene.update(dt, inp)
        self._transition(dt)
        if render:
            self.scene.draw(self.canvas)
            self.present()

    def present(self):
        self.screen.fill((0, 0, 0))
        if self.view_rect.size == (VW, VH):
            scaled = self.canvas
        else:
            scaled = pygame.transform.scale(self.canvas, self.view_rect.size)
        self.screen.blit(scaled, self.view_rect.topleft)
        if getattr(self.scene, "show_touch", False):
            self.input.touch.draw(self.screen)
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            if dt > 0.05:
                dt = 0.05
            self.process_events()
            if not self.running:
                break
            self.step(dt)
        pygame.quit()
