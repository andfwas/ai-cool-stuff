// Smoke Simulator using Three.js and Cannon.js
// Minimalist Physics Playground MVP

// Three.js setup
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x000000);

const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
camera.position.set(0, 0, 10);

const renderer = new THREE.WebGLRenderer();
renderer.setSize(window.innerWidth, window.innerHeight);
document.getElementById('container').appendChild(renderer.domElement);

// Cannon.js setup
const world = new CANNON.World();
world.gravity.set(0, -5.82, 0); // Gravity

// Add a default material to control bounciness between particles
const defaultMaterial = new CANNON.Material("default");
const contactMaterial = new CANNON.ContactMaterial(defaultMaterial, defaultMaterial, {
    restitution: 0.9, // This controls bounciness (0.0 to 1.0)
    friction: 0.1
});
world.addContactMaterial(contactMaterial);

// EXPERT PERFORMANCE TIP:
world.broadphase = new CANNON.SAPBroadphase(world);
world.solver.iterations = 5;

// Particle system
const particleCount = 200;
const particles = [];
const particleMeshes = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.2, 8, 8),
    new THREE.MeshBasicMaterial({ color: 0x00ffff, transparent: true, opacity: 0.7 }), // Ravey Blue
    particleCount
);
scene.add(particleMeshes);

const particleBodies = [];
for (let i = 0; i < particleCount; i++) {
    const body = new CANNON.Body({ 
        mass: 0.1, 
        position: new CANNON.Vec3(0, -20, 0), // Start far off-screen
        material: defaultMaterial,
        // EXPERT TIP: By setting these to 0, we tell the physics engine
        // "Ignore this body for now." This prevents the 20fps lag on start-up!
        collisionFilterGroup: 0, 
        collisionFilterMask: 0 
    });
    body.addShape(new CANNON.Sphere(0.2));
    world.addBody(body);
    particleBodies.push(body);
}

// Controls
const temperatureSlider = document.getElementById('temperature');
const windSlider = document.getElementById('wind');

// Mouse interaction
const mouse = new THREE.Vector2();
const raycaster = new THREE.Raycaster();
let isMouseDown = false;
let currentIntersection = new THREE.Vector3();
let nextParticleIndex = 0; // Recycling particles for smooth spraying

function updateMouse(event) {
    mouse.x = (event.clientX / window.innerWidth) * 2 - 1;
    mouse.y = -(event.clientY / window.innerHeight) * 2 + 1;
    raycaster.setFromCamera(mouse, camera);
    const plane = new THREE.Plane(new THREE.Vector3(0, 0, 1), 0);
    raycaster.ray.intersectPlane(plane, currentIntersection);
}

function onMouseDown(event) {
    // If the user is clicking a slider or the controls box, don't spray!
    if (event.target.closest('#controls')) return;
    
    isMouseDown = true;
    updateMouse(event);
}

function onMouseUp() {
    isMouseDown = false;
}

window.addEventListener('mousedown', onMouseDown);
window.addEventListener('mouseup', onMouseUp);
window.addEventListener('mousemove', updateMouse);

// FPS Counter logic
const fpsDisplay = document.getElementById('fps');
let lastTime = performance.now();
let frames = 0;

function updateFPS() {
    const now = performance.now();
    frames++;
    if (now >= lastTime + 1000) {
        fpsDisplay.innerText = `FPS: ${frames}`;
        frames = 0;
        lastTime = now;
    }
}

// Viewport bounds calculation
function getViewportBounds() {
    const vFOV = camera.fov * Math.PI / 180;
    const height = 2 * Math.tan(vFOV / 2) * camera.position.z;
    const width = height * camera.aspect;
    return {
        top: height / 2,
        bottom: -height / 2,
        left: -width / 2,
        right: width / 2
    };
}

let bounds = getViewportBounds();

// Animation loop
function animate() {
    requestAnimationFrame(animate);
    updateFPS();

    // Update physics
    world.step(1 / 60);

    // Spray particles if mouse is down
    if (isMouseDown) {
        for (let i = 0; i < 2; i++) { // Spray 2 particles per frame
            const body = particleBodies[nextParticleIndex];
            body.position.set(currentIntersection.x + (Math.random() - 0.5) * 0.5, currentIntersection.y + (Math.random() - 0.5) * 0.5, 0);
            body.velocity.set((Math.random() - 0.5) * 2, Math.random() * 2, 0);
            nextParticleIndex = (nextParticleIndex + 1) % particleCount;
        }
    }

    // Apply forces based on controls
    const temperature = parseFloat(temperatureSlider.value);
    const wind = parseFloat(windSlider.value);

    particleBodies.forEach(body => {
        // Only process particles that are "spawned"
        if (body.position.y > bounds.bottom - 1) {
            // Buoyancy (upward force based on temperature)
            body.force.y += temperature * 0.01;
            // Wind
            body.force.x += wind * 0.1;

            // FISHTANK LOGIC: Bounce off walls and floor
            const bounce = 0.5; // lose some energy on bounce
            const floorBounce = 0.8; // extra bouncy floor!

            // Bottom
            if (body.position.y < bounds.bottom) {
                body.position.y = bounds.bottom;
                body.velocity.y *= -floorBounce;
            }
            // Top
            if (body.position.y > bounds.top) {
                body.position.y = bounds.top;
                body.velocity.y *= -bounce;
            }
            // Left
            if (body.position.x < bounds.left) {
                body.position.x = bounds.left;
                body.velocity.x *= -bounce;
            }
            // Right
            if (body.position.x > bounds.right) {
                body.position.x = bounds.right;
                body.velocity.x *= -bounce;
            }
        }
    });

    // Update mesh positions
    const matrix = new THREE.Matrix4();
    particleBodies.forEach((body, i) => {
        matrix.setPosition(body.position.x, body.position.y, body.position.z);
        particleMeshes.setMatrixAt(i, matrix);
    });
    particleMeshes.instanceMatrix.needsUpdate = true;

    renderer.render(scene, camera);
}

animate();

// Handle window resize
window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
    bounds = getViewportBounds(); // Update bounds when resizing
});