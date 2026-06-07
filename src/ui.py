import pygame
from settings import *


class UI:
    def __init__(self):
        self.font_large = None
        self.font_medium = None
        self.font_small = None
        self._init_fonts()
        self.menu_selection = 0
        self.level_select_world = 1
        self.level_select_level = 1

    def _init_fonts(self):
        self.font_large = pygame.font.SysFont("Arial", 48, bold=True)
        self.font_medium = pygame.font.SysFont("Arial", 28)
        self.font_small = pygame.font.SysFont("Arial", 20)

    def draw_hud(self, surface, player, world_num, level_num, timer, progress=0, show_controls=False):
        # Semi-transparent bar
        bar = pygame.Surface((SCREEN_WIDTH, 36), pygame.SRCALPHA)
        bar.fill((0, 0, 0, 140))
        surface.blit(bar, (0, 0))

        # Kirby icon + power
        pygame.draw.circle(surface, PINK, (20, 18), 12)
        pygame.draw.circle(surface, WHITE, (17, 14), 3)
        pygame.draw.circle(surface, WHITE, (23, 14), 3)
        pygame.draw.circle(surface, BLACK, (18, 15), 1)
        pygame.draw.circle(surface, BLACK, (24, 15), 1)

        if player.current_power != POWER_NONE:
            power_colors = {POWER_FIRE: (255, 100, 0), POWER_SHELL: (0, 200, 0), POWER_SPIKE: (200, 200, 0)}
            power_names = {POWER_FIRE: "FEU", POWER_SHELL: "SHELL", POWER_SPIKE: "SPIKE"}
            pc = power_colors.get(player.current_power, WHITE)
            pygame.draw.circle(surface, pc, (40, 18), 7)
            pygame.draw.circle(surface, WHITE, (40, 18), 7, 1)
            # Power name label
            pname = pygame.font.SysFont("Arial", 11, bold=True).render(
                power_names.get(player.current_power, ""), True, pc)
            surface.blit(pname, (48, 12))

        # Invincibility timer bar
        if player.invincible_timer > 0:
            inv_pct = player.invincible_timer / INVINCIBILITY_DURATION
            bar_w = 50
            inv_x = 55
            inv_y = 30
            pygame.draw.rect(surface, (40, 40, 40), (inv_x, inv_y, bar_w, 4), border_radius=2)
            t = pygame.time.get_ticks()
            import math
            r = int(128 + 127 * math.sin(t / 100))
            g = int(128 + 127 * math.sin(t / 100 + 2))
            b = int(128 + 127 * math.sin(t / 100 + 4))
            pygame.draw.rect(surface, (r, g, b), (inv_x, inv_y, int(bar_w * inv_pct), 4), border_radius=2)
            star_label = pygame.font.SysFont("Arial", 11).render("★", True, (255, 255, 100))
            surface.blit(star_label, (inv_x - 12, inv_y - 3))

        # Health bar
        max_hp = getattr(player, 'max_health', KIRBY_HEALTH)
        for i in range(max_hp):
            x = 55 + i * 16
            color = PINK if i < player.health else (80, 80, 80)
            pygame.draw.rect(surface, color, (x, 8, 12, 14), border_radius=3)
            pygame.draw.rect(surface, BLACK, (x, 8, 12, 14), 1, border_radius=3)

        # World-Level
        wl_text = self.font_small.render(f"World {world_num}-{level_num}", True, WHITE)
        surface.blit(wl_text, (SCREEN_WIDTH // 2 - wl_text.get_width() // 2, 2))

        # Timer
        time_sec = timer // 60
        time_txt = self.font_small.render(f"{time_sec}s", True, (200, 200, 200))
        surface.blit(time_txt, (SCREEN_WIDTH // 2 - time_txt.get_width() // 2, 18))

        # Score
        score_text = self.font_small.render(f"{player.score}", True, WHITE)
        surface.blit(score_text, (SCREEN_WIDTH - 230, 8))
        score_label = pygame.font.SysFont("Arial", 12).render("SCORE", True, (150, 150, 150))
        surface.blit(score_label, (SCREEN_WIDTH - 230, 24))

        # Coins
        pygame.draw.ellipse(surface, (255, 215, 0), (SCREEN_WIDTH - 120, 8, 12, 16))
        coin_text = self.font_small.render(f"x{player.coins}", True, WHITE)
        surface.blit(coin_text, (SCREEN_WIDTH - 105, 8))

        # Lives
        lives_text = self.font_small.render(f"x{player.lives}", True, WHITE)
        pygame.draw.circle(surface, PINK, (SCREEN_WIDTH - 45, 18), 8)
        surface.blit(lives_text, (SCREEN_WIDTH - 33, 8))

        # Progress bar at bottom
        if progress > 0:
            bar_w = SCREEN_WIDTH - 40
            bar_h = 6
            bar_x = 20
            bar_y = SCREEN_HEIGHT - 12
            # Background
            pygame.draw.rect(surface, (0, 0, 0, 100), (bar_x - 1, bar_y - 1, bar_w + 2, bar_h + 2), border_radius=3)
            pygame.draw.rect(surface, (40, 40, 40), (bar_x, bar_y, bar_w, bar_h), border_radius=2)
            # Fill
            fill_w = int(bar_w * min(1.0, progress))
            if fill_w > 0:
                pygame.draw.rect(surface, (100, 220, 100), (bar_x, bar_y, fill_w, bar_h), border_radius=2)
            # Kirby indicator dot
            dot_x = bar_x + fill_w
            pygame.draw.circle(surface, PINK, (dot_x, bar_y + bar_h // 2), 5)
            pygame.draw.circle(surface, (200, 100, 150), (dot_x, bar_y + bar_h // 2), 5, 1)
            # Star at end
            pygame.draw.polygon(surface, (255, 255, 0), [
                (bar_x + bar_w, bar_y - 2), (bar_x + bar_w + 3, bar_y + 3),
                (bar_x + bar_w + 6, bar_y - 2), (bar_x + bar_w + 4, bar_y + 5),
                (bar_x + bar_w + 2, bar_y + 5),
            ])

        # Controls tutorial (first level only)
        if show_controls:
            t = pygame.time.get_ticks()
            if t < 10000:  # Show for 10 seconds
                alpha = min(220, 220 if t < 8000 else int(220 * (10000 - t) / 2000))
                controls = [
                    "Flèches / ZQSD : Déplacer",
                    "Espace : Sauter / Voler / Wall Jump",
                    "E : Aspirer / Attaquer",
                    "A : Dash (esquive rapide)",
                    "Shift : Courir",
                    "Échap : Pause",
                ]
                box_h = len(controls) * 22 + 20
                ctrl_bg = pygame.Surface((300, box_h), pygame.SRCALPHA)
                ctrl_bg.fill((0, 0, 0, alpha))
                bx = SCREEN_WIDTH // 2 - 150
                by = SCREEN_HEIGHT // 2 - box_h // 2 - 40
                surface.blit(ctrl_bg, (bx, by))
                # Title
                title = self.font_small.render("— CONTRÔLES —", True, (255, 215, 0))
                title.set_alpha(alpha)
                surface.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, by + 2))
                for i, c in enumerate(controls):
                    txt = self.font_small.render(c, True, (255, 255, 255))
                    txt.set_alpha(alpha)
                    surface.blit(txt, (bx + 15, by + 22 + i * 22))

    def draw_combo(self, surface, combo_count, combo_timer, combo_window):
        """Draw combo counter on screen."""
        import math
        t = pygame.time.get_ticks()
        alpha = min(255, int(255 * combo_timer / combo_window))

        # Pulsating size based on combo count
        scale = 1.0 + 0.1 * min(combo_count, 5) + 0.05 * math.sin(t / 100)
        font_size = int(24 * scale)
        combo_font = pygame.font.SysFont("Arial", font_size, bold=True)

        # Color shifts with combo level
        if combo_count >= 5:
            color = (255, 50, 50)
        elif combo_count >= 3:
            color = (255, 150, 50)
        else:
            color = (255, 255, 100)

        combo_text = combo_font.render(f"COMBO x{combo_count}!", True, color)
        combo_text.set_alpha(alpha)
        x = SCREEN_WIDTH // 2 - combo_text.get_width() // 2
        y = 50
        surface.blit(combo_text, (x, y))

        # Multiplier text
        mult = f"x{combo_count} Points!"
        mult_txt = self.font_small.render(mult, True, (255, 215, 0))
        mult_txt.set_alpha(alpha)
        surface.blit(mult_txt, (SCREEN_WIDTH // 2 - mult_txt.get_width() // 2, y + font_size + 2))

    def draw_dash_cooldown(self, surface, cooldown, max_cooldown):
        """Draw a small dash cooldown indicator."""
        pct = cooldown / max_cooldown
        bar_w = 40
        bar_h = 4
        x = 55
        y = 30
        pygame.draw.rect(surface, (60, 60, 60), (x, y, bar_w, bar_h), border_radius=2)
        fill_w = int(bar_w * (1 - pct))
        if fill_w > 0:
            pygame.draw.rect(surface, (100, 200, 255), (x, y, fill_w, bar_h), border_radius=2)
        label = self.font_small.render("A", True, (100, 200, 255) if pct < 0.1 else (120, 120, 120))
        surface.blit(label, (x - 14, y - 4))

    def draw_menu(self, surface, has_save=False):
        import math
        t = pygame.time.get_ticks()
        # Animated gradient background
        for y_line in range(0, SCREEN_HEIGHT, 2):
            hue = (y_line / SCREEN_HEIGHT + t / 20000) % 1.0
            r = max(0, min(255, int(20 + 15 * math.sin(hue * 6.28))))
            g = max(0, min(255, int(5 + 10 * math.sin(hue * 6.28 + 2))))
            b = max(0, min(255, int(40 + 25 * math.sin(hue * 6.28 + 4))))
            pygame.draw.line(surface, (r, g, b), (0, y_line), (SCREEN_WIDTH, y_line))

        # Stars background (twinkling)
        import random
        rng = random.Random(42)
        for _ in range(60):
            sx = rng.randint(0, SCREEN_WIDTH)
            sy = rng.randint(0, SCREEN_HEIGHT)
            brightness = max(0, min(255, 150 + int(105 * math.sin(t / 500 + sx + sy))))
            size = rng.randint(1, 2)
            pygame.draw.circle(surface, (brightness, brightness, min(255, brightness + 30)), (sx, sy), size)

        # Title with shadow
        title1 = self.font_large.render("Super Kirby Bros", True, PINK)
        title1_shadow = self.font_large.render("Super Kirby Bros", True, (100, 50, 80))
        title2 = self.font_medium.render("Dreamland Plumber", True, (255, 215, 0))
        bob = int(3 * math.sin(t / 400))
        surface.blit(title1_shadow, (SCREEN_WIDTH // 2 - title1.get_width() // 2 + 2, 102 + bob))
        surface.blit(title1, (SCREEN_WIDTH // 2 - title1.get_width() // 2, 100 + bob))
        surface.blit(title2, (SCREEN_WIDTH // 2 - title2.get_width() // 2, 160))

        # Kirby sprite
        kx, ky = SCREEN_WIDTH // 2, 250
        pygame.draw.ellipse(surface, PINK, (kx - 30, ky - 25, 60, 50))
        pygame.draw.circle(surface, WHITE, (kx - 8, ky - 10), 8)
        pygame.draw.circle(surface, WHITE, (kx + 8, ky - 10), 8)
        pygame.draw.circle(surface, BLACK, (kx - 6, ky - 8), 4)
        pygame.draw.circle(surface, BLACK, (kx + 10, ky - 8), 4)
        pygame.draw.ellipse(surface, RED, (kx - 12, ky + 18, 12, 7))
        pygame.draw.ellipse(surface, RED, (kx + 2, ky + 18, 12, 7))
        pygame.draw.circle(surface, (255, 105, 180), (kx - 20, ky + 2), 5)
        pygame.draw.circle(surface, (255, 105, 180), (kx + 20, ky + 2), 5)

        # Menu options
        if has_save:
            options = ["Continuer", "Nouvelle Partie", "Sélection de Niveau", "Quitter"]
        else:
            options = ["Nouvelle Partie", "Sélection de Niveau", "Quitter"]
        for i, opt in enumerate(options):
            color = (255, 255, 0) if i == self.menu_selection else WHITE
            txt = self.font_medium.render(opt, True, color)
            y = 320 + i * 45
            surface.blit(txt, (SCREEN_WIDTH // 2 - txt.get_width() // 2, y))
            if i == self.menu_selection:
                pygame.draw.polygon(surface, (255, 255, 0), [
                    (SCREEN_WIDTH // 2 - txt.get_width() // 2 - 25, y + 14),
                    (SCREEN_WIDTH // 2 - txt.get_width() // 2 - 10, y + 8),
                    (SCREEN_WIDTH // 2 - txt.get_width() // 2 - 10, y + 20),
                ])

        # Instructions
        instr = self.font_small.render("Flèches: Naviguer | Entrée: Sélectionner", True, (150, 150, 150))
        surface.blit(instr, (SCREEN_WIDTH // 2 - instr.get_width() // 2, SCREEN_HEIGHT - 40))

    def draw_level_select(self, surface, unlocked=None, star_ratings=None):
        if unlocked is None:
            unlocked = {}
        if star_ratings is None:
            star_ratings = {}
        surface.fill((20, 10, 40))
        title = self.font_large.render("Sélection de Niveau", True, WHITE)
        surface.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 40))

        for w in range(1, 4):
            world_name = WORLDS[w]["name"]
            wy = 120 + (w - 1) * 150

            # Check if any level in this world is unlocked
            world_accessible = any(unlocked.get((w, l), False) for l in range(1, 5))
            wcolor = (255, 255, 0) if w == self.level_select_world else WHITE
            if not world_accessible:
                wcolor = (80, 80, 80)
            wtxt = self.font_medium.render(f"Monde {w}: {world_name}", True, wcolor)
            surface.blit(wtxt, (60, wy))

            for l in range(1, 5):
                lx = 80 + (l - 1) * 160
                ly = wy + 40
                is_unlocked = unlocked.get((w, l), False)
                selected = w == self.level_select_world and l == self.level_select_level

                if is_unlocked:
                    bg_color = (255, 255, 0) if selected else (80, 120, 80)
                    border_color = WHITE if selected else (100, 160, 100)
                    label = f"{w}-{l}{'  (Boss)' if l == 4 else ''}"
                    txt_color = BLACK if selected else WHITE
                else:
                    bg_color = (50, 50, 50)
                    border_color = (70, 70, 70)
                    label = f"  {w}-{l}  "
                    txt_color = (100, 100, 100)

                pygame.draw.rect(surface, bg_color, (lx, ly, 120, 50), border_radius=5)
                pygame.draw.rect(surface, border_color, (lx, ly, 120, 50), 2, border_radius=5)
                ltxt = self.font_small.render(label, True, txt_color)
                surface.blit(ltxt, (lx + 10, ly + 5))

                # Star ratings for completed levels
                stars = star_ratings.get((w, l), 0)
                if stars > 0 and is_unlocked:
                    for s in range(3):
                        star_x = lx + 10 + s * 18
                        star_y = ly + 30
                        star_color = (255, 255, 0) if s < stars else (60, 60, 60)
                        self._draw_star(surface, star_x + 6, star_y + 5, 6, star_color)
                elif is_unlocked and stars == 0:
                    # Show dashes for uncompleted levels
                    dash_txt = pygame.font.SysFont("Arial", 12).render("- - -", True, (100, 100, 100))
                    surface.blit(dash_txt, (lx + 15, ly + 32))

                # Lock icon for locked levels
                if not is_unlocked:
                    lock = self.font_small.render("🔒", True, (100, 100, 100))
                    surface.blit(lock, (lx + 95, ly + 15))

        instr = self.font_small.render("Flèches: Naviguer | Entrée: Jouer | Échap: Retour", True, (150, 150, 150))
        surface.blit(instr, (SCREEN_WIDTH // 2 - instr.get_width() // 2, SCREEN_HEIGHT - 40))

    def draw_pause(self, surface):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))

        title = self.font_large.render("PAUSE", True, WHITE)
        surface.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 180))

        options = ["Reprendre", "Retour au Menu"]
        for i, opt in enumerate(options):
            color = (255, 255, 0) if i == self.menu_selection else WHITE
            txt = self.font_medium.render(opt, True, color)
            surface.blit(txt, (SCREEN_WIDTH // 2 - txt.get_width() // 2, 280 + i * 50))

    def draw_game_over(self, surface, player):
        import math
        t = pygame.time.get_ticks()
        surface.fill((10, 0, 0))

        # Dramatic red vignette
        for r in range(20):
            alpha = max(0, 30 - r * 2)
            vignette = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(vignette, (80, 0, 0, alpha), (r * 5, r * 4, SCREEN_WIDTH - r * 10, SCREEN_HEIGHT - r * 8))
            surface.blit(vignette, (0, 0))

        # Pulsating title
        scale = 1.0 + 0.05 * math.sin(t / 300)
        title_font = pygame.font.SysFont("Arial", int(52 * scale), bold=True)
        title = title_font.render("GAME OVER", True, (200, 0, 0))
        shadow = title_font.render("GAME OVER", True, (60, 0, 0))
        surface.blit(shadow, (SCREEN_WIDTH // 2 - shadow.get_width() // 2 + 3, 193))
        surface.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 190))

        # Fallen Kirby
        kx = SCREEN_WIDTH // 2
        ky = 290
        # Body on side
        pygame.draw.ellipse(surface, (200, 150, 160), (kx - 18, ky - 8, 36, 28))
        # X eyes
        for side in [-1, 1]:
            ex = kx + side * 6
            ey = ky - 2
            pygame.draw.line(surface, BLACK, (ex - 3, ey - 3), (ex + 3, ey + 3), 2)
            pygame.draw.line(surface, BLACK, (ex + 3, ey - 3), (ex - 3, ey + 3), 2)

        # Stats
        stats = [
            f"Score: {player.score}",
            f"Pièces: {player.coins}",
        ]
        for i, s in enumerate(stats):
            txt = self.font_medium.render(s, True, (180, 180, 180))
            surface.blit(txt, (SCREEN_WIDTH // 2 - txt.get_width() // 2, 340 + i * 40))

        # Continue option
        continue_txt = self.font_medium.render("Entrée: Continuer (-10 pièces)", True, (100, 255, 100))
        bob = int(3 * math.sin(t / 400))
        surface.blit(continue_txt, (SCREEN_WIDTH // 2 - continue_txt.get_width() // 2, 440 + bob))

        menu_txt = self.font_small.render("Échap: Retour au Menu", True, (120, 120, 120))
        surface.blit(menu_txt, (SCREEN_WIDTH // 2 - menu_txt.get_width() // 2, 490))

    def draw_victory(self, surface, player):
        import math
        t = pygame.time.get_ticks()
        # Rainbow gradient background
        for y in range(0, 600, 3):
            hue = (y / 600 + t / 5000) % 1.0
            r = int(128 + 127 * math.sin(hue * 6.28))
            g = int(128 + 127 * math.sin(hue * 6.28 + 2.09))
            b = int(128 + 127 * math.sin(hue * 6.28 + 4.18))
            pygame.draw.line(surface, (r // 3, g // 3, b // 3), (0, y), (800, y))

        # Stars
        import random
        rng = random.Random(42)
        for _ in range(30):
            sx = rng.randint(0, 800)
            sy = rng.randint(0, 600)
            ss = 1 + int(2 * abs(math.sin(t / 200 + sx)))
            pygame.draw.circle(surface, (255, 255, 200), (sx, sy), ss)

        # Title
        title = self.font_large.render("FÉLICITATIONS !", True, (255, 255, 100))
        shadow = self.font_large.render("FÉLICITATIONS !", True, (100, 80, 0))
        surface.blit(shadow, (SCREEN_WIDTH // 2 - shadow.get_width() // 2 + 2, 102))
        surface.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 100))

        sub = self.font_medium.render("Kirby a sauvé le Royaume Champignon !", True, WHITE)
        surface.blit(sub, (SCREEN_WIDTH // 2 - sub.get_width() // 2, 170))

        # Happy Kirby dancing
        kx = SCREEN_WIDTH // 2
        ky = 280 + int(8 * abs(math.sin(t / 200)))
        pygame.draw.ellipse(surface, PINK, (kx - 22, ky - 18, 44, 36))
        # Happy eyes
        for side in [-1, 1]:
            ex = kx + side * 7
            pygame.draw.ellipse(surface, WHITE, (ex - 5, ky - 10, 10, 12))
            pygame.draw.circle(surface, (30, 50, 180), (ex, ky - 5), 3)
            pygame.draw.circle(surface, WHITE, (ex + 1, ky - 7), 1)
        # Big smile
        pygame.draw.arc(surface, (180, 50, 80), (kx - 6, ky, 12, 8), 3.14, 6.28, 2)
        # Arms up
        for side in [-1, 1]:
            ax = kx + side * 22
            pygame.draw.ellipse(surface, PINK, (ax - 4, ky - 16 + int(4 * math.sin(t / 150)), 10, 8))
        # Feet
        pygame.draw.ellipse(surface, RED, (kx - 12, ky + 14, 11, 7))
        pygame.draw.ellipse(surface, RED, (kx + 3, ky + 14, 11, 7))

        # Score
        score_txt = self.font_medium.render(f"Score Final: {player.score}", True, (255, 215, 0))
        surface.blit(score_txt, (SCREEN_WIDTH // 2 - score_txt.get_width() // 2, 350))

        instr = self.font_medium.render("Entrée: Menu Principal", True, (200, 200, 200))
        surface.blit(instr, (SCREEN_WIDTH // 2 - instr.get_width() // 2, 440))

    def draw_level_clear(self, surface, world_num, level_num, score, timer=0, coins=0, enemies_killed=0):
        import math
        t = pygame.time.get_ticks()
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        surface.blit(overlay, (0, 0))

        # Animated title
        bob = int(3 * math.sin(t / 200))
        title = self.font_large.render("NIVEAU TERMINÉ!", True, (255, 255, 0))
        shadow = self.font_large.render("NIVEAU TERMINÉ!", True, (100, 100, 0))
        surface.blit(shadow, (SCREEN_WIDTH // 2 - shadow.get_width() // 2 + 2, 142 + bob))
        surface.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 140 + bob))

        info = self.font_medium.render(f"Monde {world_num}-{level_num} Complété", True, WHITE)
        surface.blit(info, (SCREEN_WIDTH // 2 - info.get_width() // 2, 210))

        # Stats box
        stats_x = SCREEN_WIDTH // 2 - 130
        stats_y = 260
        stats_bg = pygame.Surface((260, 130), pygame.SRCALPHA)
        stats_bg.fill((0, 0, 0, 100))
        surface.blit(stats_bg, (stats_x, stats_y))

        # Time
        time_sec = timer // 60
        time_txt = self.font_medium.render(f"Temps: {time_sec}s", True, (200, 200, 255))
        surface.blit(time_txt, (stats_x + 15, stats_y + 10))

        # Score
        sc = self.font_medium.render(f"Score: {score}", True, (255, 215, 0))
        surface.blit(sc, (stats_x + 15, stats_y + 45))

        # Coins
        coin_t = self.font_medium.render(f"Pièces: {coins}", True, (255, 215, 0))
        surface.blit(coin_t, (stats_x + 15, stats_y + 80))

        # Stars rating (based on time and score)
        stars = 3 if time_sec < 60 else 2 if time_sec < 120 else 1
        star_y = stats_y + 115
        for i in range(3):
            sx = SCREEN_WIDTH // 2 - 30 + i * 25
            color = (255, 255, 0) if i < stars else (80, 80, 80)
            # Draw star shape
            self._draw_star(surface, sx, star_y, 10, color)

        instr = self.font_medium.render("Entrée: Boutique →", True, (150, 255, 150))
        bob2 = int(2 * math.sin(t / 300))
        surface.blit(instr, (SCREEN_WIDTH // 2 - instr.get_width() // 2, 440 + bob2))

    def _draw_star(self, surface, x, y, size, color):
        """Draw a 5-pointed star."""
        import math
        points = []
        for i in range(10):
            angle = math.pi / 2 + i * math.pi / 5
            r = size if i % 2 == 0 else size * 0.4
            points.append((x + r * math.cos(angle), y - r * math.sin(angle)))
        pygame.draw.polygon(surface, color, points)
        darker = tuple(max(0, c - 40) for c in color)
        pygame.draw.polygon(surface, darker, points, 1)

    def draw_shop(self, surface, shop_items, upgrades, coins, selection):
        # Solid dark background — no transparency issues
        surface.fill((10, 8, 25))

        # Header background
        header_bg = pygame.Rect(0, 0, SCREEN_WIDTH, 68)
        pygame.draw.rect(surface, (25, 15, 50), header_bg)
        pygame.draw.line(surface, (200, 170, 0), (0, 67), (SCREEN_WIDTH, 67), 2)

        # Title
        title_shadow = self.font_large.render("BOUTIQUE", True, (120, 80, 0))
        title = self.font_large.render("BOUTIQUE", True, (255, 215, 0))
        surface.blit(title_shadow, (SCREEN_WIDTH // 2 - title.get_width() // 2 + 2, 6))
        surface.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 4))

        # Coins display
        coin_icon_x = SCREEN_WIDTH // 2 - 40
        pygame.draw.ellipse(surface, (255, 200, 0), (coin_icon_x, 42, 14, 18))
        pygame.draw.ellipse(surface, (200, 160, 0), (coin_icon_x + 3, 45, 8, 12))
        coin_txt = self.font_medium.render(f"{coins}", True, (255, 215, 0))
        surface.blit(coin_txt, (coin_icon_x + 20, 40))

        # Type color mapping
        type_colors = {
            "fire_level": (255, 100, 0), "shell_level": (0, 200, 0),
            "spike_level": (220, 200, 0), "health_bonus": (255, 80, 120),
            "speed_bonus": (80, 180, 255), "hover_bonus": (180, 120, 255),
            "double_jump": (255, 200, 50), "coin_magnet": (180, 180, 220),
        }

        # Scrollable list
        visible_items = 6
        scroll_offset = max(0, selection - visible_items + 1)
        if selection == len(shop_items):
            scroll_offset = max(0, len(shop_items) - visible_items + 1)

        y = 78
        item_h = 62

        for idx in range(scroll_offset, min(len(shop_items), scroll_offset + visible_items)):
            item = shop_items[idx]
            current = upgrades[item["key"]]
            is_maxed = current >= item["max"]
            is_selected = idx == selection

            box = pygame.Rect(30, y, SCREEN_WIDTH - 60, item_h)

            # Background
            if is_selected:
                pygame.draw.rect(surface, (40, 30, 70), box, border_radius=8)
                pygame.draw.rect(surface, (255, 220, 50), box, 3, border_radius=8)
            else:
                pygame.draw.rect(surface, (20, 15, 38), box, border_radius=8)
                pygame.draw.rect(surface, (50, 40, 70), box, 1, border_radius=8)

            tc = type_colors.get(item["key"], (200, 200, 200))

            # Color stripe on left
            pygame.draw.rect(surface, tc, (32, y + 4, 5, item_h - 8), border_radius=2)

            # Item name
            name_color = WHITE if not is_maxed else (80, 220, 80)
            name_txt = self.font_small.render(item["name"], True, name_color)
            surface.blit(name_txt, (48, y + 6))

            # Description (below name)
            desc_font = pygame.font.SysFont("Arial", 14)
            desc_txt = desc_font.render(item["desc"], True, (140, 130, 160))
            surface.blit(desc_txt, (48, y + 28))

            # Level pips (bottom row)
            for lvl in range(item["max"]):
                pip_x = 48 + lvl * 20
                pip_y = y + 44
                if lvl < current:
                    pygame.draw.rect(surface, tc, (pip_x, pip_y, 16, 10), border_radius=3)
                    pygame.draw.rect(surface, (255, 255, 255), (pip_x, pip_y, 16, 10), 1, border_radius=3)
                else:
                    pygame.draw.rect(surface, (35, 30, 50), (pip_x, pip_y, 16, 10), border_radius=3)
                    pygame.draw.rect(surface, (60, 55, 80), (pip_x, pip_y, 16, 10), 1, border_radius=3)

            # Cost or MAX on right side
            if is_maxed:
                max_txt = self.font_small.render("MAX", True, (80, 220, 80))
                surface.blit(max_txt, (SCREEN_WIDTH - 105, y + 8))
                # Checkmark
                pygame.draw.line(surface, (80, 220, 80),
                    (SCREEN_WIDTH - 115, y + 20), (SCREEN_WIDTH - 110, y + 26), 2)
                pygame.draw.line(surface, (80, 220, 80),
                    (SCREEN_WIDTH - 110, y + 26), (SCREEN_WIDTH - 100, y + 14), 2)
            else:
                cost = item["costs"][current]
                affordable = coins >= cost
                # Coin icon
                ci_x = SCREEN_WIDTH - 130
                pygame.draw.ellipse(surface, (255, 200, 0), (ci_x, y + 10, 10, 13))
                # Cost value
                cost_color = (255, 215, 0) if affordable else (200, 60, 60)
                cost_txt = self.font_medium.render(f"{cost}", True, cost_color)
                surface.blit(cost_txt, (ci_x + 16, y + 6))
                # "can't afford" label
                if not affordable:
                    nope_txt = desc_font.render("Pas assez!", True, (180, 50, 50))
                    surface.blit(nope_txt, (ci_x, y + 36))

            y += item_h + 4

        # Scroll indicators
        if scroll_offset > 0:
            pygame.draw.polygon(surface, (180, 180, 200), [
                (SCREEN_WIDTH // 2 - 10, 76), (SCREEN_WIDTH // 2 + 10, 76), (SCREEN_WIDTH // 2, 70)])
        if scroll_offset + visible_items < len(shop_items):
            arrow_y = y - 2
            pygame.draw.polygon(surface, (180, 180, 200), [
                (SCREEN_WIDTH // 2 - 10, arrow_y), (SCREEN_WIDTH // 2 + 10, arrow_y),
                (SCREEN_WIDTH // 2, arrow_y + 8)])

        # Continue button
        is_continue = selection == len(shop_items)
        btn_y = min(y + 10, SCREEN_HEIGHT - 75)
        btn_rect = pygame.Rect(SCREEN_WIDTH // 2 - 110, btn_y, 220, 40)
        if is_continue:
            pygame.draw.rect(surface, (20, 80, 30), btn_rect, border_radius=10)
            pygame.draw.rect(surface, (80, 255, 80), btn_rect, 3, border_radius=10)
            btn_txt = self.font_medium.render("Continuer →", True, (80, 255, 80))
        else:
            pygame.draw.rect(surface, (25, 25, 35), btn_rect, border_radius=10)
            pygame.draw.rect(surface, (80, 80, 100), btn_rect, 2, border_radius=10)
            btn_txt = self.font_medium.render("Continuer →", True, (100, 100, 120))
        surface.blit(btn_txt, (SCREEN_WIDTH // 2 - btn_txt.get_width() // 2, btn_y + 6))

        # Instructions bar at bottom
        instr_bg = pygame.Rect(0, SCREEN_HEIGHT - 30, SCREEN_WIDTH, 30)
        pygame.draw.rect(surface, (15, 10, 30), instr_bg)
        instr = self.font_small.render("↑↓: Naviguer | Entrée: Acheter | Échap: Passer", True, (100, 90, 130))
        surface.blit(instr, (SCREEN_WIDTH // 2 - instr.get_width() // 2, SCREEN_HEIGHT - 26))
