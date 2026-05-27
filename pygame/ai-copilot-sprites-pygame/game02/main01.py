import pygame
import sys
import random

# Initialize
pygame.init()
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Surreal Platformer")
clock = pygame.time.Clock()

# Colors
WHITE = (255, 255, 255)
SKY = (135, 206, 235)
GROUND = (50, 205, 50)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)

# Player
player_size = (40, 60)
player = pygame.Rect(100, HEIGHT - 100, *player_size)
player_vel = pygame.Vector2(0, 0)
GRAVITY = 0.5
JUMP_STRENGTH = -10
on_ground = False

# Platforms
platforms = [
    pygame.Rect(0, HEIGHT - 40, WIDTH, 40),
    pygame.Rect(200, 450, 120, 20),
    pygame.Rect(400, 350, 120, 20),
    pygame.Rect(600, 250, 120, 20),
]

# Items
items = [
    pygame.Rect(220, 420, 20, 20),
    pygame.Rect(420, 320, 20, 20),
    pygame.Rect(620, 220, 20, 20),
]

# Enemies
enemies = [
    pygame.Rect(300, HEIGHT - 60, 40, 40),
]

enemy_dir = [1]

# Fonts
font = pygame.font.SysFont(None, 36)
score = 0

# Game loop
while True:
    screen.fill(SKY)

    # Events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    # Movement
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT]:
        player.x -= 5
    if keys[pygame.K_RIGHT]:
        player.x += 5
    if keys[pygame.K_SPACE] and on_ground:
        player_vel.y = JUMP_STRENGTH

    # Gravity
    player_vel.y += GRAVITY
    player.y += player_vel.y

    # Collision
    on_ground = False
    for plat in platforms:
        if player.colliderect(plat) and player_vel.y > 0:
            player.bottom = plat.top
            player_vel.y = 0
            on_ground = True

    # Enemy movement
    for i, enemy in enumerate(enemies):
        enemy.x += enemy_dir[i] * 2
        if enemy.left < 0 or enemy.right > WIDTH:
            enemy_dir[i] *= -1
        if player.colliderect(enemy):
            score = max(0, score - 1)

    # Item collection
    for item in items[:]:
        if player.colliderect(item):
            items.remove(item)
            score += 1

    # Draw platforms
    for plat in platforms:
        pygame.draw.rect(screen, GROUND, plat)

    # Draw player
    pygame.draw.rect(screen, WHITE, player)

    # Draw items
    for item in items:
        pygame.draw.rect(screen, YELLOW, item)

    # Draw enemies
    for enemy in enemies:
        pygame.draw.rect(screen, RED, enemy)

    # Draw score
    score_text = font.render(f"Score: {score}", True, (0, 0, 0))
    screen.blit(score_text, (10, 10))

    pygame.display.flip()
    clock.tick(60)