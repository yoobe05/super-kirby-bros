import pygame

# Display
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
TITLE = "Super Kirby Bros: Dreamland Plumber"

# Tile
TILE_SIZE = 32

# Physics (values per frame at 60 FPS)
GRAVITY = 0.25
TERMINAL_VELOCITY = 4.0
WALK_SPEED = 3.0
RUN_SPEED = 5.0
ACCELERATION = 0.15
FRICTION = 0.2
SKID_FRICTION = 0.4
JUMP_IMPULSE = -8.5
JUMP_CUT_MULTIPLIER = 0.5
HOVER_IMPULSE = -4.0
MAX_FLAPS = 4
HOVER_FALL_SPEED = 1.5

# Kirby
KIRBY_SIZE = (32, 32)
KIRBY_HEALTH = 6
KIRBY_IFRAMES = 90
KIRBY_TRANSFORM_IFRAMES = 60
KIRBY_KNOCKBACK_X = -1.5
KIRBY_KNOCKBACK_Y = -2.0
KIRBY_KNOCKBACK_DURATION = 20

# Inhale
INHALE_RANGE = 96  # 3 blocks
INHALE_STARTUP = 4
INHALE_RECOVERY = 12

# Star spit
STAR_SPEED = 5.0
STAR_STARTUP = 2
STAR_RECOVERY = 8

# Swallow
SWALLOW_FRAMES = 15

# Combat
HITSTUN_FRAMES = 3

# DDA (Dynamic Difficulty Adjustment)
DDA_MIN = 0
DDA_MAX = 100
DDA_THREAT_RATIO = 0.4  # enemy stays 60% weaker

# Sand (World 2)
SAND_SPEED_MODIFIER = 0.8  # -20%

# Water (World 3)
WATER_GRAVITY = 0.08
WATER_SWIM_SPEED = 2.0
WATER_JET_RANGE = 48

# Invincibility star
INVINCIBILITY_DURATION = 600  # 10 seconds at 60fps

# Scoring
COINS_FOR_LIFE = 100

# Colors
SKY_BLUE = (135, 206, 235)
DESERT_ORANGE = (244, 164, 96)
OCEAN_DARK = (25, 55, 100)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
PINK = (255, 192, 203)
RED = (255, 0, 0)
HUD_BG = (0, 0, 0, 128)

# Game states
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_PAUSED = "paused"
STATE_GAME_OVER = "game_over"
STATE_LEVEL_CLEAR = "level_clear"
STATE_TRANSITION = "transition"
STATE_SHOP = "shop"
STATE_VICTORY = "victory"

# Worlds config
WORLDS = {
    1: {"name": "Les Plaines de l'Aube", "levels": 4, "bg_color": SKY_BLUE},
    2: {"name": "Le Désert des Mirages", "levels": 4, "bg_color": DESERT_ORANGE},
    3: {"name": "L'Océan de Corail", "levels": 4, "bg_color": OCEAN_DARK},
}

# Powers
POWER_NONE = "none"
POWER_FIRE = "fire"
POWER_SHELL = "shell"
POWER_SPIKE = "spike"

# Fire power
FIREBALL_SPEED = 4.0
FIREBALL_BOUNCE = -3.0
FIREBALL_GRAVITY = 0.2
