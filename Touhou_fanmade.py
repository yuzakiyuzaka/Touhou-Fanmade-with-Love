import pygame
import math
from enum import Enum


class GameState(Enum):
    MENU = 1
    PLAYING = 2


def init(setting):
    pygame.init()
    screen = pygame.display.set_mode((setting["width"], setting["height"]))
    pygame.display.set_caption("Touhou fanmade with love")
    clock = pygame.time.Clock()
    return screen, clock


class Player():
    """Store the player's position, movement, health, and shooting state."""

    def __init__(self, x: int, y: int, sprite):
        """Create a player at the given position with default combat settings."""

        self.x = x
        self.y = y
        self.speed = 6
        self.health = 3
        self.shoot_time = 0.1
        self.last_shot_time = 0
        self.bullet_speed = 15
        self.last_hit_time = 0
        self.invulnerability_time = 1.0
        self.sprite = sprite
        self.hitbox_radius = 10
        self.hitbox_offset_x = 45
        self.hitbox_offset_y = 56
        self.hitbox_surface = pygame.Surface((20, 20), pygame.SRCALPHA)
        pygame.draw.circle(self.hitbox_surface, (0, 0, 255, 200), (10, 10), self.hitbox_radius)
        self.shoot_ready_time = 0


class Boss():
    """Store the boss's position, health, phase, and firing settings."""

    def __init__(self, x: int, y: int, speed: int, hitbox, health, shoot_time: float, sprite):
        """Create a boss at the given position with its combat attributes."""

        self.x = x
        self.y = y
        self.speed = speed
        self.health = health
        self.shoot_time = shoot_time
        self.last_shot_time = 0
        self.sprite = sprite
        self.phase = 1
        self.shoot_ready_time = 0


class Bullet:
    """Represent a moving projectile and its collision hitbox."""

    def __init__(self, x, y, dx, dy, speed, sprite):
        """Create a bullet with a position, direction, speed, and image."""

        self.x = x
        self.y = y
        self.dx = dx
        self.dy = dy
        self.speed = speed
        self.hitbox = 8
        self.sprite = sprite


def update_player(player, key):
    """Move the player from held keys and keep it inside the screen."""

    if key[pygame.K_LEFT] or key[pygame.K_a]:
        player.x -= player.speed

    if key[pygame.K_RIGHT] or key[pygame.K_d]:
        player.x += player.speed

    if key[pygame.K_UP] or key[pygame.K_w]:
        player.y -= player.speed

    if key[pygame.K_DOWN] or key[pygame.K_s]:
        player.y += player.speed

    if player.x < 0:
        player.x = 0

    if player.x > 1770:
        player.x = 1770

    if player.y < 0:
        player.y = 0

    if player.y > 950:
        player.y = 950


def spawn_bullet(bullets, x, y, dx, dy, speed, sprite):
    """Create a bullet and add it to the supplied bullet list."""

    bullet = Bullet(x, y, dx, dy, speed, sprite)

    bullets.append(bullet)


def update_bullets(bullets, setting):
    """Move every bullet and remove projectiles that leave the screen."""

    for bullet in bullets[:]:

        bullet.x += bullet.dx * bullet.speed
        bullet.y += bullet.dy * bullet.speed

        if (
            bullet.x < -bullet.hitbox
            or bullet.x > setting["width"] + bullet.hitbox
            or bullet.y < -bullet.hitbox
            or bullet.y > setting["height"] + bullet.hitbox
        ):
            bullets.remove(bullet)


def spread_pattern(boss, boss_bullets, bullet_image):
    """Spawn a fan-shaped spread of bullets downward from the boss."""

    angles = [-60, -52, -45, -37, -30, -22, -15, -8, 0, 8, 15, 22, 30, 37, 45, 52, 60]
    for angle in angles:
        radians = math.radians(angle)
        dx = math.sin(radians)
        dy = math.cos(radians)
        spawn_bullet(boss_bullets, boss.x + 89 / 2, boss.y + 112, dx, dy, 15, bullet_image)


def circle_pattern(boss, boss_bullets, bullet_image):
    """Spawn a circular ring of bullets around the boss."""

    bullet_count = 45
    for i in range(bullet_count):
        angle = (360 / bullet_count) * i
        radians = math.radians(angle)
        dx = math.cos(radians)
        dy = math.sin(radians)
        spawn_bullet(boss_bullets, boss.x + 89 / 2, boss.y + 112 / 2, dx, dy, 15, bullet_image)


def aimed_pattern(boss, player, boss_bullets, bullet_image):
    """Spawn a spread aimed generally toward the player's current position."""

    start_x = boss.x + 89 / 2
    start_y = boss.y + 112 / 2
    target_x = player.x + 89 / 2
    target_y = player.y + 112 / 2
    angle = math.atan2(target_y - start_y, target_x - start_x)
    for offset in [-60, -52, -45, -37, -30, -22, -15, -8, 0, 8, 15, 22, 30, 37, 45, 52, 60]:
        bullet_angle = angle + math.radians(offset)
        dx = math.cos(bullet_angle)
        dy = math.sin(bullet_angle)
        spawn_bullet(boss_bullets, boss.x + 89 / 2, boss.y + 112 / 2, dx, dy, 15, bullet_image)


def boss_shoot(boss, player, boss_bullets, boss_bullet_1, boss_bullet_2, boss_bullet_3):
    """Update the boss phase and fire the appropriate pattern on schedule."""

    current_time = pygame.time.get_ticks() / 1000
    if boss.health > 1200:
        new_phase = 1
    elif boss.health > 500:
        new_phase = 2
    else:
        new_phase = 3
    if new_phase != boss.phase:
        boss.phase = new_phase
        boss.shoot_ready_time = current_time + 2.0
    if current_time < boss.shoot_ready_time:
        return
    if current_time - boss.last_shot_time >= boss.shoot_time:
        if boss.phase == 1:
            spread_pattern(boss, boss_bullets, boss_bullet_1)
        elif boss.phase == 2:
            circle_pattern(boss, boss_bullets, boss_bullet_2)
        else:
            aimed_pattern(boss, player, boss_bullets, boss_bullet_3)
        boss.last_shot_time = current_time


def player_shoot(player, player_bullets, player_bullet):
    """Fire a five-arc player volley when the player's fire cooldown expires."""

    current_time = pygame.time.get_ticks() / 1000

    if current_time < player.shoot_ready_time:
        return

    if current_time - player.last_shot_time >= player.shoot_time:

        center_x = player.x + player.sprite.get_width() / 2
        start_y = player.y + 10

        spawn_bullet(player_bullets, center_x - 20, start_y, -0.2, -1, player.bullet_speed, player_bullet)
        spawn_bullet(player_bullets, center_x - 10, start_y, 0, -1, player.bullet_speed, player_bullet)
        spawn_bullet(player_bullets, center_x + 10, start_y, 0, -1, player.bullet_speed, player_bullet)
        spawn_bullet(player_bullets, center_x + 20, start_y, 0.2, -1, player.bullet_speed, player_bullet)

        player.last_shot_time = current_time


def check_hit_boss(bullet, target):
    """Check whether a circular bullet hits a rectangular boss area."""

    closest_x = max(target.left, min(bullet.x, target.right))

    closest_y = max(target.top, min(bullet.y, target.bottom))

    distance_x = bullet.x - closest_x
    distance_y = bullet.y - closest_y

    return (distance_x ** 2 + distance_y ** 2) <= bullet.hitbox ** 2


def get_player_hitbox(player):
    """Calculate the current center coordinates of the player's hitbox."""

    center_x = player.x + player.hitbox_offset_x
    center_y = player.y + player.hitbox_offset_y

    return center_x, center_y


def check_hit_player(x1, y1, radius1, x2, y2, radius2):
    """Return whether two circular hitboxes overlap."""

    distance_x = x1 - x2
    distance_y = y1 - y2

    distance_squared = distance_x ** 2 + distance_y ** 2

    return distance_squared <= (radius1 + radius2) ** 2


def check_collisions(player, boss, player_bullets, boss_bullets):
    """Resolve player and boss bullet collisions and apply damage."""

    current_time = pygame.time.get_ticks() / 1000

    player_center_x, player_center_y = get_player_hitbox(player)

    boss_rect = pygame.Rect(boss.x, boss.y, boss.sprite.get_width(), boss.sprite.get_height())

    for bullet in boss_bullets[:]:

        if check_hit_player(bullet.x, bullet.y, bullet.hitbox, player_center_x, player_center_y, player.hitbox_radius):

            boss_bullets.remove(bullet)

            if (current_time - player.last_hit_time >= player.invulnerability_time):

                player.health -= 1
                player.last_hit_time = current_time

    for bullet in player_bullets[:]:

        if check_hit_boss(bullet, boss_rect):

            player_bullets.remove(bullet)

            boss.health -= 3

            if boss.health < 0:
                boss.health = 0


def draw_player(screen, player):
    """Draw the player, including a blinking effect during invulnerability."""

    current_time = pygame.time.get_ticks() / 1000
    elapsed_since_hit = current_time - player.last_hit_time
    if elapsed_since_hit >= player.invulnerability_time or int(elapsed_since_hit * 10) % 2 == 0:
        screen.blit(player.sprite, (player.x, player.y))
    center_x, center_y = get_player_hitbox(player)
    screen.blit(player.hitbox_surface, (center_x - 10, center_y - 10))


def draw_boss(screen, boss):
    """Draw the boss sprite at its current position."""

    screen.blit(boss.sprite, (boss.x, boss.y))


def draw_bullets(screen, bullets):
    """Draw every bullet in a supplied list at its current position."""

    for bullet in bullets:
        screen.blit(bullet.sprite, (bullet.x - bullet.sprite.get_width(), bullet.y - bullet.sprite.get_height()))


def draw_hp_bar(screen, boss):
    """Draw the boss's remaining health in the top health bar."""

    max_health = 2000
    bar_width = 1200
    bar_height = 20
    pygame.draw.rect(screen, (39, 44, 4), (50, 30, bar_width, bar_height))
    health_width = int((boss.health / max_health) * bar_width)
    pygame.draw.rect(screen, (204, 229, 16), (50, 30, health_width, bar_height))
    pygame.draw.rect(screen, (255, 255, 255), (50, 30, bar_width, bar_height), 2)


def draw_player_lives(screen, player, player_live):
    """Draw one heart icon for each of the player's remaining lives."""

    for i in range(player.health):

        x = 1600 + i * 45
        y = 30

        screen.blit(player_live, (x, y))


def draw(screen, player, boss, player_bullets, boss_bullets, player_live):
    """Render all gameplay entities and interface elements."""

    draw_player(screen, player)
    draw_boss(screen, boss)
    draw_bullets(screen, player_bullets)
    draw_bullets(screen, boss_bullets)
    draw_hp_bar(screen, boss)
    draw_player_lives(screen, player, player_live)


def load_images():
    """Load and scale all sprites, then return them in game-use order."""

    player_image = pygame.image.load("images/reimu.png").convert_alpha()
    player_image = pygame.transform.scale(player_image, (90, 112))
    boss_image = pygame.image.load("images/remilia.png").convert_alpha()
    boss_image = pygame.transform.scale(boss_image, (100, 122))
    player_bullet = pygame.image.load("images/bullets/reimu_1.png").convert_alpha()
    player_bullet = pygame.transform.scale(player_bullet, (20, 40))
    boss_bullet_1 = pygame.image.load("images/bullets/remilia_1.png").convert_alpha()
    boss_bullet_1 = pygame.transform.scale(boss_bullet_1, (20, 20))
    boss_bullet_2 = pygame.image.load("images/bullets/remilia_2.png").convert_alpha()
    boss_bullet_2 = pygame.transform.scale(boss_bullet_2, (20, 40))
    boss_bullet_3 = pygame.image.load("images/bullets/remilia_3.png").convert_alpha()
    boss_bullet_3 = pygame.transform.scale(boss_bullet_3, (15, 25))
    player_live = pygame.image.load("images/heart.png").convert_alpha()
    player_live = pygame.transform.scale(player_live, (80, 80))
    return player_image, boss_image, player_bullet, boss_bullet_1, boss_bullet_2, boss_bullet_3, player_live


def play_music(filename, muted):
    """Load and loop a soundtrack, applying the requested mute state."""

    pygame.mixer.music.load(filename)
    if muted:
        pygame.mixer.music.set_volume(0)
    else:
        pygame.mixer.music.set_volume(0.3)
    pygame.mixer.music.play(-1)


def menu(screen):
    """Draw the title menu and return clickable start and quit rectangles."""

    title_font = pygame.font.Font(None, 100)
    button_font = pygame.font.Font(None, 55)
    title_text = title_font.render("TOUHOU", True, (220, 180, 255))
    start_text = button_font.render("START", True, (255, 255, 255))
    quit_text = button_font.render("QUIT", True, (255, 255, 255))
    title_rect = title_text.get_rect(center=(900, 300))
    start_rect = start_text.get_rect(center=(900, 500))
    quit_rect = quit_text.get_rect(center=(900, 590))
    screen.blit(title_text, title_rect)
    screen.blit(start_text, start_rect)
    screen.blit(quit_text, quit_rect)
    return start_rect, quit_rect


def draw_mute_button(screen, muted):
    """Draw the music toggle label and return its clickable rectangle."""

    font = pygame.font.Font(None, 30)
    if muted:
        text = font.render("MUSIC OFF", True, (255, 100, 100))
    else:
        text = font.render("MUSIC ON", True, (255, 255, 255))
    button_rect = text.get_rect(bottomright=(1760, 970))
    screen.blit(text, button_rect)
    return button_rect


def reset_game(player_image, boss_image):
    """Create a fresh player, boss, and pair of bullet lists."""

    player = Player(870, 850, player_image)
    boss = Boss(860, 100, 0, 80, 2000, 0.2, boss_image)
    player_bullets = []
    boss_bullets = []
    return player, boss, player_bullets, boss_bullets


def main():
    """Run initialization, event handling, updates, rendering, and cleanup."""

    setting = {"width": 1800, "height": 1000, "background_color": (45, 37, 46), "fps": 60}
    screen, clock = init(setting)
    player_image, boss_image, player_bullet, boss_bullet_1, boss_bullet_2, boss_bullet_3, player_live = load_images()
    player, boss, player_bullets, boss_bullets = reset_game(player_image, boss_image)
    game_state = GameState.MENU
    running = True
    game_over = False
    game_result = ""
    music_muted = False
    play_music("soundtrack/menu.mp3", music_muted)

    start_rect = pygame.Rect(0, 0, 0, 0)
    quit_rect = pygame.Rect(0, 0, 0, 0)
    mute_rect = pygame.Rect(0, 0, 0, 0)
    back_rect = pygame.Rect(0, 0, 0, 0)

    while running:
        # Handle window, keyboard, and mouse input.
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if game_state == GameState.MENU:
                    if event.key == pygame.K_RETURN:
                        player, boss, player_bullets, boss_bullets = reset_game(player_image, boss_image)
                        game_over = False
                        game_result = ""
                        current_time = pygame.time.get_ticks() / 1000
                        player.shoot_ready_time = current_time + 3
                        boss.shoot_ready_time = current_time + 3
                        game_state = GameState.PLAYING
                        play_music("soundtrack/game.mp3", music_muted)
                    elif event.key == pygame.K_ESCAPE:
                        running = False
                elif game_state == GameState.PLAYING:
                    if event.key == pygame.K_ESCAPE:
                        game_state = GameState.MENU
                        game_over = False
                        game_result = ""
                        play_music("soundtrack/menu.mp3", music_muted)
                    elif game_over and event.key == pygame.K_RETURN:
                        game_state = GameState.MENU
                        game_over = False
                        game_result = ""
                        play_music("soundtrack/menu.mp3", music_muted)

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    if mute_rect.collidepoint(event.pos):
                        music_muted = not music_muted
                        if music_muted:
                            pygame.mixer.music.set_volume(0)
                        else:
                            pygame.mixer.music.set_volume(0.5)
                    if game_state == GameState.MENU:
                        if start_rect.collidepoint(event.pos):
                            player, boss, player_bullets, boss_bullets = reset_game(player_image, boss_image)
                            game_over = False
                            game_result = ""
                            current_time = pygame.time.get_ticks() / 1000
                            player.shoot_ready_time = current_time + 3
                            boss.shoot_ready_time = current_time + 3
                            game_state = GameState.PLAYING
                            play_music("soundtrack/game.mp3", music_muted)
                        elif quit_rect.collidepoint(event.pos):
                            running = False
                    if game_state == GameState.PLAYING and game_over:
                        if back_rect.collidepoint(event.pos):
                            game_state = GameState.MENU
                            game_over = False
                            game_result = ""
                            player_bullets = []
                            boss_bullets = []
                            play_music("soundtrack/menu.mp3", music_muted)

        # Update and render the menu or active game state.
        if game_state == GameState.MENU:
            screen.fill(setting["background_color"])
            start_rect, quit_rect = menu(screen)
            mute_rect = draw_mute_button(screen, music_muted)
        elif game_state == GameState.PLAYING:
            key = pygame.key.get_pressed()
            if not game_over:
                update_player(player, key)
                player_shoot(player, player_bullets, player_bullet)
                boss_shoot(boss, player, boss_bullets, boss_bullet_1, boss_bullet_2, boss_bullet_3)
                update_bullets(player_bullets, setting)
                update_bullets(boss_bullets, setting)
                check_collisions(player, boss, player_bullets, boss_bullets)
                if player.health <= 0:
                    game_over = True
                    game_result = "Game Over"
                elif boss.health <= 0:
                    game_over = True
                    game_result = "Game Won"

            if game_over:
                screen.fill((132, 38, 40))
                font = pygame.font.Font(None, 100)
                text = font.render(game_result, True, (255, 255, 255))
                text_rect = text.get_rect(center=(setting["width"] // 2, setting["height"] // 2))

                button_font = pygame.font.Font(None, 50)
                button_text = button_font.render("BACK TO MENU", True, (255,255,255))
                back_rect = button_text.get_rect(center=(setting["width"] // 2, 600))
                screen.blit(text, text_rect)
                screen.blit(button_text, back_rect)

            else:
                screen.fill(setting["background_color"])
                draw(screen, player, boss, player_bullets, boss_bullets, player_live)

            mute_rect = draw_mute_button(screen, music_muted)

        pygame.display.flip()
        clock.tick(setting["fps"])

    pygame.quit()


if __name__ == "__main__":
    main()
