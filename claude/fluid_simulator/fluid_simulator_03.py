import numpy as np
import pygame
from pygame.locals import *
import math

pygame.init()

# Display configuration
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 900
GRID_SIZE = 4  # Finer resolution - was 6, now 4 for smoother detail
SIM_WIDTH = WINDOW_WIDTH // GRID_SIZE
SIM_HEIGHT = WINDOW_HEIGHT // GRID_SIZE
FPS = 60

# Physics parameters
VELOCITY_DAMPING = 0.975  # Slightly less damping for more flow
DENSITY_DISSIPATION = 0.985  # Much faster dissipation - smoke actually fades now! (was 0.996)
DIFFUSION_RATE = 0.35  # Reduced from 0.45 for gentler, smoother gradients
VORTICITY_CONFINEMENT = 0.08  # Slightly less aggressive swirling
FORCE_SCALE = 120

# CONSTANT GENTLE GRAVITY - barely noticeable, just a suggestion
CONSTANT_GRAVITY = 0.008  # Was 0.05 - now 6.4x gentler!

# Color scheme - Pure grayscale on black void
COLOR_BG = np.array([0, 0, 0], dtype=np.uint8)  # Pure black background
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
        
        # Age of smoke - tracks how old each particle is (for color persistence)
        self.age = np.zeros((height, width), dtype=np.float32)
        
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
        
        # Add density and reset age (new smoke is young!)
        self.density[y_start:y_end, x_start:x_end] = np.minimum(1.0, self.density[y_start:y_end, x_start:x_end] + amount * falloff_slice)
        self.age[y_start:y_end, x_start:x_end] = 0  # Brand new smoke
    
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
        """Apply constant gravity + wind forces"""
        # ALWAYS apply gentle downward gravity (natural buoyancy effect)
        self.v += CONSTANT_GRAVITY
        
        # Wind force (user-controlled)
        self.u += self.wind
    
    def create_void(self, x, y, strength=1.0):
        """Create a gentle dissipation void - subtractive force that slowly erases
        
        Much slower and more elegant than before - smoke gets gently sucked in
        and slowly fades away, creating beautiful vortex-into-nothing patterns
        """
        x = max(3, min(self.width - 4, x))
        y = max(3, min(self.height - 4, y))
        
        # Void is slower and more elegant
        max_radius = 12
        
        for i in range(-max_radius, max_radius + 1):
            for j in range(-max_radius, max_radius + 1):
                dist = math.sqrt(i*i + j*j)
                if dist < max_radius:
                    xi, yi = x + i, y + j
                    if 0 <= xi < self.width and 0 <= yi < self.height:
                        # Smooth falloff
                        core_falloff = 1.0 - (dist / max_radius)
                        core_falloff = core_falloff ** 1.5  # Smoother curve
                        
                        # SLOWLY erase density (was 0.8, now 0.3 for gentleness)
                        self.density[yi, xi] *= (1.0 - core_falloff * strength * 0.3)
                        
                        # GENTLY dampen velocity (was 0.6, now 0.4)
                        self.u[yi, xi] *= (1.0 - core_falloff * strength * 0.4)
                        self.v[yi, xi] *= (1.0 - core_falloff * strength * 0.4)
                        
                        # Stronger suction pull (makes it feel more like vacuuming)
                        if dist > 0.5:
                            pull_x = (x - xi) / (dist + 0.1)
                            pull_y = (y - yi) / (dist + 0.1)
                            self.u[yi, xi] += pull_x * core_falloff * strength * 50  # Increased from 30
                            self.v[yi, xi] += pull_y * core_falloff * strength * 50
    
    def step(self):
        """One physics step"""
        self.time += 1.0 / 60.0
        
        # Age the smoke - older smoke dissipates faster
        self.age += 1.0
        
        # Age-based dissipation: older smoke fades faster than new smoke
        # Young smoke (age < 30 frames) dissipates slowly
        # Old smoke (age > 100 frames) dissipates much faster
        age_factor = np.clip(self.age / 100.0, 0, 1)  # Ramps from 0 to 1
        dissipation_rate = 0.996 + (age_factor * 0.015)  # 0.996 for young, up to 0.011 for old
        self.density *= (1.0 - (1.0 - dissipation_rate))  # Inverted logic for dissipation
        
        # Apply external forces
        self.apply_forces()
        
        # Advect velocity (self-advection)
        self.advect_velocity()
        
        # Vorticity confinement for beautiful swirls
        self.vorticity_confinement()
        
        # Advect density
        self.advect_density()
        
        # Diffuse - smoke desperately wants to expand
        self.diffuse_density()
        
        # Dissipation (now age-based)
        self.u *= VELOCITY_DAMPING
        self.v *= VELOCITY_DAMPING
        
        # Calculate velocity magnitude for color feedback
        self.velocity_mag = np.sqrt(self.u**2 + self.v**2)
        
        # Smart boundaries - let smoke pile up then bounce back
        # Top and bottom - reflect vertical velocity
        self.v[0, :] = np.maximum(self.v[0, :], 0) * 0.5  # Only allow exiting upward, damped
        self.v[-1, :] = np.minimum(self.v[-1, :], 0) * 0.5  # Only allow exiting downward, damped
        
        # Left and right - reflect horizontal velocity  
        self.u[:, 0] = np.maximum(self.u[:, 0], 0) * 0.5  # Only allow exiting left, damped
        self.u[:, -1] = np.minimum(self.u[:, -1], 0) * 0.5  # Only allow exiting right, damped
        
        # Density boundaries - softer fade
        self.density[0, :] *= 0.8  # Top
        self.density[-1, :] *= 0.8  # Bottom
        self.density[:, 0] *= 0.8  # Left
        self.density[:, -1] *= 0.8  # Right
        
        # Also age the boundary smoke (it dissipates faster)
        self.age[0, :] += 50
        self.age[-1, :] += 50
        self.age[:, 0] += 50
        self.age[:, -1] += 50

def apply_blur(arr, kernel_size=1):
    """Apply gaussian blur using scipy - fast and elegant"""
    from scipy import ndimage
    # Gaussian blur is smoother and more natural than box blur
    return ndimage.gaussian_filter(arr, sigma=kernel_size)

def get_color_dynamic(density, vel_mag, age, time_val):
    """Pure grayscale smoke - elegant and minimal
    
    Young smoke: Bright white
    Old smoke: Gradually darkens to dark gray
    No color - just luminance based on age and density
    """
    # Clamp density for smoother falloff
    base_amount = np.clip(density * 0.8, 0, 1)
    
    # Smooth age factor
    age_factor = 1.0 - np.exp(-age / 200.0)
    
    # Grayscale brightness: young smoke is bright white, ages to dark
    brightness = 1.0 - (age_factor * 0.5)  # 1.0 (white) to 0.5 (dark gray)
    
    # Single grayscale value
    gray = (base_amount * 255 * brightness).astype(np.uint8)
    
    # RGB all the same = grayscale
    return np.stack([gray, gray, gray], axis=-1)

def main():
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("🌀 SPECTACULAR SMOKE SIMULATOR 🌀")
    clock = pygame.time.Clock()
    
    sim = SpectacularFluidSimulator(SIM_WIDTH, SIM_HEIGHT)
    display_surf = pygame.Surface((SIM_WIDTH, SIM_HEIGHT), depth=24)
    
    mouse_prev_x, mouse_prev_y = 0, 0
    paused = False
    frame_count = 0
    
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
                    sim.age.fill(0)
                elif event.key == K_ESCAPE:
                    running = False
        
        # Wind controls - 4 directions with WASD
        keys = pygame.key.get_pressed()
        
        # W/A/S/D for wind in 4 directions
        if keys[K_w]:  # Up = upward wind (fighting gravity)
            sim.wind = 0.0
            sim.v -= 0.2  # Direct upward force
        elif keys[K_a]:  # Left = leftward wind
            sim.wind = -0.2
        elif keys[K_s]:  # Down = downward wind (amplifies gravity)
            sim.wind = 0.0
            sim.v += 0.2  # Direct downward force
        elif keys[K_d]:  # Right = rightward wind
            sim.wind = 0.2
        else:
            sim.wind *= 0.85  # Wind decay
        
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
        
        # Render with transparency for realistic smoke
        # Only blur every 4 frames for performance (was 2)
        if frame_count % 4 == 0:
            smoothed_density = apply_blur(sim.density, kernel_size=1.0)
            smoothed_age = apply_blur(sim.age, kernel_size=0.5)
        
        colors = get_color_dynamic(smoothed_density, sim.velocity_mag, smoothed_age, sim.time)
        
        # Age-based transparency: older/expanded smoke is MORE transparent
        # Young dense smoke (age 0) = fully opaque
        # Old dispersed smoke (age 300+) = very transparent
        age_transparency_factor = np.clip(smoothed_age / 350.0, 0, 1)  # Slower fade
        
        # Density determines base opacity
        base_alpha = np.clip(smoothed_density * 200, 0, 255).astype(np.float32)
        
        # Age makes smoke gradually more transparent (goes from 1.0 to 0.2)
        age_transparency_multiplier = 1.0 - (age_transparency_factor * 0.8)  # Less aggressive (was 0.85)
        alpha = (base_alpha * age_transparency_multiplier).astype(np.uint8)
        
        # Blend with background using alpha
        # Bright pixels (high alpha) = opaque smoke, dark pixels (low alpha) = transparent
        colors_rgb = colors.astype(np.float32)
        bg_rgb = COLOR_BG.astype(np.float32)
        
        # Alpha blend: result = smoke * (alpha/255) + bg * (1 - alpha/255)
        alpha_f = alpha.astype(np.float32) / 255.0
        blended = (colors_rgb * alpha_f[:, :, np.newaxis] + 
                   bg_rgb * (1.0 - alpha_f[:, :, np.newaxis])).astype(np.uint8)
        
        colors = blended
        
        pygame.surfarray.blit_array(display_surf, colors.swapaxes(0, 1))
        # Use high-quality upscaling (LANCZOS) instead of LINEAR for smoothness
        scaled_surf = pygame.transform.smoothscale(display_surf, (WINDOW_WIDTH, WINDOW_HEIGHT))
        screen.fill((0, 0, 0))  # Pure black background
        screen.blit(scaled_surf, (0, 0))
        
        # UI
        font = pygame.font.Font(None, 26)
        small_font = pygame.font.Font(None, 20)
        
        status = "⏸ PAUSED" if paused else "▶ RUNNING"
        text = font.render(
            f"{status} | LClick: Paint Smoke | RClick: Create Void | WASD: Wind (4 directions) | C: Clear | ESC: Quit",
            True, (0, 255, 200)
        )
        screen.blit(text, (10, 10))
        
        wind_str = f"Wind: {sim.wind:+.2f}"
        info = small_font.render(f"{wind_str}  |  Gravity: Always On", True, (100, 200, 255))
        screen.blit(info, (10, 45))
        
        fps_text = font.render(f"FPS: {int(clock.get_fps())}", True, (255, 100, 200))
        screen.blit(fps_text, (WINDOW_WIDTH - 180, 10))
        
        pygame.display.flip()
        clock.tick(FPS)
        frame_count += 1
    
    pygame.quit()

if __name__ == "__main__":
    main()