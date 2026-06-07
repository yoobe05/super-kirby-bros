import pygame
import math
from settings import *
from src.physics import apply_gravity, check_tile_collision
from src.sprite_loader import get_kirby_sprites


class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 28, 28)
        self.vel_x = 0
        self.vel_y = 0
        self.facing = 1  # 1=right, -1=left
        self.on_ground = False
        self.is_running = False
        self.is_crouching = False

        # Jump / flight
        self.is_jumping = False
        self.jump_held = False
        self.flaps_remaining = MAX_FLAPS
        self.is_hovering = False

        # Coyote time: frames after leaving edge where jump is still allowed
        self.coyote_timer = 0
        self.COYOTE_FRAMES = 8
        # Jump buffer: press jump slightly before landing
        self.jump_buffer = 0
        self.JUMP_BUFFER_FRAMES = 8

        # Wall slide / wall jump
        self.on_wall = False
        self.wall_dir = 0  # -1=left wall, 1=right wall
        self.wall_slide_speed = 1.2
        self.wall_jump_cooldown = 0

        # Double jump
        self.has_double_jump = False
        self.double_jump_used = False

        # Dash
        self.is_dashing = False
        self.dash_timer = 0
        self.dash_cooldown = 0
        self.DASH_SPEED = 10.0
        self.DASH_DURATION = 8
        self.DASH_COOLDOWN = 30
        self.dash_trail = []  # list of (x, y, timer) for visual trail

        # Inhale
        self.is_inhaling = False
        self.inhale_timer = 0
        self.has_enemy = False
        self.inhale_startup = 0
        self.inhale_recovery = 0

        # Power
        self.current_power = POWER_NONE
        self.power_timer = 0

        # Combat
        self.health = KIRBY_HEALTH
        self.max_health = KIRBY_HEALTH
        self.max_flaps = MAX_FLAPS
        self.lives = 3
        self.iframes = 0
        self.knockback_timer = 0
        self.is_dead = False
        self.death_timer = 0

        # Invincibility star
        self.invincible_timer = 0

        # Score
        self.score = 0
        self.coins = 0

        # Combo system
        self.combo_count = 0
        self.combo_timer = 0
        self.COMBO_WINDOW = 120  # 2 seconds at 60fps

        # Speed multiplier (from shop upgrades)
        self.speed_mult = 1.0

        # Animation
        self.anim_state = "idle"
        self.anim_frame = 0
        self.anim_timer = 0

        # Projectiles
        self.projectiles = []

        # Water
        self.in_water = False

    def handle_event(self, event):
        """Handle single key press events for dash."""
        if self.is_dead or self.knockback_timer > 0:
            return
        if event.type == pygame.KEYDOWN:
            # Dash on A key
            if event.key == pygame.K_a and self.dash_cooldown <= 0 and not self.is_dashing:
                self.is_dashing = True
                self.dash_timer = self.DASH_DURATION
                self.dash_cooldown = self.DASH_COOLDOWN
                self.iframes = max(self.iframes, self.DASH_DURATION)  # invincible during dash

    def handle_input(self, keys):
        if self.is_dead or self.knockback_timer > 0:
            return

        # Dashing overrides normal movement
        if self.is_dashing:
            self.vel_x = self.DASH_SPEED * self.facing * self.speed_mult
            self.vel_y = 0
            return

        # Horizontal movement
        move_dir = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_q]:
            move_dir = -1
            self.facing = -1
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_dir = 1
            self.facing = 1

        self.is_running = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        max_speed = (RUN_SPEED if self.is_running else WALK_SPEED) * self.speed_mult

        if move_dir != 0:
            # Check skid (changing direction while moving)
            if (self.vel_x > 0 and move_dir < 0) or (self.vel_x < 0 and move_dir > 0):
                self.vel_x += move_dir * SKID_FRICTION
            else:
                self.vel_x += move_dir * ACCELERATION
            self.vel_x = max(-max_speed, min(self.vel_x, max_speed))
        else:
            # Apply friction
            if abs(self.vel_x) < FRICTION:
                self.vel_x = 0
            elif self.vel_x > 0:
                self.vel_x -= FRICTION
            else:
                self.vel_x += FRICTION

        # Crouch
        self.is_crouching = (keys[pygame.K_DOWN] or keys[pygame.K_s]) and self.on_ground

        # Wall slide (reduce fall speed when touching wall and pressing toward it)
        self.on_wall = False
        if not self.on_ground and self.wall_jump_cooldown <= 0:
            if move_dir != 0 and self.vel_y > 0:
                # Check wall contact (detected via collision in update)
                pass  # wall_dir set in update

        # Jump / Hover / Wall Jump
        if keys[pygame.K_SPACE]:
            if not self.jump_held:
                # Wall jump
                if self.on_wall and not self.on_ground and self.wall_jump_cooldown <= 0:
                    self.vel_y = JUMP_IMPULSE * 0.9
                    self.vel_x = -self.wall_dir * 4.0  # bounce away from wall
                    self.facing = -self.wall_dir
                    self.is_jumping = True
                    self.jump_held = True
                    self.on_wall = False
                    self.wall_jump_cooldown = 12
                    self.flaps_remaining = self.max_flaps
                    self.is_hovering = False
                # Normal jump (with coyote time support)
                elif self.on_ground or self.coyote_timer > 0:
                    self.vel_y = JUMP_IMPULSE
                    self.on_ground = False
                    self.coyote_timer = 0
                    self.is_jumping = True
                    self.jump_held = True
                    self.flaps_remaining = self.max_flaps
                    self.is_hovering = False
                    self.double_jump_used = False
                # Double jump (if upgraded)
                elif self.has_double_jump and not self.double_jump_used and not self.on_ground:
                    self.vel_y = JUMP_IMPULSE * 0.85
                    self.double_jump_used = True
                    self.is_jumping = True
                    self.jump_held = True
                elif self.flaps_remaining > 0 and not self.in_water:
                    self.vel_y = HOVER_IMPULSE
                    self.flaps_remaining -= 1
                    self.is_hovering = True
                    self.jump_held = True
                elif self.in_water:
                    self.vel_y = HOVER_IMPULSE
                    self.jump_held = True
                else:
                    # Jump buffer: remember the press for when we land
                    self.jump_buffer = self.JUMP_BUFFER_FRAMES
        else:
            self.jump_held = False
            if self.is_jumping and self.vel_y < 0:
                self.vel_y *= JUMP_CUT_MULTIPLIER
                self.is_jumping = False

        # Inhale / Attack — KEY E (was K)
        if keys[pygame.K_e]:
            if self.has_enemy:
                self._spit_star()
            elif self.current_power != POWER_NONE:
                self._use_power()
            else:
                self.is_inhaling = True
        else:
            self.is_inhaling = False

    def _spit_star(self):
        self.has_enemy = False
        proj = Projectile(
            self.rect.centerx,
            self.rect.centery,
            STAR_SPEED * self.facing,
            0,
            "star",
            damage=2,
        )
        self.projectiles.append(proj)

    def _use_power(self):
        if self.power_timer > 0:
            return
        if self.current_power == POWER_FIRE:
            proj = Projectile(
                self.rect.centerx + 10 * self.facing,
                self.rect.centery,
                FIREBALL_SPEED * self.facing,
                0,
                "fireball",
                damage=1,
                has_gravity=True,
            )
            self.projectiles.append(proj)
            self.power_timer = 15
        elif self.current_power == POWER_SHELL:
            if self.is_crouching:
                self.vel_x = 5.0 * self.facing
                self.iframes = 30
                self.power_timer = 30
        elif self.current_power == POWER_SPIKE:
            self.power_timer = 10

    def update(self, tiles, in_water=False):
        self.in_water = in_water

        if self.is_dead:
            self.death_timer += 1
            self.vel_y = min(self.vel_y + GRAVITY, TERMINAL_VELOCITY)
            self.rect.y += self.vel_y
            return

        # Knockback
        if self.knockback_timer > 0:
            self.knockback_timer -= 1
            self.vel_y += GRAVITY
            collisions = check_tile_collision(self, tiles, self.vel_x, self.vel_y)
            if "bottom" in collisions:
                self.on_ground = True
            return

        # Timers
        if self.iframes > 0:
            self.iframes -= 1
        if self.power_timer > 0:
            self.power_timer -= 1
        if self.invincible_timer > 0:
            self.invincible_timer -= 1
        if self.wall_jump_cooldown > 0:
            self.wall_jump_cooldown -= 1
        if self.dash_cooldown > 0:
            self.dash_cooldown -= 1

        # Combo timer
        if self.combo_timer > 0:
            self.combo_timer -= 1
            if self.combo_timer <= 0:
                self.combo_count = 0

        # Dash update
        if self.is_dashing:
            self.dash_timer -= 1
            # Add trail position
            self.dash_trail.append((self.rect.centerx, self.rect.centery, 8))
            if self.dash_timer <= 0:
                self.is_dashing = False

        # Update dash trail
        self.dash_trail = [(x, y, t - 1) for x, y, t in self.dash_trail if t > 0]

        was_on_ground = self.on_ground

        # Gravity (skip during dash)
        if not self.is_dashing:
            apply_gravity(self, in_water)
            if self.is_hovering and self.vel_y > HOVER_FALL_SPEED:
                self.vel_y = HOVER_FALL_SPEED

        # Collisions
        collisions = check_tile_collision(self, tiles, self.vel_x, self.vel_y)
        if "bottom" in collisions:
            self.on_ground = True
            self.is_jumping = False
            self.is_hovering = False
            self.flaps_remaining = self.max_flaps
            self.double_jump_used = False
            # Jump buffer: if player pressed jump recently, auto-jump
            if self.jump_buffer > 0:
                self.vel_y = JUMP_IMPULSE
                self.on_ground = False
                self.is_jumping = True
                self.jump_buffer = 0
                self.flaps_remaining = self.max_flaps
        else:
            # Ground proximity check: if we're within 2px of a solid tile below, snap
            foot_check = pygame.Rect(self.rect.x + 2, self.rect.bottom, self.rect.width - 4, 3)
            on_solid = any(foot_check.colliderect(t.rect) for t in tiles if t.solid)
            if on_solid and self.vel_y >= 0:
                self.on_ground = True
                self.is_jumping = False
                self.is_hovering = False
                self.flaps_remaining = self.max_flaps
                self.vel_y = 0
            else:
                self.on_ground = False

        # Coyote time: if we just left the ground (not from jumping), start timer
        if was_on_ground and not self.on_ground and not self.is_jumping:
            self.coyote_timer = self.COYOTE_FRAMES
        elif self.on_ground:
            self.coyote_timer = 0
        elif self.coyote_timer > 0:
            self.coyote_timer -= 1

        # Jump buffer countdown
        if self.jump_buffer > 0:
            self.jump_buffer -= 1

        # Wall slide detection
        if ("left" in collisions or "right" in collisions) and not self.on_ground and self.vel_y > 0:
            self.on_wall = True
            self.wall_dir = -1 if "left" in collisions else 1
            # Slow down fall while wall sliding
            keys = pygame.key.get_pressed()
            pressing_toward = (self.wall_dir == -1 and (keys[pygame.K_LEFT] or keys[pygame.K_q])) or \
                              (self.wall_dir == 1 and (keys[pygame.K_RIGHT] or keys[pygame.K_d]))
            if pressing_toward:
                self.vel_y = min(self.vel_y, self.wall_slide_speed)
        else:
            if "left" not in collisions and "right" not in collisions:
                self.on_wall = False

        if "left" in collisions or "right" in collisions:
            if not self.is_dashing:
                self.vel_x = 0

        # Projectiles
        for proj in self.projectiles[:]:
            proj.update()
            if proj.is_offscreen():
                self.projectiles.remove(proj)

        # Running trail effect
        if self.is_running and self.on_ground and abs(self.vel_x) > WALK_SPEED:
            if self.anim_timer % 4 == 0:
                self.dash_trail.append((self.rect.centerx, self.rect.bottom - 4, 6))

        # Animation state
        self._update_animation()

    def add_combo(self):
        """Called when player kills/stomps an enemy. Returns combo multiplier."""
        self.combo_count += 1
        self.combo_timer = self.COMBO_WINDOW
        return self.combo_count

    def _update_animation(self):
        if self.is_dead:
            self.anim_state = "dead"
        elif self.knockback_timer > 0:
            self.anim_state = "hurt"
        elif self.is_dashing:
            self.anim_state = "run"
        elif self.is_inhaling:
            self.anim_state = "inhale"
        elif self.on_wall and not self.on_ground:
            self.anim_state = "jump"  # uses jump frame for wall slide
        elif self.is_hovering:
            self.anim_state = "hover"
        elif not self.on_ground:
            self.anim_state = "jump"
        elif self.is_crouching:
            self.anim_state = "crouch"
        elif abs(self.vel_x) > 0.1:
            self.anim_state = "walk" if not self.is_running else "run"
        else:
            self.anim_state = "idle"

        self.anim_timer += 1
        if self.anim_timer >= 8:
            self.anim_timer = 0
            self.anim_frame += 1

    def take_damage(self, amount=1):
        if self.iframes > 0 or self.invincible_timer > 0 or self.is_dead:
            return False
        self.health -= amount
        self.iframes = KIRBY_IFRAMES
        self.knockback_timer = KIRBY_KNOCKBACK_DURATION
        self.vel_x = KIRBY_KNOCKBACK_X * (-self.facing)
        self.vel_y = KIRBY_KNOCKBACK_Y
        if self.health <= 0:
            self.die()
        return True

    def die(self):
        self.is_dead = True
        self.death_timer = 0
        self.vel_y = JUMP_IMPULSE
        self.vel_x = 0
        self.lives -= 1

    def heal(self, amount):
        self.health = min(self.max_health, self.health + amount)

    def add_coins(self, amount=1):
        self.coins += amount
        self.score += 100
        if self.coins >= COINS_FOR_LIFE:
            self.coins -= COINS_FOR_LIFE
            self.lives += 1

    def set_power(self, power):
        self.current_power = power
        self.iframes = KIRBY_TRANSFORM_IFRAMES

    def get_inhale_rect(self):
        if not self.is_inhaling:
            return None
        x = self.rect.right if self.facing > 0 else self.rect.left - INHALE_RANGE
        return pygame.Rect(x, self.rect.y - 4, INHALE_RANGE, self.rect.height + 8)

    def draw(self, surface, camera):
        draw_rect = camera.apply(self.rect)
        t = pygame.time.get_ticks()

        # Draw dash/run trail first (behind character)
        for tx, ty, tt in self.dash_trail:
            sx = int(tx - camera.offset.x - camera.shake_offset.x)
            sy = int(ty - camera.offset.y - camera.shake_offset.y)
            alpha = int(150 * tt / 8)
            size = max(2, int(6 * tt / 8))
            trail_s = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            if self.is_dashing:
                trail_color = (255, 255, 100, alpha)
            elif self.invincible_timer > 0:
                colors = [(255, 100, 100), (100, 255, 100), (100, 100, 255)]
                c = colors[(t // 40 + tt) % 3]
                trail_color = (*c, alpha)
            else:
                trail_color = (255, 192, 203, alpha)
            pygame.draw.circle(trail_s, trail_color, (size, size), size)
            surface.blit(trail_s, (sx - size, sy - size))

        # Wall slide visual: dust particles
        if self.on_wall and not self.on_ground and self.vel_y > 0:
            wall_x = draw_rect.left if self.wall_dir == -1 else draw_rect.right
            for i in range(2):
                dy = draw_rect.top + (t // 30 + i * 12) % draw_rect.height
                dust_s = pygame.Surface((4, 4), pygame.SRCALPHA)
                pygame.draw.circle(dust_s, (255, 255, 255, 100), (2, 2), 2)
                surface.blit(dust_s, (wall_x - 2, dy))

        # Blink during iframes
        if self.iframes > 0 and (self.iframes // 4) % 2 == 0:
            return

        # Try sprite-based rendering first
        sprites = get_kirby_sprites()
        sprite_frame = sprites.get_frame(self.anim_state, self.facing, self.anim_frame)
        if sprite_frame is not None:
            # Tint sprite based on power
            frame = sprite_frame.copy()
            if self.current_power != POWER_NONE or self.invincible_timer > 0:
                tint = pygame.Surface(frame.get_size(), pygame.SRCALPHA)
                if self.invincible_timer > 0:
                    phase = t // 40
                    colors = [(255, 100, 100, 80), (100, 255, 100, 80), (100, 100, 255, 80)]
                    tint.fill(colors[phase % 3])
                elif self.current_power == POWER_FIRE:
                    tint.fill((255, 80, 0, 50))
                elif self.current_power == POWER_SHELL:
                    tint.fill((0, 180, 0, 50))
                elif self.current_power == POWER_SPIKE:
                    tint.fill((200, 200, 0, 50))
                frame.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

            # Center sprite on hitbox — feet aligned to bottom
            fw, fh = frame.get_size()
            sx = draw_rect.centerx - fw // 2
            sy = draw_rect.bottom - fh
            surface.blit(frame, (sx, sy))

            # Inhale effect
            if self.is_inhaling:
                inhale_rect = self.get_inhale_rect()
                if inhale_rect:
                    ir = camera.apply(inhale_rect)
                    for i in range(5):
                        progress = ((t // 30 + i * 20) % 100) / 100
                        lx = ir.right - progress * ir.width if self.facing > 0 else ir.left + progress * ir.width
                        ly = ir.centery + int(10 * math.sin(i * 1.5))
                        alpha = int(150 * (1 - progress))
                        line_s = pygame.Surface((4, 2), pygame.SRCALPHA)
                        line_s.fill((255, 255, 255, alpha))
                        surface.blit(line_s, (lx, ly))

            # Projectiles
            for proj in self.projectiles:
                proj.draw(surface, camera)
            return

        # Fallback: procedural rendering
        # Kirby colors based on power
        body_color = (255, 182, 193)       # light pink
        body_dark = (240, 140, 160)        # shadow pink
        body_highlight = (255, 220, 230)   # highlight
        if self.current_power == POWER_FIRE:
            body_color = (255, 130, 60)
            body_dark = (220, 90, 30)
            body_highlight = (255, 180, 120)
        elif self.current_power == POWER_SHELL:
            body_color = (80, 210, 80)
            body_dark = (40, 160, 40)
            body_highlight = (140, 240, 140)
        elif self.current_power == POWER_SPIKE:
            body_color = (230, 210, 60)
            body_dark = (190, 170, 30)
            body_highlight = (255, 240, 130)
        if self.invincible_timer > 0:
            phase = t // 40
            body_color = [(255, 100, 100), (100, 255, 100), (100, 100, 255),
                          (255, 255, 100), (255, 100, 255)][phase % 5]
            body_dark = tuple(max(0, c - 60) for c in body_color)
            body_highlight = tuple(min(255, c + 60) for c in body_color)

        cx, cy = draw_rect.centerx, draw_rect.centery
        w, h = draw_rect.width, draw_rect.height

        # Animation offsets
        bob = 0
        squish_x, squish_y = 0, 0
        if self.anim_state == "idle":
            bob = int(1.5 * math.sin(t / 400))
            # Eye blink every 3 seconds
            blink = (t % 3000) < 100
        elif self.anim_state in ("walk", "run"):
            bob = int(2 * abs(math.sin(t / 120)))
            blink = False
        elif self.anim_state == "jump":
            squish_x = -2
            squish_y = 2
            blink = False
        elif self.anim_state == "hover":
            bob = int(3 * math.sin(t / 100))
            squish_x = 2
            squish_y = -2
            blink = False
        elif self.anim_state == "crouch":
            squish_x = 3
            squish_y = -4
            blink = False
        elif self.anim_state == "inhale":
            squish_x = 3 + int(2 * math.sin(t / 60))
            blink = False
        elif self.anim_state == "hurt":
            bob = int(3 * math.sin(t / 50))
            blink = False
        elif self.anim_state == "dead":
            blink = False
        else:
            blink = False

        body_rect = pygame.Rect(
            cx - w // 2 - squish_x,
            cy - h // 2 + bob - squish_y,
            w + squish_x * 2,
            h + squish_y * 2,
        )

        # Shadow on ground
        if self.on_ground:
            shadow_surf = pygame.Surface((w + 4, 6), pygame.SRCALPHA)
            pygame.draw.ellipse(shadow_surf, (0, 0, 0, 50), (0, 0, w + 4, 6))
            surface.blit(shadow_surf, (body_rect.centerx - w // 2 - 2, body_rect.bottom - 1))

        # Body (main ellipse)
        pygame.draw.ellipse(surface, body_color, body_rect)
        # Body shadow (bottom)
        shadow_rect = pygame.Rect(body_rect.left + 3, body_rect.centery, body_rect.width - 6, body_rect.height // 2)
        shadow_s = pygame.Surface((shadow_rect.width, shadow_rect.height), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_s, (*body_dark, 80), (0, 0, shadow_rect.width, shadow_rect.height))
        surface.blit(shadow_s, shadow_rect)
        # Body highlight (top-left)
        hl_rect = pygame.Rect(body_rect.left + 5, body_rect.top + 3, body_rect.width // 3, body_rect.height // 3)
        hl_s = pygame.Surface((hl_rect.width, hl_rect.height), pygame.SRCALPHA)
        pygame.draw.ellipse(hl_s, (*body_highlight, 120), (0, 0, hl_rect.width, hl_rect.height))
        surface.blit(hl_s, hl_rect)
        # Body outline
        pygame.draw.ellipse(surface, body_dark, body_rect, 2)

        # Arms (small stubs on sides during walk/run)
        if self.anim_state in ("walk", "run"):
            arm_phase = int(4 * math.sin(t / 100))
            arm_y = body_rect.centery + arm_phase
            # Back arm
            pygame.draw.ellipse(surface, body_color,
                (body_rect.left - 3 if self.facing > 0 else body_rect.right - 5, arm_y, 8, 6))
            # Front arm
            pygame.draw.ellipse(surface, body_color,
                (body_rect.right - 5 if self.facing > 0 else body_rect.left - 3, arm_y - arm_phase, 8, 6))

        # Hover wings
        if self.anim_state == "hover":
            wing_phase = int(4 * math.sin(t / 50))
            for side in [-1, 1]:
                wx = body_rect.centerx + side * (w // 2 + 2)
                wy = body_rect.top + 6 + wing_phase * side
                pts = [(wx, wy), (wx + side * 10, wy - 6), (wx + side * 8, wy + 4)]
                pygame.draw.polygon(surface, body_highlight, pts)
                pygame.draw.polygon(surface, body_dark, pts, 1)

        # Eyes
        eye_spread = 5
        eye_base_x = body_rect.centerx + 3 * self.facing
        eye_y = body_rect.top + body_rect.height // 3 + bob

        for side in [-1, 1]:
            ex = eye_base_x + side * eye_spread
            # White
            ew, eh = 9, 11
            if blink:
                eh = 2
            pygame.draw.ellipse(surface, WHITE, (ex - ew // 2, eye_y - eh // 2, ew, eh))
            pygame.draw.ellipse(surface, (200, 200, 210), (ex - ew // 2, eye_y - eh // 2, ew, eh), 1)
            if not blink:
                # Iris (blue)
                ix = ex + self.facing * 1
                iy = eye_y + 1
                pygame.draw.ellipse(surface, (30, 50, 180), (ix - 3, iy - 3, 6, 7))
                # Pupil
                pygame.draw.ellipse(surface, BLACK, (ix - 2, iy - 2, 4, 5))
                # Shine
                pygame.draw.circle(surface, WHITE, (ix + 1, iy - 2), 1)

        # Mouth
        mouth_y = body_rect.centery + 4 + bob
        mouth_x = body_rect.centerx + 2 * self.facing
        if self.anim_state == "inhale":
            # Open mouth (big circle)
            mouth_ox = body_rect.centerx + self.facing * (w // 2 - 4)
            pygame.draw.ellipse(surface, (80, 0, 0), (mouth_ox - 6, mouth_y - 5, 12, 10))
            pygame.draw.ellipse(surface, (40, 0, 0), (mouth_ox - 4, mouth_y - 3, 8, 6))
        elif self.has_enemy:
            # Puffed cheeks
            pygame.draw.ellipse(surface, body_color,
                (body_rect.left - 2, body_rect.centery - 2, body_rect.width + 4, body_rect.height // 2 + 4))
        elif self.anim_state == "dead":
            # X eyes drawn above, sad mouth
            pygame.draw.arc(surface, (100, 0, 0), (mouth_x - 4, mouth_y, 8, 6), 0, 3.14, 2)
        else:
            # Small happy mouth
            pygame.draw.arc(surface, (180, 50, 80), (mouth_x - 3, mouth_y - 2, 6, 5), 3.14, 6.28, 1)

        # Cheek blush
        cheek_y = body_rect.centery + 3 + bob
        blush_alpha = 100 + int(30 * math.sin(t / 500))
        for side in [-1, 1]:
            bx = body_rect.centerx + side * (w // 2 - 6)
            blush_s = pygame.Surface((8, 5), pygame.SRCALPHA)
            pygame.draw.ellipse(blush_s, (255, 100, 130, blush_alpha), (0, 0, 8, 5))
            surface.blit(blush_s, (bx - 4, cheek_y))

        # Feet
        foot_y = body_rect.bottom - 4
        foot_spread = 5
        if self.anim_state in ("walk", "run"):
            walk_phase = int(3 * math.sin(t / 100))
            foot_offsets = [walk_phase, -walk_phase]
        else:
            foot_offsets = [0, 0]

        for i, side in enumerate([-1, 1]):
            fx = body_rect.centerx + side * foot_spread - 5
            fy = foot_y + foot_offsets[i]
            pygame.draw.ellipse(surface, (200, 30, 30), (fx, fy, 11, 7))
            pygame.draw.ellipse(surface, (150, 10, 10), (fx, fy, 11, 7), 1)
            # Shoe highlight
            pygame.draw.ellipse(surface, (240, 80, 80), (fx + 2, fy + 1, 5, 3))

        # Power hat/accessory
        if self.current_power == POWER_FIRE:
            # Fire crown
            crown_y = body_rect.top - 2 + bob
            for i in range(3):
                px = body_rect.centerx - 8 + i * 8
                flame_h = 6 + int(3 * math.sin(t / 80 + i))
                pygame.draw.polygon(surface, (255, 200, 0),
                    [(px, crown_y), (px + 4, crown_y - flame_h), (px + 8, crown_y)])
                pygame.draw.polygon(surface, (255, 100, 0),
                    [(px + 2, crown_y), (px + 4, crown_y - flame_h + 2), (px + 6, crown_y)])
        elif self.current_power == POWER_SHELL:
            # Shell on back
            sx = body_rect.left - 2 if self.facing > 0 else body_rect.right - 10
            sy = body_rect.centery - 4 + bob
            pygame.draw.ellipse(surface, (0, 150, 0), (sx, sy, 12, 14))
            pygame.draw.ellipse(surface, (0, 100, 0), (sx + 2, sy + 2, 8, 10))
            pygame.draw.line(surface, (0, 180, 0), (sx + 6, sy + 2), (sx + 6, sy + 12), 1)
        elif self.current_power == POWER_SPIKE:
            # Spike helmet
            helmet_y = body_rect.top + 2 + bob
            pygame.draw.arc(surface, (180, 180, 180),
                (body_rect.centerx - 10, helmet_y - 6, 20, 14), 0, 3.14, 2)
            pygame.draw.polygon(surface, (200, 200, 50),
                [(body_rect.centerx, helmet_y - 10),
                 (body_rect.centerx - 4, helmet_y - 2),
                 (body_rect.centerx + 4, helmet_y - 2)])

        # Inhale visual effect
        if self.is_inhaling:
            inhale_rect = self.get_inhale_rect()
            if inhale_rect:
                ir = camera.apply(inhale_rect)
                # Animated suction lines
                for i in range(5):
                    progress = ((t // 30 + i * 20) % 100) / 100
                    lx = ir.right - progress * ir.width if self.facing > 0 else ir.left + progress * ir.width
                    ly = ir.centery + int(10 * math.sin(i * 1.5))
                    alpha = int(150 * (1 - progress))
                    line_s = pygame.Surface((4, 2), pygame.SRCALPHA)
                    line_s.fill((255, 255, 255, alpha))
                    surface.blit(line_s, (lx, ly))

        # Projectiles
        for proj in self.projectiles:
            proj.draw(surface, camera)


class Projectile:
    def __init__(self, x, y, vx, vy, ptype="star", damage=1, has_gravity=False):
        self.rect = pygame.Rect(x, y, 12, 12)
        self.vel_x = vx
        self.vel_y = vy
        self.ptype = ptype
        self.damage = damage
        self.has_gravity = has_gravity
        self.lifetime = 300
        self.alive = True

    def update(self):
        if self.has_gravity:
            self.vel_y += FIREBALL_GRAVITY
        self.rect.x += self.vel_x
        self.rect.y += self.vel_y
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.alive = False

    def is_offscreen(self):
        return not self.alive or self.rect.x < -50 or self.rect.x > 5000 or self.rect.y > 2000

    def draw(self, surface, camera):
        dr = camera.apply(self.rect)
        t = pygame.time.get_ticks()
        if self.ptype == "star":
            # Rotating star with glow
            angle = t / 80
            cx, cy = dr.centerx, dr.centery
            r = 7
            r_inner = 3
            points = []
            for i in range(8):
                a = angle + i * math.pi / 4
                radius = r if i % 2 == 0 else r_inner
                points.append((cx + radius * math.cos(a), cy + radius * math.sin(a)))
            # Glow
            glow_s = pygame.Surface((20, 20), pygame.SRCALPHA)
            pygame.draw.circle(glow_s, (255, 255, 100, 60), (10, 10), 10)
            surface.blit(glow_s, (cx - 10, cy - 10))
            # Star
            pygame.draw.polygon(surface, (255, 255, 0), points)
            pygame.draw.polygon(surface, (255, 200, 0), points, 1)
            # Center shine
            pygame.draw.circle(surface, WHITE, (cx, cy), 2)
        elif self.ptype == "fireball":
            cx, cy = dr.centerx, dr.centery
            # Outer glow
            glow_s = pygame.Surface((18, 18), pygame.SRCALPHA)
            pygame.draw.circle(glow_s, (255, 100, 0, 80), (9, 9), 9)
            surface.blit(glow_s, (cx - 9, cy - 9))
            # Core
            pygame.draw.circle(surface, (255, 140, 20), (cx, cy), 6)
            pygame.draw.circle(surface, (255, 220, 80), (cx, cy), 3)
            pygame.draw.circle(surface, (255, 255, 200), (cx - 1, cy - 1), 1)
            # Trailing sparks
            for i in range(3):
                sx = cx - self.vel_x * (i + 1) * 0.4
                sy = cy + int(2 * math.sin(t / 40 + i))
                alpha = 120 - i * 40
                spark_s = pygame.Surface((4, 4), pygame.SRCALPHA)
                pygame.draw.circle(spark_s, (255, 180, 50, alpha), (2, 2), 2)
                surface.blit(spark_s, (sx - 2, sy - 2))

    def bounce(self):
        self.vel_y = FIREBALL_BOUNCE
