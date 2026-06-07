"""Generate all game sound effects as WAV files using pygame/numpy-free synthesis."""
import struct
import wave
import math
import os

SOUND_DIR = os.path.join(os.path.dirname(__file__), "assets", "sounds", "sfx")
os.makedirs(SOUND_DIR, exist_ok=True)

SAMPLE_RATE = 22050


def save_wav(filename, samples, rate=SAMPLE_RATE):
    path = os.path.join(SOUND_DIR, filename)
    with wave.open(path, "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        for s in samples:
            s = max(-32767, min(32767, int(s * 32767)))
            f.writeframes(struct.pack("<h", s))
    print(f"  Created {filename}")


def sine(freq, duration, volume=0.5):
    samples = []
    n = int(SAMPLE_RATE * duration)
    for i in range(n):
        t = i / SAMPLE_RATE
        fade = min(1, (n - i) / (n * 0.2))  # fade out last 20%
        samples.append(volume * fade * math.sin(2 * math.pi * freq * t))
    return samples


def square(freq, duration, volume=0.3):
    samples = []
    n = int(SAMPLE_RATE * duration)
    for i in range(n):
        t = i / SAMPLE_RATE
        fade = min(1, (n - i) / (n * 0.15))
        val = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
        samples.append(volume * fade * val)
    return samples


def noise(duration, volume=0.3):
    import random
    samples = []
    n = int(SAMPLE_RATE * duration)
    rng = random.Random(42)
    for i in range(n):
        fade = min(1, (n - i) / (n * 0.3))
        samples.append(volume * fade * (rng.random() * 2 - 1))
    return samples


def pitch_bend(start_freq, end_freq, duration, volume=0.5):
    samples = []
    n = int(SAMPLE_RATE * duration)
    for i in range(n):
        t = i / SAMPLE_RATE
        p = i / n
        freq = start_freq + (end_freq - start_freq) * p
        fade = min(1, min(i / (n * 0.05), (n - i) / (n * 0.1)))
        samples.append(volume * fade * math.sin(2 * math.pi * freq * t))
    return samples


print("Generating sound effects...")

# Jump - ascending pitch bend
save_wav("jump.wav", pitch_bend(250, 600, 0.2, 0.4))

# Coin - two bright notes
coin = sine(988, 0.07, 0.4) + sine(1319, 0.12, 0.4)
save_wav("coin.wav", coin)

# Stomp - short thud
stomp = pitch_bend(200, 80, 0.12, 0.5)
save_wav("stomp.wav", stomp)

# Hurt - descending buzz
hurt = pitch_bend(500, 150, 0.3, 0.35)
for i in range(len(hurt)):
    hurt[i] *= (1.0 if (i // 400) % 2 == 0 else 0.5)
save_wav("hurt.wav", hurt)

# Inhale - white noise whoosh
inhale = noise(0.4, 0.25)
# Add pitch filter
for i in range(len(inhale)):
    p = i / len(inhale)
    inhale[i] *= (0.5 + 0.5 * math.sin(p * math.pi))
save_wav("inhale.wav", inhale)

# Brick break - crunch
brick = noise(0.15, 0.5)
for i in range(len(brick)):
    t = i / SAMPLE_RATE
    brick[i] += 0.3 * math.sin(2 * math.pi * 120 * t) * max(0, 1 - i / len(brick))
save_wav("brick_break.wav", brick)

# Heal - ascending chime
heal = sine(523, 0.1, 0.3) + sine(659, 0.1, 0.3) + sine(784, 0.15, 0.3)
save_wav("heal.wav", heal)

# Star - magical sparkle
star = []
for note in [523, 659, 784, 1047]:
    star += sine(note, 0.1, 0.3)
save_wav("star.wav", star)

# Clear - victory fanfare
clear = []
for note in [523, 659, 784, 1047, 1047]:
    clear += sine(note, 0.15, 0.35)
save_wav("clear.wav", clear)

# Menu select
select = sine(700, 0.05, 0.3) + sine(900, 0.08, 0.3)
save_wav("select.wav", select)

# Death
death = pitch_bend(600, 100, 0.6, 0.4)
save_wav("death.wav", death)

# Power up
powerup = []
for note in [400, 500, 600, 800, 1000]:
    powerup += sine(note, 0.06, 0.35)
save_wav("powerup.wav", powerup)

# Dash - quick whoosh
dash = pitch_bend(800, 400, 0.15, 0.3)
for i in range(len(dash)):
    dash[i] += noise(0.15, 0.15)[i] * 0.5
save_wav("dash.wav", dash)

# Checkpoint - cheerful ding
checkpoint = sine(880, 0.08, 0.3) + sine(1100, 0.08, 0.3) + sine(1320, 0.15, 0.35)
save_wav("checkpoint.wav", checkpoint)

# Combo - escalating tones
combo = sine(600, 0.05, 0.3) + sine(800, 0.05, 0.3) + sine(1000, 0.08, 0.35)
save_wav("combo.wav", combo)

# Wall jump - quick spring
wall_jump = pitch_bend(300, 700, 0.12, 0.35)
save_wav("wall_jump.wav", wall_jump)

# Boss defeat - dramatic fanfare
boss_defeat = []
for note in [400, 500, 600, 800, 1000, 1200, 1400]:
    boss_defeat += sine(note, 0.12, 0.4)
save_wav("boss_defeat.wav", boss_defeat)

# Level start - upbeat jingle
level_start = []
for note in [523, 587, 659, 784, 880]:
    level_start += sine(note, 0.06, 0.3)
level_start += sine(1047, 0.15, 0.35)
save_wav("level_start.wav", level_start)

# Purchase - cash register ding
purchase = sine(1200, 0.05, 0.3) + sine(1500, 0.05, 0.3) + sine(1800, 0.1, 0.35)
save_wav("purchase.wav", purchase)

# Double jump - quick flutter
double_jump = pitch_bend(400, 800, 0.1, 0.3)
for i in range(len(double_jump)):
    double_jump[i] *= 0.7 + 0.3 * math.sin(i / 10)
save_wav("double_jump.wav", double_jump)

print("Done! All sounds generated.")
