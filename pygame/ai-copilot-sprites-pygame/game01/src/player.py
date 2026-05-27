import pygame
from src.utils import load_sprite_sheet

class Player:
    def __init__(self, pos):
        self.animations = {
            "idle": load_sprite_sheet("assets/sprites/player/idle.png", 64, 64),
            "walk": load_sprite_sheet("assets/sprites/player/walk.png", 64, 64),
            "run": load_sprite_sheet("assets/sprites/player/run.png", 64, 64),
            "slide": load_sprite_sheet("assets/sprites/player/slide.png", 64, 64),
            "jump": load_sprite_sheet("assets/sprites/player/jump.png", 64, 64),
        }
        self.state = "idle"
        self.frame = 0
        self.image = self.animations[self.state][self.frame]
        self.rect = self.image.get_rect(topleft=pos)
        self.velocity = pygame.Vector2(0, 0)

    def update(self, dt, tilemap):
        keys = pygame.key.get_pressed()
        self.velocity.x = 0
        if keys[pygame.K_LEFT]:
            self.velocity.x = -200
            self.state = "walk"
        elif keys[pygame.K_RIGHT]:
            self.velocity.x = 200
            self.state = "walk"
        else:
            self.state = "idle"

        self.rect.x += self.velocity.x * dt
        self.frame = (self.frame + 1) % len(self.animations[self.state])
        self.image = self.animations[self.state][self.frame]

    def draw(self, surface):
        surface.blit(self.image, self.rect)