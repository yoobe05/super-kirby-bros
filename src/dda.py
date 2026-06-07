from settings import DDA_MIN, DDA_MAX, DDA_THREAT_RATIO


class DDAManager:
    """Dynamic Difficulty Adjustment - tracks player mastery index (IMJ 0-100)."""

    def __init__(self):
        self.imj = 50
        self.damage_taken = 0
        self.enemies_killed = 0
        self.deaths = 0
        self.level_time = 0
        self.coins_collected = 0
        self._update_timer = 0

    def record_damage(self):
        self.damage_taken += 1
        self._adjust(-5)

    def record_kill(self):
        self.enemies_killed += 1
        self._adjust(3)

    def record_death(self):
        self.deaths += 1
        self._adjust(-15)

    def record_coin(self):
        self.coins_collected += 1
        self._adjust(1)

    def _adjust(self, amount):
        self.imj = max(DDA_MIN, min(DDA_MAX, self.imj + amount))

    def update(self):
        self._update_timer += 1
        if self._update_timer >= 300:  # every 5 seconds
            # drift toward 50 slowly
            if self.imj > 55:
                self._adjust(-1)
            elif self.imj < 45:
                self._adjust(1)
            self._update_timer = 0

    def get_enemy_speed_mult(self):
        """Higher IMJ = faster enemies."""
        return 0.7 + (self.imj / 100) * 0.6  # 0.7x to 1.3x

    def get_enemy_aggression(self):
        """Returns 'low', 'medium', or 'high'."""
        if self.imj < 35:
            return "low"
        elif self.imj < 65:
            return "medium"
        return "high"

    def get_threat_level(self):
        return self.imj * DDA_THREAT_RATIO / 100

    def reset_level_stats(self):
        self.damage_taken = 0
        self.enemies_killed = 0
        self.level_time = 0
        self.coins_collected = 0
