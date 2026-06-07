import pygame
import json
import os
import math
from settings import *
from src.enemy import Enemy


class MovingPlatform:
    def __init__(self, x, y, width, move_type="horizontal", distance=96, speed=1.0):
        self.rect = pygame.Rect(x, y, width, 12)
        self.start_x = x
        self.start_y = y
        self.move_type = move_type
        self.distance = distance
        self.speed = speed
        self.timer = 0
        self.solid = True
        self.active = True
        self.vel_x = 0
        self.vel_y = 0

    def update(self):
        self.timer += self.speed
        old_x, old_y = self.rect.x, self.rect.y
        if self.move_type == "horizontal":
            self.rect.x = self.start_x + int(self.distance * math.sin(self.timer / 60))
        elif self.move_type == "vertical":
            self.rect.y = self.start_y + int(self.distance * math.sin(self.timer / 60))
        elif self.move_type == "circular":
            self.rect.x = self.start_x + int(self.distance * math.cos(self.timer / 60))
            self.rect.y = self.start_y + int(self.distance * 0.5 * math.sin(self.timer / 60))
        self.vel_x = self.rect.x - old_x
        self.vel_y = self.rect.y - old_y

    def draw(self, surface, camera, world_num=1):
        dr = camera.apply(self.rect)
        if dr.right < 0 or dr.left > 800:
            return
        colors = TILE_COLORS.get(world_num, TILE_COLORS[1])
        # Platform look
        pygame.draw.rect(surface, colors.get("platform", (139, 90, 43)), dr, border_radius=3)
        top_color = colors.get("platform_top", (34, 139, 34))
        pygame.draw.rect(surface, top_color, (dr.x, dr.y, dr.width, 4), border_radius=2)
        pygame.draw.rect(surface, (0, 0, 0), dr, 1, border_radius=3)
        # Rails indicator
        if self.move_type == "horizontal":
            cx = self.start_x + self.distance
            # Don't draw rails (too complex with camera), just add shine
            shine = pygame.Surface((dr.width - 4, 2), pygame.SRCALPHA)
            shine.fill((255, 255, 255, 60))
            surface.blit(shine, (dr.x + 2, dr.y + 2))


class Tile:
    def __init__(self, x, y, tile_type="ground", solid=True):
        self.rect = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)
        self.base_y = y  # original position for bump animation
        self.tile_type = tile_type
        self.solid = solid
        self.active = True
        self.content = None  # for ? blocks
        self.anim_timer = 0
        self.hit = False
        self.bump_offset = 0  # vertical offset for bump animation
        self.bump_timer = 0

    def update_bump(self):
        """Animate block bump when hit from below."""
        if self.bump_timer > 0:
            self.bump_timer -= 1
            # Quick up then back down
            if self.bump_timer > 4:
                self.bump_offset = -(8 - (self.bump_timer - 4) * 2)
            else:
                self.bump_offset = -(self.bump_timer * 2)
            self.rect.y = self.base_y + self.bump_offset
        elif self.bump_offset != 0:
            self.bump_offset = 0
            self.rect.y = self.base_y

    def draw(self, surface, camera, world_num=1):
        if not self.active:
            return
        dr = camera.apply(self.rect)
        if dr.right < 0 or dr.left > 800 or dr.bottom < 0 or dr.top > 600:
            return  # Off-screen culling

        colors = TILE_COLORS.get(world_num, TILE_COLORS[1])

        if self.tile_type == "ground":
            pygame.draw.rect(surface, colors["ground"], dr)
            # Subtle texture lines
            pygame.draw.line(surface, colors["ground_edge"], (dr.left, dr.top + 8), (dr.right, dr.top + 8), 1)
            pygame.draw.line(surface, colors["ground_edge"], (dr.left + 8, dr.top), (dr.left + 8, dr.bottom), 1)
            pygame.draw.rect(surface, colors["ground_edge"], dr, 1)
        elif self.tile_type == "grass":
            pygame.draw.rect(surface, colors["ground"], dr)
            # Grass top with highlight
            pygame.draw.rect(surface, colors["grass"], (dr.x, dr.y, dr.width, 8))
            grass_light = tuple(min(255, c + 30) for c in colors["grass"])
            pygame.draw.rect(surface, grass_light, (dr.x, dr.y, dr.width, 3))
            pygame.draw.rect(surface, colors["ground_edge"], dr, 1)
        elif self.tile_type == "brick":
            if not self.hit:
                pygame.draw.rect(surface, colors["brick"], dr)
                # Brick pattern: 2 rows of staggered bricks
                bl = colors["brick_line"]
                # Horizontal mortar
                pygame.draw.line(surface, bl, (dr.left, dr.centery), (dr.right, dr.centery), 2)
                # Vertical mortar (staggered)
                pygame.draw.line(surface, bl, (dr.left + dr.width // 3, dr.top), (dr.left + dr.width // 3, dr.centery), 2)
                pygame.draw.line(surface, bl, (dr.left + dr.width * 2 // 3, dr.top), (dr.left + dr.width * 2 // 3, dr.centery), 2)
                pygame.draw.line(surface, bl, (dr.centerx, dr.centery), (dr.centerx, dr.bottom), 2)
                # Highlight top-left of each brick
                bh = tuple(min(255, c + 30) for c in colors["brick"])
                pygame.draw.line(surface, bh, (dr.left + 1, dr.top + 1), (dr.left + dr.width // 3 - 1, dr.top + 1), 1)
                pygame.draw.line(surface, bh, (dr.left + 1, dr.centery + 1), (dr.centerx - 1, dr.centery + 1), 1)
                pygame.draw.rect(surface, bl, dr, 1)
        elif self.tile_type == "question":
            t = pygame.time.get_ticks()
            if not self.hit:
                color = colors["question"]
                # Animated glow
                bright = tuple(min(255, c + 20) for c in color)
                pygame.draw.rect(surface, color, dr, border_radius=4)
                # Inner border highlight
                inner = pygame.Rect(dr.x + 2, dr.y + 2, dr.width - 4, dr.height - 4)
                pygame.draw.rect(surface, bright, inner, 2, border_radius=3)
                pygame.draw.rect(surface, (0, 0, 0), dr, 2, border_radius=4)
                # Bold "?" with shadow
                font = pygame.font.SysFont("Arial", 20, bold=True)
                shadow = font.render("?", True, (120, 90, 0))
                txt = font.render("?", True, WHITE)
                surface.blit(shadow, (dr.centerx - txt.get_width() // 2 + 1, dr.centery - txt.get_height() // 2 + 1))
                surface.blit(txt, (dr.centerx - txt.get_width() // 2, dr.centery - txt.get_height() // 2))
            else:
                # Used block — dark and flat
                pygame.draw.rect(surface, (90, 80, 70), dr, border_radius=3)
                pygame.draw.rect(surface, (60, 55, 45), dr, 2, border_radius=3)
        elif self.tile_type == "pipe_top_left":
            pygame.draw.rect(surface, colors["pipe"], dr)
            pygame.draw.rect(surface, colors["pipe_highlight"], (dr.x, dr.y, 5, dr.height))
            pygame.draw.line(surface, colors["pipe_shadow"], (dr.right - 1, dr.top), (dr.right - 1, dr.bottom), 1)
            pygame.draw.rect(surface, (0, 0, 0), dr, 1)
        elif self.tile_type == "pipe_top_right":
            pygame.draw.rect(surface, colors["pipe"], dr)
            pygame.draw.rect(surface, colors["pipe_shadow"], (dr.right - 5, dr.y, 5, dr.height))
            pygame.draw.line(surface, colors["pipe_highlight"], (dr.left, dr.top), (dr.left, dr.bottom), 1)
            pygame.draw.rect(surface, (0, 0, 0), dr, 1)
        elif self.tile_type == "pipe_body_left":
            pygame.draw.rect(surface, colors["pipe"], dr)
            pygame.draw.rect(surface, colors["pipe_highlight"], (dr.x + 4, dr.y, 4, dr.height))
            pygame.draw.rect(surface, (0, 0, 0), (dr.x, dr.y, dr.width, dr.height), 1)
        elif self.tile_type == "pipe_body_right":
            pygame.draw.rect(surface, colors["pipe"], dr)
            pygame.draw.rect(surface, colors["pipe_shadow"], (dr.right - 8, dr.y, 4, dr.height))
            pygame.draw.rect(surface, (0, 0, 0), dr, 1)
        elif self.tile_type == "platform":
            pygame.draw.rect(surface, colors["platform"], dr)
            # Top highlight
            pygame.draw.rect(surface, colors["platform_top"], (dr.x, dr.y, dr.width, 4))
            pygame.draw.rect(surface, colors.get("ground_edge", (80, 50, 20)), dr, 1)
        elif self.tile_type == "water":
            t = pygame.time.get_ticks()
            s = pygame.Surface((dr.width, dr.height), pygame.SRCALPHA)
            s.fill(colors.get("water", (0, 100, 200, 100)))
            # Wave shimmer at top
            import math
            wave = int(2 * math.sin(t / 300 + dr.x / 20))
            pygame.draw.line(s, (100, 200, 255, 80), (0, wave + 2), (dr.width, wave + 2), 2)
            surface.blit(s, dr)
            self.solid = False
        elif self.tile_type == "sand":
            sand_c = colors.get("sand", (210, 180, 100))
            pygame.draw.rect(surface, sand_c, dr)
            # Dotted texture
            sand_dark = tuple(max(0, c - 20) for c in sand_c)
            for i in range(3):
                dx = 5 + i * 10
                dy = 8 + (i % 2) * 12
                pygame.draw.circle(surface, sand_dark, (dr.x + dx, dr.y + dy), 1)
        elif self.tile_type == "coral":
            coral_c = colors.get("coral", (200, 80, 120))
            pygame.draw.rect(surface, coral_c, dr)
            coral_light = tuple(min(255, c + 30) for c in coral_c)
            pygame.draw.ellipse(surface, coral_light, (dr.x + 4, dr.y + 4, dr.width - 8, dr.height - 8))
        elif self.tile_type == "bush":
            # Green bush decoration
            t = pygame.time.get_ticks()
            import math
            sway = int(1 * math.sin(t / 500 + dr.x / 30))
            pygame.draw.ellipse(surface, (30, 140, 30), (dr.x - 4 + sway, dr.y + 6, dr.width + 8, dr.height - 6))
            pygame.draw.ellipse(surface, (50, 180, 50), (dr.x + 2 + sway, dr.y + 2, dr.width - 4, dr.height - 8))
            pygame.draw.ellipse(surface, (70, 200, 70), (dr.x + 8 + sway, dr.y + 4, 12, 10))
        elif self.tile_type == "flower":
            # Small flower
            t = pygame.time.get_ticks()
            import math
            sway = int(1 * math.sin(t / 400 + dr.x / 20))
            # Stem
            pygame.draw.line(surface, (30, 140, 30), (dr.centerx, dr.bottom), (dr.centerx + sway, dr.centery), 2)
            # Petals
            colors = [(255, 100, 100), (255, 200, 100), (255, 150, 200), (200, 100, 255)]
            color = colors[(dr.x // TILE_SIZE) % len(colors)]
            cx, cy = dr.centerx + sway, dr.centery
            for i in range(5):
                angle = i * math.pi * 2 / 5 + t / 1000
                px = cx + int(5 * math.cos(angle))
                py = cy + int(5 * math.sin(angle))
                pygame.draw.circle(surface, color, (px, py), 3)
            pygame.draw.circle(surface, (255, 255, 100), (cx, cy), 3)
        elif self.tile_type == "decoration":
            pass


TILE_COLORS = {
    1: {
        "ground": (139, 90, 43),
        "ground_edge": (100, 65, 30),
        "grass": (34, 139, 34),
        "brick": (180, 100, 50),
        "brick_line": (120, 60, 30),
        "question": (220, 180, 0),
        "pipe": (0, 160, 0),
        "pipe_highlight": (0, 200, 0),
        "pipe_shadow": (0, 120, 0),
        "platform": (139, 90, 43),
        "platform_top": (34, 139, 34),
    },
    2: {
        "ground": (210, 180, 100),
        "ground_edge": (180, 150, 80),
        "grass": (180, 160, 80),
        "brick": (200, 170, 100),
        "brick_line": (160, 130, 70),
        "question": (220, 180, 0),
        "pipe": (140, 120, 60),
        "pipe_highlight": (170, 150, 80),
        "pipe_shadow": (110, 90, 40),
        "platform": (190, 160, 90),
        "platform_top": (160, 140, 70),
        "sand": (230, 200, 120),
    },
    3: {
        "ground": (60, 100, 140),
        "ground_edge": (40, 80, 120),
        "grass": (30, 130, 100),
        "brick": (80, 120, 160),
        "brick_line": (50, 90, 130),
        "question": (220, 180, 0),
        "pipe": (0, 120, 100),
        "pipe_highlight": (0, 160, 130),
        "pipe_shadow": (0, 80, 70),
        "platform": (70, 110, 150),
        "platform_top": (50, 140, 130),
        "water": (0, 80, 180, 100),
        "coral": (200, 80, 120),
    },
}


class Item:
    def __init__(self, x, y, item_type="coin"):
        self.rect = pygame.Rect(x, y, 20, 20)
        self.item_type = item_type
        self.collected = False
        self.anim_timer = 0
        self.vel_y = 0

    def update(self):
        self.anim_timer += 1

    def draw(self, surface, camera):
        if self.collected:
            return
        dr = camera.apply(self.rect)
        if self.item_type == "coin":
            bob = int(2 * (1 + pygame.math.Vector2(0, 1).rotate(self.anim_timer * 5).y))
            pygame.draw.ellipse(surface, (255, 215, 0), (dr.x + 4, dr.y + bob, 14, 18))
            pygame.draw.ellipse(surface, (255, 240, 100), (dr.x + 7, dr.y + bob + 3, 8, 12))
        elif self.item_type == "maxim_tomato":
            pygame.draw.circle(surface, (255, 0, 0), dr.center, 10)
            pygame.draw.polygon(surface, (0, 160, 0), [
                (dr.centerx - 2, dr.top + 2), (dr.centerx, dr.top - 4), (dr.centerx + 4, dr.top + 4)
            ])
        elif self.item_type == "star":
            cx, cy = dr.center
            pygame.draw.polygon(surface, (255, 255, 100), [
                (cx, cy - 12), (cx + 4, cy - 4), (cx + 12, cy - 2),
                (cx + 6, cy + 4), (cx + 8, cy + 12), (cx, cy + 8),
                (cx - 8, cy + 12), (cx - 6, cy + 4), (cx - 12, cy - 2),
                (cx - 4, cy - 4),
            ])
        elif self.item_type == "checkpoint":
            # Flag pole
            t = pygame.time.get_ticks()
            pole_x = dr.centerx
            pygame.draw.line(surface, (160, 160, 160), (pole_x, dr.top - 8), (pole_x, dr.bottom + 10), 3)
            # Flag (waves)
            wave = int(2 * math.sin(t / 200))
            flag_color = (0, 200, 0) if not self.collected else (200, 200, 200)
            pygame.draw.polygon(surface, flag_color, [
                (pole_x + 1, dr.top - 6),
                (pole_x + 14 + wave, dr.top),
                (pole_x + 1, dr.top + 8),
            ])
            # Star on top
            if not self.collected:
                pygame.draw.circle(surface, (255, 255, 0), (pole_x, dr.top - 10), 4)
        elif self.item_type == "warp_star":
            cx, cy = dr.center
            size = 14 + int(2 * abs(pygame.math.Vector2(0, 1).rotate(self.anim_timer * 3).y))
            pygame.draw.polygon(surface, (255, 255, 0), [
                (cx, cy - size), (cx + size // 3, cy - size // 3),
                (cx + size, cy), (cx + size // 3, cy + size // 3),
                (cx, cy + size), (cx - size // 3, cy + size // 3),
                (cx - size, cy), (cx - size // 3, cy - size // 3),
            ])
            pygame.draw.circle(surface, WHITE, (cx, cy), size // 3)


class Level:
    def __init__(self, world_num, level_num):
        self.world_num = world_num
        self.level_num = level_num
        self.tiles = []
        self.enemies = []
        self.items = []
        self.moving_platforms = []
        self.spawn_pos = (64, 300)
        self.width = 0
        self.height = 0
        self.bg_color = WORLDS[world_num]["bg_color"]
        self.bg_image = None
        self._load_bg()
        self.has_water = False
        self.water_level = 0

        self._generate()

    def _generate(self):
        """Generate level procedurally with sections for complexity."""
        import random
        seed = self.world_num * 100 + self.level_num * 10
        self.rng = random.Random(seed)

        difficulty = (self.world_num - 1) * 4 + self.level_num  # 1-12
        # MUCH longer levels: 200-500+ tiles wide
        level_length = 200 + difficulty * 30
        # Boss levels are extra long with an arena at the end
        if self.level_num == 4:
            level_length += 60
        level_height = 22
        self.width = level_length * TILE_SIZE
        self.height = level_height * TILE_SIZE

        ground_y = 17
        self.ground_y = ground_y

        # Build ground with gaps, hills, and pits
        self._build_terrain(level_length, level_height, ground_y, difficulty)

        # Add sections: platforming challenges (MORE of them)
        self._add_platform_sections(level_length, ground_y, difficulty)

        # Brick/question block clusters
        self._add_block_clusters(level_length, ground_y, difficulty)

        # Pipes with piranhas
        self._add_pipes(level_length, ground_y, difficulty)

        # Enemies with variety
        self._add_enemies(level_length, ground_y, difficulty)

        # Coins and items
        self._add_items(level_length, ground_y, difficulty)

        # Checkpoints spread through the level
        num_checkpoints = max(1, level_length // 100)
        for i in range(num_checkpoints):
            cp_x = (i + 1) * level_length // (num_checkpoints + 1)
            self.items.append(Item(cp_x * TILE_SIZE, (ground_y - 3) * TILE_SIZE, "checkpoint"))

        # Warp star at end
        end_x = (level_length - 5) * TILE_SIZE
        end_y = (ground_y - 3) * TILE_SIZE
        self.items.append(Item(end_x, end_y, "warp_star"))

        # Moving platforms over gaps
        self._add_moving_platforms(level_length, ground_y, difficulty)

        # World-specific features
        if self.world_num == 2:
            self._add_sand_zones(level_length, ground_y, difficulty)
        elif self.world_num == 3:
            self._add_water_zones(level_length, ground_y, difficulty)

        # Background decorations (non-solid visual elements)
        self._add_decorations(level_length, ground_y)

        self.spawn_pos = (3 * TILE_SIZE, (ground_y - 2) * TILE_SIZE)

    def _build_terrain(self, length, height, gy, difficulty):
        """Build ground with gaps, elevation changes, pits, and varied terrain."""
        gap_positions = set()
        # More gaps as difficulty increases, and wider gaps later
        num_gaps = 4 + difficulty * 2
        for _ in range(num_gaps):
            gx = self.rng.randint(12, length - 12)
            gap_w = self.rng.randint(3, 4 + difficulty // 3)
            for g in range(gap_w):
                gap_positions.add(gx + g)
        # Ensure start and end are always safe
        for x in range(0, 10):
            gap_positions.discard(x)
        for x in range(length - 10, length):
            gap_positions.discard(x)

        # Hills (raised ground sections) — more of them
        hills = []
        num_hills = 3 + difficulty // 2
        for _ in range(num_hills):
            hx = self.rng.randint(10, length - 20)
            hw = self.rng.randint(5, 14)
            hh = self.rng.randint(1, 3)
            hills.append((hx, hw, hh))

        # Valleys (lowered ground sections — pits you fall into)
        valleys = []
        num_valleys = 1 + difficulty // 3
        for _ in range(num_valleys):
            vx = self.rng.randint(20, length - 25)
            vw = self.rng.randint(6, 12)
            vd = self.rng.randint(1, 2)
            valleys.append((vx, vw, vd))

        for x in range(length):
            if x in gap_positions:
                continue

            # Check if on a hill
            hill_raise = 0
            for hx, hw, hh in hills:
                if hx <= x < hx + hw:
                    # Smooth hill: ramp up then down
                    mid = hx + hw // 2
                    dist_from_edge = min(x - hx, hx + hw - 1 - x)
                    ramp = min(hh, dist_from_edge + 1)
                    hill_raise = max(hill_raise, ramp)

            # Check if in a valley
            valley_depth = 0
            for vx, vw, vd in valleys:
                if vx <= x < vx + vw:
                    valley_depth = vd

            actual_gy = gy - hill_raise + valley_depth
            actual_gy = max(4, min(height - 2, actual_gy))
            self.tiles.append(Tile(x * TILE_SIZE, actual_gy * TILE_SIZE, "grass", True))
            for fill_y in range(actual_gy + 1, height):
                self.tiles.append(Tile(x * TILE_SIZE, fill_y * TILE_SIZE, "ground", True))

            # Wall pillars at gap edges (for wall jumping)
            if (x + 1) in gap_positions and x not in gap_positions:
                # Right edge of ground before gap — add wall
                if difficulty >= 3 and self.rng.random() < 0.5:
                    for wy in range(actual_gy - 4, actual_gy):
                        self.tiles.append(Tile(x * TILE_SIZE, wy * TILE_SIZE, "brick", True))
            if (x - 1) in gap_positions and x not in gap_positions:
                # Left edge of ground after gap — add wall
                if difficulty >= 3 and self.rng.random() < 0.5:
                    for wy in range(actual_gy - 4, actual_gy):
                        self.tiles.append(Tile(x * TILE_SIZE, wy * TILE_SIZE, "brick", True))

    def _add_platform_sections(self, length, gy, difficulty):
        """Add many platforming challenges: varied section types for long levels."""
        section_types = ["floating", "staircase", "zigzag", "tower", "corridor",
                         "gap_run", "sky_path", "wall_climb", "pyramid", "bridge"]

        cursor = 8
        section_count = 0
        max_sections = 6 + difficulty * 2  # Many more sections for longer levels

        while cursor < length - 20 and section_count < max_sections:
            section_type = self.rng.choice(section_types)
            section_count += 1

            if section_type == "floating":
                # Floating platforms over a gap or at height
                num_plats = self.rng.randint(3, 5 + difficulty // 3)
                py = gy - self.rng.randint(3, 6)
                for i in range(num_plats):
                    pw = self.rng.randint(2, 4)
                    px = cursor + i * (pw + self.rng.randint(2, 4))
                    for j in range(pw):
                        if px + j < length - 5:
                            self.tiles.append(Tile((px + j) * TILE_SIZE, py * TILE_SIZE, "platform", True))
                    # Add coins above platforms
                    if self.rng.random() < 0.5:
                        self.items.append(Item(px * TILE_SIZE + 8, (py - 2) * TILE_SIZE, "coin"))
                    py += self.rng.choice([-1, 0, 1, -2])
                    py = max(gy - 10, min(gy - 2, py))
                cursor += num_plats * 6

            elif section_type == "staircase":
                steps = self.rng.randint(4, 7 + difficulty // 3)
                direction = self.rng.choice([-1, 1])
                base_y = gy - 2
                for i in range(steps):
                    sx = cursor + i * 2
                    sy = base_y + direction * i
                    sy = max(gy - 10, min(gy - 1, sy))
                    for h in range(sy, gy + 1):
                        if sx < length - 5:
                            self.tiles.append(Tile(sx * TILE_SIZE, h * TILE_SIZE, "brick" if h == sy else "ground", True))
                            self.tiles.append(Tile((sx + 1) * TILE_SIZE, h * TILE_SIZE, "brick" if h == sy else "ground", True))
                cursor += steps * 2 + 3

            elif section_type == "zigzag":
                num = self.rng.randint(4, 7)
                for i in range(num):
                    px = cursor + i * 5
                    py = gy - 3 if i % 2 == 0 else gy - 6
                    pw = self.rng.randint(2, 4)
                    for j in range(pw):
                        if px + j < length - 5:
                            self.tiles.append(Tile((px + j) * TILE_SIZE, py * TILE_SIZE, "platform", True))
                    # Enemy on some platforms
                    if self.rng.random() < 0.3:
                        self.enemies.append(Enemy(px * TILE_SIZE, (py - 1) * TILE_SIZE, "goomba"))
                cursor += num * 5 + 3

            elif section_type == "tower":
                tx = cursor
                tower_height = 5 + difficulty // 2
                for i in range(tower_height):
                    py = gy - 2 - i * 2
                    side = 1 if i % 2 == 0 else -1
                    px = tx + side * 3
                    pw = 3
                    for j in range(pw):
                        if 0 < px + j < length - 5 and py > 2:
                            self.tiles.append(Tile((px + j) * TILE_SIZE, py * TILE_SIZE, "platform", True))
                    # Coins to guide the path up
                    if py > 3:
                        self.items.append(Item((tx + side * 3 + 1) * TILE_SIZE, (py - 1) * TILE_SIZE, "coin"))
                # Reward at top
                top_y = gy - 2 - tower_height * 2
                if top_y > 2:
                    self.items.append(Item(tx * TILE_SIZE, top_y * TILE_SIZE, "maxim_tomato"))
                cursor += 12

            elif section_type == "corridor":
                cx = cursor
                cw = self.rng.randint(10, 20)
                ceil_y = gy - 3
                for i in range(cw):
                    if cx + i < length - 5:
                        self.tiles.append(Tile((cx + i) * TILE_SIZE, ceil_y * TILE_SIZE, "brick", True))
                # Enemies inside corridor
                for i in range(cw // 5):
                    ex = cx + 3 + i * 5
                    if ex < cx + cw - 2 and ex < length - 5:
                        self.enemies.append(Enemy(ex * TILE_SIZE, (gy - 1) * TILE_SIZE,
                                                  self.rng.choice(["goomba", "koopa"])))
                cursor += cw + 4

            elif section_type == "gap_run":
                # Series of small platforms over a big gap — needs precise jumping
                num_plats = self.rng.randint(4, 8)
                py = gy - 1
                for i in range(num_plats):
                    px = cursor + i * 4
                    pw = self.rng.randint(1, 2)  # Small platforms
                    for j in range(pw):
                        if px + j < length - 5:
                            self.tiles.append(Tile((px + j) * TILE_SIZE, py * TILE_SIZE, "platform", True))
                    py += self.rng.choice([-1, 0, 1])
                    py = max(gy - 4, min(gy, py))
                    # Coin trail
                    self.items.append(Item(px * TILE_SIZE, (py - 2) * TILE_SIZE, "coin"))
                cursor += num_plats * 4 + 3

            elif section_type == "sky_path":
                # High altitude path with platforms far above ground
                num_plats = self.rng.randint(5, 9)
                py = gy - self.rng.randint(7, 10)
                for i in range(num_plats):
                    px = cursor + i * self.rng.randint(3, 5)
                    pw = self.rng.randint(2, 4)
                    for j in range(pw):
                        if px + j < length - 5 and py > 2:
                            self.tiles.append(Tile((px + j) * TILE_SIZE, py * TILE_SIZE, "platform", True))
                    # Coins above sky path
                    self.items.append(Item(px * TILE_SIZE + 8, (py - 2) * TILE_SIZE, "coin"))
                    self.items.append(Item((px + 1) * TILE_SIZE + 8, (py - 2) * TILE_SIZE, "coin"))
                    py += self.rng.choice([-1, 0, 1])
                    py = max(3, min(gy - 5, py))
                cursor += num_plats * 5

            elif section_type == "wall_climb":
                # Two walls facing each other — wall jump section
                wx = cursor
                wall_h = self.rng.randint(6, 10)
                gap = self.rng.randint(4, 6)  # gap between walls
                for i in range(wall_h):
                    wy = gy - 1 - i
                    if wy > 2:
                        # Left wall
                        self.tiles.append(Tile(wx * TILE_SIZE, wy * TILE_SIZE, "brick", True))
                        self.tiles.append(Tile((wx + 1) * TILE_SIZE, wy * TILE_SIZE, "brick", True))
                        # Right wall
                        self.tiles.append(Tile((wx + gap) * TILE_SIZE, wy * TILE_SIZE, "brick", True))
                        self.tiles.append(Tile((wx + gap + 1) * TILE_SIZE, wy * TILE_SIZE, "brick", True))
                    # Coins between walls
                    if i % 2 == 0 and wy > 3:
                        self.items.append(Item((wx + gap // 2) * TILE_SIZE, wy * TILE_SIZE, "coin"))
                # Reward at top
                top_y = gy - 1 - wall_h
                if top_y > 2:
                    # Platform at top connecting the walls
                    for j in range(gap + 2):
                        self.tiles.append(Tile((wx + j) * TILE_SIZE, top_y * TILE_SIZE, "platform", True))
                    self.items.append(Item((wx + gap // 2) * TILE_SIZE, (top_y - 2) * TILE_SIZE,
                                          "maxim_tomato" if self.rng.random() < 0.4 else "coin"))
                cursor += gap + 6

            elif section_type == "pyramid":
                # Pyramid shape to climb
                px = cursor
                base_w = self.rng.randint(8, 14)
                for row in range(base_w // 2):
                    py = gy - row
                    start = px + row
                    width = base_w - row * 2
                    for j in range(width):
                        if start + j < length - 5 and py > 3:
                            ttype = "brick" if row > 0 else "ground"
                            self.tiles.append(Tile((start + j) * TILE_SIZE, py * TILE_SIZE, ttype, True))
                # Enemy at top
                top_row = base_w // 2 - 1
                top_y = gy - top_row
                if top_y > 3:
                    self.enemies.append(Enemy((px + top_row + 1) * TILE_SIZE, (top_y - 1) * TILE_SIZE,
                                              self.rng.choice(["koopa", "pokey"])))
                cursor += base_w + 4

            elif section_type == "bridge":
                # Long thin bridge with enemies — dangerous crossing
                bx = cursor
                bw = self.rng.randint(12, 22)
                by = gy - self.rng.randint(2, 5)
                for i in range(bw):
                    if bx + i < length - 5:
                        self.tiles.append(Tile((bx + i) * TILE_SIZE, by * TILE_SIZE, "platform", True))
                # Enemies on bridge
                num_bridge_enemies = bw // 6
                for i in range(num_bridge_enemies):
                    ex = bx + 3 + i * 6
                    if ex < bx + bw - 2 and ex < length - 5:
                        self.enemies.append(Enemy(ex * TILE_SIZE, (by - 1) * TILE_SIZE,
                                                  self.rng.choice(self._get_enemy_types())))
                # Coins along bridge
                for i in range(0, bw, 3):
                    if bx + i < length - 5:
                        self.items.append(Item((bx + i) * TILE_SIZE, (by - 2) * TILE_SIZE, "coin"))
                cursor += bw + 4

            cursor += self.rng.randint(4, 8)

    def _add_block_clusters(self, length, gy, difficulty):
        """Add brick and question block clusters throughout — more for longer levels."""
        cursor = 8
        while cursor < length - 10:
            cluster_w = self.rng.randint(3, 7)
            cluster_y = gy - self.rng.randint(3, 6)
            for i in range(cluster_w):
                px = cursor + i
                if px >= length - 5:
                    break
                is_question = self.rng.random() < 0.3
                btype = "question" if is_question else "brick"
                t = Tile(px * TILE_SIZE, cluster_y * TILE_SIZE, btype, True)
                if is_question:
                    t.content = "coin"
                self.tiles.append(t)

                # Double/triple layer on harder levels
                if difficulty >= 4 and self.rng.random() < 0.3:
                    t2 = Tile(px * TILE_SIZE, (cluster_y - 1) * TILE_SIZE,
                              "question" if self.rng.random() < 0.25 else "brick", True)
                    if t2.tile_type == "question":
                        t2.content = "coin"
                    self.tiles.append(t2)

                if difficulty >= 8 and self.rng.random() < 0.15:
                    t3 = Tile(px * TILE_SIZE, (cluster_y - 2) * TILE_SIZE, "brick", True)
                    self.tiles.append(t3)

            # Secret question block hidden above a cluster sometimes
            if self.rng.random() < 0.2:
                secret_x = cursor + cluster_w // 2
                if secret_x < length - 5:
                    st = Tile(secret_x * TILE_SIZE, (cluster_y - 3) * TILE_SIZE, "question", True)
                    st.content = "coin"
                    self.tiles.append(st)

            cursor += cluster_w + self.rng.randint(6, 14)

    def _add_pipes(self, length, gy, difficulty):
        num_pipes = 5 + difficulty
        spacing = max(10, (length - 20) // num_pipes)
        for i in range(num_pipes):
            px = 14 + i * spacing + self.rng.randint(-3, 3)
            if px >= length - 8:
                continue
            pipe_h = self.rng.randint(2, 4 + difficulty // 3)
            for ph in range(pipe_h):
                py = gy - pipe_h + ph
                if ph == 0:
                    self.tiles.append(Tile(px * TILE_SIZE, py * TILE_SIZE, "pipe_top_left", True))
                    self.tiles.append(Tile((px + 1) * TILE_SIZE, py * TILE_SIZE, "pipe_top_right", True))
                else:
                    self.tiles.append(Tile(px * TILE_SIZE, py * TILE_SIZE, "pipe_body_left", True))
                    self.tiles.append(Tile((px + 1) * TILE_SIZE, py * TILE_SIZE, "pipe_body_right", True))
            # Piranha in some pipes — more likely on harder levels
            if self.rng.random() < 0.35 + difficulty * 0.04:
                self.enemies.append(Enemy(px * TILE_SIZE + 4, (gy - pipe_h - 1) * TILE_SIZE, "piranha"))

    def _add_enemies(self, length, gy, difficulty):
        enemy_types = self._get_enemy_types()
        # Many more enemies for longer levels
        num_enemies = 12 + difficulty * 3
        spacing = max(5, (length - 20) // num_enemies)

        for i in range(num_enemies):
            ex = 10 + i * spacing + self.rng.randint(-2, 2)
            if ex >= length - 10:
                continue
            etype = self.rng.choice(enemy_types)
            ey = (gy - 1) * TILE_SIZE

            if etype == "cheep_cheep":
                ey = (gy - 2) * TILE_SIZE
            elif etype == "blooper":
                ey = (gy - 4) * TILE_SIZE

            self.enemies.append(Enemy(ex * TILE_SIZE, ey, etype))

            # Enemy pairs/groups on harder levels
            if difficulty >= 5 and self.rng.random() < 0.25:
                pair_x = ex + self.rng.randint(2, 4)
                if pair_x < length - 10:
                    self.enemies.append(Enemy(pair_x * TILE_SIZE, ey,
                                              self.rng.choice(enemy_types)))

        # Mini-boss at mid-level (levels 3+)
        if self.level_num >= 3 and difficulty >= 5:
            mid_x = (length // 2) * TILE_SIZE
            mid_y = (gy - 2) * TILE_SIZE
            mini_boss = Enemy(mid_x, mid_y, "boss")
            mini_boss.health = 5  # Weaker than real boss
            mini_boss.rect = pygame.Rect(mid_x, mid_y, 40, 40)
            self.enemies.append(mini_boss)
            # Mini-boss arena walls
            for ax in range(length // 2 - 12, length // 2 - 10):
                for ay in range(gy - 6, gy):
                    self.tiles.append(Tile(ax * TILE_SIZE, ay * TILE_SIZE, "brick", True))

        # Boss on level 4
        if self.level_num == 4:
            boss_x = (length - 14) * TILE_SIZE
            boss_y = (gy - 2) * TILE_SIZE
            self.enemies.append(Enemy(boss_x, boss_y, "boss"))
            # Boss arena: flat ground with walls on sides
            arena_start = length - 30
            for ax in range(arena_start, arena_start + 3):
                for ay in range(gy - 8, gy):
                    if ax < length:
                        self.tiles.append(Tile(ax * TILE_SIZE, ay * TILE_SIZE, "brick", True))
            # Boss minions
            for i in range(3 + self.world_num):
                mx = (length - 24 + i * 3) * TILE_SIZE
                self.enemies.append(Enemy(mx, (gy - 1) * TILE_SIZE,
                                          self.rng.choice(enemy_types[:3])))

    def _get_enemy_types(self):
        if self.world_num == 1:
            return ["goomba", "koopa", "goomba", "koopa", "goomba"]
        elif self.world_num == 2:
            return ["pokey", "dry_bones", "goomba", "cheep_cheep", "koopa"]
        else:
            return ["blooper", "cheep_cheep", "bullet_bill", "goomba", "koopa"]

    def _add_items(self, length, gy, difficulty):
        # Many more coins for longer levels
        num_coins = 30 + difficulty * 5
        spacing = max(3, (length - 15) // num_coins)
        for i in range(num_coins):
            cx = 5 + i * spacing + self.rng.randint(0, 3)
            if cx >= length - 5:
                continue
            cy = gy - self.rng.randint(1, 5)
            self.items.append(Item(cx * TILE_SIZE, cy * TILE_SIZE, "coin"))

        # Coin arcs over gaps (reward for risky jumps)
        gap_tiles = set()
        for t in self.tiles:
            if t.tile_type == "grass":
                gap_tiles.add(t.rect.x // TILE_SIZE)
        for x in range(10, length - 10):
            if x not in gap_tiles and self.rng.random() < 0.35:
                self.items.append(Item(x * TILE_SIZE, (gy - 4) * TILE_SIZE, "coin"))
                if self.rng.random() < 0.3:
                    self.items.append(Item(x * TILE_SIZE, (gy - 6) * TILE_SIZE, "coin"))

        # Coin lines (horizontal rows of coins to guide jumping)
        num_lines = 3 + difficulty
        for _ in range(num_lines):
            lx = self.rng.randint(15, length - 20)
            ly = gy - self.rng.randint(3, 7)
            lw = self.rng.randint(3, 8)
            for j in range(lw):
                if lx + j < length - 5 and ly > 2:
                    self.items.append(Item((lx + j) * TILE_SIZE, ly * TILE_SIZE, "coin"))

        # Maxim tomatoes — spaced throughout the level
        num_tomatoes = 2 + difficulty // 3
        for i in range(num_tomatoes):
            section = (i + 1) * length // (num_tomatoes + 1)
            mx = section + self.rng.randint(-5, 5)
            mx = max(10, min(length - 10, mx))
            my = gy - self.rng.randint(5, 8)
            self.items.append(Item(mx * TILE_SIZE, my * TILE_SIZE, "maxim_tomato"))

        # Invincibility stars — more on harder levels
        num_stars = 1 if difficulty >= 3 else 0
        if difficulty >= 8:
            num_stars = 2
        for _ in range(num_stars):
            sx = self.rng.randint(length // 4, length * 3 // 4)
            self.items.append(Item(sx * TILE_SIZE, (gy - 8) * TILE_SIZE, "star"))

    def _load_bg(self):
        bg_path = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                               "assets", "tiles", f"bg_world{self.world_num}.png")
        if os.path.exists(bg_path):
            try:
                self.bg_image = pygame.image.load(bg_path).convert()
            except Exception:
                self.bg_image = None

    def _add_moving_platforms(self, length, gy, difficulty):
        num = 4 + difficulty
        for _ in range(num):
            px = self.rng.randint(15, length - 15) * TILE_SIZE
            py = (gy - self.rng.randint(3, 7)) * TILE_SIZE
            pw = self.rng.randint(2, 4) * TILE_SIZE
            mtype = self.rng.choice(["horizontal", "vertical", "horizontal", "circular"])
            dist = self.rng.randint(48, 160)
            spd = 0.7 + self.rng.random() * 0.8
            self.moving_platforms.append(MovingPlatform(px, py, pw, mtype, dist, spd))

    def _add_decorations(self, length, gy):
        """Add visual-only decoration tiles: bushes, flowers, signs."""
        # Find grass positions to place decorations on
        grass_xs = set()
        for t in self.tiles:
            if t.tile_type == "grass":
                grass_xs.add(t.rect.x // TILE_SIZE)

        for x in range(5, length - 5):
            if x not in grass_xs:
                continue
            if self.rng.random() < 0.06:
                # Bush (non-solid decoration)
                dt = Tile(x * TILE_SIZE, (gy - 1) * TILE_SIZE, "bush", False)
                self.tiles.append(dt)
            elif self.rng.random() < 0.03:
                # Flower
                dt = Tile(x * TILE_SIZE, (gy - 1) * TILE_SIZE, "flower", False)
                self.tiles.append(dt)

    def _add_sand_zones(self, length, gy, difficulty):
        num_zones = 4 + difficulty
        for _ in range(num_zones):
            zx = self.rng.randint(8, length - 10)
            zw = self.rng.randint(5, 12 + difficulty)
            for i in range(zw):
                if zx + i < length:
                    self.tiles.append(Tile((zx + i) * TILE_SIZE, gy * TILE_SIZE, "sand", False))
        # Add quicksand pits (dangerous!)
        if difficulty >= 6:
            num_pits = difficulty // 3
            for _ in range(num_pits):
                px = self.rng.randint(20, length - 20)
                pw = self.rng.randint(3, 5)
                for i in range(pw):
                    if px + i < length:
                        self.tiles.append(Tile((px + i) * TILE_SIZE, (gy + 1) * TILE_SIZE, "sand", False))

    def _add_water_zones(self, length, gy, difficulty):
        self.has_water = True
        self.water_level = (gy - 3) * TILE_SIZE
        num_zones = 3 + difficulty // 2
        for _ in range(num_zones):
            zx = self.rng.randint(12, length - 15)
            zw = self.rng.randint(10, 20 + difficulty)
            for i in range(zw):
                for wy in range(gy - 6, gy):
                    if zx + i < length:
                        self.tiles.append(Tile((zx + i) * TILE_SIZE, wy * TILE_SIZE, "water", False))
            # Add coral decorations at bottom of water
            for i in range(0, zw, 3):
                if zx + i < length:
                    self.tiles.append(Tile((zx + i) * TILE_SIZE, (gy - 1) * TILE_SIZE, "coral", True))

    def update(self):
        for tile in self.tiles:
            if tile.bump_timer > 0:
                tile.update_bump()
        for item in self.items:
            item.update()
        for mp in self.moving_platforms:
            mp.update()

    def get_solid_tiles(self):
        solids = [t for t in self.tiles if t.solid and t.active]
        solids.extend(self.moving_platforms)
        return solids

    def get_water_rects(self):
        return [t.rect for t in self.tiles if t.tile_type == "water"]

    def get_sand_rects(self):
        return [t.rect for t in self.tiles if t.tile_type == "sand"]

    def draw_bg(self, surface, camera_x=0):
        if self.bg_image:
            bg_w = self.bg_image.get_width()
            parallax_x = int(camera_x * 0.3) % bg_w
            surface.blit(self.bg_image, (-parallax_x, 0))
            if parallax_x > 0:
                surface.blit(self.bg_image, (bg_w - parallax_x, 0))
        else:
            surface.fill(self.bg_color)

        # Parallax layers: mountains/hills (far background)
        self._draw_parallax_mountains(surface, camera_x)
        # Parallax layer: clouds
        self._draw_parallax_clouds(surface, camera_x)

    def _draw_parallax_mountains(self, surface, camera_x):
        """Draw distant mountain/hill silhouettes scrolling at 10-20% speed."""
        import math
        import random
        rng = random.Random(self.world_num * 7 + 3)

        if self.world_num == 1:
            # Green rolling hills
            colors = [(80, 160, 80, 50), (60, 130, 60, 60)]
        elif self.world_num == 2:
            # Sandy dunes
            colors = [(200, 160, 80, 50), (180, 140, 60, 60)]
        else:
            # Ocean horizon islands
            colors = [(30, 80, 60, 60), (20, 60, 80, 50)]

        for layer_i, (r, g, b, a) in enumerate(colors):
            speed = 0.1 + layer_i * 0.08
            offset = int(camera_x * speed)
            hill_s = pygame.Surface((SCREEN_WIDTH, 200), pygame.SRCALPHA)
            # Generate smooth hills
            points = [(0, 200)]
            for x in range(0, SCREEN_WIDTH + 40, 20):
                # Multiple sine waves for natural hill shapes
                world_x = x + offset
                h = 100 + int(40 * math.sin(world_x / 200 + layer_i * 2))
                h += int(20 * math.sin(world_x / 80 + layer_i))
                h += int(10 * math.sin(world_x / 40))
                points.append((x, h))
            points.append((SCREEN_WIDTH, 200))
            pygame.draw.polygon(hill_s, (r, g, b, a), points)
            surface.blit(hill_s, (0, SCREEN_HEIGHT - 250 + layer_i * 40))

    def _draw_parallax_clouds(self, surface, camera_x):
        """Draw floating clouds at 5% scroll speed."""
        import random
        import math
        rng = random.Random(self.world_num * 13 + 1)
        t = pygame.time.get_ticks()

        cloud_s = pygame.Surface((SCREEN_WIDTH, 200), pygame.SRCALPHA)
        offset = int(camera_x * 0.05)

        num_clouds = 8
        for i in range(num_clouds):
            cx = (rng.randint(0, SCREEN_WIDTH * 2) - offset) % (SCREEN_WIDTH + 200) - 100
            cy = rng.randint(30, 160)
            cw = rng.randint(50, 120)
            ch = rng.randint(20, 40)
            # Gentle vertical bob
            cy += int(3 * math.sin(t / 3000 + i * 1.5))

            if self.world_num == 3:
                alpha = 40  # Dimmer clouds for ocean world
            else:
                alpha = 60 + rng.randint(0, 30)

            # Cloud shape: overlapping ellipses
            for dx, dy, dw, dh in [(0, 0, cw, ch), (-cw * 0.2, -ch * 0.3, cw * 0.7, ch * 0.8),
                                    (cw * 0.3, -ch * 0.2, cw * 0.6, ch * 0.7)]:
                pygame.draw.ellipse(cloud_s, (255, 255, 255, alpha),
                                    (cx + dx, cy + dy, dw, dh))

        surface.blit(cloud_s, (0, 0))

    def draw(self, surface, camera):
        for tile in self.tiles:
            tile.draw(surface, camera, self.world_num)
        for mp in self.moving_platforms:
            mp.draw(surface, camera, self.world_num)
        for item in self.items:
            item.draw(surface, camera)
