import pygame
from src.player import Player
from src.tilemap import TileMap

pygame.init()
screen = pygame.display.set_mode((800, 600))
clock = pygame.time.Clock()

player = Player((100, 100))
tilemap = TileMap("maps/level1.tmx")

running = True
while running:
    dt = clock.tick(60) / 1000
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    player.update(dt, tilemap)
    screen.fill((50, 50, 80))  # Placeholder background
    tilemap.draw(screen)
    player.draw(screen)
    pygame.display.flip()

pygame.quit()