import numpy as np
import pygame
from pygame.locals import *
import math
try:
    import pymunk
    import pymunk.pygame_util
    PYMUNK_AVAILABLE = True
except ImportError:
    PYMUNK_AVAILABLE = False
    print("WARNING: pymunk not installed. Install with: pip install pymunk")
    print("Running fallback mode (slower)")

pygame.init()

# Display
WINDOW_WIDTH = 1600
WINDOW_HEIGHT = 1000
FPS = 60

# Physics
GRAVITY = (0, 150)  # pymunk uses (x, y) tuples
AIR_DAMPING = 0.98
PARTICLE_LIFETIME = 300
PARTICLE_RADIUS = 1.0  # Even smaller with pymunk

# Particle limits
MAX_PARTICLES = 100000

# Colors
COLOR_BG = (8, 8, 10)
COLOR_PARTICLE_YOUNG = np.array([255, 255, 255])
COLOR_PARTICLE_OLD = np.array([30, 30, 35])

class ParticleWithAge:
    """Wrapper to track age of pymunk bodies"""
    def __init__(self, body, shape):
        self.body = body
        self.shape = shape
        self.age = 0
        self.lifetime = PARTICLE_LIFETIME + np.random.randint(-50, 50)
    
    def get_alpha(self):
        age_factor = self.age / self.lifetime
        if age_factor < 0.7:
            return 1.0
        else:
            return 1.0 - ((age_factor - 0.7) / 0.3) ** 1.5
    
    def get_color(self):
        age_factor = self.age / self.lifetime
        progress = age_factor ** 1.2
        color = (COLOR_PARTICLE_YOUNG * (1 - progress) + 
                 COLOR_PARTICLE_OLD * progress).astype(np.uint8)
        return tuple(color)
    
    def update(self):
        self.age += 1
        return self.age < self.lifetime

class SmokeParticleSystemPymunk:
    """Pymunk-based particle system - FAST"""
    def __init__(self, width, height):
        self.width = width
        self.height = height
        
        self.space = pymunk.Space()
        self.space.gravity = GRAVITY
        self.space.damping = 0.98
        
        self.particles = []  # List of ParticleWithAge wrappers
        self.wind = 0.0
        self.time = 0
    
    def emit(self, x, y, vx, vy, count):
        """Emit particles"""
        if not PYMUNK_AVAILABLE:
            return
            
        for _ in range(count):
            if len(self.particles) >= MAX_PARTICLES:
                break
            
            px = x + np.random.randn() * 2
            py = y + np.random.randn() * 2
            pvx = vx + np.random.randn() * 0.2
            pvy = vy + np.random.randn() * 0.2
            
            # Create pymunk body
            mass = 1.0
            moment = pymunk.moment_for_circle(mass, 0, PARTICLE_RADIUS)
            body = pymunk.Body(mass, moment)
            body.position = (px, py)
            body.velocity = (pvx, pvy)
            
            # Create shape
            shape = pymunk.Circle(body, PARTICLE_RADIUS)
            shape.elasticity = 0.0
            shape.friction = 0.0
            
            # Add to space
            self.space.add(body, shape)
            
            # Wrap for tracking
            self.particles.append(ParticleWithAge(body, shape))
    
    def emit_gust(self, x, y, force_x, force_y):
        """Emit burst with force"""
        for _ in range(120):
            if len(self.particles) >= MAX_PARTICLES:
                break
            
            px = x + np.random.randn() * 4
            py = y + np.random.randn() * 4
            pvx = force_x + np.random.randn() * 0.4
            pvy = force_y + np.random.randn() * 0.4
            
            mass = 1.0
            moment = pymunk.moment_for_circle(mass, 0, PARTICLE_RADIUS)
            body = pymunk.Body(mass, moment)
            body.position = (px, py)
            body.velocity = (pvx, pvy)
            
            shape = pymunk.Circle(body, PARTICLE_RADIUS)
            shape.elasticity = 0.0
            shape.friction = 0.0
            
            self.space.add(body, shape)
            self.particles.append(ParticleWithAge(body, shape))
    
    def apply_vortex(self, x, y, strength=1.0):
        """Apply rotating force"""
        for wrapper in self.particles:
            body = wrapper.body
            dx = body.position.x - x
            dy = body.position.y - y
            dist_sq = dx*dx + dy*dy
            
            if dist_sq < 10000 and dist_sq > 4:
                dist = math.sqrt(dist_sq)
                angle = math.atan2(dy, dx)
                tangent_x = -math.sin(angle)
                tangent_y = math.cos(angle)
                
                falloff = 1.0 - (dist / 100.0)
                force_x = tangent_x * falloff * strength * 150
                force_y = tangent_y * falloff * strength * 150
                
                body.velocity += (force_x, force_y)
    
    def apply_sink(self, x, y, strength=1.0):
        """Pull particles in"""
        for wrapper in self.particles:
            body = wrapper.body
            dx = body.position.x - x
            dy = body.position.y - y
            dist_sq = dx*dx + dy*dy
            
            if dist_sq < 6400 and dist_sq > 1:
                dist = math.sqrt(dist_sq)
                pull_x = -dx / (dist + 0.1)
                pull_y = -dy / (dist + 0.1)
                
                falloff = 1.0 - (dist / 80.0)
                force_x = pull_x * falloff * strength * 200
                force_y = pull_y * falloff * strength * 200
                
                body.velocity += (force_x, force_y)
                wrapper.age += falloff * strength * 2
    
    def step(self):
        """Physics step"""
        self.time += 1.0 / 60.0
        
        # Apply wind
        for wrapper in self.particles:
            wrapper.body.velocity = (wrapper.body.velocity.x + self.wind, 
                                     wrapper.body.velocity.y)
        
        # Physics simulation
        self.space.step(1.0 / 60.0)
        
        # Update ages and remove dead particles
        alive = []
        for wrapper in self.particles:
            if wrapper.update():
                # Boundary wrapping
                x, y = wrapper.body.position
                if x < 0 or x > self.width:
                    wrapper.body.position = (x % self.width, y)
                if y < 0 or y > self.height:
                    wrapper.body.position = (x, y % self.height)
                alive.append(wrapper)
            else:
                # Remove dead particle from space
                self.space.remove(wrapper.body, wrapper.shape)
        
        self.particles = alive
        
        # Wind oscillation
        self.wind = math.sin(self.time * 0.3) * 0.5

def main():
    if not PYMUNK_AVAILABLE:
        print("ERROR: pymunk is required for this version!")
        print("Install with: pip install pymunk")
        return
    
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("🌫️ SMOKE SCULPTOR (Pymunk)")
    clock = pygame.time.Clock()
    
    sim = SmokeParticleSystemPymunk(WINDOW_WIDTH, WINDOW_HEIGHT)
    
    mouse_prev_x, mouse_prev_y = 0, 0
    paused = False
    
    running = True
    
    while running:
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN:
                if event.key == K_SPACE:
                    paused = not paused
                elif event.key == K_c:
                    sim.particles.clear()
                    sim.space.bodies.clear()
                elif event.key == K_ESCAPE:
                    running = False
        
        mouse_buttons = pygame.mouse.get_pressed()
        mouse_x, mouse_y = pygame.mouse.get_pos()
        
        if not paused:
            if mouse_buttons[0]:
                dx = (mouse_x - mouse_prev_x) * 0.1
                dy = (mouse_y - mouse_prev_y) * 0.1
                sim.emit(mouse_x, mouse_y, dx, dy, 30)
            
            if mouse_buttons[2]:
                dx = (mouse_x - mouse_prev_x) * 0.3
                dy = (mouse_y - mouse_prev_y) * 0.3
                sim.emit_gust(mouse_x, mouse_y, dx, dy)
            
            if mouse_buttons[1]:
                sim.apply_vortex(mouse_x, mouse_y, strength=2.0)
            
            keys = pygame.key.get_pressed()
            if keys[K_LSHIFT] and mouse_buttons[0]:
                sim.apply_sink(mouse_x, mouse_y, strength=1.5)
        
        mouse_prev_x = mouse_x
        mouse_prev_y = mouse_y
        
        keys = pygame.key.get_pressed()
        if keys[K_LEFT] or keys[K_a]:
            sim.wind = -0.5
        elif keys[K_RIGHT] or keys[K_d]:
            sim.wind = 0.5
        else:
            sim.wind *= 0.9
        
        if not paused:
            sim.step()
        
        screen.fill(COLOR_BG)
        
        # Draw particles
        for wrapper in sim.particles:
            body = wrapper.body
            color = wrapper.get_color()
            alpha = wrapper.get_alpha()
            particle_color = tuple(int(c * alpha) for c in color)
            pygame.draw.circle(screen, particle_color, 
                             (int(body.position.x), int(body.position.y)), 
                             max(1, int(PARTICLE_RADIUS + 0.5)))
        
        font = pygame.font.Font(None, 16)
        small_font = pygame.font.Font(None, 14)
        
        controls = [
            "LClick: Paint | RClick: Gust | Shift+Click: Sink",
            "WASD: Wind | C: Clear | Space: Pause | ESC: Quit"
        ]
        for i, line in enumerate(controls):
            text = font.render(line, True, (120, 120, 125))
            screen.blit(text, (15, 15 + i * 20))
        
        current_fps = clock.get_fps()
        fps_color = (100, 200, 100) if current_fps > 45 else (200, 100, 100)
        fps_text = font.render(f"FPS: {current_fps:.1f}", True, fps_color)
        screen.blit(fps_text, (WINDOW_WIDTH - 200, 15))
        
        particle_text = small_font.render(f"Particles: {len(sim.particles)} / {MAX_PARTICLES}", True, (100, 100, 110))
        screen.blit(particle_text, (WINDOW_WIDTH - 300, WINDOW_HEIGHT - 30))
        
        if paused:
            pause_text = font.render("⏸ PAUSED", True, (180, 60, 60))
            screen.blit(pause_text, (WINDOW_WIDTH // 2 - 60, 15))
        
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()

if __name__ == "__main__":
    main()