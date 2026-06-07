import pygame
import os

ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")


def load_image(path):
    full = os.path.join(ASSETS_DIR, path)
    if os.path.exists(full):
        return pygame.image.load(full).convert_alpha()
    return None


def extract_frame(sheet, x, y, w, h):
    sw, sh = sheet.get_size()
    w = min(w, sw - x)
    h = min(h, sh - y)
    if w <= 0 or h <= 0:
        return None
    return sheet.subsurface(pygame.Rect(x, y, w, h)).copy()


def scale_frame(frame, tw, th):
    if frame is None:
        return None
    return pygame.transform.smoothscale(frame, (tw, th))


def flip_frames(frames):
    return [pygame.transform.flip(f, True, False) for f in frames if f]


def _crop_transparent(surface):
    """Remove transparent padding around a sprite."""
    w, h = surface.get_size()
    min_x, min_y, max_x, max_y = w, h, 0, 0
    for y in range(h):
        for x in range(w):
            if surface.get_at((x, y))[3] > 10:
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)
    if max_x <= min_x or max_y <= min_y:
        return None
    return surface.subsurface(pygame.Rect(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)).copy()


class KirbySprites:
    def __init__(self):
        self.loaded = False
        self.frames = {}
        self._load()

    def _load(self):
        sheet = load_image(os.path.join("sprites", "kirby", "kirby_sheet.png"))
        if sheet is None:
            return
        self.loaded = True
        S = 38

        # Row 1: idle (y=0..65)
        self.frames["idle_r"] = self._extract_row(sheet, [
            (0, 0, 40, 60), (47, 0, 41, 60),
        ], S)

        # Row 2: walk (y=70..145) — 10 sprites, take first 8
        self.frames["walk_r"] = self._extract_row(sheet, [
            (5, 72, 41, 70), (67, 72, 40, 70), (130, 72, 36, 70),
            (188, 72, 39, 70), (231, 72, 58, 70), (308, 72, 52, 70),
            (367, 72, 43, 70), (431, 72, 37, 70),
        ], S)

        # Row 3: hurt + crouch
        self.frames["hurt_r"] = self._extract_row(sheet, [
            (7, 155, 43, 80),
        ], S)
        self.frames["crouch_r"] = self._extract_row(sheet, [
            (69, 170, 40, 50),
        ], S)

        # Row 4: jump/tumble (y=245..330)
        self.frames["jump_r"] = self._extract_row(sheet, [
            (10, 250, 50, 75), (80, 250, 39, 75), (147, 250, 52, 75),
            (225, 250, 46, 75), (294, 250, 42, 75), (358, 250, 51, 75),
            (427, 250, 46, 75), (491, 250, 51, 75),
        ], S)

        # Row 5: run (y=335..400)
        self.frames["run_r"] = self._extract_row(sheet, [
            (11, 340, 44, 60), (75, 340, 46, 60),
            (139, 340, 47, 60), (204, 340, 48, 60),
        ], S)

        # Row 6: hover/float (y=405..480)
        self.frames["hover_r"] = self._extract_row(sheet, [
            (10, 410, 43, 70), (74, 410, 46, 70), (141, 410, 43, 70),
            (205, 410, 36, 70), (269, 410, 43, 70), (336, 410, 46, 70),
            (407, 410, 43, 70), (477, 410, 36, 70),
        ], S)

        # Left-facing
        for key in list(self.frames.keys()):
            if key.endswith("_r"):
                self.frames[key[:-2] + "_l"] = flip_frames(self.frames[key])

        # Aliases
        self.frames["inhale_r"] = self.frames.get("hover_r", self.frames["idle_r"])
        self.frames["inhale_l"] = self.frames.get("hover_l", self.frames["idle_l"])
        self.frames["dead_r"] = self.frames.get("hurt_r", self.frames["idle_r"])
        self.frames["dead_l"] = self.frames.get("hurt_l", self.frames["idle_l"])

    def _extract_row(self, sheet, rects, target_size):
        frames = []
        for x, y, w, h in rects:
            f = extract_frame(sheet, x, y, w, h)
            if f:
                # Crop transparent padding
                f = _crop_transparent(f)
                if f is None:
                    continue
                cw, ch = f.get_size()
                # Scale to fit target_size keeping aspect ratio
                scale = min(target_size / cw, target_size / ch)
                tw = int(cw * scale)
                th = int(ch * scale)
                scaled = scale_frame(f, tw, th)
                # Place on target surface — bottom-center aligned
                result = pygame.Surface((target_size, target_size), pygame.SRCALPHA)
                result.blit(scaled, ((target_size - tw) // 2, target_size - th))
                frames.append(result)
        return frames

    def get_frame(self, state, facing, frame_index):
        if not self.loaded:
            return None
        d = "r" if facing > 0 else "l"
        key = f"{state}_{d}"
        frames = self.frames.get(key)
        if not frames:
            for fb in [f"idle_{d}", f"walk_{d}"]:
                frames = self.frames.get(fb)
                if frames:
                    break
        if not frames:
            return None
        return frames[frame_index % len(frames)]


class EnemySprites:
    def __init__(self):
        self.loaded = False
        self.mushroom_frames = {}
        self._load()

    def _load(self):
        sheet = load_image(os.path.join("sprites", "enemies", "mushroom_sheet.png"))
        if sheet is None:
            return
        self.loaded = True
        S = 34

        # STAND: 4 sprites — exact pixel bounds from scan
        self.mushroom_frames["stand"] = self._extract(sheet, [
            (9, 35, 61, 70), (90, 36, 63, 51),
            (171, 35, 61, 52), (255, 34, 61, 53),
        ], S)

        # MOVE: 6 sprites
        self.mushroom_frames["move"] = self._extract(sheet, [
            (8, 108, 61, 71), (89, 126, 61, 53),
            (172, 125, 61, 54), (251, 125, 61, 54),
            (331, 127, 61, 52), (411, 130, 62, 49),
        ], S)

        # JUMP + HIT
        self.mushroom_frames["jump"] = self._extract(sheet, [
            (10, 205, 61, 76),
        ], S)
        self.mushroom_frames["hit"] = self._extract(sheet, [
            (109, 205, 81, 76),
        ], S)

        # DEAD: 8 sprites
        self.mushroom_frames["dead"] = self._extract(sheet, [
            (10, 300, 81, 87), (107, 324, 82, 63),
            (205, 326, 82, 61), (299, 328, 85, 59),
            (398, 340, 72, 47), (558, 354, 61, 33),
            (632, 354, 61, 33), (705, 355, 62, 32),
        ], S)

        # Flipped
        for key in list(self.mushroom_frames.keys()):
            self.mushroom_frames[key + "_l"] = flip_frames(self.mushroom_frames[key])

    def _extract(self, sheet, rects, target_size):
        frames = []
        for x, y, w, h in rects:
            f = extract_frame(sheet, x, y, w, h)
            if f:
                f = _crop_transparent(f)
                if f is None:
                    continue
                cw, ch = f.get_size()
                scale = min(target_size / cw, target_size / ch)
                tw = int(cw * scale)
                th = int(ch * scale)
                scaled = scale_frame(f, tw, th)
                result = pygame.Surface((target_size, target_size), pygame.SRCALPHA)
                result.blit(scaled, ((target_size - tw) // 2, target_size - th))
                frames.append(result)
        return frames

    def get_mushroom_frame(self, state, facing, frame_index):
        if not self.loaded:
            return None
        suffix = "_l" if facing < 0 else ""
        key = state + suffix
        frames = self.mushroom_frames.get(key)
        if not frames:
            frames = self.mushroom_frames.get("stand" + suffix)
        if not frames:
            return None
        return frames[frame_index % len(frames)]


_kirby_sprites = None
_enemy_sprites = None


def get_kirby_sprites():
    global _kirby_sprites
    if _kirby_sprites is None:
        _kirby_sprites = KirbySprites()
    return _kirby_sprites


def get_enemy_sprites():
    global _enemy_sprites
    if _enemy_sprites is None:
        _enemy_sprites = EnemySprites()
    return _enemy_sprites
