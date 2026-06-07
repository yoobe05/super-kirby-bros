# Super Kirby Bros: Dreamland Plumber

Jeu de plateforme 2D développé avec Python et Pygame, inspiré des univers de Kirby et Mario.

## Prérequis

- **Python 3.10+** (testé avec Python 3.12)
- **Pygame 2.5+**

## Installation et lancement

```bash
# 1. Cloner le dépôt
git clone https://github.com/waeladawi/super-kirby-bros.git
cd super-kirby-bros

# 2. (Optionnel) Créer un environnement virtuel
python -m venv .venv
# Windows :
.venv\Scripts\activate
# Linux/Mac :
source .venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Générer les effets sonores (optionnel mais recommandé)
python generate_sounds.py

# 5. Lancer le jeu
python main.py
```

## Contrôles

| Action | Touche |
|--------|--------|
| Se déplacer | Flèches directionnelles / ZQSD |
| Sauter / Voler / Wall Jump | Espace |
| Aspirer / Attaquer / Pouvoir | E |
| Dash (esquive rapide) | A |
| Courir | Shift |
| S'accroupir | Bas / S |
| Pause | Échap / P |

## Contenu du jeu

- **3 Mondes** (Plaines de l'Aube, Désert des Mirages, Océan de Corail) x 4 niveaux = **12 niveaux**
- **8 types d'ennemis** (Goomba, Koopa, Piranha, Pokey, Dry Bones, Cheep Cheep, Blooper, Bullet Bill) + **3 boss**
- **3 pouvoirs de copie** : Feu, Carapace, Épines
- **8 améliorations** achetables en boutique (Double Saut, Aimant à Pièces, Vitesse+, Vie+, Vol+, etc.)
- **Système de sauvegarde** automatique de la progression
- **Étoiles de performance** (1 à 3 étoiles par niveau selon le temps)

## Mécaniques de gameplay

- **Aspiration** (E) : Aspire les ennemis proches. Un ennemi avalé peut être recraché comme projectile étoile.
- **Vol** : Appuyer sur Espace en l'air permet 4 battements d'ailes.
- **Pouvoirs** : Aspirer certains ennemis donne un pouvoir (Feu via Piranha, Carapace via Koopa, Épines via Pokey).
- **Wall Slide / Wall Jump** : Glisser le long des murs et rebondir.
- **Dash** (A) : Esquive rapide avec invincibilité temporaire.
- **Double Saut** : Disponible après achat en boutique.
- **Coyote Time** : Quelques frames de grâce après avoir quitté une plateforme.
- **Jump Buffer** : Appuyer sur saut juste avant d'atterrir déclenche le saut automatiquement.
- **Combo System** : Enchaîner les éliminations augmente le multiplicateur de points.
- **Coin Magnet** : Les pièces proches sont attirées vers le joueur.
- **Checkpoints** : Points de sauvegarde dans chaque niveau.
- **IA adaptative (DDA)** : La difficulté s'ajuste dynamiquement selon les performances du joueur.

## Architecture du projet

```
Game/
├── main.py                # Point d'entrée — ouvre la fenêtre Pygame, boucle principale
├── settings.py            # Constantes globales (physique, couleurs, config mondes)
├── requirements.txt       # Dépendances Python
├── generate_sounds.py     # Génération procédurale des 20 effets sonores (.wav)
├── README.md
├── assets/
│   ├── sprites/
│   │   ├── kirby/         # Spritesheet de Kirby (kirby_sheet.png)
│   │   └── enemies/       # Spritesheet ennemis (mushroom_sheet.png)
│   ├── sounds/
│   │   ├── sfx/           # Effets sonores générés (.wav)
│   │   └── music/         # Musiques de fond (.ogg, optionnel)
│   └── tiles/             # Backgrounds de monde (optionnel)
└── src/
    ├── __init__.py
    ├── game_manager.py    # Orchestrateur : états, collisions, transitions, boutique
    ├── player.py          # Classe Player (Kirby) + Projectile — mouvements, pouvoirs
    ├── enemy.py           # 8 types d'ennemis + Boss + IA + projectiles ennemis
    ├── level.py           # Génération procédurale des niveaux (10 types de sections)
    ├── camera.py          # Caméra smooth avec look-ahead et screen shake
    ├── physics.py         # Gravité, collisions AABB avec résolution float-precision
    ├── particles.py       # Système de particules (15+ effets) + texte flottant
    ├── ui.py              # HUD, menus, boutique, écrans (pause, game over, victoire)
    ├── dda.py             # Dynamic Difficulty Adjustment
    ├── audio_manager.py   # Gestion audio (SFX + musique) avec fallback gracieux
    ├── sprite_loader.py   # Chargement et découpage des spritesheets
    └── save_manager.py    # Sauvegarde/chargement de la progression (JSON)
```

## Rendu graphique

Le jeu utilise un **rendu hybride** :
- **Sprites PNG** : Spritesheets pour Kirby et certains ennemis (chargés depuis `assets/sprites/`)
- **Rendu procédural** : Tous les éléments sont dessinables via les primitives Pygame (formes géométriques, ellipses, polygones) comme fallback — le jeu fonctionne même sans fichiers image.
- **Tuiles de terrain** : Ground, grass, brick, question blocks, pipes, plateformes, eau, sable, corail, buissons, fleurs — tous rendus procéduralement avec textures et ombres.
- **Effets visuels** : Particules (20+ types), screen shake, slow motion, flash d'écran, trails de dash, arrière-plans parallaxe (montagnes + nuages).

## Effets sonores

Les 20 effets sonores sont générés procéduralement via `generate_sounds.py` (synthèse WAV pure Python, sans dépendance externe) :
jump, coin, stomp, hurt, inhale, brick_break, heal, star, clear, select, death, powerup, dash, checkpoint, combo, wall_jump, boss_defeat, level_start, purchase, double_jump.

## Sources et outils

- **Moteur** : Pygame 2.5+
- **Langage** : Python 3.10+
- **Assets graphiques** : Dessinés procéduralement + spritesheets PNG
- **Assets sonores** : Générés procéduralement (synthèse WAV)
- **Développement** : Claude (Anthropic) utilisé comme assistant de développement
