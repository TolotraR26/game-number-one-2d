"""Construction des trois niveaux de Ranger Force.

Chaque niveau est bâti par code : sol, fosses, plateformes, ennemis, bonus.
"""

from .settings import TILE, ROWS
from .tilemap import TileMap, SOLID, PLATFORM, EMPTY

GROUND_KINDS = ("soldier", "rusher", "gunner", "turret")
FLY_KINDS = ("drone", "pod")
FLOOR_TOP = ROWS - 2  # 16 : surface du sol a y = 256


class LevelData:
    def __init__(self, name, theme, music, boss_kind, boss_name, tmap, spawns,
                 player_spawn, arena_col, floor_top):
        self.name = name
        self.theme = theme
        self.music = music
        self.boss_kind = boss_kind
        self.boss_name = boss_name
        self.tmap = tmap
        self.spawns = spawns
        self.player_spawn = player_spawn
        self.arena_col = arena_col
        self.floor_top = floor_top
        self.cols = tmap.cols
        self.width_px = tmap.cols * TILE
        self.floor_y = floor_top * TILE


class LevelBuilder:
    def __init__(self, name, theme, music, cols, boss_kind, boss_name):
        self.name = name
        self.theme = theme
        self.music = music
        self.cols = cols
        self.boss_kind = boss_kind
        self.boss_name = boss_name
        self.tmap = TileMap(cols, ROWS)
        self.spawns = []
        self.floor_top = FLOOR_TOP

    # --- geometrie -----------------------------------------------------
    def ground(self, c0, c1, top=None):
        """Sol plein de la colonne c0 a c1 (exclu), surface a la ligne `top`."""
        top = self.floor_top if top is None else top
        for c in range(c0, c1):
            for r in range(top, ROWS):
                self.tmap.set(c, r, SOLID)

    def pit(self, c0, c1):
        """Creuse un trou (on tombe et on meurt)."""
        for c in range(c0, c1):
            for r in range(ROWS):
                self.tmap.set(c, r, EMPTY)

    def platform(self, c0, c1, row):
        for c in range(c0, c1):
            self.tmap.set(c, row, PLATFORM)

    # --- entites -------------------------------------------------------
    def spawn(self, kind, col, row, weapon=None):
        if col < 0 or col >= self.cols:
            raise ValueError(f"{self.name}: colonne {col} hors carte ({kind})")
        cx = col * TILE + TILE // 2
        if kind in GROUND_KINDS:
            cell = self.tmap.get(col, row)
            if cell not in (SOLID, PLATFORM):
                raise ValueError(f"{self.name}: pas de sol en ({col},{row}) pour {kind}")
            self.spawns.append({"kind": kind, "x": cx, "y": row * TILE, "weapon": weapon})
        elif kind in FLY_KINDS or kind == "capsule":
            if row < 0 or row >= ROWS:
                raise ValueError(f"{self.name}: rangee {row} invalide pour {kind}")
            self.spawns.append({"kind": kind, "x": cx, "y": row * TILE + TILE // 2, "weapon": weapon})
        else:
            raise ValueError(f"type d'ennemi inconnu : {kind}")

    def finish(self):
        # Zone d'arene : sol plat et degage sur tout l'ecran final.
        arena_start = self.cols - 32
        for c in range(arena_start, self.cols):
            for r in range(ROWS):
                self.tmap.set(c, r, EMPTY)
            for r in range(self.floor_top, ROWS):
                self.tmap.set(c, r, SOLID)
        for sp in self.spawns:
            if sp["kind"] in GROUND_KINDS or sp["kind"] in FLY_KINDS or sp["kind"] == "capsule":
                pass
            if sp["x"] > arena_start * TILE and sp["kind"] != "capsule":
                raise ValueError(f"{self.name}: ennemi {sp['kind']} place dans l'arene (x={sp['x']})")
        return LevelData(
            name=self.name, theme=self.theme, music=self.music,
            boss_kind=self.boss_kind, boss_name=self.boss_name,
            tmap=self.tmap, spawns=self.spawns,
            player_spawn=(3 * TILE + 8, self.floor_top * TILE),
            arena_col=self.cols - 16, floor_top=self.floor_top,
        )


# ==========================================================================
# NIVEAU 1 : JUNGLE PERDUE
# ==========================================================================
def build_stage1():
    b = LevelBuilder("JUNGLE PERDUE", "jungle", "stage1", 196, "tank", "CHAR DE FER")
    b.ground(0, 196)
    # fosses
    for c0, c1 in ((22, 25), (31, 35), (58, 62), (96, 99), (128, 132)):
        b.pit(c0, c1)
    # buttes
    b.ground(46, 56, top=14)
    b.ground(76, 78, top=15)
    b.ground(78, 86, top=14)
    b.ground(112, 118, top=15)
    # plateformes
    b.platform(7, 11, 13)
    b.platform(14, 18, 13)
    b.platform(26, 30, 13)
    b.platform(37, 41, 13)
    b.platform(48, 53, 12)
    b.platform(64, 68, 13)
    b.platform(68, 72, 11)
    b.platform(88, 92, 13)
    b.platform(93, 96, 11)
    b.platform(100, 104, 13)
    b.platform(119, 123, 13)
    b.platform(124, 127, 11)
    b.platform(135, 139, 13)
    b.platform(141, 146, 11)
    # soldats
    for col, row in ((11, 16), (16, 13), (20, 16), (38, 13), (48, 14), (66, 13), (72, 16),
                     (79, 14), (82, 14), (89, 13), (101, 13), (110, 16), (114, 15), (116, 15),
                     (120, 13), (133, 16), (138, 16), (145, 16)):
        b.spawn("soldier", col, row)
    # assaillants
    for col, row in ((40, 16), (44, 16), (74, 16), (92, 16), (108, 16), (124, 16), (142, 16)):
        b.spawn("rusher", col, row)
    # mitrailleurs
    for col, row in ((28, 16), (52, 14), (70, 11), (80, 14), (94, 11), (106, 16), (125, 11),
                     (136, 13), (143, 11)):
        b.spawn("gunner", col, row)
    # tourelles
    for col, row in ((65, 16), (84, 14), (122, 16), (133, 16), (148, 16)):
        b.spawn("turret", col, row)
    # drones
    for col, row in ((34, 8), (60, 9), (90, 8), (110, 7), (126, 9), (147, 8)):
        b.spawn("drone", col, row)
    # pods (larguent une arme)
    b.spawn("pod", 44, 7, weapon="SPREAD")
    b.spawn("pod", 104, 6, weapon="LASER")
    b.spawn("pod", 140, 7, weapon="MACHINE")
    # capsules
    b.spawn("capsule", 19, 0, weapon="MACHINE")
    b.spawn("capsule", 55, 0, weapon="SPREAD")
    b.spawn("capsule", 100, 0, weapon="LASER")
    b.spawn("capsule", 134, 0, weapon="MACHINE")
    return b.finish()


# ==========================================================================
# NIVEAU 2 : FORTERESSE D'ACIER
# ==========================================================================
def build_stage2():
    b = LevelBuilder("FORTERESSE D'ACIER", "base", "stage2", 204, "falcon", "FAUCON DE FER")
    b.ground(0, 204)
    for c0, c1 in ((34, 37), (66, 70), (100, 104), (140, 143), (152, 155)):
        b.pit(c0, c1)
    b.ground(20, 28, top=15)
    b.ground(48, 50, top=15)
    b.ground(50, 62, top=14)
    b.ground(84, 86, top=15)
    b.ground(86, 96, top=14)
    b.ground(118, 126, top=15)
    # plateformes
    b.platform(6, 10, 13)
    b.platform(12, 16, 11)
    b.platform(22, 27, 12)
    b.platform(38, 42, 13)
    b.platform(43, 47, 11)
    b.platform(51, 55, 12)
    b.platform(57, 61, 12)
    b.platform(71, 75, 13)
    b.platform(76, 80, 11)
    b.platform(87, 95, 12)
    b.platform(105, 109, 13)
    b.platform(110, 113, 11)
    b.platform(119, 125, 12)
    b.platform(128, 132, 13)
    b.platform(133, 137, 11)
    b.platform(145, 149, 13)
    b.platform(150, 153, 11)
    # soldats
    for col, row in ((10, 16), (24, 15), (40, 13), (46, 16), (52, 14), (58, 14), (63, 16),
                     (72, 13), (75, 16), (88, 12), (92, 12), (89, 14), (97, 16), (106, 13),
                     (112, 16), (121, 15), (130, 13), (134, 16), (144, 16), (152, 11), (155, 16)):
        b.spawn("soldier", col, row)
    # assaillants
    for col, row in ((26, 15), (47, 16), (54, 14), (65, 16), (73, 16), (94, 12), (99, 16),
                     (108, 16), (123, 15), (132, 16), (146, 13), (155, 16 + 0), (157, 16)):
        b.spawn("rusher", col, row)
    # mitrailleurs
    for col, row in ((14, 11), (31, 16), (45, 11), (79, 16), (91, 12), (94, 14), (111, 11),
                     (115, 16), (125, 15), (135, 11), (147, 16), (157, 16)):
        if col == 157:
            continue
        b.spawn("gunner", col, row)
    # tourelles
    for col, row in ((33, 16), (59, 14), (82, 16), (117, 16), (138, 16), (159, 16)):
        b.spawn("turret", col, row)
    # drones
    for col, row in ((32, 8), (64, 7), (98, 8), (116, 7), (139, 8), (150, 9), (158, 7)):
        b.spawn("drone", col, row)
    # pods
    b.spawn("pod", 30, 6, weapon="SPREAD")
    b.spawn("pod", 68, 7, weapon="LASER")
    b.spawn("pod", 102, 6, weapon="MACHINE")
    b.spawn("pod", 141, 7, weapon="SPREAD")
    # capsules
    b.spawn("capsule", 8, 0, weapon="MACHINE")
    b.spawn("capsule", 44, 0, weapon="SPREAD")
    b.spawn("capsule", 80, 0, weapon="LASER")
    b.spawn("capsule", 126, 0, weapon="MACHINE")
    b.spawn("capsule", 149, 0, weapon="LASER")
    return b.finish()


# ==========================================================================
# NIVEAU 3 : NOYAU OMEGA
# ==========================================================================
def build_stage3():
    b = LevelBuilder("NOYAU OMEGA", "omega", "stage3", 208, "core", "NOYAU OMEGA")
    b.ground(0, 208)
    for c0, c1 in ((18, 21), (40, 44), (68, 72), (96, 99), (104, 108), (136, 139), (152, 155)):
        b.pit(c0, c1)
    b.ground(28, 34, top=15)
    b.ground(52, 54, top=15)
    b.ground(54, 64, top=14)
    b.ground(82, 84, top=15)
    b.ground(84, 92, top=14)
    b.ground(120, 128, top=15)
    # plateformes
    b.platform(5, 9, 13)
    b.platform(10, 14, 11)
    b.platform(22, 27, 13)
    b.platform(35, 39, 13)
    b.platform(45, 49, 13)
    b.platform(55, 59, 12)
    b.platform(61, 64, 12)
    b.platform(73, 77, 13)
    b.platform(78, 81, 11)
    b.platform(85, 92, 12)
    b.platform(100, 103, 13)
    b.platform(109, 113, 13)
    b.platform(114, 117, 11)
    b.platform(121, 125, 12)
    b.platform(129, 133, 13)
    b.platform(134, 138, 11)
    b.platform(140, 144, 13)
    b.platform(145, 149, 11)
    b.platform(156, 160, 13)
    b.platform(162, 167, 11)
    b.platform(168, 172, 13)
    # soldats
    for col, row in ((8, 16), (16, 16), (25, 16), (30, 15), (36, 13), (47, 13), (50, 16), (53, 15),
                     (58, 14), (65, 16), (74, 13), (76, 16), (86, 12), (88, 12), (93, 16), (101, 13),
                     (110, 13), (113, 16), (122, 15), (130, 13), (133, 16), (141, 16), (148, 16),
                     (157, 13), (163, 16), (171, 16)):
        b.spawn("soldier", col, row)
    # assaillants
    for col, row in ((11, 11), (23, 16), (32, 15), (38, 16), (55, 14), (63, 14), (67, 16),
                     (74, 16), (87, 14), (95, 16), (103, 16), (111, 16), (119, 16), (124, 15),
                     (131, 16), (143, 16), (146, 16), (158, 16), (170, 13)):
        b.spawn("rusher", col, row)
    # mitrailleurs
    for col, row in ((26, 13), (39, 16), (48, 16), (57, 12), (62, 12), (79, 11), (80, 16),
                     (90, 12), (102, 16), (115, 11), (116, 16), (126, 15), (135, 11), (147, 11),
                     (163, 11), (173, 16)):
        b.spawn("gunner", col, row)
    # tourelles
    for col, row in ((27, 16), (37, 16), (60, 14), (81, 16), (118, 16), (139, 16), (165, 16), (175, 16)):
        b.spawn("turret", col, row)
    # drones
    for col, row in ((20, 8), (42, 7), (70, 8), (83, 6), (98, 8), (106, 7), (121, 6), (138, 8),
                     (153, 7), (160, 6), (174, 7)):
        b.spawn("drone", col, row)
    # pods
    b.spawn("pod", 26, 6, weapon="SPREAD")
    b.spawn("pod", 66, 7, weapon="LASER")
    b.spawn("pod", 94, 6, weapon="MACHINE")
    b.spawn("pod", 134, 7, weapon="SPREAD")
    b.spawn("pod", 146, 6, weapon="LASER")
    # capsules
    b.spawn("capsule", 7, 0, weapon="MACHINE")
    b.spawn("capsule", 36, 0, weapon="SPREAD")
    b.spawn("capsule", 66, 0, weapon="LASER")
    b.spawn("capsule", 101, 0, weapon="MACHINE")
    b.spawn("capsule", 123, 0, weapon="SPREAD")
    b.spawn("capsule", 146, 0, weapon="LASER")
    return b.finish()


_STAGE_BUILDERS = (build_stage1, build_stage2, build_stage3)
LEVEL_NAMES = ("JUNGLE PERDUE", "FORTERESSE D'ACIER", "NOYAU OMEGA")
_cache = {}


def get_level(index):
    """Construit (une fois) et retourne le niveau `index` (0..2)."""
    level = _cache.get(index)
    if level is None:
        level = _STAGE_BUILDERS[index]()
        _cache[index] = level
    return level


def stage_count():
    return len(_STAGE_BUILDERS)
