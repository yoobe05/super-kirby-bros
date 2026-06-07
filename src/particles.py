import pygame
import math
import random


class Particle:
    def __init__(self, x, y, vx, vy, color, lifetime=30, size=3, gravity=0.1):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = size
        self.gravity = gravity
        self.alive = True

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.alive = False

    def draw(self, surface, camera_offset):
        if not self.alive:
            return
        alpha = max(0, min(255, int(255 * self.lifetime / self.max_lifetime)))
        sx = int(self.x - camera_offset[0])
        sy = int(self.y - camera_offset[1])
        # Skip if off-screen
        if sx < -20 or sx > 820 or sy < -20 or sy > 620:
            return
        s = max(1, int(self.size * self.lifetime / self.max_lifetime))
        r = max(0, min(255, self.color[0]))
        g = max(0, min(255, self.color[1]))
        b = max(0, min(255, self.color[2]))
        ps = pygame.Surface((s * 2, s * 2), pygame.SRCALPHA)
        pygame.draw.circle(ps, (int(r), int(g), int(b), int(alpha)), (s, s), s)
        surface.blit(ps, (sx - s, sy - s))


class FloatingText:
    def __init__(self, x, y, text, color=(255, 255, 255), size=18):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.font = pygame.font.SysFont("Arial", size, bold=True)
        self.lifetime = 45
        self.max_lifetime = 45
        self.alive = True
        self.vy = -1.5

    def update(self):
        self.y += self.vy
        self.vy *= 0.97
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.alive = False

    def draw(self, surface, camera_offset):
        if not self.alive:
            return
        alpha = int(255 * self.lifetime / self.max_lifetime)
        sx = int(self.x - camera_offset[0])
        sy = int(self.y - camera_offset[1])
        txt = self.font.render(self.text, True, self.color)
        txt.set_alpha(alpha)
        surface.blit(txt, (sx - txt.get_width() // 2, sy))


class ParticleManager:
    def __init__(self):
        self.particles = []
        self.texts = []

    def update(self):
        for p in self.particles[:]:
            p.update()
            if not p.alive:
                self.particles.remove(p)
        for t in self.texts[:]:
            t.update()
            if not t.alive:
                self.texts.remove(t)

    def draw(self, surface, camera_offset):
        for p in self.particles:
            p.draw(surface, camera_offset)
        for t in self.texts:
            t.draw(surface, camera_offset)

    def add_text(self, x, y, text, color=(255, 255, 255)):
        self.texts.append(FloatingText(x, y, text, color))

    def emit_coin_collect(self, x, y):
        """Golden sparkles when collecting a coin."""
        for _ in range(8):
            vx = random.uniform(-2, 2)
            vy = random.uniform(-3, -0.5)
            color = random.choice([(255, 215, 0), (255, 240, 100), (255, 180, 0)])
            self.particles.append(Particle(x, y, vx, vy, color, lifetime=25, size=3, gravity=0.08))

    def emit_enemy_death(self, x, y, color=(255, 255, 255)):
        """Poof effect when enemy dies."""
        for _ in range(12):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, 3)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            c = tuple(max(0, min(255, c + random.randint(-20, 40))) for c in color)
            self.particles.append(Particle(x, y, vx, vy, c, lifetime=20, size=4, gravity=0.05))
        # Small stars
        for _ in range(5):
            vx = random.uniform(-1.5, 1.5)
            vy = random.uniform(-4, -1)
            self.particles.append(Particle(x, y, vx, vy, (255, 255, 100), lifetime=30, size=2, gravity=0.12))

    def emit_brick_break(self, x, y):
        """Brown chunks flying when a brick breaks."""
        for _ in range(10):
            vx = random.uniform(-3, 3)
            vy = random.uniform(-5, -1)
            color = random.choice([(180, 100, 50), (150, 80, 40), (120, 70, 30)])
            self.particles.append(Particle(x, y, vx, vy, color, lifetime=35, size=4, gravity=0.2))

    def emit_damage(self, x, y):
        """Red flash when player takes damage."""
        for _ in range(8):
            vx = random.uniform(-2, 2)
            vy = random.uniform(-2, 0)
            self.particles.append(Particle(x, y, vx, vy, (255, 50, 50), lifetime=15, size=3, gravity=0.05))

    def emit_heal(self, x, y):
        """Green/pink hearts when healing."""
        for _ in range(10):
            vx = random.uniform(-1, 1)
            vy = random.uniform(-3, -1)
            color = random.choice([(255, 100, 150), (100, 255, 100), (255, 200, 200)])
            self.particles.append(Particle(x, y, vx, vy, color, lifetime=40, size=3, gravity=-0.02))

    def emit_star_collect(self, x, y):
        """Rainbow burst for invincibility star."""
        for _ in range(20):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 5)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            color = random.choice([
                (255, 50, 50), (50, 255, 50), (50, 50, 255),
                (255, 255, 50), (255, 50, 255), (50, 255, 255),
            ])
            self.particles.append(Particle(x, y, vx, vy, color, lifetime=40, size=4, gravity=0.03))

    def emit_stomp(self, x, y):
        """Small dust when stomping enemy."""
        for _ in range(6):
            vx = random.uniform(-2, 2)
            vy = random.uniform(-1, 0)
            self.particles.append(Particle(x, y, vx, vy, (200, 200, 180), lifetime=15, size=3, gravity=0.05))

    def emit_land(self, x, y):
        """Dust puff when landing."""
        for _ in range(4):
            vx = random.uniform(-1.5, 1.5)
            vy = random.uniform(-0.5, 0)
            self.particles.append(Particle(x, y, vx, vy, (180, 160, 140), lifetime=12, size=2, gravity=0.03))

    def emit_power_get(self, x, y, power_color):
        """Flash when getting a power."""
        for _ in range(15):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, 4)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            self.particles.append(Particle(x, y, vx, vy, power_color, lifetime=30, size=5, gravity=0))

    def emit_dash(self, x, y, facing):
        """Burst when dashing."""
        for _ in range(8):
            vx = random.uniform(-3, 3) - facing * 2
            vy = random.uniform(-1, 1)
            color = random.choice([(255, 255, 150), (255, 220, 100), (255, 200, 50)])
            self.particles.append(Particle(x, y, vx, vy, color, lifetime=15, size=4, gravity=0.02))

    def emit_wall_jump(self, x, y, wall_dir):
        """Dust burst when wall jumping."""
        for _ in range(6):
            vx = random.uniform(0.5, 2.5) * wall_dir
            vy = random.uniform(-2, 0)
            self.particles.append(Particle(x, y, vx, vy, (220, 220, 200), lifetime=18, size=3, gravity=0.05))

    def emit_combo(self, x, y, combo_count):
        """Celebratory burst for combos."""
        count = min(combo_count * 3, 20)
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, 3 + combo_count * 0.5)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            color = random.choice([
                (255, 215, 0), (255, 150, 50), (255, 100, 100),
                (255, 255, 100), (255, 200, 0)
            ])
            self.particles.append(Particle(x, y, vx, vy, color, lifetime=25, size=3, gravity=0.04))

    def emit_item_sparkle(self, x, y, color=(255, 255, 200)):
        """Sparkle trail when item is magneted toward player."""
        for _ in range(3):
            vx = random.uniform(-0.5, 0.5)
            vy = random.uniform(-1, 0)
            self.particles.append(Particle(x, y, vx, vy, color, lifetime=10, size=2, gravity=-0.02))

    def emit_checkpoint_fireworks(self, x, y):
        """Fireworks burst at checkpoint activation."""
        for _ in range(25):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 5)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed - 2  # Bias upward
            color = random.choice([
                (0, 255, 100), (100, 255, 200), (200, 255, 100),
                (255, 255, 255), (150, 255, 150)
            ])
            self.particles.append(Particle(x, y, vx, vy, color, lifetime=35, size=3, gravity=0.08))

    def emit_level_clear_celebration(self, x, y):
        """Big celebratory burst when warp star is collected."""
        for _ in range(40):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, 7)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            color = random.choice([
                (255, 255, 0), (255, 200, 0), (255, 100, 200),
                (100, 200, 255), (255, 150, 50), (200, 255, 100)
            ])
            size = random.randint(2, 5)
            self.particles.append(Particle(x, y, vx, vy, color, lifetime=50, size=size, gravity=0.05))
