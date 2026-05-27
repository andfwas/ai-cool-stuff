import pygame
import sys
import math
import random

# Initialize Pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 800, 600
FPS = 60
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BLUE = (100, 150, 255)
GREEN = (50, 200, 50)
BROWN = (139, 69, 19)
GRAY = (128, 128, 128)
YELLOW = (255, 255, 100)

# Player constants
PLAYER_WIDTH, PLAYER_HEIGHT = 50, 70
PLAYER_SPEED = 6
JUMP_STRENGTH = 16
GRAVITY = 0.8
DEATH_ZONE = HEIGHT + 100

# Time constants (in seconds)
DAY_CYCLE_LENGTH = 60  # Full day/night cycle

# Create display
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("2D Scroller Game")
clock = pygame.time.Clock()

def create_sprite_sheet():
    """Create sprite sheet with bouncy blob character with propeller hat"""
    sprite_size = 80
    sheet = pygame.Surface((sprite_size * 6, sprite_size), pygame.SRCALPHA)
    
    def draw_blob_character(surf, x, y, squash=1.0, stretch=1.0, propeller_angle=0, arm_angle1=0, arm_angle2=0):
        center_x = x + 40
        center_y = y + 45
        
        # Body (stretchy blob with gradient effect)
        body_width = int(35 * squash)
        body_height = int(40 * stretch)
        
        # Main body - multiple ellipses for depth
        for i in range(3):
            offset = i * 2
            color = (100 - i * 10, 200 - i * 15, 255 - i * 20)
            pygame.draw.ellipse(surf, color, 
                              (center_x - body_width + offset, center_y - body_height + offset,
                               body_width * 2 - offset * 2, body_height * 2 - offset * 2))
        
        # Cute face
        # Eyes
        eye_offset = int(8 * squash)
        eye_y = center_y - 5
        # Left eye
        pygame.draw.circle(surf, WHITE, (center_x - eye_offset, eye_y), 8)
        pygame.draw.circle(surf, BLACK, (center_x - eye_offset + 2, eye_y), 5)
        pygame.draw.circle(surf, WHITE, (center_x - eye_offset + 4, eye_y - 2), 2)
        # Right eye
        pygame.draw.circle(surf, WHITE, (center_x + eye_offset, eye_y), 8)
        pygame.draw.circle(surf, BLACK, (center_x + eye_offset + 2, eye_y), 5)
        pygame.draw.circle(surf, WHITE, (center_x + eye_offset + 4, eye_y - 2), 2)
        
        # Happy mouth
        mouth_points = []
        for i in range(11):
            angle = math.pi + i * math.pi / 10
            mx = center_x + math.cos(angle) * 12
            my = center_y + 8 + math.sin(angle) * 6
            mouth_points.append((mx, my))
        if len(mouth_points) > 1:
            pygame.draw.lines(surf, (50, 50, 50), False, mouth_points, 3)
        
        # Rosy cheeks
        pygame.draw.circle(surf, (255, 150, 150), (center_x - 20, center_y + 5), 6)
        pygame.draw.circle(surf, (255, 150, 150), (center_x + 20, center_y + 5), 6)
        
        # Noodly arms with hands
        # Left arm
        arm1_end_x = center_x - 25 + math.cos(arm_angle1) * 20
        arm1_end_y = center_y + 10 + math.sin(arm_angle1) * 20
        pygame.draw.line(surf, (80, 180, 230), (center_x - 15, center_y), 
                        (arm1_end_x, arm1_end_y), 5)
        pygame.draw.circle(surf, (255, 200, 150), (int(arm1_end_x), int(arm1_end_y)), 6)
        
        # Right arm
        arm2_end_x = center_x + 25 + math.cos(arm_angle2) * 20
        arm2_end_y = center_y + 10 + math.sin(arm_angle2) * 20
        pygame.draw.line(surf, (80, 180, 230), (center_x + 15, center_y),
                        (arm2_end_x, arm2_end_y), 5)
        pygame.draw.circle(surf, (255, 200, 150), (int(arm2_end_x), int(arm2_end_y)), 6)
        
        # Propeller hat
        hat_y = center_y - body_height - 15
        # Hat base
        pygame.draw.circle(surf, (255, 100, 100), (center_x, hat_y), 12)
        pygame.draw.circle(surf, (255, 150, 150), (center_x, hat_y), 8)
        # Propeller
        prop_length = 25
        for i in range(2):
            angle = propeller_angle + i * math.pi
            x1 = center_x + math.cos(angle) * prop_length
            y1 = hat_y + math.sin(angle) * 5
            x2 = center_x - math.cos(angle) * prop_length
            y2 = hat_y - math.sin(angle) * 5
            pygame.draw.line(surf, (255, 200, 0), (x1, y1), (x2, y2), 4)
    
    # Sprite 0: Idle
    draw_blob_character(sheet, 0, 0, squash=1.0, stretch=1.0, propeller_angle=0,
                       arm_angle1=math.pi/4, arm_angle2=-math.pi/4)
    
    # Sprite 1: Idle bounce down
    draw_blob_character(sheet, 80, 5, squash=1.1, stretch=0.9, propeller_angle=math.pi/6,
                       arm_angle1=math.pi/3, arm_angle2=-math.pi/3)
    
    # Sprite 2: Walk 1 - squash
    draw_blob_character(sheet, 160, 3, squash=1.15, stretch=0.92, propeller_angle=math.pi/4,
                       arm_angle1=math.pi/2, arm_angle2=-math.pi/6)
    
    # Sprite 3: Walk 2 - stretch
    draw_blob_character(sheet, 240, -2, squash=0.9, stretch=1.08, propeller_angle=math.pi/3,
                       arm_angle1=math.pi/6, arm_angle2=-math.pi/2)
    
    # Sprite 4: Jump - super stretch
    draw_blob_character(sheet, 320, -5, squash=0.85, stretch=1.15, propeller_angle=math.pi/2,
                       arm_angle1=-math.pi/6, arm_angle2=-math.pi/6)
    
    # Sprite 5: Fall - squash
    draw_blob_character(sheet, 400, 8, squash=1.2, stretch=0.85, propeller_angle=math.pi,
                       arm_angle1=math.pi/2, arm_angle2=math.pi/2)
    
    return sheet

class PlatformGenerator:
    def __init__(self):
        self.platforms = {}
        self.chunk_size = 400
        self.generated_chunks = set()
        random.seed(42)  # Consistent generation
        
    def get_chunk_id(self, x):
        return x // self.chunk_size
    
    def generate_chunk(self, chunk_id):
        if chunk_id in self.generated_chunks:
            return
        
        self.generated_chunks.add(chunk_id)
        chunk_x = chunk_id * self.chunk_size
        
        # Ground platform
        ground_platform = Platform(chunk_x, HEIGHT - 50, self.chunk_size, 50)
        self.platforms[f"{chunk_id}_ground"] = ground_platform
        
        # Random seed based on chunk for consistent generation
        random.seed(chunk_id * 1000)
        
        # Generate 3-5 platforms per chunk
        num_platforms = random.randint(3, 5)
        for i in range(num_platforms):
            x = chunk_x + random.randint(50, self.chunk_size - 150)
            y = random.randint(HEIGHT - 400, HEIGHT - 150)
            width = random.randint(100, 200)
            platform = Platform(x, y, width, 20)
            self.platforms[f"{chunk_id}_{i}"] = platform
        
        # Reset random seed
        random.seed()
    
    def get_platforms_in_range(self, camera_x, range_width):
        start_chunk = self.get_chunk_id(camera_x - 400)
        end_chunk = self.get_chunk_id(camera_x + range_width + 400)
        
        for chunk_id in range(start_chunk, end_chunk + 1):
            self.generate_chunk(chunk_id)
        
        visible_platforms = []
        for platform in self.platforms.values():
            if platform.rect.right > camera_x - 200 and platform.rect.left < camera_x + range_width + 200:
                visible_platforms.append(platform)
        
        return visible_platforms

class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, PLAYER_WIDTH, PLAYER_HEIGHT)
        self.vel_y = 0
        self.on_ground = False
        self.facing_right = True
        self.alive = True
        self.respawn_x = x
        self.respawn_y = y
        
        # Animation
        self.sprite_sheet = create_sprite_sheet()
        self.current_frame = 0
        self.animation_timer = 0
        self.animation_speed = 10
        self.idle_timer = 0
        
    def update(self, platforms):
        if not self.alive:
            # Simple respawn
            if pygame.key.get_pressed()[pygame.K_r]:
                self.rect.x = self.respawn_x
                self.rect.y = self.respawn_y
                self.vel_y = 0
                self.alive = True
            return
        
        keys = pygame.key.get_pressed()
        moving = False
        
        # Horizontal movement
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.rect.x -= PLAYER_SPEED
            self.facing_right = False
            moving = True
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.rect.x += PLAYER_SPEED
            self.facing_right = True
            moving = True
            
        # Jump
        if (keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]) and self.on_ground:
            self.vel_y = -JUMP_STRENGTH
            self.on_ground = False
            
        # Apply gravity
        self.vel_y += GRAVITY
        self.rect.y += self.vel_y
        
        # Check death
        if self.rect.top > DEATH_ZONE:
            self.alive = False
            return
        
        # Check collisions
        self.on_ground = False
        for platform in platforms:
            if self.rect.colliderect(platform.get_rect()):
                if self.vel_y > 0 and self.rect.bottom <= platform.rect.top + 20:
                    self.rect.bottom = platform.rect.top
                    self.vel_y = 0
                    self.on_ground = True
                elif self.vel_y < 0 and self.rect.top >= platform.rect.bottom - 20:
                    self.rect.top = platform.rect.bottom
                    self.vel_y = 0
            
        if self.rect.top < 0:
            self.rect.top = 0
            self.vel_y = 0
            
        # Update animation
        if not self.on_ground:
            self.current_frame = 4 if self.vel_y < 0 else 5
            self.idle_timer = 0
        elif moving:
            self.animation_timer += 1
            if self.animation_timer >= self.animation_speed:
                self.animation_timer = 0
                if self.current_frame == 2:
                    self.current_frame = 3
                else:
                    self.current_frame = 2
            self.idle_timer = 0
        else:
            self.idle_timer += 1
            if self.idle_timer >= self.animation_speed:
                self.idle_timer = 0
                self.current_frame = 1 if self.current_frame == 0 else 0
            
    def draw(self, surface, camera_x):
        if not self.alive:
            # Draw "X_X" dead face
            font = pygame.font.Font(None, 72)
            text = font.render("X_X", True, (255, 0, 0))
            surface.blit(text, (WIDTH // 2 - 50, HEIGHT // 2 - 50))
            font2 = pygame.font.Font(None, 36)
            text2 = font2.render("Press R to Respawn", True, WHITE)
            surface.blit(text2, (WIDTH // 2 - 120, HEIGHT // 2 + 20))
            return
        
        draw_x = self.rect.x - camera_x
        sprite_rect = pygame.Rect(self.current_frame * 80, 0, 80, 80)
        sprite = self.sprite_sheet.subsurface(sprite_rect)
        
        if not self.facing_right:
            sprite = pygame.transform.flip(sprite, True, False)
            
        surface.blit(sprite, (draw_x - 15, self.rect.y - 10))

class Platform:
    def __init__(self, x, y, width, height, color=GREEN):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = color
        
    def get_rect(self):
        return self.rect
        
    def draw(self, surface, camera_x):
        draw_rect = self.rect.copy()
        draw_rect.x -= camera_x
        pygame.draw.rect(surface, self.color, draw_rect)
        pygame.draw.rect(surface, BROWN, draw_rect, 3)

class DayNightCycle:
    def __init__(self):
        self.time = 0
        
    def update(self, dt):
        self.time += dt
        
    def get_sky_color(self):
        # Cycle: 0 = midnight, 0.25 = sunrise, 0.5 = noon, 0.75 = sunset, 1.0 = midnight
        cycle_position = (self.time % DAY_CYCLE_LENGTH) / DAY_CYCLE_LENGTH
        
        if cycle_position < 0.25:  # Night to dawn
            t = cycle_position / 0.25
            return self.lerp_color((20, 24, 82), (135, 206, 235), t)
        elif cycle_position < 0.5:  # Dawn to day
            t = (cycle_position - 0.25) / 0.25
            return self.lerp_color((135, 206, 235), (135, 206, 250), t)
        elif cycle_position < 0.75:  # Day to dusk
            t = (cycle_position - 0.5) / 0.25
            return self.lerp_color((135, 206, 250), (255, 140, 100), t)
        else:  # Dusk to night
            t = (cycle_position - 0.75) / 0.25
            return self.lerp_color((255, 140, 100), (20, 24, 82), t)
    
    def lerp_color(self, c1, c2, t):
        return (
            int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t)
        )
    
    def draw(self, surface):
        sky_color = self.get_sky_color()
        for i in range(HEIGHT):
            blend = i / HEIGHT
            color = self.lerp_color(sky_color, (sky_color[0] * 0.7, sky_color[1] * 0.7, sky_color[2] * 0.7), blend)
            pygame.draw.line(surface, color, (0, i), (WIDTH, i))
        
        # Draw sun/moon
        cycle_position = (self.time % DAY_CYCLE_LENGTH) / DAY_CYCLE_LENGTH
        if 0.2 < cycle_position < 0.8:  # Daytime - draw sun
            sun_x = WIDTH // 2
            sun_y = 100
            pygame.draw.circle(surface, YELLOW, (sun_x, sun_y), 40)
            pygame.draw.circle(surface, (255, 255, 150), (sun_x, sun_y), 35)
        else:  # Nighttime - draw moon and stars
            moon_x = WIDTH // 2 + 100
            moon_y = 80
            pygame.draw.circle(surface, (240, 240, 255), (moon_x, moon_y), 30)
            pygame.draw.circle(surface, sky_color, (moon_x + 10, moon_y - 5), 25)
            
            # Stars
            random.seed(12345)
            for _ in range(50):
                star_x = random.randint(0, WIDTH)
                star_y = random.randint(0, HEIGHT // 2)
                brightness = random.randint(150, 255)
                size = random.randint(1, 2)
                pygame.draw.circle(surface, (brightness, brightness, brightness), (star_x, star_y), size)

# Create game objects
player = Player(100, HEIGHT - 200)
platform_generator = PlatformGenerator()
day_night = DayNightCycle()

# Camera
camera_x = 0
camera_min = 0

# Game loop
running = True
dt = 0
while running:
    dt = clock.tick(FPS) / 1000.0
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            
    # Update
    platforms = platform_generator.get_platforms_in_range(camera_x, WIDTH)
    player.update(platforms)
    day_night.update(dt)
    
    # Camera follows player with bidirectional scrolling
    target_camera_x = player.rect.x - WIDTH // 3
    camera_x = max(camera_min, target_camera_x)
    
    # Update camera min (can go left but not before starting position)
    camera_min = min(camera_min, player.rect.x - WIDTH + 100)
    
    # Draw
    day_night.draw(screen)
    
    for platform in platforms:
        platform.draw(screen, camera_x)
        
    player.draw(screen, camera_x)
    
    # Display instructions
    font = pygame.font.Font(None, 30)
    text = font.render("WASD/Arrows: Move | Space: Jump | Watch for gaps!", True, BLACK)
    outline_text = font.render("WASD/Arrows: Move | Space: Jump | Watch for gaps!", True, WHITE)
    screen.blit(outline_text, (9, 9))
    screen.blit(outline_text, (11, 11))
    screen.blit(text, (10, 10))
    
    pygame.display.flip()

pygame.quit()
sys.exit()