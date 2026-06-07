import pygame
import sys
from settings import *
from src.player import Player
from src.level import Level
from src.camera import Camera
from src.ui import UI
from src.dda import DDAManager
from src.audio_manager import AudioManager
from src.particles import ParticleManager
from src.save_manager import save_game, load_game, delete_save


class GameManager:
    def __init__(self, screen):
        self.screen = screen
        self.state = STATE_MENU
        self.ui = UI()
        self.dda = DDAManager()
        self.audio = AudioManager()
        self.particles = ParticleManager()

        self.current_world = 1
        self.current_level = 1
        self.level = None
        self.player = None
        self.camera = None
        self.level_timer = 0
        self.transition_timer = 0
        self.transition_alpha = 0
        self.transition_target = None  # (world, level) or None
        self.transition_phase = None  # "fade_out", "fade_in", None

        self.level_select_mode = False

        # Shop / upgrades system
        self.shop_selection = 0
        self.upgrades = {
            "fire_level": 0,     # 0-3
            "shell_level": 0,    # 0-3
            "spike_level": 0,    # 0-3
            "health_bonus": 0,   # 0-3 (+2 HP each)
            "speed_bonus": 0,    # 0-3
            "hover_bonus": 0,    # 0-2 (+2 flaps each)
            "double_jump": 0,    # 0-1
            "coin_magnet": 0,    # 0-2 (increases magnet range)
        }
        self.shop_items = [
            {"key": "fire_level", "name": "Pouvoir Feu", "desc": "Boules de feu plus puissantes",
             "max": 3, "costs": [30, 60, 100], "icon": "🔥"},
            {"key": "shell_level", "name": "Pouvoir Carapace", "desc": "Glissade plus rapide et longue",
             "max": 3, "costs": [30, 60, 100], "icon": "🐚"},
            {"key": "spike_level", "name": "Pouvoir Épines", "desc": "Détruit plus de blocs",
             "max": 3, "costs": [30, 60, 100], "icon": "🦔"},
            {"key": "health_bonus", "name": "Vie +2", "desc": "Barre de vie augmentée",
             "max": 3, "costs": [50, 80, 120], "icon": "❤️"},
            {"key": "speed_bonus", "name": "Vitesse +", "desc": "Kirby court plus vite",
             "max": 3, "costs": [25, 50, 80], "icon": "⚡"},
            {"key": "hover_bonus", "name": "Vol +2 flaps", "desc": "Plus de battements d'ailes",
             "max": 2, "costs": [40, 80], "icon": "🪽"},
            {"key": "double_jump", "name": "Double Saut", "desc": "Saut supplémentaire en l'air",
             "max": 1, "costs": [60], "icon": "⬆️"},
            {"key": "coin_magnet", "name": "Aimant à Pièces", "desc": "Attire les pièces de plus loin",
             "max": 2, "costs": [35, 70], "icon": "🧲"},
        ]

        # Progression: tracks which levels are unlocked
        # Format: {(world, level): True/False}
        self.unlocked = {}
        # Star ratings: {(world, level): stars} — 0 if not completed, 1-3
        self.star_ratings = {}
        self._init_progression()
        self._try_load_save()

    def _init_progression(self):
        """Only 1-1 is unlocked at start."""
        for w in range(1, 4):
            for l in range(1, 5):
                self.unlocked[(w, l)] = False
        self.unlocked[(1, 1)] = True

    def _try_load_save(self):
        """Load saved progression if available."""
        data = load_game()
        if data:
            self.unlocked.update(data.get("unlocked", {}))
            self.upgrades.update(data.get("upgrades", {}))
            self._saved_coins = data.get("coins", 0)
            self._saved_score = data.get("score", 0)
            self._saved_lives = data.get("lives", 3)
        else:
            self._saved_coins = 0
            self._saved_score = 0
            self._saved_lives = 3

    def _auto_save(self):
        """Save current progression."""
        coins = self.player.coins if self.player else 0
        score = self.player.score if self.player else 0
        lives = self.player.lives if self.player else 3
        save_game(self.unlocked, self.upgrades, coins, score, lives)

    def is_unlocked(self, world, level):
        return self.unlocked.get((world, level), False)

    def _unlock_next(self, world, level):
        """Unlock the next level after completing current one."""
        if level < 4:
            self.unlocked[(world, level + 1)] = True
        elif world < 3:
            self.unlocked[(world + 1, 1)] = True

    def start_level(self, world, level):
        self.current_world = world
        self.current_level = level
        self.level = Level(world, level)

        # Keep coins across levels if player exists, otherwise use saved data
        old_coins = self.player.coins if self.player else getattr(self, '_saved_coins', 0)
        old_score = self.player.score if self.player else getattr(self, '_saved_score', 0)
        old_lives = self.player.lives if self.player else getattr(self, '_saved_lives', 3)

        self.player = Player(*self.level.spawn_pos)
        self.player.coins = old_coins
        self.player.score = old_score
        self.player.lives = old_lives

        # Apply upgrades to player
        self.player.health = KIRBY_HEALTH + self.upgrades["health_bonus"] * 2
        self.player.max_health = self.player.health
        if self.upgrades["hover_bonus"] > 0:
            self.player.flaps_remaining = MAX_FLAPS + self.upgrades["hover_bonus"] * 2
            self.player.max_flaps = self.player.flaps_remaining
        # Double jump upgrade
        if self.upgrades.get("double_jump", 0) > 0:
            self.player.has_double_jump = True

        # Apply speed bonus (stored as a multiplier on player)
        self.player.speed_mult = 1.0 + self.upgrades["speed_bonus"] * 0.15

        self.camera = Camera(self.level.width, self.level.height)
        self.level_timer = 0
        self.state = STATE_PLAYING
        self.dda.reset_level_stats()
        self.audio.play_music(world)
        self.audio.play_sfx("level_start")

        # Checkpoint system
        self.checkpoint_pos = self.level.spawn_pos
        self.checkpoint_coins = old_coins
        self.checkpoint_score = old_score

        # Screen effects
        self.screen_flash_timer = 0
        self.screen_flash_color = (255, 255, 255)
        self.slowmo_timer = 0

        # Apply DDA + skill adaptation to enemies
        for enemy in self.level.enemies:
            enemy.apply_dda(self.dda)
            enemy.adapt_to_player(self.upgrades)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return

        if self.state == STATE_MENU:
            if self.level_select_mode:
                self._handle_level_select_input(event.key)
            else:
                self._handle_menu_input(event.key)
        elif self.state == STATE_PLAYING:
            # Forward events to player (for dash)
            if self.player:
                self.player.handle_event(event)
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_p):
                if event.key == pygame.K_ESCAPE or event.key == pygame.K_p:
                    self.state = STATE_PAUSED
                    self.ui.menu_selection = 0
                    self.audio.pause_music()
        elif self.state == STATE_PAUSED:
            self._handle_pause_input(event.key)
        elif self.state == STATE_GAME_OVER:
            if event.key == pygame.K_RETURN:
                # Restart current level with 3 lives (continue)
                if self.player:
                    self.player.lives = 3
                    self.player.coins = max(0, self.player.coins - 10)  # Lose some coins
                self.start_level(self.current_world, self.current_level)
            elif event.key == pygame.K_ESCAPE:
                self.state = STATE_MENU
                self.level_select_mode = False
                self.ui.menu_selection = 0
        elif self.state == STATE_VICTORY:
            if event.key == pygame.K_RETURN:
                self.state = STATE_MENU
                self.level_select_mode = False
                self.ui.menu_selection = 0
        elif self.state == STATE_LEVEL_CLEAR:
            if event.key == pygame.K_RETURN:
                self._unlock_next(self.current_world, self.current_level)
                self._auto_save()
                self.state = STATE_SHOP
                self.shop_selection = 0
        elif self.state == STATE_SHOP:
            self._handle_shop_input(event.key)

    def _handle_menu_input(self, key):
        has_save = load_game() is not None
        num_options = 4 if has_save else 3
        if key in (pygame.K_UP, pygame.K_z):
            self.ui.menu_selection = (self.ui.menu_selection - 1) % num_options
            self.audio.play_sfx("select")
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.ui.menu_selection = (self.ui.menu_selection + 1) % num_options
            self.audio.play_sfx("select")
        elif key == pygame.K_RETURN:
            idx = self.ui.menu_selection
            if has_save:
                if idx == 0:
                    # Continue from save
                    self._try_load_save()
                    # Find highest unlocked level
                    best_w, best_l = 1, 1
                    for (w, l), unlocked in self.unlocked.items():
                        if unlocked and (w > best_w or (w == best_w and l > best_l)):
                            best_w, best_l = w, l
                    self._start_transition(best_w, best_l)
                elif idx == 1:
                    # New game (reset save)
                    delete_save()
                    self._init_progression()
                    self.upgrades = {k: 0 for k in self.upgrades}
                    self._saved_coins = 0
                    self._saved_score = 0
                    self._saved_lives = 3
                    self.player = None
                    self._start_transition(1, 1)
                elif idx == 2:
                    self.level_select_mode = True
                    self.ui.level_select_world = 1
                    self.ui.level_select_level = 1
                elif idx == 3:
                    pygame.quit()
                    sys.exit()
            else:
                if idx == 0:
                    self._start_transition(1, 1)
                elif idx == 1:
                    self.level_select_mode = True
                    self.ui.level_select_world = 1
                    self.ui.level_select_level = 1
                elif idx == 2:
                    pygame.quit()
                    sys.exit()

    def _handle_level_select_input(self, key):
        if key in (pygame.K_UP, pygame.K_z):
            self.ui.level_select_world = max(1, self.ui.level_select_world - 1)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.ui.level_select_world = min(3, self.ui.level_select_world + 1)
        elif key in (pygame.K_LEFT, pygame.K_q):
            self.ui.level_select_level = max(1, self.ui.level_select_level - 1)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            self.ui.level_select_level = min(4, self.ui.level_select_level + 1)
        elif key == pygame.K_RETURN:
            w = self.ui.level_select_world
            l = self.ui.level_select_level
            if self.is_unlocked(w, l):
                self._start_transition(w, l)
                self.level_select_mode = False
        elif key == pygame.K_ESCAPE:
            self.level_select_mode = False

    def _handle_pause_input(self, key):
        if key in (pygame.K_UP, pygame.K_z):
            self.ui.menu_selection = (self.ui.menu_selection - 1) % 2
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.ui.menu_selection = (self.ui.menu_selection + 1) % 2
        elif key == pygame.K_RETURN:
            if self.ui.menu_selection == 0:
                self.state = STATE_PLAYING
                self.audio.unpause_music()
            else:
                self.state = STATE_MENU
                self.level_select_mode = False
                self.ui.menu_selection = 0
                self.audio.stop_music()
        elif key in (pygame.K_ESCAPE, pygame.K_p):
            self.state = STATE_PLAYING
            self.audio.unpause_music()

    def _handle_shop_input(self, key):
        if key in (pygame.K_UP, pygame.K_z):
            self.shop_selection = (self.shop_selection - 1) % (len(self.shop_items) + 1)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.shop_selection = (self.shop_selection + 1) % (len(self.shop_items) + 1)
        elif key == pygame.K_RETURN:
            if self.shop_selection == len(self.shop_items):
                # "Continuer" button
                self._apply_upgrades()
                self._next_level()
            else:
                self._buy_upgrade(self.shop_selection)
        elif key == pygame.K_ESCAPE:
            self._apply_upgrades()
            self._next_level()

    def _buy_upgrade(self, index):
        item = self.shop_items[index]
        current = self.upgrades[item["key"]]
        if current >= item["max"]:
            return
        cost = item["costs"][current]
        if self.player.coins >= cost:
            self.player.coins -= cost
            self.upgrades[item["key"]] = current + 1
            self.audio.play_sfx("purchase")

    def _apply_upgrades(self):
        """Apply purchased upgrades to gameplay."""
        # Will be applied when starting next level
        pass

    def _next_level(self):
        if self.current_level < 4:
            self._start_transition(self.current_world, self.current_level + 1)
        elif self.current_world < 3:
            self._start_transition(self.current_world + 1, 1)
        else:
            # Game complete!
            self.state = STATE_VICTORY
            self.audio.stop_music()

    def _start_transition(self, world, level):
        """Start a fade-out → load → fade-in transition."""
        self.transition_target = (world, level)
        self.transition_phase = "fade_out"
        self.transition_alpha = 0

    def _update_transition(self):
        """Update level transition fade effect."""
        if self.transition_phase == "fade_out":
            self.transition_alpha += 8
            if self.transition_alpha >= 255:
                self.transition_alpha = 255
                # Load new level
                w, l = self.transition_target
                self.start_level(w, l)
                self.transition_phase = "fade_in"
        elif self.transition_phase == "fade_in":
            self.transition_alpha -= 6
            if self.transition_alpha <= 0:
                self.transition_alpha = 0
                self.transition_phase = None
                self.transition_target = None

    def update(self, dt):
        # Handle level transitions
        if self.transition_phase:
            self._update_transition()
            return

        if self.state != STATE_PLAYING:
            return
        if not self.player or not self.level:
            return

        # Slowmo effect: skip every other frame
        if hasattr(self, 'slowmo_timer') and self.slowmo_timer > 0:
            if self.level_timer % 2 == 0:
                return  # Skip this frame for slow-motion effect

        self.level_timer += 1
        self.dda.update()

        # Player input
        keys = pygame.key.get_pressed()
        was_on_ground = self.player.on_ground
        self.player.handle_input(keys)

        # Sound: jump / double jump
        if was_on_ground and not self.player.on_ground and self.player.vel_y < 0:
            self.audio.play_sfx("jump")
        if self.player.double_jump_used and not getattr(self, '_was_double_jump', False):
            self.audio.play_sfx("double_jump")
            self.particles.emit_dash(self.player.rect.centerx, self.player.rect.bottom, 0)
        self._was_double_jump = self.player.double_jump_used

        # Dash particle burst + sound + camera shake
        if self.player.is_dashing and self.player.dash_timer == self.player.DASH_DURATION:
            self.particles.emit_dash(self.player.rect.centerx, self.player.rect.centery, self.player.facing)
            self.audio.play_sfx("dash")
            self.camera.dash_shake()

        # Wall jump particles + sound
        if self.player.wall_jump_cooldown == 11:  # just started (12-1)
            self.particles.emit_wall_jump(self.player.rect.centerx, self.player.rect.centery, self.player.wall_dir)
            self.audio.play_sfx("wall_jump")

        # Check if player is in water or sand
        in_water = False
        player_in_sand = False
        for wr in self.level.get_water_rects():
            if self.player.rect.colliderect(wr):
                in_water = True
                break
        for sr in self.level.get_sand_rects():
            if self.player.rect.colliderect(sr):
                player_in_sand = True
                break

        if player_in_sand:
            self.player.vel_x *= SAND_SPEED_MODIFIER

        # Update level first (moves platforms)
        self.level.update()

        # Update player
        solid_tiles = self.level.get_solid_tiles()
        self.player.update(solid_tiles, in_water)

        # Moving platform carry: if player stands on a moving platform, move with it
        if self.player.on_ground:
            foot = pygame.Rect(self.player.rect.x, self.player.rect.bottom, self.player.rect.width, 4)
            for mp in self.level.moving_platforms:
                if foot.colliderect(mp.rect):
                    self.player.rect.x += mp.vel_x
                    self.player.rect.y += mp.vel_y
                    if hasattr(self.player, '_float_x'):
                        self.player._float_x += mp.vel_x
                        self.player._float_y += mp.vel_y
                    break

        # Update enemies (only those near the player for performance)
        px = self.player.rect.centerx
        ENEMY_UPDATE_RANGE = SCREEN_WIDTH * 2  # 2 screens away
        for enemy in self.level.enemies:
            if enemy.alive:
                dist = abs(enemy.rect.centerx - px)
                if dist < ENEMY_UPDATE_RANGE or enemy.enemy_type == "boss":
                    enemy.update(solid_tiles, self.player.rect)

        # Particles
        self.particles.update()

        # Landing particles
        if self.player.on_ground and not getattr(self, '_was_on_ground', False):
            if abs(self.player.vel_y) > 0.5 or not self._was_on_ground:
                self.particles.emit_land(self.player.rect.centerx, self.player.rect.bottom)
        self._was_on_ground = self.player.on_ground

        # Running dust particles (every few frames when sprinting)
        if self.player.is_running and self.player.on_ground and abs(self.player.vel_x) > 3:
            if self.level_timer % 6 == 0:
                self.particles.emit_land(self.player.rect.centerx, self.player.rect.bottom)

        # Hover sparkles
        if self.player.is_hovering:
            if self.level_timer % 4 == 0:
                import random
                sx = self.player.rect.centerx + random.randint(-10, 10)
                sy = self.player.rect.bottom + random.randint(0, 5)
                self.particles.particles.append(
                    __import__('src.particles', fromlist=['Particle']).Particle(
                        sx, sy, random.uniform(-0.3, 0.3), random.uniform(0.5, 1.5),
                        (255, 255, 200), lifetime=15, size=2, gravity=-0.05))

        # Invincibility particle trail
        if self.player.invincible_timer > 0 and self.level_timer % 3 == 0:
            import random
            colors = [(255, 100, 100), (100, 255, 100), (100, 100, 255), (255, 255, 100)]
            self.particles.particles.append(
                __import__('src.particles', fromlist=['Particle']).Particle(
                    self.player.rect.centerx + random.randint(-8, 8),
                    self.player.rect.centery + random.randint(-8, 8),
                    random.uniform(-1, 1), random.uniform(-1, 1),
                    random.choice(colors), lifetime=20, size=3, gravity=0))

        # Camera with look-ahead
        self.camera.update(self.player.rect, self.player.vel_x)

        # Collisions
        self._check_enemy_collisions()
        self._check_item_collisions()
        self._check_block_collisions()
        self._check_projectile_collisions()
        self._check_enemy_projectiles()

        # Coin magnet: attract nearby coins toward player (range scales with upgrade)
        magnet_level = self.upgrades.get("coin_magnet", 0)
        MAGNET_RANGE = 80 + magnet_level * 50  # 80, 130, 180
        MAGNET_SPEED = 2.5 + magnet_level * 1.0
        for item in self.level.items:
            if item.collected or item.item_type != "coin":
                continue
            dx = self.player.rect.centerx - item.rect.centerx
            dy = self.player.rect.centery - item.rect.centery
            dist = max(1, (dx * dx + dy * dy) ** 0.5)
            if dist < MAGNET_RANGE:
                # Move coin toward player
                pull = MAGNET_SPEED * (1 - dist / MAGNET_RANGE)
                item.rect.x += int(dx / dist * pull)
                item.rect.y += int(dy / dist * pull)

        # Screen effects
        if hasattr(self, 'screen_flash_timer') and self.screen_flash_timer > 0:
            self.screen_flash_timer -= 1
        if hasattr(self, 'slowmo_timer') and self.slowmo_timer > 0:
            self.slowmo_timer -= 1

        # Death
        if self.player.is_dead:
            if self.player.death_timer > 120:
                if self.player.lives > 0:
                    self.player.is_dead = False
                    self.player.health = self.player.max_health
                    # Respawn at checkpoint
                    cp = getattr(self, 'checkpoint_pos', self.level.spawn_pos)
                    self.player.rect.topleft = cp
                    self.player.vel_x = 0
                    self.player.vel_y = 0
                    self.player.iframes = KIRBY_IFRAMES
                    self.player.current_power = POWER_NONE
                    self.player.has_enemy = False
                    self.screen_flash_timer = 12
                    self.screen_flash_color = (255, 255, 255)
                else:
                    self.state = STATE_GAME_OVER

        # Fell off map
        if self.player.rect.top > self.level.height + 100:
            if not self.player.is_dead:
                self.player.die()
                self.dda.record_death()
                self.audio.play_sfx("death")
                self.camera.shake(8, 15)

    def _check_enemy_collisions(self):
        if self.player.is_dead or self.player.iframes > 0:
            return

        inhale_rect = self.player.get_inhale_rect()

        for enemy in self.level.enemies:
            if not enemy.alive or enemy.squished:
                continue

            # Inhale
            if inhale_rect and enemy.can_be_inhaled and inhale_rect.colliderect(enemy.rect):
                self.particles.emit_enemy_death(enemy.rect.centerx, enemy.rect.centery, enemy.color)
                enemy.alive = False
                self.player.has_enemy = True
                power = enemy.get_power_on_inhale()
                if power != POWER_NONE:
                    self.player.set_power(power)
                    pc = {POWER_FIRE: (255, 100, 0), POWER_SHELL: (0, 200, 0), POWER_SPIKE: (200, 200, 0)}
                    self.particles.emit_power_get(self.player.rect.centerx, self.player.rect.centery, pc.get(power, (255, 255, 255)))
                    self.audio.play_sfx("powerup")
                self.player.score += 200
                self.dda.record_kill()
                self.audio.play_sfx("inhale")
                self.particles.add_text(enemy.rect.centerx, enemy.rect.top - 10, "+200", (255, 255, 100))
                continue

            if not self.player.rect.colliderect(enemy.rect):
                continue

            # Stomp check
            if (self.player.vel_y > 0 and
                    self.player.rect.bottom - enemy.rect.top < 16):
                if enemy.stomp():
                    self.player.vel_y = -5.0  # Higher bounce for combo chaining
                    combo = self.player.add_combo()
                    combo_bonus = 100 * combo  # 100, 200, 300...
                    self.player.score += combo_bonus
                    self.dda.record_kill()
                    self.audio.play_sfx("stomp")
                    self.particles.emit_stomp(enemy.rect.centerx, enemy.rect.top)
                    if combo > 1:
                        self.particles.add_text(enemy.rect.centerx, enemy.rect.top - 10,
                                                f"COMBO x{combo}! +{combo_bonus}", (255, 150, 50))
                        self.particles.emit_combo(enemy.rect.centerx, enemy.rect.centery, combo)
                        self.camera.shake(3, 6)
                        self.audio.play_sfx("combo")
                    else:
                        self.particles.add_text(enemy.rect.centerx, enemy.rect.top - 10, "+100", (255, 255, 100))
                    # Boss kill celebration
                    if not enemy.alive and enemy.enemy_type == "boss":
                        self.screen_flash_timer = 20
                        self.screen_flash_color = (255, 255, 200)
                        self.slowmo_timer = 45
                        self.camera.shake(12, 30)
                        self.player.score += 5000
                        self.particles.emit_star_collect(enemy.rect.centerx, enemy.rect.centery)
                        self.particles.add_text(enemy.rect.centerx, enemy.rect.top - 30,
                                                "BOSS VAINCU! +5000", (255, 100, 50))
                        self.audio.play_sfx("boss_defeat")
            else:
                # Player takes damage
                if self.player.invincible_timer > 0:
                    enemy.hit_by_projectile(3)
                    self.player.score += 150
                    self.dda.record_kill()
                    self.particles.emit_enemy_death(enemy.rect.centerx, enemy.rect.centery, enemy.color)
                else:
                    if self.player.take_damage():
                        self.dda.record_damage()
                        self.audio.play_sfx("hurt")
                        self.particles.emit_damage(self.player.rect.centerx, self.player.rect.centery)
                        self.camera.shake(6, 12)

    def _check_item_collisions(self):
        for item in self.level.items:
            if item.collected:
                continue
            if not self.player.rect.colliderect(item.rect):
                continue

            item.collected = True
            ix, iy = item.rect.centerx, item.rect.centery
            if item.item_type == "coin":
                self.player.add_coins()
                self.dda.record_coin()
                self.audio.play_sfx("coin")
                self.particles.emit_coin_collect(ix, iy)
                self.particles.add_text(ix, iy - 15, "+1", (255, 215, 0))
            elif item.item_type == "maxim_tomato":
                self.player.heal(6)
                self.audio.play_sfx("heal")
                self.particles.emit_heal(ix, iy)
            elif item.item_type == "star":
                self.player.invincible_timer = INVINCIBILITY_DURATION
                self.audio.play_sfx("star")
                self.particles.emit_star_collect(ix, iy)
            elif item.item_type == "checkpoint":
                # Save checkpoint position
                self.checkpoint_pos = (item.rect.x, item.rect.y - TILE_SIZE)
                self.checkpoint_coins = self.player.coins
                self.checkpoint_score = self.player.score
                self.audio.play_sfx("checkpoint")
                self.particles.add_text(ix, iy - 20, "CHECKPOINT!", (0, 255, 100))
                self.particles.emit_checkpoint_fireworks(ix, iy)
                self.screen_flash_timer = 8
                self.screen_flash_color = (0, 255, 100)
            elif item.item_type == "warp_star":
                self.state = STATE_LEVEL_CLEAR
                # Time bonus: faster = more points
                time_bonus = max(0, 3000 - self.level_timer)
                self.player.score += 1000 + time_bonus
                self.audio.play_sfx("clear")
                self.particles.add_text(ix, iy - 30, f"+{1000 + time_bonus}", (255, 255, 0))
                self.particles.emit_level_clear_celebration(ix, iy)
                self.screen_flash_timer = 15
                self.screen_flash_color = (255, 255, 200)
                # Calculate and save star rating
                time_sec = self.level_timer // 60
                stars = 3 if time_sec < 60 else 2 if time_sec < 120 else 1
                key = (self.current_world, self.current_level)
                self.star_ratings[key] = max(self.star_ratings.get(key, 0), stars)

    def _check_block_collisions(self):
        if self.player.vel_y >= 0:
            return
        for tile in self.level.tiles:
            if not tile.active:
                continue
            if tile.tile_type not in ("question", "brick"):
                continue

            head_rect = pygame.Rect(
                self.player.rect.x + 4,
                self.player.rect.top - 2,
                self.player.rect.width - 8,
                4,
            )
            if head_rect.colliderect(tile.rect):
                if tile.tile_type == "question" and not tile.hit:
                    tile.hit = True
                    tile.bump_timer = 8  # Bump animation
                    # Block "?" stays solid but becomes empty (like Mario)
                    if tile.content == "coin":
                        self.player.add_coins()
                        self.audio.play_sfx("coin")
                        self.particles.emit_coin_collect(tile.rect.centerx, tile.rect.top - 10)
                        self.particles.add_text(tile.rect.centerx, tile.rect.top - 20, "+1", (255, 215, 0))
                elif tile.tile_type == "brick" and not tile.hit:
                    # Bricks always break when hit from below
                    tile.active = False
                    tile.solid = False
                    self.player.score += 50
                    self.audio.play_sfx("brick_break")
                    self.particles.emit_brick_break(tile.rect.centerx, tile.rect.centery)
                    # Kill enemies standing on top of the brick
                    brick_top = pygame.Rect(tile.rect.x - 2, tile.rect.y - 30, tile.rect.width + 4, 28)
                    for enemy in self.level.enemies:
                        if enemy.alive and not enemy.squished and brick_top.colliderect(enemy.rect):
                            enemy.hit_by_projectile(3)
                            self.player.score += 100
                            self.particles.emit_enemy_death(enemy.rect.centerx, enemy.rect.centery, enemy.color)
                            self.particles.add_text(enemy.rect.centerx, enemy.rect.top - 10, "+100", (255, 255, 100))
                self.player.vel_y = 0

    def _check_projectile_collisions(self):
        for proj in self.player.projectiles[:]:
            for enemy in self.level.enemies:
                if not enemy.alive or enemy.squished:
                    continue
                if proj.rect.colliderect(enemy.rect):
                    was_alive = enemy.alive
                    enemy.hit_by_projectile(proj.damage)
                    combo = self.player.add_combo()
                    bonus = 150 * combo
                    self.player.score += bonus
                    self.dda.record_kill()
                    self.particles.add_text(enemy.rect.centerx, enemy.rect.top - 10,
                                            f"+{bonus}", (255, 200, 50))
                    # Boss killed: big celebration
                    if not enemy.alive and enemy.enemy_type == "boss":
                        self.screen_flash_timer = 20
                        self.screen_flash_color = (255, 255, 200)
                        self.slowmo_timer = 45
                        self.camera.shake(12, 30)
                        self.player.score += 5000
                        self.particles.emit_star_collect(enemy.rect.centerx, enemy.rect.centery)
                        self.particles.add_text(enemy.rect.centerx, enemy.rect.top - 30,
                                                "BOSS VAINCU! +5000", (255, 100, 50))
                    elif not enemy.alive:
                        self.particles.emit_enemy_death(enemy.rect.centerx, enemy.rect.centery, enemy.color)
                    if proj in self.player.projectiles:
                        self.player.projectiles.remove(proj)
                    break

            # Fireball bounces on ground
            if proj.ptype == "fireball" and proj.has_gravity:
                for tile in self.level.get_solid_tiles():
                    if proj.rect.colliderect(tile.rect) and proj.vel_y > 0:
                        proj.rect.bottom = tile.rect.top
                        proj.bounce()
                        break

    def _check_enemy_projectiles(self):
        """Check if enemy projectiles hit the player."""
        if self.player.is_dead or self.player.iframes > 0:
            return
        for enemy in self.level.enemies:
            if not enemy.alive:
                continue
            for proj in enemy.projectiles[:]:
                if not proj.alive:
                    continue
                if proj.rect.colliderect(self.player.rect):
                    if self.player.invincible_timer > 0:
                        proj.alive = False
                    else:
                        if self.player.take_damage(proj.damage):
                            self.dda.record_damage()
                            self.audio.play_sfx("hurt")
                        proj.alive = False

    def draw(self, surface):
        if self.state == STATE_MENU:
            if self.level_select_mode:
                self.ui.draw_level_select(surface, self.unlocked, self.star_ratings)
            else:
                self.ui.draw_menu(surface, has_save=load_game() is not None)
        elif self.state in (STATE_PLAYING, STATE_PAUSED, STATE_LEVEL_CLEAR):
            self._draw_game(surface)
            progress = self.player.rect.x / max(1, self.level.width) if self.level else 0
            show_ctrl = (self.current_world == 1 and self.current_level == 1)
            self.ui.draw_hud(surface, self.player, self.current_world, self.current_level, self.level_timer, progress, show_ctrl)
            # Combo display
            if self.player.combo_count > 1:
                self.ui.draw_combo(surface, self.player.combo_count, self.player.combo_timer, self.player.COMBO_WINDOW)
            # Dash cooldown indicator
            if self.player.dash_cooldown > 0:
                self.ui.draw_dash_cooldown(surface, self.player.dash_cooldown, self.player.DASH_COOLDOWN)
            if self.state == STATE_PAUSED:
                self.ui.draw_pause(surface)
            elif self.state == STATE_LEVEL_CLEAR:
                self.ui.draw_level_clear(surface, self.current_world, self.current_level,
                                         self.player.score, self.level_timer, self.player.coins)
        elif self.state == STATE_SHOP:
            self.ui.draw_shop(surface, self.shop_items, self.upgrades,
                            self.player.coins, self.shop_selection)
        elif self.state == STATE_GAME_OVER:
            self.ui.draw_game_over(surface, self.player)
        elif self.state == STATE_VICTORY:
            self.ui.draw_victory(surface, self.player)

        # Screen flash effect
        if hasattr(self, 'screen_flash_timer') and self.screen_flash_timer > 0:
            flash = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            alpha = int(180 * self.screen_flash_timer / 12)
            c = getattr(self, 'screen_flash_color', (255, 255, 255))
            flash.fill((*c, alpha))
            surface.blit(flash, (0, 0))

        # Level transition overlay
        if self.transition_phase and self.transition_alpha > 0:
            fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            fade.fill((0, 0, 0, min(255, self.transition_alpha)))
            surface.blit(fade, (0, 0))
            # Show world name during transition
            if self.transition_phase == "fade_out" and self.transition_alpha > 200 and self.transition_target:
                w, l = self.transition_target
                font = pygame.font.SysFont("Arial", 36, bold=True)
                world_name = WORLDS[w]["name"]
                txt = font.render(f"Monde {w}-{l}", True, WHITE)
                sub = pygame.font.SysFont("Arial", 22).render(world_name, True, (200, 200, 200))
                surface.blit(txt, (SCREEN_WIDTH // 2 - txt.get_width() // 2, SCREEN_HEIGHT // 2 - 30))
                surface.blit(sub, (SCREEN_WIDTH // 2 - sub.get_width() // 2, SCREEN_HEIGHT // 2 + 15))

    def _draw_game(self, surface):
        self.level.draw_bg(surface, self.camera.offset.x)
        self.level.draw(surface, self.camera)
        for enemy in self.level.enemies:
            enemy.draw(surface, self.camera)
        self.player.draw(surface, self.camera)
        self.particles.draw(surface, (self.camera.offset.x, self.camera.offset.y))
