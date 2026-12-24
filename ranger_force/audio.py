"""Audio procedural : effets et musiques chiptune synthetises (aucun fichier son)."""

import array
import math
import random

import pygame

RATE = 22050
MUSIC_VOLUME = 0.5

_NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6,
         "G": 7, "G#": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def note_freq(name):
    octave = int(name[-1])
    pitch = _NOTE[name[:-1]]
    midi = 12 * (octave + 1) + pitch
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def _wave(wave, phase, duty=0.5):
    x = phase % 1.0
    if wave == "square":
        return 1.0 if x < duty else -1.0
    if wave == "saw":
        return 2.0 * x - 1.0
    if wave == "tri":
        return 4.0 * abs(x - 0.5) - 1.0
    return math.sin(x * 2.0 * math.pi)


# --------------------------------------------------------------------------
# Briques de synthese
# --------------------------------------------------------------------------

def tone(freq, dur, wave="square", vol=0.4, end_freq=None, duty=0.5,
         noise=0.0, decay=1.0, attack=0.004, release=0.02, seed=1):
    n = max(1, int(dur * RATE))
    rng = random.Random(seed)
    out = [0.0] * n
    phase = 0.0
    a_n = max(1.0, attack * RATE)
    r_n = max(1.0, release * RATE)
    for i in range(n):
        t = i / n
        f = freq if end_freq is None else freq + (end_freq - freq) * t
        phase += f / RATE
        v = _wave(wave, phase, duty)
        if noise:
            v = v * (1.0 - noise) + (rng.random() * 2.0 - 1.0) * noise
        env = min(1.0, (i + 1) / a_n) * min(1.0, (n - i) / r_n)
        if decay != 1.0:
            env *= (1.0 - t) ** decay
        out[i] = v * env * vol
    return out


def noise_burst(dur, vol=0.4, decay=2.0, attack=0.002, seed=7, tone_freq=None, tone_mix=0.5):
    n = max(1, int(dur * RATE))
    rng = random.Random(seed)
    out = [0.0] * n
    a_n = max(1.0, attack * RATE)
    phase = 0.0
    for i in range(n):
        t = i / n
        env = min(1.0, (i + 1) / a_n) * ((1.0 - t) ** decay)
        v = rng.random() * 2.0 - 1.0
        if tone_freq is not None:
            phase += (tone_freq * (1.0 - 0.7 * t)) / RATE
            v = v * (1.0 - tone_mix) + math.sin(phase * 2.0 * math.pi) * tone_mix
        out[i] = v * env * vol
    return out


def mix(*parts):
    n = max(len(p) for p in parts)
    out = [0.0] * n
    for p in parts:
        for i, v in enumerate(p):
            out[i] += v
    return out


def seq(*parts):
    out = []
    for p in parts:
        out.extend(p)
    return out


def silence(dur):
    return [0.0] * int(dur * RATE)


# --------------------------------------------------------------------------
# Effets sonores
# --------------------------------------------------------------------------

def _make_sfx():
    s = {}
    s["shoot"] = tone(900, 0.07, "square", 0.26, end_freq=260, duty=0.35, noise=0.25, decay=1.5, seed=3)
    s["shoot_mg"] = tone(700, 0.05, "square", 0.20, end_freq=230, duty=0.3, noise=0.35, decay=1.4, seed=4)
    s["shoot_spread"] = tone(520, 0.13, "saw", 0.26, end_freq=130, noise=0.5, decay=1.3, seed=5)
    s["shoot_laser"] = tone(1500, 0.20, "sine", 0.26, end_freq=240, decay=0.9, seed=6)
    s["jump"] = tone(230, 0.15, "square", 0.22, end_freq=560, duty=0.25, decay=0.7, seed=7)
    s["hit"] = mix(noise_burst(0.05, 0.26, 2.2, seed=8), tone(320, 0.05, "square", 0.2, end_freq=140, duty=0.4, decay=1.5))
    s["enemy_shot"] = tone(430, 0.08, "square", 0.16, end_freq=160, duty=0.5, decay=1.4, seed=9)
    s["explode"] = mix(noise_burst(0.38, 0.42, 2.2, seed=10, tone_freq=95, tone_mix=0.45))
    s["big_explode"] = mix(noise_burst(0.9, 0.5, 1.6, seed=11, tone_freq=110, tone_mix=0.55))
    s["powerup"] = seq(tone(660, 0.07, "square", 0.24, duty=0.3), tone(880, 0.07, "square", 0.24, duty=0.3),
                       tone(1320, 0.12, "square", 0.24, duty=0.3, decay=0.8))
    s["player_die"] = mix(tone(620, 0.55, "saw", 0.3, end_freq=70, decay=0.8, seed=12),
                          noise_burst(0.4, 0.25, 2.0, seed=13))
    s["clear"] = seq(tone(523, 0.11, "square", 0.24, duty=0.3), tone(659, 0.11, "square", 0.24, duty=0.3),
                     tone(784, 0.11, "square", 0.24, duty=0.3), tone(1047, 0.13, "square", 0.24, duty=0.3),
                     tone(1319, 0.42, "square", 0.26, duty=0.3, decay=0.7))
    s["select"] = tone(700, 0.05, "square", 0.20, duty=0.3)
    s["start"] = seq(tone(392, 0.08, "square", 0.22, duty=0.3), tone(523, 0.08, "square", 0.22, duty=0.3),
                     tone(784, 0.16, "square", 0.24, duty=0.3, decay=0.8))
    s["boss_hit"] = mix(noise_burst(0.05, 0.22, 2.0, seed=14), tone(200, 0.05, "square", 0.2, end_freq=120, duty=0.3, decay=1.2))
    s["warning"] = seq(tone(380, 0.22, "saw", 0.24, end_freq=720, decay=0.4), tone(720, 0.26, "saw", 0.24, end_freq=380, decay=0.6))
    s["oneup"] = seq(tone(784, 0.08, "square", 0.22, duty=0.3), tone(988, 0.08, "square", 0.22, duty=0.3),
                     tone(1175, 0.08, "square", 0.22, duty=0.3), tone(1568, 0.2, "square", 0.24, duty=0.3, decay=0.8))
    return s


# --------------------------------------------------------------------------
# Musiques chiptune
# --------------------------------------------------------------------------

def _split(text):
    return [t for t in text.split() if t != "|"]


def _bars(*bars):
    return " | ".join(bars)


_BASIC_DRUM = "K . . . H . . . S . . . H . . ."
_BASIC_FILL = "K . . . H . . . S . . S K . S ."


def _drums(bars, fill_bars=(3, 7), fill=None):
    out = []
    for i in range(bars):
        out.append(fill if (fill and i in fill_bars) else _BASIC_DRUM)
    return _bars(*out)


def _bass8(root):
    """Croches sur une note : root . root . ..."""
    return f"{root} . {root} . {root} - {root} . {root} . {root} . {root} - {root} ."


def _bass16(root):
    toks = []
    for _ in range(8):
        toks += [root, "-"]
    return " ".join(toks)


def _build_songs():
    songs = {}

    # --- TITRE ---------------------------------------------------------
    lead = _bars(
        "A4 - - - E5 - - - D5 - C5 - D5 - - -",
        "E5 - - - C5 - - - A4 - - - - - . .",
        "F4 - - - C5 - - - D5 - E5 - F5 - E5 -",
        "E5 - - - - - - - . . . . G4 - - -",
        "A4 - - - E5 - - - G5 - - - E5 - D5 -",
        "C5 - - - A4 - - - C5 - D5 - E5 - - -",
        "F5 - - - E5 - - - D5 - C5 - B4 - - -",
        "A4 - - - - - - - . . . . E4 - G4 -",
    )
    bass = _bars(
        _bass8("A2"), _bass8("A2"), _bass8("F2"), _bass8("E2"),
        _bass8("A2"), _bass8("C3"), _bass8("D3"), _bass8("E2"),
    )
    songs["title"] = dict(bpm=128, lead=lead, bass=bass,
                          drums=_drums(8, (3, 7), "K . . . H . . . S . . . H . S ."),
                          lead_wave="square", lead_duty=0.25, lead_vol=0.17,
                          bass_wave="tri", bass_vol=0.26, hat_vol=0.04, snare_vol=0.09)

    # --- NIVEAU 1 : JUNGLE --------------------------------------------
    lead = _bars(
        "A4 . C5 . E5 . D5 . C5 . D5 . E5 - - .",
        "G5 . E5 . D5 . C5 . D5 - C5 - A4 - - .",
        "A4 . C5 . E5 . G5 . A5 . G5 . E5 - D5 -",
        "C5 . D5 . E5 - - . A4 - - - . . . .",
        "A4 . C5 . E5 . D5 . C5 . D5 . E5 - - .",
        "G5 . E5 . D5 . C5 . D5 - E5 - C5 - - .",
        "F5 . E5 . D5 . C5 . B4 . C5 . D5 - E5 -",
        "A4 - - - E4 - A4 - A4 - - - . . . .",
    )
    bass = _bars(
        _bass8("A2"), _bass8("A2"), _bass8("A2"), _bass8("A2"),
        _bass8("A2"), _bass8("C3"), _bass8("D3"), _bass8("E2"),
    )
    songs["stage1"] = dict(bpm=142, lead=lead, bass=bass,
                           drums=_drums(8, (3, 7), "K . . . H . . . S . . S K . H ."),
                           lead_wave="square", lead_duty=0.25, lead_vol=0.17,
                           bass_wave="tri", bass_vol=0.27, hat_vol=0.05, snare_vol=0.10)

    # --- NIVEAU 2 : FORTERESSE ----------------------------------------
    lead = _bars(
        "D5 . F5 . A5 . G5 . F5 . G5 . A5 - - .",
        "A5 . F5 . E5 . D5 . E5 - F5 - D5 - - .",
        "D5 . F5 . A5 . C6 . A5 . G5 . F5 - E5 -",
        "F5 . E5 . D5 - - . A4 - - - . . . .",
        "D5 . F5 . A5 . G5 . F5 . G5 . A5 - - .",
        "C6 . A5 . G5 . F5 . G5 - A5 - F5 - - .",
        "Bb4 . D5 . F5 . A5 . G5 . F5 . E5 - C5 -",
        "D5 - - - A4 - D5 - D5 - - - . . . .",
    )
    bass = _bars(
        _bass8("D2"), _bass8("D2"), _bass8("D2"), _bass8("D2"),
        _bass8("D2"), _bass8("D2"), _bass8("Bb2"), _bass8("A2"),
    )
    songs["stage2"] = dict(bpm=138, lead=lead, bass=bass,
                           drums=_drums(8, (3, 7), "K . H . S . H . K . K . S . H S"),
                           lead_wave="square", lead_duty=0.25, lead_vol=0.17,
                           bass_wave="tri", bass_vol=0.27, hat_vol=0.05, snare_vol=0.10)

    # --- NIVEAU 3 : NOYAU OMEGA ---------------------------------------
    lead = _bars(
        "E5 . E5 . G5 . B5 . A5 . G5 . A5 - B5 -",
        "E5 . E5 . G5 . B5 . C6 - B5 - G5 - - .",
        "D5 . D5 . F#5 . A5 . G5 . F#5 . G5 - A5 -",
        "B5 - - . A5 - G5 - F#5 - - - E5 - - .",
        "E5 . E5 . G5 . B5 . A5 . G5 . A5 - B5 -",
        "E5 . E5 . G5 . B5 . C6 - D6 - B5 - - .",
        "C5 . E5 . G5 . C6 . B5 . A5 . G5 - D5 -",
        "E5 - - - B4 - E5 - E5 - - - . . . .",
    )
    bass = _bars(
        _bass16("E2"), _bass16("E2"), _bass16("D2"), _bass16("B2"),
        _bass16("E2"), _bass16("E2"), _bass16("C2"), _bass16("E2"),
    )
    songs["stage3"] = dict(bpm=150, lead=lead, bass=bass,
                           drums=_drums(8, (3, 7), "K . H . S . H . K . H K S . H S"),
                           lead_wave="square", lead_duty=0.25, lead_vol=0.16,
                           bass_wave="saw", bass_vol=0.16, hat_vol=0.05, snare_vol=0.10)

    # --- BOSS ----------------------------------------------------------
    lead = _bars(
        "A4 A4 . E5 . A4 A4 . G5 . A4 A4 . E5 . F5 .",
        "A4 A4 . E5 . A4 A4 . C6 . B5 . A5 . G5 . E5 .",
        "A4 A4 . E5 . A4 A4 . G5 . A4 A4 . E5 . F5 .",
        "E5 . D5 . C5 . B4 . A4 - - - . E5 . G5",
        "A5 . A5 . G5 . A5 . F5 . F5 . E5 . E5 .",
        "A5 . A5 . G5 . A5 . B5 - C6 - B5 - G5 -",
        "F5 . E5 . F5 . G5 . A5 . G5 . F5 . E5 .",
        "A5 - - - E5 - A5 - A5 - - - . . . .",
    )
    bass = _bars(
        _bass16("A2"), _bass16("A2"), _bass16("F2"), _bass16("G2"),
        _bass16("A2"), _bass16("F2"), _bass16("G2"), _bass16("A2"),
    )
    songs["boss"] = dict(bpm=170, lead=lead, bass=bass,
                         drums=_drums(8, (3, 7), "K . . K S . H . K . . K S . H S"),
                         lead_wave="square", lead_duty=0.125, lead_vol=0.15,
                         bass_wave="saw", bass_vol=0.16, hat_vol=0.05, snare_vol=0.11)
    return songs


SONGS = _build_songs()


def render_song(spec):
    bpm = spec["bpm"]
    step = 60.0 / bpm / 4.0
    lead_s = _split(spec["lead"])
    bass_s = _split(spec["bass"])
    drum_s = _split(spec["drums"])
    steps = max(len(lead_s), len(bass_s), len(drum_s))
    total = int(steps * step * RATE) + 1
    buf = [0.0] * total

    def add_notes(tokens, wave, duty, vol, sustain):
        i = 0
        ntok = len(tokens)
        rel_n = max(1, int(0.025 * RATE))
        while i < ntok:
            tok = tokens[i]
            if tok in (".", "-"):
                i += 1
                continue
            ln = 1
            while i + ln < ntok and tokens[i + ln] == "-":
                ln += 1
            try:
                f = note_freq(tok)
            except (KeyError, ValueError):
                i += ln
                continue
            n0 = int(i * step * RATE)
            n = min(int(ln * step * RATE), total - n0)
            phase = 0.0
            for k in range(n):
                phase += f / RATE
                v = _wave(wave, phase, duty)
                env = min(1.0, (k + 1) / 60.0) * min(1.0, (n - k) / rel_n)
                if sustain < 1.0:
                    env *= 1.0 - (1.0 - sustain) * (k / n)
                buf[n0 + k] += v * env * vol
            i += ln

    add_notes(lead_s, spec.get("lead_wave", "square"), spec.get("lead_duty", 0.25),
              spec.get("lead_vol", 0.17), 0.72)
    add_notes(bass_s, spec.get("bass_wave", "tri"), 0.5, spec.get("bass_vol", 0.26), 0.9)

    kick_vol = spec.get("kick_vol", 0.30)
    snare_vol = spec.get("snare_vol", 0.10)
    hat_vol = spec.get("hat_vol", 0.05)
    rng = random.Random(11)
    for idx, tok in enumerate(drum_s):
        if tok in (".", "-"):
            continue
        n0 = int(idx * step * RATE)
        if tok == "K":
            n = int(0.10 * RATE)
            ph = 0.0
            for k in range(n):
                pos = n0 + k
                if pos >= total:
                    break
                t = k / n
                ph += (130.0 * (1.0 - 0.75 * t)) / RATE
                buf[pos] += math.sin(ph * 2.0 * math.pi) * ((1.0 - t) ** 1.6) * kick_vol
        elif tok == "S":
            n = int(0.11 * RATE)
            for k in range(n):
                pos = n0 + k
                if pos >= total:
                    break
                t = k / n
                buf[pos] += (rng.random() * 2.0 - 1.0) * ((1.0 - t) ** 2.2) * snare_vol
        elif tok == "H":
            n = int(0.03 * RATE)
            for k in range(n):
                pos = n0 + k
                if pos >= total:
                    break
                t = k / n
                buf[pos] += (rng.random() * 2.0 - 1.0) * ((1.0 - t) ** 1.2) * hat_vol
    return buf


def _to_sound(samples):
    arr = array.array("h")
    for v in samples:
        if v > 1.0:
            v = 1.0
        elif v < -1.0:
            v = -1.0
        arr.append(int(v * 32767.0))
    return pygame.mixer.Sound(buffer=arr.tobytes())


class Audio:
    """Gestionnaire de sons. Se desactive proprement si aucun peripherique audio."""

    def __init__(self, enabled=True):
        self.enabled = bool(enabled) and pygame.mixer.get_init() is not None
        self.sounds = {}
        self.music_cache = {}
        self.channel = None
        self.current = None
        self.music_volume = MUSIC_VOLUME
        if not self.enabled:
            return
        try:
            pygame.mixer.set_num_channels(24)
            pygame.mixer.set_reserved(1)
            self.channel = pygame.mixer.Channel(0)
            for name, samples in _make_sfx().items():
                self.sounds[name] = _to_sound(samples)
        except Exception:
            self.enabled = False
            self.sounds = {}

    def play(self, name):
        if not self.enabled:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            snd.play()

    def play_music(self, name, volume=None):
        if not self.enabled or name == self.current:
            return
        self.stop_music(60)
        song = self.music_cache.get(name)
        if song is None:
            spec = SONGS.get(name)
            if spec is None:
                return
            song = _to_sound(render_song(spec))
            self.music_cache[name] = song
        song.set_volume(self.music_volume if volume is None else volume)
        self.channel.play(song, loops=-1, fade_ms=200)
        self.current = name

    def stop_music(self, fade_ms=120):
        if not self.enabled:
            return
        if self.channel is not None and self.current is not None:
            self.channel.fadeout(fade_ms)
        self.current = None
