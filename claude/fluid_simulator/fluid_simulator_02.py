import numpy as np
import pygame
from pygame.locals import *
import math

pygame.init()

# Display configuration
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 900
GRID_SIZE = 6  # Smaller cells = better detail, still fast
SIM_WIDTH = WINDOW_WIDTH // GRID_SIZE
SIM_HEIGHT = WINDOW_HEIGHT // GRID_SIZE
FPS = 60

# Physics parameters
VELOCITY_DAMPING = 0.98  # How much velocity persists
DENSITY_DISSIPATION = 0.99  # How long smoke stays (higher = longer)
DIFFUSION_RATE = 0.1  # How much smoke spreads
VORTICITY_CONFINEMENT = 0.1  # Makes swirls more pronounced
FORCE_SCALE = 150

# Color scheme - Dynamic neon that responds to physics
COLOR_BG = np.array([8, 3, 25], dtype=np.uint8)
COLOR_PRIMARY = np.array([0, 255, 150], dtype=np.uint8)    # Cyan
COLOR_SECONDARY = np.array([255, 0, 180], dtype=np.uint8)  # Magenta
COLOR_ACCENT = np.array([100, 200, 255], dtype=np.uint8)   # Light blue

class SpectacularFluidSimulator:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        
        # Velocity field - where the magic happens
        self.u = np.zeros((height, width), dtype=np.float32)
        self.v = np.zeros((height, width), dtype=np.float32)
        
        # Density (smoke concentration)
        self.density = np.zeros((height, width), dtype=np.float32)
        self.density_prev = np.zeros((height, width), dtype=np.float32)
        
        # Vorticity for turbulence
        self.vorticity = np.zeros((height, width), dtype=np.float32)
        
        # Velocity magnitude for color feedback
        self.velocity_mag = np.zeros((height, width), dtype=np.float32)
        
        # Wind and gravity
        self.wind = 0.0
        self.gravity = 0.0
        
        # Time for evolving turbulence
        self.time = 0.0
    
    def add_source(self, x, y, dx, dy, amount):
        """Add smoke with velocity - vectorized"""
        x = max(2, min(self.width - 3, x))
        y = max(2, min(self.height - 3, y))
        
        radius = 4
        yy, xx = np.ogrid[-radius:radius+1, -radius:radius+1]
        dist_sq = xx**2 + yy**2
        
        # Gaussian falloff
        mask = dist_sq < (radius ** 2)
        falloff = np.zeros((2*radius+1, 2*radius+1), dtype=np.float32)
        falloff[mask] = np.exp(-(dist_sq[mask] / (radius*radius * 0.5)))
        
        # Place on grid with clamping
        y_start = max(0, y - radius)
        y_end = min(self.height, y + radius + 1)
        x_start = max(0, x - radius)
        x_end = min(self.width, x + radius + 1)
        
        fy_start = y_start - (y - radius)
        fx_start = x_start - (x - radius)
        fy_end = fy_start + (y_end - y_start)
        fx_end = fx_start + (x_end - x_start)
        
        falloff_slice = falloff[fy_start:fy_end, fx_start:fx_end]
        
        # Add to fields
        self.u[y_start:y_end, x_start:x_end] += dx * falloff_slice * FORCE_SCALE
        self.v[y_start:y_end, x_start:x_end] += dy * falloff_slice * FORCE_SCALE
        self.v[y_start:y_end, x_start:x_end] -= 0.5 * falloff_slice  # Buoyancy
        self.density[y_start:y_end, x_start:x_end] = np.minimum(1.0, self.density[y_start:y_end, x_start:x_end] + amount * falloff_slice)
    
    def advect_velocity(self):
        """Move velocity field using itself (semi-Lagrangian advection) - VECTORIZED"""
        y_indices, x_indices = np.meshgrid(np.arange(1, self.height - 1), np.arange(1, self.width - 1), indexing='ij')
        
        # Backtrack where velocities came from
        src_x = x_indices - self.u[1:-1, 1:-1]
        src_y = y_indices - self.v[1:-1, 1:-1]
        
        # Clamp to valid region
        src_x = np.clip(src_x, 1, self.width - 2).astype(np.float32)
        src_y = np.clip(src_y, 1, self.height - 2).astype(np.float32)
        
        # Integer and fractional parts
        ix = np.floor(src_x).astype(int)
        iy = np.floor(src_y).astype(int)
        fx = src_x - ix
        fy = src_y - iy
        
        # Bilinear interpolation for u
        u_new = (
            (1-fx)*(1-fy) * self.u[iy, ix] +
            fx*(1-fy) * self.u[iy, np.minimum(ix+1, self.width-2)] +
            (1-fx)*fy * self.u[np.minimum(iy+1, self.height-2), ix] +
            fx*fy * self.u[np.minimum(iy+1, self.height-2), np.minimum(ix+1, self.width-2)]
        )
        
        # Bilinear interpolation for v
        v_new = (
            (1-fx)*(1-fy) * self.v[iy, ix] +
            fx*(1-fy) * self.v[iy, np.minimum(ix+1, self.width-2)] +
            (1-fx)*fy * self.v[np.minimum(iy+1, self.height-2), ix] +
            fx*fy * self.v[np.minimum(iy+1, self.height-2), np.minimum(ix+1, self.width-2)]
        )
        
        self.u[1:-1, 1:-1] = u_new
        self.v[1:-1, 1:-1] = v_new
    
    def advect_density(self):
        """Move smoke following velocity field - VECTORIZED"""
        y_indices, x_indices = np.meshgrid(np.arange(1, self.height - 1), np.arange(1, self.width - 1), indexing='ij')
        
        # Backtrack
        src_x = x_indices - self.u[1:-1, 1:-1] * 0.5
        src_y = y_indices - self.v[1:-1, 1:-1] * 0.5
        
        src_x = np.clip(src_x, 1, self.width - 2).astype(np.float32)
        src_y = np.clip(src_y, 1, self.height - 2).astype(np.float32)
        
        ix = np.floor(src_x).astype(int)
        iy = np.floor(src_y).astype(int)
        fx = src_x - ix
        fy = src_y - iy
        
        # Bilinear interpolation
        density_new = (
            (1-fx)*(1-fy) * self.density[iy, ix] +
            fx*(1-fy) * self.density[iy, np.minimum(ix+1, self.width-2)] +
            (1-fx)*fy * self.density[np.minimum(iy+1, self.height-2), ix] +
            fx*fy * self.density[np.minimum(iy+1, self.height-2), np.minimum(ix+1, self.width-2)]
        )
        
        self.density[1:-1, 1:-1] = density_new
    
    def diffuse_density(self):
        """Spread smoke naturally - VECTORIZED"""
        # Single Jacobi iteration
        for _ in range(1):
            avg = (
                np.roll(self.density, 1, axis=0) +
                np.roll(self.density, -1, axis=0) +
                np.roll(self.density, 1, axis=1) +
                np.roll(self.density, -1, axis=1)
            ) / 4.0
            self.density = self.density * (1 - DIFFUSION_RATE) + avg * DIFFUSION_RATE
    
    def vorticity_confinement(self):
        """Make swirls more pronounced - VECTORIZED"""
        # Calculate vorticity (curl of velocity)
        dv_dx = (np.roll(self.v, -1, axis=1) - np.roll(self.v, 1, axis=1)) / 2.0
        du_dy = (np.roll(self.u, -1, axis=0) - np.roll(self.u, 1, axis=0)) / 2.0
        self.vorticity = dv_dx - du_dy
        
        # Confinement force
        curl_mag = np.abs(self.vorticity)
        curl_dx = (np.roll(curl_mag, -1, axis=1) - np.roll(curl_mag, 1, axis=1)) / 2.0
        curl_dy = (np.roll(curl_mag, -1, axis=0) - np.roll(curl_mag, 1, axis=0)) / 2.0
        
        self.u += curl_dy * VORTICITY_CONFINEMENT
        self.v -= curl_dx * VORTICITY_CONFINEMENT
    
    def apply_forces(self):
        """Apply wind and gravity"""
        self.u += self.wind
        self.v += self.gravity
    
    def create_void(self, x, y, strength=1.0):
        """Create an expanding dissipation void - subtractive force that erases reality
        
        This creates a temporary expanding zone where:
        - Smoke is rapidly dissipated
        - Velocity is absorbed/dampened
        - It creates a calming, destructive effect
        Like opening a drain in the fabric of the simulation
        """
        if not hasattr(self, 'void_time'):
            self.void_time = 0
        
        x = max(3, min(self.width - 4, x))
        y = max(3, min(self.height - 4, y))
        
        # Void expands outward over time
        max_radius = 15
        
        for i in range(-max_radius, max_radius + 1):
            for j in range(-max_radius, max_radius + 1):
                dist = math.sqrt(i*i + j*j)
                if dist < max_radius:
                    xi, yi = x + i, y + j
                    if 0 <= xi < self.width and 0 <= yi < self.height:
                        # Strength increases toward center
                        core_falloff = 1.0 - (dist / max_radius)
                        core_falloff = core_falloff ** 2  # Smooth falloff
                        
                        # Erase density (dissipate)
                        self.density[yi, xi] *= (1.0 - core_falloff * strength * 0.8)
                        
                        # Dampen velocity (absorb energy)
                        self.u[yi, xi] *= (1.0 - core_falloff * strength * 0.6)
                        self.v[yi, xi] *= (1.0 - core_falloff * strength * 0.6)
                        
                        # Optional: pull toward center slightly (mild suction)
                        if dist > 0.5:
                            pull_x = (x - xi) / (dist + 0.1)
                            pull_y = (y - yi) / (dist + 0.1)
                            self.u[yi, xi] += pull_x * core_falloff * strength * 30
                            self.v[yi, xi] += pull_y * core_falloff * strength * 30
    
    def step(self):
        """One physics step"""
        self.time += 1.0 / 60.0
        
        # Apply external forces
        self.apply_forces()
        
        # Advect velocity (self-advection)
        self.advect_velocity()
        
        # Vorticity confinement for beautiful swirls
        self.vorticity_confinement()
        
        # Advect density
        self.advect_density()
        
        # Diffuse
        self.diffuse_density()
        
        # Dissipation
        self.density *= DENSITY_DISSIPATION
        self.u *= VELOCITY_DAMPING
        self.v *= VELOCITY_DAMPING
        
        # Calculate velocity magnitude for color feedback
        self.velocity_mag = np.sqrt(self.u**2 + self.v**2)
        
        # Hard boundaries
        self.density[0, :] = 0
        self.density[-1, :] = 0
        self.density[:, 0] = 0
        self.density[:, -1] = 0
        
        self.u[0, :] = 0
        self.u[-1, :] = 0
        self.u[:, 0] = 0
        self.u[:, -1] = 0
        self.v[0, :] = 0
        self.v[-1, :] = 0
        self.v[:, 0] = 0
        self.v[:, -1] = 0

def get_color_dynamic(density, vel_mag, time_val):
    """Dynamic colors based on density, velocity, and time"""
    # Base color from density
    base_amount = np.clip(density, 0, 1)
    
    # Velocity creates turbulence coloring
    turbulence = np.clip(vel_mag * 0.3, 0, 1)
    
    # Hue shifts with time for living effect
    time_shift = math.sin(time_val * 0.5) * 0.2
    
    # Create colors that respond to motion
    r = (base_amount * 255 * (0.5 + turbulence * 0.5)).astype(np.uint8)
    g = (base_amount * 200 + turbulence * 100).astype(np.uint8)
    b = (base_amount * 255 + turbulence * 150).astype(np.uint8)
    
    return np.stack([r, g, b], axis=-1)

def main():
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("🌀 SPECTACULAR SMOKE SIMULATOR 🌀")
    clock = pygame.time.Clock()
    
    sim = SpectacularFluidSimulator(SIM_WIDTH, SIM_HEIGHT)
    display_surf = pygame.Surface((SIM_WIDTH, SIM_HEIGHT), depth=24)
    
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
                    sim.density.fill(0)
                    sim.u.fill(0)
                    sim.v.fill(0)
                    sim.vorticity.fill(0)
                elif event.key == K_r:
                    sim.wind = 0.0
                    sim.gravity = 0.0
                elif event.key == K_ESCAPE:
                    running = False
        
        # Controls
        keys = pygame.key.get_pressed()
        if keys[K_LEFT] or keys[K_a]:
            sim.wind = -0.2
        elif keys[K_RIGHT] or keys[K_d]:
            sim.wind = 0.2
        else:
            sim.wind *= 0.85
        
        if keys[K_UP] or keys[K_w]:
            sim.gravity = -0.2
        elif keys[K_DOWN] or keys[K_s]:
            sim.gravity = 0.2
        else:
            sim.gravity *= 0.85
        
        # Mouse input
        mouse_buttons = pygame.mouse.get_pressed()
        mouse_x, mouse_y = pygame.mouse.get_pos()
        
        sim_x = int(mouse_x // GRID_SIZE)
        sim_y = int(mouse_y // GRID_SIZE)
        
        sim_x = max(0, min(SIM_WIDTH - 1, sim_x))
        sim_y = max(0, min(SIM_HEIGHT - 1, sim_y))
        
        if mouse_buttons[0]:  # Left click - paint smoke
            dx = (sim_x - mouse_prev_x) / 3.0
            dy = (sim_y - mouse_prev_y) / 3.0
            sim.add_source(sim_x, sim_y, dx, dy, 0.8)
        
        if mouse_buttons[2]:  # Right click - create void (erase/dissipate)
            sim.create_void(sim_x, sim_y, strength=0.9)
        
        mouse_prev_x = sim_x
        mouse_prev_y = sim_y
        
        # Simulation
        if not paused:
            sim.step()
        
        # Render
        colors = get_color_dynamic(sim.density, sim.velocity_mag, sim.time)
        colors = np.where(sim.density[:, :, np.newaxis] > 0.01, colors, COLOR_BG)
        
        pygame.surfarray.blit_array(display_surf, colors.swapaxes(0, 1))
        scaled_surf = pygame.transform.scale(display_surf, (WINDOW_WIDTH, WINDOW_HEIGHT))
        screen.blit(scaled_surf, (0, 0))
        
        # UI
        font = pygame.font.Font(None, 26)
        small_font = pygame.font.Font(None, 20)
        
        status = "⏸ PAUSED" if paused else "▶ RUNNING"
        text = font.render(
            f"{status} | LClick: Paint Smoke | RClick: Create Void | WASD/Arrows: Wind/Gravity | C: Clear | R: Reset | ESC: Quit",
            True, (0, 255, 200)
        )
        screen.blit(text, (10, 10))
        
        wind_str = f"Wind: {sim.wind:+.2f}"
        gravity_str = f"Gravity: {sim.gravity:+.2f}"
        info = small_font.render(f"{wind_str}  |  {gravity_str}", True, (100, 200, 255))
        screen.blit(info, (10, 45))
        
        fps_text = font.render(f"FPS: {int(clock.get_fps())}", True, (255, 100, 200))
        screen.blit(fps_text, (WINDOW_WIDTH - 180, 10))
        
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()

if __name__ == "__main__":
    main()