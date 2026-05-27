import numpy as np
import pygame
from pygame.locals import *
import math

pygame.init()

WINDOW_WIDTH = 1600
WINDOW_HEIGHT = 1000
FPS = 60

GRAVITY = 0.02
AIR_DAMPING = 0.98
PARTICLE_LIFETIME = 300
PARTICLE_RADIUS = 1.2
MAX_PARTICLES = 100000

COLOR_BG = (8, 8, 10)
COLOR_PARTICLE_YOUNG = np.array([255, 255, 255])
COLOR_PARTICLE_OLD = np.array([30, 30, 35])

class SmokeParticleSystemFast:
    """Vectorized particle system using NumPy - FAST"""
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.max_particles = MAX_PARTICLES
        
        # Pre-allocate arrays for maximum capacity
        self.x = np.zeros(self.max_particles, dtype=np.float32)
        self.y = np.zeros(self.max_particles, dtype=np.float32)
        self.vx = np.zeros(self.max_particles, dtype=np.float32)
        self.vy = np.zeros(self.max_particles, dtype=np.float32)
        self.age = np.zeros(self.max_particles, dtype=np.int16)
        self.lifetime = np.zeros(self.max_particles, dtype=np.int16)
        self.active = np.zeros(self.max_particles, dtype=bool)
        
        self.count = 0  # Number of active particles
        self.wind = 0.0
        self.gravity = GRAVITY
        self.time = 0.0
    
    def emit(self, x, y, vx, vy, count):
        """Emit particles"""
        if self.count + count > self.max_particles:
            count = self.max_particles - self.count
        
        if count <= 0:
            return
        
        idx = self.count
        end = self.count + count
        
        self.x[idx:end] = x + np.random.randn(count) * 2
        self.y[idx:end] = y + np.random.randn(count) * 2
        self.vx[idx:end] = vx + np.random.randn(count) * 0.2
        self.vy[idx:end] = vy + np.random.randn(count) * 0.2
        self.age[idx:end] = 0
        self.lifetime[idx:end] = PARTICLE_LIFETIME + np.random.randint(-50, 51, count)
        self.active[idx:end] = True
        
        self.count = end
    
    def emit_gust(self, x, y, force_x, force_y):
        """Emit burst"""
        count = 120
        if self.count + count > self.max_particles:
            count = self.max_particles - self.count
        
        if count <= 0:
            return
        
        idx = self.count
        end = self.count + count
        
        self.x[idx:end] = x + np.random.randn(count) * 4
        self.y[idx:end] = y + np.random.randn(count) * 4
        self.vx[idx:end] = force_x + np.random.randn(count) * 0.4
        self.vy[idx:end] = force_y + np.random.randn(count) * 0.4
        self.age[idx:end] = 0
        self.lifetime[idx:end] = PARTICLE_LIFETIME + np.random.randint(-50, 51, count)
        self.active[idx:end] = True
        
        self.count = end
    
    def apply_vortex(self, cx, cy, strength=1.0):
        """Apply vortex force - vectorized"""
        active_idx = np.where(self.active[:self.count])[0]
        if len(active_idx) == 0:
            return
        
        dx = self.x[active_idx] - cx
        dy = self.y[active_idx] - cy
        dist_sq = dx*dx + dy*dy
        
        mask = (dist_sq < 10000) & (dist_sq > 4)
        if not np.any(mask):
            return
        
        idx = active_idx[mask]
        dist = np.sqrt(dist_sq[mask])
        angle = np.arctan2(dy[mask], dx[mask])
        
        tangent_x = -np.sin(angle)
        tangent_y = np.cos(angle)
        falloff = 1.0 - (dist / 100.0)
        
        self.vx[idx] += tangent_x * falloff * strength * 0.15
        self.vy[idx] += tangent_y * falloff * strength * 0.15
    
    def apply_sink(self, cx, cy, strength=1.0):
        """Apply sink force - vectorized"""
        active_idx = np.where(self.active[:self.count])[0]
        if len(active_idx) == 0:
            return
        
        dx = self.x[active_idx] - cx
        dy = self.y[active_idx] - cy
        dist_sq = dx*dx + dy*dy
        
        mask = (dist_sq < 6400) & (dist_sq > 1)
        if not np.any(mask):
            return
        
        idx = active_idx[mask]
        dist = np.sqrt(dist_sq[mask])
        
        pull_x = -dx[mask] / (dist + 0.1)
        pull_y = -dy[mask] / (dist + 0.1)
        falloff = 1.0 - (dist / 80.0)
        
        self.vx[idx] += pull_x * falloff * strength * 0.2
        self.vy[idx] += pull_y * falloff * strength * 0.2
        self.age[idx] += (falloff * strength * 2).astype(np.int16)
    
    def step(self):
        """Update all particles - fully vectorized"""
        self.time += 1.0 / 60.0
        
        # Only update active particles
        active_idx = np.where(self.active[:self.count])[0]
        
        # Physics
        self.vx[active_idx] += self.wind
        self.vy[active_idx] += self.gravity
        self.vx[active_idx] *= AIR_DAMPING
        self.vy[active_idx] *= AIR_DAMPING
        
        self.x[active_idx] += self.vx[active_idx]
        self.y[active_idx] += self.vy[active_idx]
        self.age[active_idx] += 1
        
        # Boundary wrapping
        self.x[active_idx] = self.x[active_idx] % self.width
        self.y[active_idx] = self.y[active_idx] % self.height
        
        # Deactivate dead particles
        dead_mask = self.age[active_idx] >= self.lifetime[active_idx]
        self.active[active_idx[dead_mask]] = False
        
        # Wind oscillation
        self.wind = math.sin(self.time * 0.3) * 0.05
    
    def get_alpha_array(self):
        """Get alpha for active particles"""
        active_idx = np.where(self.active[:self.count])[0]
        age_factor = self.age[active_idx].astype(np.float32) / self.lifetime[active_idx].astype(np.float32)
        
        alpha = np.ones(len(active_idx), dtype=np.float32)
        fade_mask = age_factor >= 0.7
        alpha[fade_mask] = 1.0 - ((age_factor[fade_mask] - 0.7) / 0.3) ** 1.5
        
        return active_idx, alpha
    
    def get_color_array(self):
        """Get colors for active particles"""
        active_idx = np.where(self.active[:self.count])[0]
        age_factor = self.age[active_idx].astype(np.float32) / self.lifetime[active_idx].astype(np.float32)
        progress = age_factor ** 1.2
        
        colors = np.zeros((len(active_idx), 3), dtype=np.uint8)
        for i, p in enumerate(progress):
            color = (COLOR_PARTICLE_YOUNG * (1 - p) + COLOR_PARTICLE_OLD * p).astype(np.uint8)
            colors[i] = color
        
        return active_idx, colors

def main():
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("🌫️ SMOKE SCULPTOR (Vectorized)")
    clock = pygame.time.Clock()
    
    sim = SmokeParticleSystemFast(WINDOW_WIDTH, WINDOW_HEIGHT)
    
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
                    sim.active[:sim.count] = False
                    sim.count = 0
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
            sim.wind = -0.15
        elif keys[K_RIGHT] or keys[K_d]:
            sim.wind = 0.15
        
        if keys[K_UP] or keys[K_w]:
            sim.gravity = -0.01
        elif keys[K_DOWN] or keys[K_s]:
            sim.gravity = 0.08
        else:
            sim.gravity = GRAVITY
        
        if not paused:
            sim.step()
        
        screen.fill(COLOR_BG)
        
        # Draw all active particles
        active_idx, colors = sim.get_color_array()
        _, alphas = sim.get_alpha_array()
        
        for i, idx in enumerate(active_idx):
            color = colors[i]
            alpha = alphas[i]
            particle_color = tuple(int(c * alpha) for c in color)
            pygame.draw.circle(screen, particle_color, 
                             (int(sim.x[idx]), int(sim.y[idx])), 
                             max(1, int(PARTICLE_RADIUS)))
        
        font = pygame.font.Font(None, 16)
        small_font = pygame.font.Font(None, 14)
        
        controls = [
            "LClick: Paint | RClick: Gust | Shift+Click: Sink",
            "WASD: Wind/Gravity | C: Clear | Space: Pause | ESC: Quit"
        ]
        for i, line in enumerate(controls):
            text = font.render(line, True, (120, 120, 125))
            screen.blit(text, (15, 15 + i * 20))
        
        current_fps = clock.get_fps()
        fps_color = (100, 200, 100) if current_fps > 45 else (200, 100, 100)
        fps_text = font.render(f"FPS: {current_fps:.1f}", True, fps_color)
        screen.blit(fps_text, (WINDOW_WIDTH - 200, 15))
        
        particle_text = small_font.render(f"Particles: {sim.count:6d} / {MAX_PARTICLES}", True, (100, 100, 110))
        screen.blit(particle_text, (WINDOW_WIDTH - 300, WINDOW_HEIGHT - 30))
        
        if paused:
            pause_text = font.render("⏸ PAUSED", True, (180, 60, 60))
            screen.blit(pause_text, (WINDOW_WIDTH // 2 - 60, 15))
        
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()

if __name__ == "__main__":
    main()