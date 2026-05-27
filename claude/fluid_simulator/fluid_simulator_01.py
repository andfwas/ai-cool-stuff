import numpy as np
import pygame
import math
from pygame.locals import *

# Initialize Pygame
pygame.init()

# Configuration
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800
GRID_SIZE = 8  # Larger grid size = faster simulation
SIM_WIDTH = WINDOW_WIDTH // GRID_SIZE
SIM_HEIGHT = WINDOW_HEIGHT // GRID_SIZE
FPS = 60

# Physics parameters - simplified for speed
DIFFUSION = 0.0001
VISCOSITY = 0.00001
FORCE_RADIUS = 2  # Halved from 5 - very small initial blobs (~4 feet)
FORCE_SCALE = 100  # Reduced from 200 - slower expansion
GRID_SCALE = 10.0  # 1 simulation unit = 10 feet (so 150x100 grid = 1500x1000 feet = ~80 feet wide displayed)

# Color scheme - Neon Cyberpunk
COLOR_BG = np.array([5, 5, 20], dtype=np.uint8)

class FastFluidSimulator:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        
        # Velocity field
        self.u = np.zeros((height, width), dtype=np.float32)
        self.v = np.zeros((height, width), dtype=np.float32)
        
        # Density field
        self.density = np.zeros((height, width), dtype=np.float32)
        
        # Temperature for color variation
        self.temperature = np.zeros((height, width), dtype=np.float32)
        
        self.dt = 1.0 / 60.0
        
        # Force fields for wind and gravity
        self.wind = 0.0  # Wind force in X direction
        self.gravity = 0.0  # Gravity force in Y direction (positive = down)
        
        # Pre-made kernel for diffusion
        self.kernel = np.array([[0, 0.25, 0],
                               [0.25, 0, 0.25],
                               [0, 0.25, 0]], dtype=np.float32)
    
    def add_source(self, x, y, dx, dy, amount):
        """Add velocity and density at a point using vectorized operations"""
        radius = FORCE_RADIUS
        
        # Create meshgrid for distance calculation
        yy, xx = np.ogrid[-radius:radius+1, -radius:radius+1]
        dist_sq = xx**2 + yy**2
        
        mask = dist_sq < (radius ** 2)
        falloff = np.zeros_like(mask, dtype=np.float32)
        falloff[mask] = 1.0 - (dist_sq[mask] / (radius ** 2))
        
        # Clamp to valid region
        y_start = max(1, y - radius)
        y_end = min(self.height - 1, y + radius + 1)
        x_start = max(1, x - radius)
        x_end = min(self.width - 1, x + radius + 1)
        
        # Adjust falloff to match the clamped region
        fy_start = y_start - (y - radius)
        fx_start = x_start - (x - radius)
        fy_end = fy_start + (y_end - y_start)
        fx_end = fx_start + (x_end - x_start)
        
        falloff_slice = falloff[fy_start:fy_end, fx_start:fx_end]
        
        # Add from mouse movement
        self.u[y_start:y_end, x_start:x_end] += dx * falloff_slice * FORCE_SCALE
        self.v[y_start:y_end, x_start:x_end] += dy * falloff_slice * FORCE_SCALE
        
        # Add initial upward velocity to new smoke (like hot air rising)
        self.v[y_start:y_end, x_start:x_end] += -0.3 * falloff_slice
        
        # Add density and temperature
        self.density[y_start:y_end, x_start:x_end] += amount * falloff_slice
        self.temperature[y_start:y_end, x_start:x_end] += falloff_slice
    
    def step(self):
        """Perform one simulation step with simplified physics"""
        # Dampen velocity first
        self.u *= 0.95
        self.v *= 0.95
        
        # Then apply wind and gravity AFTER damping so they have persistent effect
        self.u += self.wind
        self.v += self.gravity
        
        # Advect density using simple shift-based approach
        # This is fast and works well for our use case
        self.density = np.maximum(self.density, 0)  # Ensure non-negative
        
        # Shift density based on average velocity (simpler and faster)
        avg_shift_y = int(np.mean(self.v))
        avg_shift_x = int(np.mean(self.u))
        
        if avg_shift_y != 0:
            self.density = np.roll(self.density, avg_shift_y, axis=0)
        if avg_shift_x != 0:
            self.density = np.roll(self.density, avg_shift_x, axis=1)
        
        # Simple decay
        self.density *= 0.985
        self.temperature *= 0.96
        
        # Diffusion via neighbor averaging
        self.density = (
            self.density * 0.4 +
            np.roll(self.density, 1, axis=0) * 0.15 +
            np.roll(self.density, -1, axis=0) * 0.15 +
            np.roll(self.density, 1, axis=1) * 0.15 +
            np.roll(self.density, -1, axis=1) * 0.15
        )
        
        # HARD BOUNDARY: Zero out all density at borders - smoke cannot escape
        self.density[0, :] = 0
        self.density[-1, :] = 0
        self.density[:, 0] = 0
        self.density[:, -1] = 0
        
        # Also zero out velocity at borders to prevent escape
        self.u[0, :] = 0
        self.u[-1, :] = 0
        self.u[:, 0] = 0
        self.u[:, -1] = 0
        self.v[0, :] = 0
        self.v[-1, :] = 0
        self.v[:, 0] = 0
        self.v[:, -1] = 0
    
    def _apply_velocity_boundaries(self):
        """Apply proper velocity reflection at borders to create bounce and curl"""
        # Create buffer zone - kill velocities pointing outward at edges
        # Top border
        self.v[0, :] = np.maximum(self.v[0, :], 0)  # Only allow upward movement
        # Bottom border  
        self.v[-1, :] = np.minimum(self.v[-1, :], 0)  # Only allow downward movement
        # Left border
        self.u[:, 0] = np.maximum(self.u[:, 0], 0)  # Only allow leftward movement
        # Right border
        self.u[:, -1] = np.minimum(self.u[:, -1], 0)  # Only allow rightward movement
        
        # Add reflection for realistic bounce
        # Reflect velocities that try to escape
        escape_mask_top = self.v[0, :] < 0
        self.v[0, escape_mask_top] = -self.v[0, escape_mask_top] * 0.7
        
        escape_mask_bottom = self.v[-1, :] > 0
        self.v[-1, escape_mask_bottom] = -self.v[-1, escape_mask_bottom] * 0.7
        
        escape_mask_left = self.u[:, 0] < 0
        self.u[escape_mask_left, 0] = -self.u[escape_mask_left, 0] * 0.7
        
        escape_mask_right = self.u[:, -1] > 0
        self.u[escape_mask_right, -1] = -self.u[escape_mask_right, -1] * 0.7
    
    def _apply_density_boundaries(self):
        """Keep smoke confined at boundaries - no escape allowed"""
        # Zero out any density in the border cells completely
        self.density[0, :] = 0  # Top
        self.density[-1, :] = 0  # Bottom
        self.density[:, 0] = 0  # Left
        self.density[:, -1] = 0  # Right

def get_color_fast(density, temp):
    """Vectorized color generation"""
    # Clamp density
    base = np.clip(density * 500, 0, 255).astype(np.uint8)
    
    # Create RGB array
    r = np.clip(base * 1.2 + temp * 50, 0, 255).astype(np.uint8)
    g = np.clip(base * 0.3 + temp * 30, 0, 255).astype(np.uint8)
    b = np.clip(base * 2 + temp * 80, 0, 255).astype(np.uint8)
    
    return np.stack([r, g, b], axis=-1)

def main():
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("🌀 NEON FLUID SIMULATOR 🌀")
    clock = pygame.time.Clock()
    
    sim = FastFluidSimulator(SIM_WIDTH, SIM_HEIGHT)
    
    # Create surface for rendering
    display_surf = pygame.Surface((SIM_WIDTH, SIM_HEIGHT), depth=24)
    
    mouse_prev_x, mouse_prev_y = 0, 0
    paused = False
    
    running = True
    frame_count = 0
    
    while running:
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN:
                if event.key == K_SPACE:
                    paused = not paused
                elif event.key == K_c:
                    # Clear the simulation
                    sim.density.fill(0)
                    sim.u.fill(0)
                    sim.v.fill(0)
                    sim.temperature.fill(0)
                elif event.key == K_r:
                    # Reset wind and gravity
                    sim.wind = 0.0
                    sim.gravity = 0.0
                elif event.key == K_ESCAPE:
                    running = False
        
        # Wind and gravity controls - both arrow keys and WASD
        keys = pygame.key.get_pressed()
        if keys[K_LEFT] or keys[K_a]:
            sim.wind = -0.15
        elif keys[K_RIGHT] or keys[K_d]:
            sim.wind = 0.15
        else:
            sim.wind *= 0.85  # Decay wind
        
        if keys[K_UP] or keys[K_w]:
            sim.gravity = -0.15
        elif keys[K_DOWN] or keys[K_s]:
            sim.gravity = 0.15
        else:
            sim.gravity *= 0.85  # Decay gravity
        
        # Get mouse input
        mouse_buttons = pygame.mouse.get_pressed()
        mouse_x, mouse_y = pygame.mouse.get_pos()
        
        # Convert to simulation coordinates
        sim_x = int(mouse_x // GRID_SIZE)
        sim_y = int(mouse_y // GRID_SIZE)
        
        # Clamp to valid range
        sim_x = max(0, min(SIM_WIDTH - 1, sim_x))
        sim_y = max(0, min(SIM_HEIGHT - 1, sim_y))
        
        if mouse_buttons[0]:  # Left click - add fluid
            dx = (sim_x - mouse_prev_x) / 5.0
            dy = (sim_y - mouse_prev_y) / 5.0
            sim.add_source(sim_x, sim_y, dx, dy, 100.0)
        
        if mouse_buttons[2]:  # Right click - different color source
            dx = (sim_x - mouse_prev_x) / 5.0
            dy = (sim_y - mouse_prev_y) / 5.0
            sim.add_source(sim_x, sim_y, dx, dy, 150.0)
        
        mouse_prev_x = sim_x
        mouse_prev_y = sim_y
        
        # Simulation step
        if not paused:
            sim.step()
        
        # Render - vectorized!
        frame_count += 1
        
        # Generate colors for all pixels at once
        colors = get_color_fast(sim.density, sim.temperature)
        
        # Add background
        colors = np.where(sim.density[:, :, np.newaxis] > 0.001, colors, COLOR_BG)
        
        # Use pygame surfarray for ultra-fast rendering
        pygame.surfarray.blit_array(display_surf, colors.swapaxes(0, 1))
        
        # Scale up to window size
        scaled_surf = pygame.transform.scale(display_surf, (WINDOW_WIDTH, WINDOW_HEIGHT))
        screen.fill((5, 5, 20))
        screen.blit(scaled_surf, (0, 0))
        
        # Draw UI on top (render last so it's always visible)
        font = pygame.font.Font(None, 24)
        small_font = pygame.font.Font(None, 20)
        
        status = "PAUSED" if paused else "RUNNING"
        text = font.render(f"Status: {status} | LClick: Create Smoke | RClick: Add Velocity | C: Clear | Space: Pause | ESC: Quit", 
                          True, (0, 255, 200))
        screen.blit(text, (10, 10))
        
        # Wind and gravity info
        wind_status = f"Wind: {sim.wind:.2f}"
        gravity_status = f"Gravity: {sim.gravity:.2f}"
        controls_text = small_font.render(f"{wind_status} | {gravity_status} | Arrows/WASD: Wind/Gravity | R: Reset Forces", 
                                         True, (0, 200, 255))
        screen.blit(controls_text, (10, 40))
        
        # Draw FPS
        fps_text = font.render(f"FPS: {int(clock.get_fps())}", True, (255, 0, 127))
        screen.blit(fps_text, (WINDOW_WIDTH - 150, 10))
        
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()

if __name__ == "__main__":
    main()