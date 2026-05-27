import pygame
import sys
import random

# Init
pygame.init()
WIDTH, HEIGHT = 960, 540
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Feet of Fury")
clock = pygame.time.Clock()

# Assets (placeholder colors)
WHITE = (255, 255, 255)
SKY = (180, 220, 255)
GRASS = (50, 200, 50)
RED = (255, 80, 80)
YELLOW = (255, 255, 100)
PURPLE = (180, 100, 255)
BLACK = (0, 0, 0)

# Fonts & Sounds
font = pygame.font.SysFont("Comic Sans MS", 32)

# Dummy sound class to avoid errors
class DummySound:
    def play(self): pass

jump_sound = DummySound()

# Player
player = pygame.Rect(100, HEIGHT - 150, 40, 60)
vel = pygame.Vector2(0, 0)
GRAVITY = 0.6
JUMP = -12
double_jump_used = False
on_ground = False
lives = 3
score = 0

# Platforms
platforms = [
    pygame.Rect(0, HEIGHT - 40, WIDTH, 40),
    pygame.Rect(200, 420, 120, 20),
    pygame.Rect(400, 320, 120, 20),
    pygame.Rect(600, 220, 120, 20),
]
moving_platform = pygame.Rect(300, 150, 100, 20)
move_dir = 1

# Items
items = [
    pygame.Rect(220, 390, 20, 20),
    pygame.Rect(420, 290, 20, 20),
    pygame.Rect(620, 190, 20, 20),
]

# Enemies
enemies = [
    pygame.Rect(500, HEIGHT - 80, 40, 40),
]
enemy_dir = [1]

# Particles
particles = []

def spawn_particles(x, y, color):
    for _ in range(10):
        particles.append([x, y, random.randint(-3, 3), random.randint(-6, -2), color, random.randint(20, 40)])

# Game loop
while True:
    screen.fill(SKY)

    # Events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    # Input
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT]:
        player.x -= 5
    if keys[pygame.K_RIGHT]:
        player.x += 5
    if keys[pygame.K_SPACE]:
        if on_ground:
            vel.y = JUMP
            double_jump_used = False
            jump_sound.play()
            spawn_particles(player.centerx, player.bottom, WHITE)
        elif not double_jump_used:
            vel.y = JUMP
            double_jump_used = True
            jump_sound.play()
            spawn_particles(player.centerx, player.bottom, PURPLE)

    # Gravity
    vel.y += GRAVITY
    player.y += vel.y

    # Platform collision
    on_ground = False
    for plat in platforms + [moving_platform]:
        if player.colliderect(plat) and vel.y > 0:
            player.bottom = plat.top
            vel.y = 0
            on_ground = True

    # Moving platform logic
    moving_platform.x += move_dir * 2
    if moving_platform.left < 200 or moving_platform.right > 760:
        move_dir *= -1

    # Enemy movement
    for i, enemy in enumerate(enemies):
        enemy.x += enemy_dir[i] * 2
        if enemy.left < 0 or enemy.right > WIDTH:
            enemy_dir[i] *= -1
        if player.colliderect(enemy):
            lives -= 1
            player.x, player.y = 100, HEIGHT - 150
            vel.y = 0
            spawn_particles(player.centerx, player.centery, RED)

    # Item collection
    for item in items[:]:
        if player.colliderect(item):
            items.remove(item)
            score += 1
            spawn_particles(item.centerx, item.centery, YELLOW)

    # Particles update
    for p in particles[:]:
        p[0] += p[2]
        p[1] += p[3]
        p[4] = tuple(max(0, c - 5) for c in p[4])
        p[5] -= 1
        if p[5] <= 0:
            particles.remove(p)
        else:
            pygame.draw.circle(screen, p[4], (int(p[0]), int(p[1])), 3)

    # Draw platforms
    for plat in platforms:
        pygame.draw.rect(screen, GRASS, plat)
    pygame.draw.rect(screen, (100, 255, 100), moving_platform)

    # Draw player
    pygame.draw.rect(screen, WHITE, player)

    # Draw items
    for item in items:
        pygame.draw.rect(screen, YELLOW, item)

    # Draw enemies
    for enemy in enemies:
        pygame.draw.rect(screen, RED, enemy)

    # HUD
    screen.blit(font.render(f"Score: {score}", True, BLACK), (10, 10))
    screen.blit(font.render(f"Lives: {lives}", True, BLACK), (10, 50))

    # Game Over
    if lives <= 0:
        screen.blit(font.render("Game Over", True, RED), (WIDTH//2 - 100, HEIGHT//2))
        pygame.display.flip()
        pygame.time.wait(2000)
        pygame.quit()
        sys.exit()

    pygame.display.flip()
    clock.tick(60)