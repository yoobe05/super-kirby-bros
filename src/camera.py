import pygame
import random
import math
from settings import SCREEN_WIDTH, SCREEN_HEIGHT, TILE_SIZE


class Camera:
    def __init__(self, level_width, level_height):
        self.offset = pygame.math.Vector2(0, 0)
        self.level_width = level_width
        self.level_height = level_height
        self.shake_intensity = 0
        self.shake_duration = 0
        self.shake_offset = pygame.math.Vector2(0, 0)
        self.shake_type = "random"  # "random", "horizontal", "vertical"
        # Smooth follow
        self.target_offset = pygame.math.Vector2(0, 0)
        self.smoothing = 0.1
        # Zoom pulse (brief zoom effect on big events)
        self.zoom_pulse = 0
        self.zoom_target = 1.0

    def update(self, target_rect, vel_x=0):
        # Look-ahead: camera leads slightly in the direction of movement
        look_ahead = vel_x * 15 if abs(vel_x) > 1 else 0
        target_x = target_rect.centerx - SCREEN_WIDTH // 2 + look_ahead
        target_y = target_rect.centery - SCREEN_HEIGHT // 2

        self.target_offset.x = max(0, min(target_x, self.level_width - SCREEN_WIDTH))
        self.target_offset.y = max(0, min(target_y, self.level_height - SCREEN_HEIGHT))

        # Smooth camera lerp — faster horizontal, slower vertical for stability
        self.offset.x += (self.target_offset.x - self.offset.x) * self.smoothing
        self.offset.y += (self.target_offset.y - self.offset.y) * (self.smoothing * 0.7)

        # Screen shake with variation
        if self.shake_duration > 0:
            self.shake_duration -= 1
            decay = self.shake_duration / max(1, self.shake_duration + 1)
            intensity = self.shake_intensity * decay
            if self.shake_type == "random":
                self.shake_offset.x = random.uniform(-intensity, intensity)
                self.shake_offset.y = random.uniform(-intensity, intensity)
            elif self.shake_type == "horizontal":
                self.shake_offset.x = intensity * math.sin(self.shake_duration * 1.5)
                self.shake_offset.y = random.uniform(-intensity * 0.2, intensity * 0.2)
            elif self.shake_type == "vertical":
                self.shake_offset.x = random.uniform(-intensity * 0.2, intensity * 0.2)
                self.shake_offset.y = intensity * math.sin(self.shake_duration * 1.5)
        else:
            self.shake_offset.x = 0
            self.shake_offset.y = 0

        # Zoom pulse decay
        if self.zoom_pulse > 0:
            self.zoom_pulse -= 1

    def shake(self, intensity=5, duration=10, shake_type="random"):
        self.shake_intensity = max(self.shake_intensity, intensity)
        self.shake_duration = max(self.shake_duration, duration)
        self.shake_type = shake_type

    def impact_shake(self, intensity=8, duration=12):
        """Directional shake for impacts — heavier feel."""
        self.shake(intensity, duration, "vertical")

    def dash_shake(self, intensity=3, duration=6):
        """Quick horizontal shake for dash/charge."""
        self.shake(intensity, duration, "horizontal")

    def apply(self, rect):
        return pygame.Rect(
            rect.x - self.offset.x - self.shake_offset.x,
            rect.y - self.offset.y - self.shake_offset.y,
            rect.width,
            rect.height,
        )

    def apply_pos(self, pos):
        return (
            pos[0] - self.offset.x - self.shake_offset.x,
            pos[1] - self.offset.y - self.shake_offset.y,
        )
