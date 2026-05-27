# Smoke Simulator - Minimalist Physics Playground

A web-based interactive smoke simulator using Three.js and Cannon.js for realistic particle physics.

## Features
- Click to add smoke particles
- Adjustable density, temperature, and wind via sliders
- Real-time physics simulation with buoyancy and diffusion

## Usage
1. Open `index.html` in a modern web browser (Chrome recommended for best WebGL performance).
2. Click anywhere in the viewport to inject smoke particles.
3. Use the sliders to adjust:
   - **Density**: Controls particle spread and opacity.
   - **Temperature**: Affects upward buoyancy force.
   - **Wind**: Applies horizontal force to particles.

## Running Locally
For local development or to avoid browser security restrictions:
- Use a local HTTP server (e.g., Python: `python -m http.server 8000`, then visit `http://localhost:8000`).
- Or open `index.html` directly in the browser (may have CORS issues with CDN scripts).

## Troubleshooting
- **Particles not moving**: Ensure WebGL is enabled in your browser.
- **Performance issues**: Reduce particle count in `script.js` if needed.
- **No interaction**: Check console for errors; ensure Cannon.js loaded.
- **Mobile**: Touch events work, but performance may vary.

## Dependencies
- Three.js (loaded via CDN)
- Cannon.js (loaded via CDN)

## Future Extensions
- Add sound effects
- Implement educational overlays (graphs, presets)
- Optimize for VR/WebXR