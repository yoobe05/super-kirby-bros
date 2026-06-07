import pygame
import math
from settings import *
from src.physics import apply_gravity, check_tile_collision
from src.sprite_loader import get_enemy_sprites


class EnemyProjectile:
    def __init__(self, x, y, vx, vy, ptype="fireball", damage=1):
        self.rect = pygame.Rect(x, y, 10, 10)
        self.vel_x = vx
        self.vel_y = vy
        self.ptype = ptype
        self.damage = damage
        self.lifetime = 240
        self.alive = True

    def update(self):
        self.rect.x += self.vel_x
        self.rect.y += self.vel_y
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.alive = False

    def draw(self, surface, camera):
        if not self.alive:
            return
        dr = camera.apply(self.rect)
        if self.ptype == "fireball":
            pygame.draw.circle(surface, (255, 80, 0), dr.center, 5)
            pygame.draw.circle(surface, (255, 200, 0), dr.center, 3)
        elif self.ptype == "bone":
            pygame.draw.rect(surface, WHITE, (dr.x, dr.y, 10, 4))
            pygame.draw.rect(surface, WHITE, (dr.x + 2, dr.y - 2, 2, 8))
            pygame.draw.rect(surface, WHITE, (dr.x + 6, dr.y - 2, 2, 8))
        elif self.ptype == "ink":
            pygame.draw.circle(surface, (30, 30, 60), dr.center, 6)
        elif self.ptype == "spike":
            pygame.draw.polygon(surface, (150, 150, 150), [
                (dr.centerx, dr.top), (dr.right, dr.bottom), (dr.left, dr.bottom)
            ])
        elif self.ptype == "hammer":
            pygame.draw.rect(surface, (139, 90, 43), (dr.x, dr.y, 8, 10))
            pygame.draw.rect(surface, (100, 100, 100), (dr.x + 1, dr.y, 6, 5))


class Enemy:
    def __init__(self, x, y, enemy_type="goomba"):
        self.enemy_type = enemy_type
        self.rect = pygame.Rect(x, y, 28, 28)
        self.vel_x = 0
        self.vel_y = 0
        self.facing = -1
        self.alive = True
        self.squished = False
        self.squish_timer = 0
        self.on_ground = False
        self.can_be_inhaled = True
        self.projectiles = []
        self.attack_cooldown = 0
        self.shielded = False
        self.charge_timer = 0
        self.is_charging = False

        # DDA
        self.base_speed = 1.0
        self.speed_mult = 1.0

        # Skill adaptation
        self.player_has_fire = False
        self.player_has_shell = False
        self.player_has_spike = False

        # Hit flash
        self.hit_flash_timer = 0

        # Death animation
        self.death_anim = False
        self.death_timer = 0
        self.death_vel_y = 0
        self.death_spin = 0

        self._setup(enemy_type)

    def _setup(self, t):
        x, y = self.rect.x, self.rect.y
        if t == "goomba":
            self.base_speed = 1.2
            self.vel_x = -self.base_speed
            self.health = 1
            self.color = (165, 42, 42)
        elif t == "koopa":
            self.base_speed = 1.5
            self.vel_x = -self.base_speed
            self.health = 1
            self.color = (0, 180, 0)
            self.shell_mode = False
            self.shell_timer = 0
        elif t == "piranha":
            self.base_speed = 0
            self.vel_x = 0
            self.health = 1
            self.color = (200, 0, 50)
            self.hide_y = self.rect.y
            self.show_y = self.rect.y - 32
            self.piranha_timer = 0
            self.piranha_state = "hidden"
            self.can_be_inhaled = False
        elif t == "pokey":
            self.base_speed = 0.8
            self.vel_x = -self.base_speed
            self.health = 3
            self.color = (200, 180, 50)
            self.rect.height = 64
        elif t == "dry_bones":
            self.base_speed = 1.2
            self.vel_x = -self.base_speed
            self.health = 1
            self.color = (200, 200, 200)
            self.revive_timer = 0
            self.collapsed = False
        elif t == "cheep_cheep":
            self.base_speed = 0
            self.vel_x = 0
            self.health = 1
            self.color = (255, 80, 80)
            self.jump_timer = 0
            self.start_y = self.rect.y
        elif t == "blooper":
            self.base_speed = 1.5
            self.vel_x = 0
            self.health = 1
            self.color = (220, 220, 255)
            self.swim_timer = 0
        elif t == "bullet_bill":
            self.base_speed = 3.5
            self.vel_x = -self.base_speed
            self.health = 1
            self.color = (50, 50, 50)
            self.can_be_inhaled = True
        elif t == "boss":
            self.base_speed = 1.8
            self.vel_x = -self.base_speed
            self.health = 10
            self.color = (100, 0, 0)
            self.rect = pygame.Rect(x, y, 48, 48)
            self.attack_timer = 0
            self.phase = 1

    def adapt_to_player(self, player_power):
        """Enemies adapt to player's purchased skills."""
        self.player_has_fire = player_power.get("fire_level", 0) > 0
        self.player_has_shell = player_power.get("shell_level", 0) > 0
        self.player_has_spike = player_power.get("spike_level", 0) > 0

        # If player has fire, enemies become more evasive
        if self.player_has_fire:
            self.base_speed *= 1.2
        # If player has shell, enemies jump more to avoid ground charges
        if self.player_has_shell and self.enemy_type in ("goomba", "koopa"):
            self.base_speed *= 1.1
        # If player has spike, brick-hiding enemies come out more aggressively
        if self.player_has_spike and self.enemy_type == "dry_bones":
            self.base_speed *= 1.3

    def apply_dda(self, dda):
        self.speed_mult = dda.get_enemy_speed_mult()
        aggression = dda.get_enemy_aggression()
        if aggression == "high" and self.enemy_type == "goomba":
            self.base_speed = 1.8
        elif aggression == "low" and self.enemy_type == "goomba":
            self.base_speed = 0.9

    def update(self, tiles, player_rect=None):
        if not self.alive:
            # Continue death animation
            if self.death_anim:
                self.death_timer += 1
                self.death_vel_y += 0.3
                self.rect.y += self.death_vel_y
                self.death_spin += 12
                if self.death_timer > 60 or self.rect.y > 1000:
                    self.death_anim = False
            return

        # Kill enemies that fall off map
        if self.rect.y > 800:
            self.alive = False
            return

        if self.squished:
            self.squish_timer += 1
            if self.squish_timer > 30:
                self.alive = False
            return

        # Update cooldowns
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= 1

        # Update projectiles
        for proj in self.projectiles[:]:
            proj.update()
            if not proj.alive or proj.rect.x < -100 or proj.rect.x > 10000:
                self.projectiles.remove(proj)

        # Face player if nearby
        if player_rect and abs(player_rect.centerx - self.rect.centerx) < 300:
            self.facing = 1 if player_rect.centerx > self.rect.centerx else -1

        if self.enemy_type == "piranha":
            self._update_piranha(player_rect)
            return
        elif self.enemy_type == "cheep_cheep":
            self._update_cheep(player_rect)
            return
        elif self.enemy_type == "blooper":
            self._update_blooper(player_rect)
            return
        elif self.enemy_type == "dry_bones":
            self._update_dry_bones(tiles, player_rect)
            return
        elif self.enemy_type == "boss":
            self._update_boss(tiles, player_rect)
            return

        # Standard walking enemy
        effective_speed = self.base_speed * self.speed_mult
        self.vel_x = effective_speed * self.facing

        # Koopa: charge at player when close + jump over obstacles
        if self.enemy_type == "koopa" and player_rect:
            dist = abs(player_rect.centerx - self.rect.centerx)
            if dist < 150 and self.attack_cooldown <= 0:
                self.vel_x = effective_speed * self.facing * 2.5
                self.is_charging = True
                self.charge_timer += 1
                if self.charge_timer > 60:
                    self.is_charging = False
                    self.charge_timer = 0
                    self.attack_cooldown = 90
            else:
                self.is_charging = False
                self.charge_timer = 0
            # Jump when near player and on ground
            if dist < 120 and self.on_ground and self.attack_cooldown <= 0:
                if player_rect.centery < self.rect.centery - 20:
                    self.vel_y = -5.0
                    self.on_ground = False

        # Bullet Bill: slight homing toward player
        if self.enemy_type == "bullet_bill" and player_rect:
            dy = player_rect.centery - self.rect.centery
            if abs(dy) > 5:
                self.rect.y += 0.3 if dy > 0 else -0.3

        # Pokey: shoot spikes at player periodically
        if self.enemy_type == "pokey" and player_rect:
            if self.attack_cooldown <= 0 and abs(player_rect.centerx - self.rect.centerx) < 200:
                dx = 1 if player_rect.centerx > self.rect.centerx else -1
                self.projectiles.append(EnemyProjectile(
                    self.rect.centerx, self.rect.top + 8,
                    3.0 * dx, -1.0, "spike", 1
                ))
                self.attack_cooldown = 120

        apply_gravity(self)
        collisions = check_tile_collision(self, tiles, self.vel_x, self.vel_y)

        if "left" in collisions or "right" in collisions:
            self.facing *= -1
        if "bottom" in collisions:
            self.on_ground = True
        else:
            self.on_ground = False

        # Edge detection for walking enemies
        if self.on_ground and self.enemy_type in ("goomba", "koopa", "pokey"):
            check_x = self.rect.right + 2 if self.facing > 0 else self.rect.left - 2
            edge_check = pygame.Rect(check_x, self.rect.bottom + 2, 4, 4)
            has_floor = any(edge_check.colliderect(t.rect) for t in tiles if t.solid)
            if not has_floor:
                self.facing *= -1

    def _update_piranha(self, player_rect=None):
        self.piranha_timer += 1
        if self.piranha_state == "hidden":
            self.rect.y = self.hide_y
            if self.piranha_timer > 90:
                self.piranha_state = "rising"
                self.piranha_timer = 0
        elif self.piranha_state == "rising":
            self.rect.y -= 1.5
            if self.rect.y <= self.show_y:
                self.piranha_state = "shown"
                self.piranha_timer = 0
        elif self.piranha_state == "shown":
            # Shoot fireballs at player
            if player_rect and self.piranha_timer == 20 and self.attack_cooldown <= 0:
                dx = player_rect.centerx - self.rect.centerx
                dy = player_rect.centery - self.rect.centery
                dist = max(1, (dx**2 + dy**2)**0.5)
                self.projectiles.append(EnemyProjectile(
                    self.rect.centerx, self.rect.top,
                    2.5 * dx / dist, 2.5 * dy / dist, "fireball", 1
                ))
                self.attack_cooldown = 60
            if self.piranha_timer > 70:
                self.piranha_state = "hiding"
                self.piranha_timer = 0
        elif self.piranha_state == "hiding":
            self.rect.y += 1.5
            if self.rect.y >= self.hide_y:
                self.piranha_state = "hidden"
                self.piranha_timer = 0

    def _update_cheep(self, player_rect):
        self.jump_timer += 1
        if self.jump_timer < 90:
            self.vel_y += 0.15
            self.rect.y += self.vel_y
        else:
            self.vel_y = -4.0
            self.rect.y += self.vel_y
            if self.rect.y <= self.start_y - 128:
                self.jump_timer = 0
                self.vel_y = 0
                self.rect.y = self.start_y

    def _update_blooper(self, player_rect):
        self.swim_timer += 1
        if player_rect:
            # Chase player
            spd = self.base_speed * self.speed_mult
            if self.swim_timer % 80 < 50:
                if player_rect.centerx < self.rect.centerx:
                    self.rect.x -= spd
                else:
                    self.rect.x += spd
                if player_rect.centery < self.rect.centery:
                    self.rect.y -= spd * 0.7
                else:
                    self.rect.y += spd * 0.7
            # Ink attack
            if self.attack_cooldown <= 0 and abs(player_rect.centerx - self.rect.centerx) < 180:
                dx = 1 if player_rect.centerx > self.rect.centerx else -1
                self.projectiles.append(EnemyProjectile(
                    self.rect.centerx, self.rect.bottom,
                    2.0 * dx, 1.5, "ink", 1
                ))
                self.attack_cooldown = 100

    def _update_dry_bones(self, tiles, player_rect=None):
        if self.collapsed:
            self.revive_timer += 1
            if self.revive_timer > 240:
                self.collapsed = False
                self.revive_timer = 0
                self.health = 1
            return
        effective_speed = self.base_speed * self.speed_mult
        self.vel_x = effective_speed * self.facing
        apply_gravity(self)
        collisions = check_tile_collision(self, tiles, self.vel_x, self.vel_y)
        if "left" in collisions or "right" in collisions:
            self.facing *= -1
        if "bottom" in collisions:
            self.on_ground = True
        # Throw bones at player
        if player_rect and self.attack_cooldown <= 0:
            dist = abs(player_rect.centerx - self.rect.centerx)
            if dist < 200:
                dx = 1 if player_rect.centerx > self.rect.centerx else -1
                self.projectiles.append(EnemyProjectile(
                    self.rect.centerx, self.rect.centery,
                    3.0 * dx, -2.0, "bone", 1
                ))
                self.attack_cooldown = 90

    def _update_boss(self, tiles, player_rect):
        self.attack_timer += 1
        effective_speed = self.base_speed * self.speed_mult

        # Phase based on health
        if self.health <= 3:
            self.phase = 3
            effective_speed *= 1.5
        elif self.health <= 6:
            self.phase = 2
            effective_speed *= 1.2

        # Walk toward player
        if player_rect:
            if player_rect.centerx < self.rect.centerx:
                self.facing = -1
            else:
                self.facing = 1
        self.vel_x = effective_speed * self.facing

        # Jump periodically (more in later phases)
        jump_interval = 90 if self.phase >= 2 else 120
        if self.attack_timer % jump_interval == 0 and self.on_ground:
            self.vel_y = -6.5 if self.phase >= 3 else -5.0

        # Attack patterns
        if player_rect and self.attack_cooldown <= 0:
            dist = abs(player_rect.centerx - self.rect.centerx)
            # Fireball barrage
            if self.attack_timer % 80 == 0:
                dx = 1 if self.facing > 0 else -1
                for i in range(self.phase):
                    self.projectiles.append(EnemyProjectile(
                        self.rect.centerx + dx * 20, self.rect.centery - 5 + i * 8,
                        3.5 * dx, -0.5 + i * 0.5, "fireball", 1
                    ))
                self.attack_cooldown = 40
            # Hammer throw (phase 2+)
            elif self.phase >= 2 and self.attack_timer % 100 == 50:
                dx = 1 if self.facing > 0 else -1
                self.projectiles.append(EnemyProjectile(
                    self.rect.centerx, self.rect.top,
                    2.5 * dx, -3.0, "hammer", 2
                ))
                self.attack_cooldown = 30
            # Charge attack (phase 3)
            if self.phase >= 3 and dist < 250 and self.attack_timer % 150 == 0:
                self.vel_x = effective_speed * self.facing * 4
                self.is_charging = True
                self.attack_cooldown = 60

        apply_gravity(self)
        collisions = check_tile_collision(self, tiles, self.vel_x, self.vel_y)
        if "bottom" in collisions:
            self.on_ground = True
        else:
            self.on_ground = False

    def stomp(self):
        if self.enemy_type == "goomba":
            self.squished = True
            self.rect.height = 8
            self.rect.y += 20
            return True
        elif self.enemy_type == "koopa":
            self.squished = True
            return True
        elif self.enemy_type == "dry_bones":
            self.collapsed = True
            self.revive_timer = 0
            return True
        elif self.enemy_type == "pokey":
            # Pokey loses a segment per stomp
            self.health -= 1
            self.hit_flash_timer = 8
            if self.health <= 0:
                self.alive = False
            else:
                self.rect.height -= 20
                self.rect.y += 20
            return True
        elif self.enemy_type == "boss":
            self.health -= 1
            self.hit_flash_timer = 12
            if self.health <= 0:
                self.alive = False
            return True
        elif self.enemy_type in ("cheep_cheep", "blooper", "bullet_bill"):
            self.alive = False
            return True
        return False

    def hit_by_projectile(self, damage=1):
        self.health -= damage
        self.hit_flash_timer = 8  # Flash white for 8 frames
        if self.health <= 0:
            if self.enemy_type == "dry_bones":
                self.collapsed = True
                self.revive_timer = 0
            elif self.enemy_type not in ("goomba",):
                # Start death animation: flip and fall off screen
                self._start_death_anim()
            else:
                self.alive = False
        return True

    def _start_death_anim(self):
        """Start a spinning death animation — enemy flips off screen."""
        self.death_anim = True
        self.death_timer = 0
        self.death_vel_y = -6.0
        self.death_spin = 0
        self.vel_x = 0

    def get_power_on_inhale(self):
        power_map = {
            "koopa": POWER_SHELL,
            "piranha": POWER_FIRE,
            "pokey": POWER_SPIKE,
            "bullet_bill": POWER_FIRE,
        }
        return power_map.get(self.enemy_type, POWER_NONE)

    def draw(self, surface, camera):
        if not self.alive:
            # Draw death animation if active
            if self.death_anim:
                dr = camera.apply(self.rect)
                # Create a small colored rect that spins
                size = max(8, min(dr.width, dr.height))
                death_s = pygame.Surface((size, size), pygame.SRCALPHA)
                pygame.draw.ellipse(death_s, self.color, (0, 0, size, size))
                # Rotate
                rotated = pygame.transform.rotate(death_s, self.death_spin)
                rx = dr.centerx - rotated.get_width() // 2
                ry = dr.centery - rotated.get_height() // 2
                # Fade out
                alpha = max(0, 255 - self.death_timer * 4)
                rotated.set_alpha(alpha)
                surface.blit(rotated, (rx, ry))
            return
        dr = camera.apply(self.rect)
        t = pygame.time.get_ticks()

        # Try sprite-based rendering for goomba (mushroom sprite)
        if self.enemy_type == "goomba":
            esprites = get_enemy_sprites()
            if esprites.loaded:
                anim_frame = (t // 150) % 10
                if self.squished:
                    state = "dead"
                elif abs(self.vel_x) > 0.1:
                    state = "move"
                else:
                    state = "stand"
                frame = esprites.get_mushroom_frame(state, self.facing, anim_frame)
                if frame is not None:
                    fw, fh = frame.get_size()
                    sx = dr.centerx - fw // 2
                    sy = dr.bottom - fh
                    surface.blit(frame, (sx, sy))
                    # Draw projectiles
                    for proj in self.projectiles:
                        proj.draw(surface, camera)
                    return

        if self.enemy_type == "goomba":
            if self.squished:
                flat = pygame.Rect(dr.left, dr.bottom - 8, dr.width, 8)
                pygame.draw.ellipse(surface, (130, 30, 20), flat)
                pygame.draw.ellipse(surface, (100, 20, 10), flat, 1)
            else:
                # Body with gradient feel
                pygame.draw.ellipse(surface, self.color, dr)
                pygame.draw.ellipse(surface, (130, 30, 20), dr, 2)
                # Lighter belly
                belly = pygame.Rect(dr.left + 6, dr.centery + 2, dr.width - 12, dr.height // 3)
                pygame.draw.ellipse(surface, (210, 170, 130), belly)
                # Angry eyebrows + eyes
                for side in [-1, 1]:
                    ex = dr.centerx + side * 5
                    ey = dr.centery - 5
                    pygame.draw.ellipse(surface, WHITE, (ex - 4, ey - 3, 8, 8))
                    pygame.draw.circle(surface, BLACK, (ex + self.facing, ey + 1), 3)
                    # Eyebrow
                    brow_y = ey - 4
                    pygame.draw.line(surface, BLACK,
                        (ex - 4, brow_y + side), (ex + 4, brow_y - side), 2)
                # Feet with walk animation
                walk_off = int(2 * math.sin(t / 120))
                pygame.draw.ellipse(surface, (100, 30, 10), (dr.left + 1, dr.bottom - 7 + walk_off, 12, 7))
                pygame.draw.ellipse(surface, (100, 30, 10), (dr.right - 13, dr.bottom - 7 - walk_off, 12, 7))

        elif self.enemy_type == "koopa":
            if self.squished:
                # Shell only
                shell = pygame.Rect(dr.left + 2, dr.top + 4, dr.width - 4, dr.height - 4)
                pygame.draw.ellipse(surface, (0, 150, 0), shell)
                pygame.draw.ellipse(surface, (0, 100, 0), shell, 2)
                pygame.draw.line(surface, (0, 180, 0), (shell.centerx, shell.top + 2), (shell.centerx, shell.bottom - 2), 1)
                pygame.draw.line(surface, (0, 180, 0), (shell.left + 4, shell.centery), (shell.right - 4, shell.centery), 1)
            else:
                # Head
                head_r = pygame.Rect(dr.centerx + self.facing * 4 - 6, dr.top, 14, 14)
                pygame.draw.ellipse(surface, (0, 200, 0), head_r)
                # Eye
                pygame.draw.circle(surface, WHITE, (head_r.centerx + self.facing * 3, head_r.centery - 1), 4)
                pygame.draw.circle(surface, BLACK, (head_r.centerx + self.facing * 4, head_r.centery - 1), 2)
                # Shell body
                shell = pygame.Rect(dr.left + 3, dr.top + 10, dr.width - 6, dr.height - 12)
                pygame.draw.ellipse(surface, (0, 150, 0), shell)
                pygame.draw.ellipse(surface, (0, 110, 0), shell, 2)
                # Shell pattern
                pygame.draw.line(surface, (0, 180, 0), (shell.centerx, shell.top + 2), (shell.centerx, shell.bottom - 2), 1)
                # Feet
                pygame.draw.ellipse(surface, (230, 200, 130), (dr.left + 3, dr.bottom - 6, 10, 6))
                pygame.draw.ellipse(surface, (230, 200, 130), (dr.right - 13, dr.bottom - 6, 10, 6))
                # Charging glow
                if self.is_charging:
                    glow = pygame.Surface((dr.width + 8, dr.height + 8), pygame.SRCALPHA)
                    pygame.draw.ellipse(glow, (255, 50, 50, 60), (0, 0, dr.width + 8, dr.height + 8))
                    surface.blit(glow, (dr.left - 4, dr.top - 4))

        elif self.enemy_type == "piranha":
            if self.piranha_state != "hidden":
                # Stem
                pygame.draw.rect(surface, (0, 140, 0), (dr.centerx - 3, dr.centery, 6, dr.height // 2))
                # Head
                head = pygame.Rect(dr.left, dr.top, dr.width, dr.height // 2 + 4)
                pygame.draw.ellipse(surface, (200, 20, 40), head)
                pygame.draw.ellipse(surface, (150, 10, 30), head, 2)
                # Spots
                pygame.draw.circle(surface, (220, 80, 100), (head.centerx - 5, head.centery - 2), 3)
                pygame.draw.circle(surface, (220, 80, 100), (head.centerx + 6, head.centery), 2)
                # Teeth
                for i in range(4):
                    tx = head.left + 4 + i * 6
                    pygame.draw.polygon(surface, WHITE, [
                        (tx, head.bottom - 4), (tx + 3, head.bottom + 2), (tx + 6, head.bottom - 4)])
                # Eyes
                pygame.draw.circle(surface, WHITE, (head.centerx - 5, head.top + 6), 3)
                pygame.draw.circle(surface, WHITE, (head.centerx + 5, head.top + 6), 3)
                pygame.draw.circle(surface, BLACK, (head.centerx - 4, head.top + 6), 2)
                pygame.draw.circle(surface, BLACK, (head.centerx + 6, head.top + 6), 2)

        elif self.enemy_type == "pokey":
            seg_h = dr.height // 3
            for i in range(3):
                seg_y = dr.top + i * seg_h
                wobble = int(2 * math.sin(t / 200 + i * 1.2))
                seg_rect = pygame.Rect(dr.left + 2 + wobble, seg_y, dr.width - 4, seg_h - 2)
                # Gradient segments
                color = (200 - i * 20, 180 - i * 15, 50)
                pygame.draw.ellipse(surface, color, seg_rect)
                pygame.draw.ellipse(surface, (160 - i * 20, 140 - i * 15, 30), seg_rect, 2)
                # Spines
                for s in range(3):
                    sx = seg_rect.left + 3 + s * 8
                    sy = seg_rect.centery
                    pygame.draw.line(surface, (100, 80, 20), (sx, sy), (sx - 3, sy - 4), 2)
                    pygame.draw.line(surface, (100, 80, 20), (sx + 6, sy), (sx + 9, sy - 4), 2)
                if i == 0:
                    # Face
                    pygame.draw.circle(surface, BLACK, (seg_rect.centerx - 4, seg_rect.centery - 1), 2)
                    pygame.draw.circle(surface, BLACK, (seg_rect.centerx + 4, seg_rect.centery - 1), 2)
                    pygame.draw.arc(surface, BLACK, (seg_rect.centerx - 3, seg_rect.centery + 1, 6, 4), 3.14, 6.28, 1)

        elif self.enemy_type == "dry_bones":
            if self.collapsed:
                # Bone pile
                for i in range(4):
                    bx = dr.left + i * 7
                    by = dr.bottom - 6 - (i % 2) * 3
                    pygame.draw.rect(surface, (200, 200, 190), (bx, by, 8, 4), border_radius=2)
                    pygame.draw.circle(surface, (200, 200, 190), (bx, by + 2), 3)
                    pygame.draw.circle(surface, (200, 200, 190), (bx + 8, by + 2), 3)
            else:
                # Skull
                skull = pygame.Rect(dr.centerx - 8, dr.top, 16, 14)
                pygame.draw.ellipse(surface, (220, 220, 210), skull)
                pygame.draw.ellipse(surface, (180, 180, 170), skull, 1)
                # Eye sockets
                pygame.draw.ellipse(surface, BLACK, (skull.centerx - 6, skull.centery - 3, 5, 6))
                pygame.draw.ellipse(surface, BLACK, (skull.centerx + 1, skull.centery - 3, 5, 6))
                # Glowing eyes
                pygame.draw.circle(surface, (200, 0, 0), (skull.centerx - 4, skull.centery), 2)
                pygame.draw.circle(surface, (200, 0, 0), (skull.centerx + 3, skull.centery), 2)
                # Jaw
                pygame.draw.rect(surface, (200, 200, 190), (skull.centerx - 5, skull.bottom - 2, 10, 4))
                # Ribcage body
                body_r = pygame.Rect(dr.centerx - 6, skull.bottom, 12, dr.height - 20)
                pygame.draw.rect(surface, (190, 190, 180), body_r, border_radius=2)
                # Ribs
                for rib in range(3):
                    ry = body_r.top + 3 + rib * 5
                    pygame.draw.line(surface, (160, 160, 150), (body_r.left, ry), (body_r.left - 4, ry + 2), 2)
                    pygame.draw.line(surface, (160, 160, 150), (body_r.right, ry), (body_r.right + 4, ry + 2), 2)
                # Legs
                pygame.draw.rect(surface, (200, 200, 190), (dr.centerx - 8, dr.bottom - 8, 5, 8), border_radius=1)
                pygame.draw.rect(surface, (200, 200, 190), (dr.centerx + 3, dr.bottom - 8, 5, 8), border_radius=1)

        elif self.enemy_type == "cheep_cheep":
            # Body
            pygame.draw.ellipse(surface, self.color, dr)
            pygame.draw.ellipse(surface, (200, 40, 40), dr, 2)
            # Belly
            belly = pygame.Rect(dr.left + 6, dr.centery, dr.width - 10, dr.height // 3)
            pygame.draw.ellipse(surface, (255, 180, 160), belly)
            # Tail fin
            tail_wave = int(3 * math.sin(t / 80))
            pygame.draw.polygon(surface, (220, 50, 50), [
                (dr.right - 4, dr.centery),
                (dr.right + 8, dr.top + 4 + tail_wave),
                (dr.right + 8, dr.bottom - 4 + tail_wave)
            ])
            # Dorsal fin
            pygame.draw.polygon(surface, (220, 60, 60), [
                (dr.centerx - 4, dr.top + 2),
                (dr.centerx, dr.top - 6),
                (dr.centerx + 6, dr.top + 4)
            ])
            # Eye
            pygame.draw.circle(surface, WHITE, (dr.left + 8, dr.centery - 2), 5)
            pygame.draw.circle(surface, BLACK, (dr.left + 7, dr.centery - 2), 3)
            pygame.draw.circle(surface, WHITE, (dr.left + 6, dr.centery - 3), 1)

        elif self.enemy_type == "blooper":
            # Main body (bell shape)
            bell = pygame.Rect(dr.left, dr.top, dr.width, dr.height * 2 // 3)
            pygame.draw.ellipse(surface, (230, 230, 250), bell)
            pygame.draw.ellipse(surface, (200, 200, 230), bell, 2)
            # Spots
            pygame.draw.circle(surface, (210, 210, 240), (bell.centerx - 4, bell.centery), 3)
            pygame.draw.circle(surface, (210, 210, 240), (bell.centerx + 5, bell.centery - 3), 2)
            # Eyes
            for side in [-1, 1]:
                ex = bell.centerx + side * 5
                pygame.draw.ellipse(surface, WHITE, (ex - 4, bell.centery - 5, 8, 10))
                pygame.draw.circle(surface, (0, 0, 80), (ex, bell.centery), 3)
            # Tentacles (wavy)
            for i in range(4):
                tx = dr.left + 3 + i * (dr.width - 6) // 3
                wave = int(3 * math.sin(t / 100 + i * 1.5))
                pts = [(tx, bell.bottom), (tx + wave, bell.bottom + 5), (tx - wave, dr.bottom)]
                pygame.draw.lines(surface, (200, 200, 230), False, pts, 2)

        elif self.enemy_type == "bullet_bill":
            # Body
            pygame.draw.rect(surface, (40, 40, 40), dr, border_radius=4)
            # Nose
            nose_x = dr.left if self.facing < 0 else dr.right - 8
            pygame.draw.rect(surface, (30, 30, 30), (nose_x, dr.top + 4, 8, dr.height - 8), border_radius=3)
            # Eye
            eye_x = dr.left + 8 if self.facing < 0 else dr.right - 12
            pygame.draw.circle(surface, WHITE, (eye_x, dr.centery), 5)
            pygame.draw.circle(surface, BLACK, (eye_x + self.facing, dr.centery), 3)
            # Arms/fins
            pygame.draw.rect(surface, (60, 60, 60), (dr.right - 6 if self.facing < 0 else dr.left - 2, dr.top - 3, 8, 6))
            pygame.draw.rect(surface, (60, 60, 60), (dr.right - 6 if self.facing < 0 else dr.left - 2, dr.bottom - 3, 8, 6))
            # Trail
            trail_x = dr.right + 2 if self.facing < 0 else dr.left - 10
            for i in range(3):
                alpha = 120 - i * 40
                ts = pygame.Surface((8, 4), pygame.SRCALPHA)
                ts.fill((255, 200, 100, alpha))
                surface.blit(ts, (trail_x + i * 4 * (-self.facing), dr.centery - 2 + int(2 * math.sin(t / 50 + i))))

        elif self.enemy_type == "boss":
            # Body with phase-based color
            boss_color = (120, 20, 20) if self.phase == 1 else (150, 30, 10) if self.phase == 2 else (180, 0, 0)
            boss_dark = tuple(max(0, c - 40) for c in boss_color)
            pygame.draw.rect(surface, boss_color, dr, border_radius=8)
            pygame.draw.rect(surface, boss_dark, dr, 3, border_radius=8)
            # Shell/armor
            armor = pygame.Rect(dr.left + 4, dr.centery - 2, dr.width - 8, dr.height // 2)
            pygame.draw.ellipse(surface, (60, 80, 30), armor)
            pygame.draw.ellipse(surface, (40, 60, 20), armor, 2)
            # Spikes on shell
            for i in range(4):
                spx = armor.left + 6 + i * (armor.width - 12) // 3
                pygame.draw.polygon(surface, (200, 200, 100), [
                    (spx, armor.top), (spx + 4, armor.top - 8), (spx + 8, armor.top)])
            # Eyes (angry, glow in phase 3)
            eye_color = (255, 255, 0) if self.phase < 3 else (
                255, int(128 + 127 * math.sin(t / 100)), 0)
            for side in [-1, 1]:
                ex = dr.centerx + side * 10
                ey = dr.centery - 12
                pygame.draw.ellipse(surface, eye_color, (ex - 5, ey - 4, 10, 9))
                pygame.draw.ellipse(surface, BLACK, (ex - 3, ey - 2, 6, 6))
                pygame.draw.circle(surface, (255, 50, 0), (ex, ey), 2)
                # Eyebrow
                pygame.draw.line(surface, BLACK,
                    (ex - 6, ey - 5 + side * 2), (ex + 6, ey - 5 - side * 2), 3)
            # Horns
            for side in [-1, 1]:
                hx = dr.centerx + side * 16
                pygame.draw.polygon(surface, (200, 150, 50), [
                    (hx - 4, dr.top + 4), (hx, dr.top - 14), (hx + 4, dr.top + 4)])
                pygame.draw.polygon(surface, (180, 120, 30), [
                    (hx - 4, dr.top + 4), (hx, dr.top - 14), (hx + 4, dr.top + 4)], 1)
            # Mouth
            mouth_rect = pygame.Rect(dr.centerx - 8, dr.centery - 2, 16, 8)
            pygame.draw.ellipse(surface, (60, 0, 0), mouth_rect)
            # Teeth
            for i in range(3):
                pygame.draw.rect(surface, WHITE, (mouth_rect.left + 2 + i * 5, mouth_rect.top + 1, 3, 4))
            # Phase aura
            if self.phase >= 2:
                aura_s = pygame.Surface((dr.width + 16, dr.height + 16), pygame.SRCALPHA)
                aura_alpha = int(40 + 20 * math.sin(t / 150))
                aura_color = (255, 100, 0, aura_alpha) if self.phase == 2 else (255, 0, 0, aura_alpha)
                pygame.draw.ellipse(aura_s, aura_color, (0, 0, dr.width + 16, dr.height + 16))
                surface.blit(aura_s, (dr.left - 8, dr.top - 8))
            # HP bar (improved)
            bar_w = dr.width + 10
            bar_h = 6
            bar_x = dr.left - 5
            bar_y = dr.top - 14
            hp_pct = self.health / 10
            pygame.draw.rect(surface, (40, 40, 40), (bar_x - 1, bar_y - 1, bar_w + 2, bar_h + 2), border_radius=3)
            pygame.draw.rect(surface, (80, 0, 0), (bar_x, bar_y, bar_w, bar_h), border_radius=2)
            hp_color = (0, 220, 0) if hp_pct > 0.5 else (255, 180, 0) if hp_pct > 0.25 else (255, 40, 40)
            pygame.draw.rect(surface, hp_color, (bar_x, bar_y, int(bar_w * hp_pct), bar_h), border_radius=2)

        # Hit flash overlay (white flash when damaged)
        if self.hit_flash_timer > 0:
            flash_s = pygame.Surface((dr.width, dr.height), pygame.SRCALPHA)
            flash_alpha = int(200 * self.hit_flash_timer / 8)
            flash_s.fill((255, 255, 255, flash_alpha))
            surface.blit(flash_s, (dr.left, dr.top))

        # Charging indicator
        if self.is_charging:
            glow_size = 6 + int(3 * math.sin(t / 60))
            glow_s = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow_s, (255, 50, 50, 150), (glow_size, glow_size), glow_size)
            surface.blit(glow_s, (dr.centerx - glow_size, dr.top - glow_size - 6))

        # Enemy projectiles
        for proj in self.projectiles:
            proj.draw(surface, camera)
