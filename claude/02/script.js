console.log("Game script loaded!");

const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');

// Game constants
const TILE_SIZE = 20; // The size of each tile in pixels
const ROWS = 31;
const COLS = 27;

// Set canvas dimensions
canvas.width = COLS * TILE_SIZE;
canvas.height = ROWS * TILE_SIZE;

// Maze layout (1 = Wall, 0 = Pellet, 3 = Power Pellet, 2 = Empty, 4 = Ghost Door, 5 = Tunnel)
const mapOriginal = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,3,1,1,1,1,0,1,1,1,1,1,0,1,0,1,1,1,1,1,0,1,1,1,1,3,1],
    [1,0,1,1,1,1,0,1,1,1,1,1,0,1,0,1,1,1,1,1,0,1,1,1,1,0,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,0,1,1,1,1,0,1,1,0,1,1,1,1,1,1,1,0,1,1,0,1,1,1,1,0,1],
    [1,0,1,1,0,0,0,1,1,0,0,0,0,1,0,0,0,0,1,1,0,0,0,1,1,0,1],
    [1,0,1,1,0,1,0,1,1,1,1,1,0,1,0,1,1,1,1,1,0,1,0,1,1,0,1],
    [1,0,0,0,0,1,0,1,1,0,0,0,0,0,0,0,0,0,1,1,0,1,0,0,0,0,1],
    [1,1,1,1,1,1,0,1,1,0,1,1,1,4,1,1,1,0,1,1,0,1,1,1,1,1,1],
    [5,2,2,2,2,2,0,0,0,0,1,2,2,2,2,2,1,0,0,0,0,2,2,2,2,2,5],
    [1,1,1,1,1,1,0,1,1,0,1,2,2,2,2,2,1,0,1,1,0,1,1,1,1,1,1],
    [1,0,0,0,0,0,0,1,1,0,1,2,2,2,2,2,1,0,1,1,0,0,0,0,0,0,1],
    [1,0,1,1,1,1,0,1,1,0,1,1,1,1,1,1,1,0,1,1,0,1,1,1,1,0,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,3,1,0,1,1,0,1,1,1,1,1,0,1,0,1,1,1,1,1,0,1,1,0,1,3,1],
    [1,0,1,0,1,1,0,1,1,1,1,1,0,1,0,1,1,1,1,1,0,1,1,0,1,0,1],
    [1,0,0,0,1,1,0,0,0,0,0,0,0,2,0,0,0,0,0,0,0,1,1,0,0,0,1],
    [1,1,1,0,1,1,0,1,1,0,1,1,1,1,1,1,1,0,1,1,0,1,1,0,1,1,1],
    [1,0,0,0,0,0,0,1,1,0,0,0,0,1,0,0,0,0,1,1,0,0,0,0,0,0,1],
    [1,0,1,1,1,1,1,1,1,1,1,1,0,1,0,1,1,1,1,1,1,1,1,1,1,0,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
];

let map = JSON.parse(JSON.stringify(mapOriginal)); // Working copy of the map

// --- Game State ---
const gameState = {
    score: 0,
    lives: 3,
    pelletsRemaining: 0,
    powerPelletActive: false,
    powerPelletTimer: 0,
    ghostsEaten: 0,
    isPaused: true, // Start paused for 'Ready!' message
    level: 1,
    gameStarted: false,
    gameOver: false,
};

// --- Audio ---
const sounds = {
    intro: new Audio('sounds/02. Start Music.mp3'),
    death: new Audio('sounds/15. Fail.mp3'),
    eatGhost: new Audio('sounds/13. PAC-MAN - Eating The Ghost.mp3'),
    powerPellet: new Audio('sounds/12. Ghost - Turn to Blue.mp3'),
    eatFruit: new Audio('sounds/11. PAC-MAN - Eating The Fruit.mp3'),
    siren: new Audio('sounds/05. Ghost - Siren.mp3'),
};

// Create multiple chomp instances for overlapping playback
const chompSounds = Array.from({ length: 3 }, () => {
    const audio = new Audio('sounds/03. PAC-MAN - Eating The Pac-dots.mp3');
    audio.volume = 0.6;
    return audio;
});
let currentChompIndex = 0;

let soundsLoaded = 0;
function preloadSounds() {
    const soundKeys = Object.keys(sounds);
    const totalSounds = soundKeys.length + chompSounds.length;
    let loaded = 0;
    
    soundKeys.forEach(key => {
        sounds[key].addEventListener('canplaythrough', () => {
            loaded++;
            if (loaded === totalSounds) {
                console.log("All sounds preloaded!");
            }
        }, { once: true });
        sounds[key].load();
    });
    
    chompSounds.forEach(chomp => {
        chomp.addEventListener('canplaythrough', () => {
            loaded++;
            if (loaded === totalSounds) {
                console.log("All sounds preloaded!");
            }
        }, { once: true });
        chomp.load();
    });
    
    sounds.siren.loop = true;
}


// --- Entities ---
function createCharacter(speed) {
    return {
        x: 0,
        y: 0,
        pixelX: 0, 
        pixelY: 0,
        speed: speed,
        dir: { x: 0, y: 0 },
        nextDir: { x: 0, y: 0 },
        radius: TILE_SIZE * 0.45,
        lastX: 0,
        lastY: 0,
    };
}

const pacman = {
    ...createCharacter(1.8), // Slower than ghosts
    mouthOpen: 0,
    mouthOpening: true,
};

const ghosts = {
    blinky: { ...createCharacter(2.0), color: 'red', mode: 'scatter', targetTile: {x: 25, y: -2}, state: 'chase' },
    pinky:  { ...createCharacter(2.0), color: 'pink', mode: 'chase', targetTile: {x: 2, y: -2}, state: 'in-house' },
    inky:   { ...createCharacter(2.0), color: 'cyan', mode: 'chase', targetTile: {x: 27, y: 30}, state: 'in-house' },
    clyde:  { ...createCharacter(2.0), color: 'orange', mode: 'chase', targetTile: {x: 0, y: 30}, state: 'in-house' }
};
const ghostList = Object.values(ghosts);

// UI Elements
const scoreEl = document.getElementById('score');
const livesEl = document.getElementById('lives');
const messageMain = document.getElementById('message-main');
const messageBottom = document.getElementById('message-bottom');

// --- Initialization ---
function init() {
    gameState.pelletsRemaining = map.flat().filter(tile => tile === 0 || tile === 3).length;
    scoreEl.textContent = gameState.score;
    livesEl.textContent = gameState.lives;
    preloadSounds();
    resetPositions();
    messageBottom.textContent = "PRESS SPACE TO PLAY";
    messageBottom.style.display = 'block';
}

function startGame() {
    if (gameState.gameStarted) return;

    messageBottom.style.display = 'none';
    messageMain.textContent = "READY!";
    messageMain.style.display = 'block';
    
    // Only play intro on first start, not after death
    if (gameState.lives === 3 && gameState.score === 0) {
        let started = false;
        const begin = () => {
            if (started) return;
            started = true;
            gameState.isPaused = false;
            gameState.gameStarted = true;
            messageMain.style.display = 'none';
            sounds.siren.currentTime = 0;
            sounds.siren.play();
            releaseGhosts();
        };

        // Try to play intro; if missing or blocked, fall back quickly
        try {
            const playPromise = sounds.intro.play();
            if (playPromise && typeof playPromise.then === 'function') {
                playPromise.catch(() => setTimeout(begin, 1200));
            }
        } catch {
            setTimeout(begin, 1200);
        }
        sounds.intro.addEventListener('ended', begin, { once: true });
        sounds.intro.addEventListener('error', () => setTimeout(begin, 1200), { once: true });
    } else {
        // After death, skip intro and start immediately
        setTimeout(() => {
            gameState.isPaused = false;
            gameState.gameStarted = true;
            messageMain.style.display = 'none';
            sounds.siren.currentTime = 0;
            sounds.siren.play();
            releaseGhosts();
        }, 2000);
    }
}

function releaseGhosts() {
    let releaseTimer = 0;
    const releaseInterval = 5000;

    // Release Blinky first (inside-start)
    setTimeout(() => {
        ghosts.blinky.state = 'exiting';
    }, releaseTimer);

    setTimeout(() => {
        ghosts.pinky.state = 'exiting';
    }, releaseTimer += releaseInterval);

    setTimeout(() => {
        ghosts.inky.state = 'exiting';
    }, releaseTimer += releaseInterval);

    setTimeout(() => {
        ghosts.clyde.state = 'exiting';
    }, releaseTimer += releaseInterval);
}

// --- Drawing ---
function drawMaze() {
    for (let row = 0; row < map.length; row++) {
        for (let col = 0; col < map[row].length; col++) {
            const tile = map[row][col];
            const x = col * TILE_SIZE;
            const y = row * TILE_SIZE;

            if (tile === 1) { // Wall
                ctx.fillStyle = '#0000FF';
                ctx.fillRect(x, y, TILE_SIZE, TILE_SIZE);
            } else if (tile === 0) { // Pellet
                ctx.fillStyle = 'white';
                ctx.beginPath();
                ctx.arc(x + TILE_SIZE / 2, y + TILE_SIZE / 2, TILE_SIZE / 8, 0, 2 * Math.PI);
                ctx.fill();
            } else if (tile === 3) { // Power Pellet
                ctx.fillStyle = 'white';
                ctx.beginPath();
                ctx.arc(x + TILE_SIZE / 2, y + TILE_SIZE / 2, TILE_SIZE / 3, 0, 2 * Math.PI);
                ctx.fill();
            } else if (tile === 4) { // Ghost Door
                ctx.fillStyle = 'pink';
                ctx.fillRect(x, y + TILE_SIZE * 0.4, TILE_SIZE, TILE_SIZE * 0.2);
            }
        }
    }
}

function drawPacman() {
    // Animate mouth
    if (pacman.mouthOpening) {
        pacman.mouthOpen += 0.07;
        if (pacman.mouthOpen >= 0.5) pacman.mouthOpening = false;
    } else {
        pacman.mouthOpen -= 0.07;
        if (pacman.mouthOpen <= 0) pacman.mouthOpening = true;
    }

    ctx.save();
    ctx.translate(pacman.pixelX, pacman.pixelY);

    const angle = Math.atan2(pacman.dir.y, pacman.dir.x);
    ctx.rotate(angle);

    ctx.fillStyle = 'yellow';
    ctx.beginPath();
    ctx.arc(2, 0, pacman.radius, pacman.mouthOpen * Math.PI, (2 - pacman.mouthOpen) * Math.PI);
    ctx.lineTo(0, 0);
    ctx.fill();
    ctx.restore();
}

function drawGhosts() {
    ghostList.forEach(ghost => {
        ctx.fillStyle = ghost.mode === 'frightened' ? '#0000FF' : ghost.color;
        ctx.beginPath();
        ctx.arc(ghost.pixelX, ghost.pixelY, TILE_SIZE / 2.2, 0, 2 * Math.PI);
        ctx.fill();
    });
}

// --- Movement & Logic ---
function isWall(x, y, forPacman = false) {
    if (x < 0 || x >= COLS || y < 0 || y >= ROWS) return true;
    const tile = map[y][x];
    if (forPacman && tile === 4) {
        return true; // Pac-Man treats ghost door as a wall
    }
    return tile === 1;
}

function canTurn(character) {
    const tolerance = 3; // Fixed tolerance for better grid snapping
    const centerX = character.x * TILE_SIZE + TILE_SIZE / 2;
    const centerY = character.y * TILE_SIZE + TILE_SIZE / 2;
    const onGridX = Math.abs(character.pixelX - centerX) < tolerance;
    const onGridY = Math.abs(character.pixelY - centerY) < tolerance;
    return onGridX && onGridY;
}

function moveCharacter(character) {
    // Handle tunnel wraparound
    if (character.x <= 0 && character.dir.x === -1) {
        character.x = COLS - 1;
        character.pixelX = character.x * TILE_SIZE + TILE_SIZE / 2;
    } else if (character.x >= COLS - 1 && character.dir.x === 1) {
        character.x = 0;
        character.pixelX = character.x * TILE_SIZE + TILE_SIZE / 2;
    }

    // Check if we can turn at intersection BEFORE moving
    if (canTurn(character)) {
        // Snap to grid center
        character.pixelX = character.x * TILE_SIZE + TILE_SIZE / 2;
        character.pixelY = character.y * TILE_SIZE + TILE_SIZE / 2;

        // Try to turn in desired direction
        const nextTileX = character.x + character.nextDir.x;
        const nextTileY = character.y + character.nextDir.y;
        if (!isWall(nextTileX, nextTileY, character === pacman)) {
            character.dir = { ...character.nextDir };
        }

        // Check if current direction is blocked
        const currentTileX = character.x + character.dir.x;
        const currentTileY = character.y + character.dir.y;
        if (isWall(currentTileX, currentTileY, character === pacman)) {
            character.dir = { x: 0, y: 0 };
        }
    }

    // Update pixel position
    character.pixelX += character.dir.x * character.speed;
    character.pixelY += character.dir.y * character.speed;

    // Calculate current tile from pixel position
    const newTileX = Math.floor(character.pixelX / TILE_SIZE);
    const newTileY = Math.floor(character.pixelY / TILE_SIZE);
    
    // Clamp to valid range
    character.x = Math.max(0, Math.min(COLS - 1, newTileX));
    character.y = Math.max(0, Math.min(ROWS - 1, newTileY));
}

function updatePacman() {
    const prevTileX = pacman.x;
    const prevTileY = pacman.y;
    
    moveCharacter(pacman);
    
    // Check if we entered a new tile
    if (pacman.x !== prevTileX || pacman.y !== prevTileY) {
        const tile = map[pacman.y][pacman.x];
        if (tile === 0 || tile === 3) {
            eatPellet();
        } else {
            // Immediately stop chomp when entering empty tile
            stopChomping();
        }
    }
}

function updateGhosts() {
    ghostList.forEach(ghost => {
        if (ghost.state === 'in-house') {
            // Bob up and down while waiting
            if (ghost.pixelY <= 11 * TILE_SIZE || ghost.pixelY >= 12 * TILE_SIZE) {
                ghost.dir.y *= -1;
            }
            ghost.pixelY += ghost.dir.y * (ghost.speed / 2);
            
            // Update tile position
            ghost.y = Math.floor(ghost.pixelY / TILE_SIZE);
            return;
        }

        if (ghost.state === 'exiting') {
            const exitX = 13;
            const exitY = 9;

            if (ghost.x !== exitX) {
                ghost.nextDir = { x: Math.sign(exitX - ghost.x), y: 0 };
            } else {
                ghost.nextDir = { x: 0, y: -1 };
            }
            
            if (ghost.x === exitX && ghost.y === exitY) {
                ghost.state = 'chase';
                ghost.dir = { x: 0, y: 0 };
                ghost.nextDir = { x: -1, y: 0 };
            }
        }

        // Update target tile based on ghost personality (only when in chase mode)
        if (ghost.state === 'chase') {
            if (ghost.color === 'red') {
                ghost.targetTile = { x: pacman.x, y: pacman.y };
            } else if (ghost.color === 'pink') {
                ghost.targetTile = { 
                    x: pacman.x + pacman.dir.x * 4, 
                    y: pacman.y + pacman.dir.y * 4 
                };
            } else if (ghost.color === 'cyan') {
                const targetX = pacman.x + pacman.dir.x * 2;
                const targetY = pacman.y + pacman.dir.y * 2;
                ghost.targetTile = { 
                    x: targetX + (targetX - ghosts.blinky.x), 
                    y: targetY + (targetY - ghosts.blinky.y) 
                };
            } else {
                const dist = Math.hypot(ghost.x - pacman.x, ghost.y - pacman.y);
                if (dist > 8) {
                    ghost.targetTile = { x: pacman.x, y: pacman.y };
                } else {
                    ghost.targetTile = { x: 0, y: ROWS - 1 };
                }
            }
        }

        if (canTurn(ghost)) {
            if (ghost.state === 'chase') {
                let bestDir = { x: 0, y: 0 };
                let minDistance = Infinity;
                const possibleDirs = [
                    { x: 0, y: -1 },
                    { x: 1, y: 0 },
                    { x: 0, y: 1 },
                    { x: -1, y: 0 }
                ];

                const oppositeDir = { x: -ghost.dir.x, y: -ghost.dir.y };

                for (const dir of possibleDirs) {
                    if (dir.x === oppositeDir.x && dir.y === oppositeDir.y) {
                        continue;
                    }

                    const nextTileX = ghost.x + dir.x;
                    const nextTileY = ghost.y + dir.y;
                    
                    if (nextTileX < 0 || nextTileX >= COLS || nextTileY < 0 || nextTileY >= ROWS) {
                        continue;
                    }
                    
                    const tile = map[nextTileY][nextTileX];

                    if (tile !== 1 && tile !== 4) {
                        const dist = Math.hypot(nextTileX - ghost.targetTile.x, nextTileY - ghost.targetTile.y);
                        if (dist < minDistance) {
                            minDistance = dist;
                            bestDir = dir;
                        }
                    }
                }
                
                if (bestDir.x !== 0 || bestDir.y !== 0) {
                    ghost.nextDir = bestDir;
                }
            }
        }
        moveCharacter(ghost);
    });
}


function eatPellet() {
    const tile = map[pacman.y][pacman.x];
    
    if (tile === 0 || tile === 3) {
        // Play chomp immediately
        const chomp = chompSounds[currentChompIndex];
        chomp.currentTime = 0;
        chomp.play();
        currentChompIndex = (currentChompIndex + 1) % chompSounds.length;
        
        if (tile === 0) {
            gameState.score += 10;
        } else {
            gameState.score += 50;
            sounds.powerPellet.play();
        }
        map[pacman.y][pacman.x] = 2;
        gameState.pelletsRemaining--;
        scoreEl.textContent = gameState.score;
    }
}

function stopChomping() {
    // Stop all chomps when entering empty corridor
    chompSounds.forEach(c => {
        c.pause();
        c.currentTime = 0;
    });
}

function checkCollisions() {
    for (const ghost of ghostList) {
        const distance = Math.hypot(pacman.pixelX - ghost.pixelX, pacman.pixelY - ghost.pixelY);
        if (distance < pacman.radius + ghost.radius) {
            loseLife();
            return;
        }
    }
}

function loseLife() {
    if (gameState.isPaused) return;
    sounds.siren.pause();
    sounds.death.play();
    gameState.lives--;
    livesEl.textContent = gameState.lives;
    gameState.isPaused = true;
    pacman.dir = {x: 0, y: 0};

    if (gameState.lives <= 0) {
        gameOver();
    } else {
        setTimeout(() => {
            map = JSON.parse(JSON.stringify(mapOriginal));
            resetPositions();
            messageBottom.textContent = "PRESS SPACE TO TRY AGAIN";
            messageBottom.style.display = 'block';
            gameState.gameStarted = false;
        }, 2000);
    }
}

function gameOver() {
    gameState.gameOver = true;
    messageMain.textContent = "GAME OVER";
    messageMain.style.display = 'block';
}

function resetPositions() {
    pacman.x = 13;
    pacman.y = 17;
    pacman.pixelX = pacman.x * TILE_SIZE + TILE_SIZE / 2;
    pacman.pixelY = pacman.y * TILE_SIZE + TILE_SIZE / 2;
    pacman.dir = { x: 0, y: 0 };
    pacman.nextDir = { x: -1, y: 0 };

    ghosts.blinky.x = 13;
    ghosts.blinky.y = 11;
    ghosts.blinky.state = 'in-house';
    ghosts.blinky.pixelX = ghosts.blinky.x * TILE_SIZE + TILE_SIZE / 2;
    ghosts.blinky.pixelY = ghosts.blinky.y * TILE_SIZE + TILE_SIZE / 2;
    ghosts.blinky.dir = { x: 0, y: 1 };
    ghosts.blinky.nextDir = { x: 0, y: 1 };

    ghosts.pinky.x = 11;
    ghosts.pinky.y = 12;
    ghosts.pinky.state = 'in-house';
    ghosts.pinky.dir = { x: 0, y: 1 };
    ghosts.pinky.nextDir = { x: 0, y: 1 };
    ghosts.pinky.pixelX = ghosts.pinky.x * TILE_SIZE + TILE_SIZE / 2;
    ghosts.pinky.pixelY = ghosts.pinky.y * TILE_SIZE + TILE_SIZE / 2;

    ghosts.inky.x = 13;
    ghosts.inky.y = 12;
    ghosts.inky.state = 'in-house';
    ghosts.inky.dir = { x: 0, y: 1 };
    ghosts.inky.nextDir = { x: 0, y: 1 };
    ghosts.inky.pixelX = ghosts.inky.x * TILE_SIZE + TILE_SIZE / 2;
    ghosts.inky.pixelY = ghosts.inky.y * TILE_SIZE + TILE_SIZE / 2;

    ghosts.clyde.x = 15;
    ghosts.clyde.y = 12;
    ghosts.clyde.state = 'in-house';
    ghosts.clyde.dir = { x: 0, y: 1 };
    ghosts.clyde.nextDir = { x: 0, y: 1 };
    ghosts.clyde.pixelX = ghosts.clyde.x * TILE_SIZE + TILE_SIZE / 2;
    ghosts.clyde.pixelY = ghosts.clyde.y * TILE_SIZE + TILE_SIZE / 2;
}


function gameLoop() {
    if (!gameState.gameStarted) {
        draw();
        requestAnimationFrame(gameLoop);
        return;
    }

    if (!gameState.isPaused && !gameState.gameOver) {
        update();
    }
    
    draw();
    requestAnimationFrame(gameLoop);
}

function update() {
    updatePacman();
    updateGhosts();
    checkCollisions();
}

function draw() {
    ctx.fillStyle = 'black';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    drawMaze();
    drawPacman();
    drawGhosts();
}

document.addEventListener('keydown', (e) => {
    const keyEl = document.getElementById(`key-${e.key.toLowerCase()}`);
    if (keyEl) {
        keyEl.classList.add('active');
    }

    if (e.key === ' ' && !gameState.gameStarted) {
        startGame();
        e.preventDefault();
        return;
    }

    if (gameState.isPaused) return;
    let handled = true;
    switch (e.key) {
        case 'ArrowUp': case 'w': pacman.nextDir = { x: 0, y: -1 }; break;
        case 'ArrowDown': case 's': pacman.nextDir = { x: 0, y: 1 }; break;
        case 'ArrowLeft': case 'a': pacman.nextDir = { x: -1, y: 0 }; break;
        case 'ArrowRight': case 'd': pacman.nextDir = { x: 1, y: 0 }; break;
        default: handled = false;
    }
    if (handled) e.preventDefault();
});

document.addEventListener('keyup', (e) => {
    const keyEl = document.getElementById(`key-${e.key.toLowerCase()}`);
    if (keyEl) {
        keyEl.classList.remove('active');
    }
});

// --- Start ---
init();
gameLoop();
