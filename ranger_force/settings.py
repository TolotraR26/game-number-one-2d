"""Constantes globales de Ranger Force."""

VERSION = "1.0.0"
TITLE = "RANGER FORCE"

# Resolution virtuelle (pixel art). La fenetre est un agrandissement entier.
VW, VH = 512, 288
TILE = 16
ROWS = 18
FPS = 60
DEFAULT_WINDOW = (1024, 576)

# Physique du joueur (pixels virtuels, secondes)
GRAVITY = 660.0
JUMP_SPEED = -285.0
RUN_SPEED = 98.0
MAX_FALL = 420.0
COYOTE_TIME = 0.08
JUMP_BUFFER = 0.10
DROP_TIME = 0.22

PLAYER_W, PLAYER_H = 10, 22
PLAYER_PRONE_H = 11
START_LIVES = 3
MAX_LIVES = 5
INVULN_TIME = 2.2
RESPAWN_DELAY = 1.1

# Armes du joueur
WEAPONS = {
    "RIFLE": {
        "label": "CARABINE", "letter": "R", "cooldown": 0.17, "max": 5,
        "speed": 300.0, "dmg": 1, "pattern": "single", "color": (255, 236, 120),
    },
    "MACHINE": {
        "label": "MITRAILLEUSE", "letter": "M", "cooldown": 0.075, "max": 16,
        "speed": 320.0, "dmg": 1, "pattern": "single", "color": (255, 200, 90),
    },
    "SPREAD": {
        "label": "DISPERSION", "letter": "S", "cooldown": 0.30, "max": 24,
        "speed": 280.0, "dmg": 1, "pattern": "spread", "color": (255, 130, 70),
    },
    "LASER": {
        "label": "LASER", "letter": "L", "cooldown": 0.32, "max": 3,
        "speed": 420.0, "dmg": 3, "pattern": "laser", "color": (110, 230, 255),
    },
}
WEAPON_ORDER = ("RIFLE", "MACHINE", "SPREAD", "LASER")

# Vitesse des balles ennemies
ENEMY_BULLET_SPEED = 108.0
