import pygame
from settings import GRAVITY, TERMINAL_VELOCITY, WATER_GRAVITY, TILE_SIZE


def apply_gravity(entity, in_water=False):
    g = WATER_GRAVITY if in_water else GRAVITY
    entity.vel_y = min(entity.vel_y + g, TERMINAL_VELOCITY)


def check_tile_collision(entity, tiles, dx, dy):
    """Move entity by (dx, dy) using float positions and resolve collisions.
    Returns set of collision sides: 'left','right','top','bottom'."""
    collisions = set()

    # Use float tracking
    if not hasattr(entity, '_float_x'):
        entity._float_x = float(entity.rect.x)
        entity._float_y = float(entity.rect.y)

    # Horizontal
    entity._float_x += dx
    entity.rect.x = int(entity._float_x)
    for tile in tiles:
        if entity.rect.colliderect(tile.rect) and tile.solid:
            if dx > 0:
                entity.rect.right = tile.rect.left
                entity._float_x = float(entity.rect.x)
                collisions.add("right")
            elif dx < 0:
                entity.rect.left = tile.rect.right
                entity._float_x = float(entity.rect.x)
                collisions.add("left")

    # Vertical
    entity._float_y += dy
    entity.rect.y = int(entity._float_y)
    for tile in tiles:
        if entity.rect.colliderect(tile.rect) and tile.solid:
            if dy > 0:
                entity.rect.bottom = tile.rect.top
                entity._float_y = float(entity.rect.y)
                collisions.add("bottom")
                entity.vel_y = 0
            elif dy < 0:
                entity.rect.top = tile.rect.bottom
                entity._float_y = float(entity.rect.y)
                collisions.add("top")
                entity.vel_y = 0

    return collisions


def rect_overlap(a, b):
    return a.colliderect(b)
