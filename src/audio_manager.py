import pygame
import os

SOUND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "sounds")


class AudioManager:
    def __init__(self):
        self.sounds = {}
        self.music_volume = 0.5
        self.sfx_volume = 0.7
        self._load_sounds()

    def _load_sounds(self):
        sfx_dir = os.path.join(SOUND_DIR, "sfx")
        if not os.path.exists(sfx_dir):
            return
        for f in os.listdir(sfx_dir):
            if f.endswith(".wav"):
                name = os.path.splitext(f)[0]
                try:
                    self.sounds[name] = pygame.mixer.Sound(os.path.join(sfx_dir, f))
                    self.sounds[name].set_volume(self.sfx_volume)
                except Exception:
                    pass

    def play_sfx(self, name):
        if name in self.sounds:
            self.sounds[name].play()

    def play_music(self, world_num):
        music_dir = os.path.join(SOUND_DIR, "music")
        candidates = [
            os.path.join(music_dir, f"world{world_num}.ogg"),
            os.path.join(music_dir, f"world{world_num}.mp3"),
        ]
        for path in candidates:
            if os.path.exists(path):
                try:
                    pygame.mixer.music.load(path)
                    pygame.mixer.music.set_volume(self.music_volume)
                    pygame.mixer.music.play(-1)
                except Exception:
                    pass
                return

    def stop_music(self):
        pygame.mixer.music.stop()

    def pause_music(self):
        pygame.mixer.music.pause()

    def unpause_music(self):
        pygame.mixer.music.unpause()
