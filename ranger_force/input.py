"""Entrees : clavier, manette et commandes tactiles (mobile)."""

import math

import pygame

from .pixelfont import draw_text

KEY_LEFT = (pygame.K_LEFT, pygame.K_a, pygame.K_q)
KEY_RIGHT = (pygame.K_RIGHT, pygame.K_d)
KEY_UP = (pygame.K_UP, pygame.K_w, pygame.K_z)
KEY_DOWN = (pygame.K_DOWN, pygame.K_s)
KEY_JUMP = (pygame.K_SPACE, pygame.K_k, pygame.K_c)
KEY_FIRE = (pygame.K_x, pygame.K_j, pygame.K_LCTRL, pygame.K_RCTRL)


class InputState:
    """Etat des entrees pour une image."""

    __slots__ = (
        "left", "right", "up", "down",
        "jump_pressed", "jump_held", "fire_pressed", "fire_held",
        "start_pressed", "pause_pressed", "back_pressed",
        "up_pressed", "down_pressed", "confirm_pressed", "any_pressed",
        "tap_pos",
    )

    def __init__(self):
        for name in self.__slots__:
            setattr(self, name, False)
        self.tap_pos = None


class TouchControls:
    """Joystick virtuel (gauche) + boutons TIR / SAUT (droite) + pause."""

    def __init__(self):
        self.active = False
        self.show = True
        self.pointers = {}
        self.stick = (0.0, 0.0)
        self.fire = False
        self.jump = False
        self.pause_edge = False
        self.tap_pos = None
        self._overlay = None
        self._overlay_size = None
        self.size = (1024, 576)
        self.layout((1024, 576))

    def layout(self, size):
        w, h = int(size[0]), int(size[1])
        self.size = (w, h)
        self.stick_c = (0.17 * h, h - 0.21 * h)
        self.stick_r = 0.13 * h
        self.knob_r = 0.055 * h
        self.stick_travel = 0.085 * h
        self.fire_c = (w - 0.16 * h, h - 0.17 * h)
        self.fire_r = 0.105 * h
        self.jump_c = (w - 0.36 * h, h - 0.12 * h)
        self.jump_r = 0.085 * h
        self.pause_rect = pygame.Rect(int(w - 0.095 * h), int(0.03 * h), int(0.065 * h), int(0.065 * h))
        self._overlay = None
        self.pointers.clear()
        self.stick = (0.0, 0.0)
        self.fire = False
        self.jump = False

    @staticmethod
    def _dist(p, c):
        return math.hypot(p[0] - c[0], p[1] - c[1])

    def _recompute(self):
        sx = sy = 0.0
        fire = jump = False
        for p in self.pointers.values():
            zone = p["zone"]
            if zone == "stick":
                dx = p["x"] - self.stick_c[0]
                dy = p["y"] - self.stick_c[1]
                d = math.hypot(dx, dy)
                tr = self.stick_travel * 1.25
                if d > tr:
                    dx *= tr / d
                    dy *= tr / d
                sx, sy = dx / tr, dy / tr
                p["kx"] = self.stick_c[0] + dx
                p["ky"] = self.stick_c[1] + dy
            elif zone == "none":
                pos = (p["x"], p["y"])
                if self._dist(pos, self.fire_c) <= self.fire_r * 1.15:
                    fire = True
                if self._dist(pos, self.jump_c) <= self.jump_r * 1.2:
                    jump = True
        self.stick = (sx, sy)
        self.fire = fire
        self.jump = jump

    def _down(self, pid, pos):
        h = self.size[1]
        if self.pause_rect.collidepoint(pos) and not any(p["zone"] == "pause" for p in self.pointers.values()):
            self.pointers[pid] = {"zone": "pause", "x": pos[0], "y": pos[1], "x0": pos[0], "y0": pos[1],
                                  "t0": pygame.time.get_ticks() / 1000.0, "moved": 0.0}
            self.pause_edge = True
            self._recompute()
            return
        zone = "none"
        if self._dist(pos, self.stick_c) <= self.stick_r * 1.7:
            if not any(p["zone"] == "stick" for p in self.pointers.values()):
                zone = "stick"
        self.pointers[pid] = {"zone": zone, "x": pos[0], "y": pos[1], "x0": pos[0], "y0": pos[1],
                              "t0": pygame.time.get_ticks() / 1000.0, "moved": 0.0,
                              "kx": self.stick_c[0], "ky": self.stick_c[1]}
        self._recompute()

    def _move(self, pid, pos):
        p = self.pointers.get(pid)
        if p is None:
            return
        p["moved"] += abs(pos[0] - p["x"]) + abs(pos[1] - p["y"])
        p["x"], p["y"] = pos[0], pos[1]
        self._recompute()

    def _up(self, pid, pos):
        p = self.pointers.pop(pid, None)
        if p is not None and p["zone"] == "none":
            dt = pygame.time.get_ticks() / 1000.0 - p["t0"]
            if p["moved"] < 0.03 * self.size[1] and dt < 0.5:
                self.tap_pos = pos
        self._recompute()

    def feed(self, event):
        """Retourne True si l'evenement a ete consomme."""
        if not self.active:
            return False
        t = event.type
        w, h = self.size
        if t == pygame.FINGERDOWN or t == pygame.FINGERMOTION or t == pygame.FINGERUP:
            pid = ("f", int(event.finger_id))
            pos = (event.x * w, event.y * h)
            if t == pygame.FINGERDOWN:
                self._down(pid, pos)
            elif t == pygame.FINGERMOTION:
                self._move(pid, pos)
            else:
                self._up(pid, pos)
            return True
        if t in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP):
            if getattr(event, "touch", False):
                return False
            pid = ("m", 0)
            pos = event.pos
            if t == pygame.MOUSEBUTTONDOWN:
                if event.button != 1:
                    return False
                self._down(pid, pos)
            elif t == pygame.MOUSEMOTION:
                if pid in self.pointers:
                    self._move(pid, pos)
            else:
                if event.button == 1 and pid in self.pointers:
                    self._up(pid, pos)
            return True
        return False

    def draw(self, window):
        if not self.active or not self.show:
            return
        w, h = self.size
        if self._overlay is None or self._overlay_size != (w, h):
            self._overlay = pygame.Surface((w, h), pygame.SRCALPHA)
            self._overlay_size = (w, h)
        ov = self._overlay
        ov.fill((0, 0, 0, 0))
        line_w = max(2, int(h * 0.0045))
        # joystick
        pygame.draw.circle(ov, (255, 255, 255, 24), (int(self.stick_c[0]), int(self.stick_c[1])), int(self.stick_r))
        pygame.draw.circle(ov, (255, 255, 255, 110), (int(self.stick_c[0]), int(self.stick_c[1])), int(self.stick_r), line_w)
        kx, ky = self.stick_c
        for p in self.pointers.values():
            if p["zone"] == "stick":
                kx, ky = p["kx"], p["ky"]
        pygame.draw.circle(ov, (255, 255, 255, 130), (int(kx), int(ky)), int(self.knob_r))
        # tir
        fc = (int(self.fire_c[0]), int(self.fire_c[1]))
        col = (255, 120, 70) if self.fire else (255, 255, 255)
        pygame.draw.circle(ov, (col[0], col[1], col[2], 95 if self.fire else 26), fc, int(self.fire_r))
        pygame.draw.circle(ov, (col[0], col[1], col[2], 190), fc, int(self.fire_r), line_w)
        # saut
        jc = (int(self.jump_c[0]), int(self.jump_c[1]))
        col = (120, 220, 255) if self.jump else (255, 255, 255)
        pygame.draw.circle(ov, (col[0], col[1], col[2], 95 if self.jump else 26), jc, int(self.jump_r))
        pygame.draw.circle(ov, (col[0], col[1], col[2], 190), jc, int(self.jump_r), line_w)
        # pause
        r = self.pause_rect
        pygame.draw.rect(ov, (255, 255, 255, 90), r, line_w)
        bw = max(2, int(r.w * 0.15))
        pygame.draw.rect(ov, (255, 255, 255, 170), (r.x + int(r.w * 0.30), r.y + int(r.h * 0.26), bw, int(r.h * 0.48)))
        pygame.draw.rect(ov, (255, 255, 255, 170), (r.x + int(r.w * 0.56), r.y + int(r.h * 0.26), bw, int(r.h * 0.48)))
        window.blit(ov, (0, 0))
        ts = max(1, int(h / 300))
        draw_text(window, "TIR", fc[0], fc[1], (255, 255, 255), ts, anchor="center", shadow=(0, 0, 0))
        draw_text(window, "SAUT", jc[0], jc[1], (255, 255, 255), ts, anchor="center", shadow=(0, 0, 0))


class InputManager:
    def __init__(self, game):
        self.game = game
        self.touch = TouchControls()
        self.joystick = None
        self._init_joystick()
        self._prev = {"jump": False, "fire": False, "up": False, "down": False}
        self._events = {"start": False, "pause": False, "back": False, "up": False, "down": False}

    def enable_touch(self, active=True):
        self.touch.active = active
        if active:
            self.touch.layout(self.game.window_size)

    def _init_joystick(self):
        self.joystick = None
        try:
            if pygame.joystick.get_count() > 0:
                j = pygame.joystick.Joystick(0)
                j.init()
                self.joystick = j
        except Exception:
            self.joystick = None

    def feed(self, event):
        t = event.type
        if t == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._events["start"] = True
            elif event.key == pygame.K_p:
                self._events["pause"] = True
            elif event.key == pygame.K_ESCAPE or event.key == getattr(pygame, "K_AC_BACK", -1):
                self._events["back"] = True
            elif event.key in KEY_UP:
                self._events["up"] = True
            elif event.key in KEY_DOWN:
                self._events["down"] = True
        elif t == pygame.JOYDEVICEADDED:
            self._init_joystick()
        elif t == pygame.JOYDEVICEREMOVED:
            self._init_joystick()
        else:
            self.touch.feed(event)

    def snapshot(self):
        keys = pygame.key.get_pressed()
        st = InputState()
        left = any(keys[k] for k in KEY_LEFT)
        right = any(keys[k] for k in KEY_RIGHT)
        up = any(keys[k] for k in KEY_UP) or self._events["up"]
        down = any(keys[k] for k in KEY_DOWN) or self._events["down"]
        jump = any(keys[k] for k in KEY_JUMP)
        fire = any(keys[k] for k in KEY_FIRE)

        j = self.joystick
        if j is not None:
            try:
                ax = j.get_axis(0)
                ay = j.get_axis(1)
                if ax < -0.4:
                    left = True
                if ax > 0.4:
                    right = True
                if ay < -0.45:
                    up = True
                if ay > 0.45:
                    down = True
                nb = j.get_numbuttons()
                if nb > 0 and j.get_button(0):
                    jump = True
                if nb > 2 and (j.get_button(2) or j.get_button(1)):
                    fire = True
                if nb > 7 and j.get_button(7):
                    self._events["start"] = True
                if nb > 6 and j.get_button(6):
                    self._events["back"] = True
                if j.get_numhats() > 0:
                    hx, hy = j.get_hat(0)
                    if hy > 0:
                        up = True
                    elif hy < 0:
                        down = True
                    if hx < 0:
                        left = True
                    elif hx > 0:
                        right = True
            except Exception:
                self.joystick = None

        touch = self.touch
        if touch.active:
            sx, sy = touch.stick
            if sx < -0.38:
                left = True
            if sx > 0.38:
                right = True
            if sy < -0.45:
                up = True
            if sy > 0.45:
                down = True
            if touch.fire:
                fire = True
            if touch.jump:
                jump = True
            if touch.pause_edge:
                touch.pause_edge = False
                self._events["pause"] = True
            if touch.tap_pos is not None:
                st.tap_pos = touch.tap_pos
                touch.tap_pos = None

        st.left, st.right, st.up, st.down = left, right, up, down
        st.jump_held = jump
        st.jump_pressed = jump and not self._prev["jump"]
        st.fire_held = fire
        st.fire_pressed = fire and not self._prev["fire"]
        st.up_pressed = up and not self._prev["up"]
        st.down_pressed = down and not self._prev["down"]
        st.start_pressed = self._events["start"]
        st.pause_pressed = self._events["pause"]
        st.back_pressed = self._events["back"]
        st.confirm_pressed = st.start_pressed or st.tap_pos is not None
        st.any_pressed = st.confirm_pressed or st.jump_pressed or st.fire_pressed or st.back_pressed
        self._prev = {"jump": jump, "fire": fire, "up": up, "down": down}
        for k in self._events:
            self._events[k] = False
        return st
