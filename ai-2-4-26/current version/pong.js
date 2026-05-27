const canvas = document.getElementById('pongCanvas');
const ctx = canvas.getContext('2d');
const player1ScoreEl = document.getElementById('player1-score');
const player2ScoreEl = document.getElementById('player2-score');
const startBtn = document.getElementById('start-btn');
const restartBtn = document.getElementById('restart-btn');
const quitBtn = document.getElementById('quit-btn');
const winningScoreInput = document.getElementById('winning-score');
const winningScoreValue = document.getElementById('winning-score-value');
const gameStateEl = document.getElementById('game-state');
const winnerEl = document.getElementById('winner');

canvas.width = 1200;
canvas.height = 600;

const paddleWidth = 10;
const paddleHeight = 80;

let player1 = {
    x: 10,
    y: canvas.height / 2 - paddleHeight / 2,
    score: 0
};

let player2 = {
    x: canvas.width - 20,
    y: canvas.height / 2 - paddleHeight / 2,
    score: 0
};

let ball = {
    x: canvas.width / 2,
    y: canvas.height / 2,
    radius: 8,
    speed: 5,
    velocityX: 5,
    velocityY: 5
};

const keys = {};
let gameState = 'initial';
let winningScore = 10;
let animationId = null;
let hasPlayed = false;
let mouseY = 0;
let isTyping = false;
let difficulty = 'medium';

const audioContext = new (window.AudioContext || window.webkitAudioContext)();

function playPaddleHit() {
    const oscillator = audioContext.createOscillator();
    const gainNode = audioContext.createGain();
    
    oscillator.type = 'sawtooth';
    oscillator.connect(gainNode);
    gainNode.connect(audioContext.destination);
    
    oscillator.frequency.setValueAtTime(80, audioContext.currentTime);
    
    gainNode.gain.setValueAtTime(0.5, audioContext.currentTime);
    gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.15);
    
    oscillator.start(audioContext.currentTime);
    oscillator.stop(audioContext.currentTime + 0.15);
}

function playWallBounce() {
    const oscillator = audioContext.createOscillator();
    const gainNode = audioContext.createGain();
    
    oscillator.connect(gainNode);
    gainNode.connect(audioContext.destination);
    
    oscillator.frequency.setValueAtTime(440, audioContext.currentTime);
    oscillator.frequency.exponentialRampToValueAtTime(880, audioContext.currentTime + 0.1);
    
    gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
    gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.1);
    
    oscillator.start(audioContext.currentTime);
    oscillator.stop(audioContext.currentTime + 0.1);
}

function updateScores() {
    player1ScoreEl.textContent = player1.score;
    player2ScoreEl.textContent = player2.score;
}

function resetGame() {
    player1.score = 0;
    player2.score = 0;
    updateScores();
    resetBall();
}

function resetBall() {
    ball.x = canvas.width / 2;
    ball.y = canvas.height / 2;
    ball.speed = 5;
    ball.velocityX = 5 * (Math.random() > 0.5 ? 1 : -1);
    ball.velocityY = 5 * (Math.random() > 0.5 ? 1 : -1);
}

function setGameState(state) {
    gameState = state;
    
    if (state === 'initial') {
        winningScoreInput.disabled = false;
        gameStateEl.textContent = 'Press SPACE to ' + (hasPlayed ? 'Restart!' : 'Start!');
        winnerEl.textContent = '';
    } else if (state === 'gameover') {
        winningScoreInput.disabled = false;
        gameStateEl.textContent = 'Press SPACE to Restart!';
        const winnerText = player1.score >= winningScore ? 'Player 1 Wins!' : 'Player 2 Wins!';
        winnerEl.textContent = winnerText;
    } else if (state === 'playing') {
        winningScoreInput.disabled = true;
        gameStateEl.textContent = 'Press SPACE to Quit! | SHIFT to Pause';
        winnerEl.textContent = '';
    } else if (state === 'paused') {
        gameStateEl.textContent = 'PAUSED - Press SHIFT to Resume';
        winnerEl.textContent = '';
    }
}

document.addEventListener('keydown', (e) => {
    keys[e.key] = true;
    
    if (e.key === ' ' || e.key === 'Spacebar') {
        e.preventDefault();
        
        if (gameState === 'initial') {
            if (audioContext.state === 'suspended') {
                audioContext.resume();
            }
            hasPlayed = true;
            setGameState('playing');
        } else if (gameState === 'gameover') {
            resetGame();
            setGameState('playing');
        } else if (gameState === 'playing') {
            resetGame();
            setGameState('initial');
        }
    }
    
    if (e.key === 'Shift') {
        e.preventDefault();
        
        if (gameState === 'playing') {
            setGameState('paused');
        } else if (gameState === 'paused') {
            setGameState('playing');
        }
    }
});

document.addEventListener('keyup', (e) => {
    keys[e.key] = false;
});

document.addEventListener('mousemove', (e) => {
    const rect = canvas.getBoundingClientRect();
    mouseY = e.clientY - rect.top;
});



winningScoreInput.addEventListener('input', (e) => {
    isTyping = true;
    
    let inputValue = e.target.value;
    
    // Remove any non-digit characters
    inputValue = inputValue.replace(/\D/g, '');
    
    // Limit to 2 digits
    if (inputValue.length > 2) {
        inputValue = inputValue.slice(0, 2);
    }
    
    // Convert to number and validate range
    let value = parseInt(inputValue);
    if (isNaN(value) || value < 1) {
        value = 1;
        inputValue = '1';
    } else if (value > 99) {
        value = 99;
        inputValue = '99';
    }
    
    // Update the input field with sanitized value
    e.target.value = inputValue;
    
    // Update game variables
    winningScore = value;
    winningScoreValue.textContent = value;
});

winningScoreInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
        e.preventDefault();
        isTyping = false;
        winningScoreInput.blur();
    }
});

winningScoreInput.addEventListener('mouseout', (e) => {
    // Only auto-finalize if user hasn't been typing
    if (document.activeElement === winningScoreInput && !isTyping) {
        winningScoreInput.blur();
    }
});

winningScoreInput.addEventListener('blur', (e) => {
    isTyping = false;
});

// Difficulty selector
const difficultySelect = document.getElementById('difficulty');
difficultySelect.addEventListener('change', (e) => {
    difficulty = e.target.value;
    
    // Update CSS class for color styling
    difficultySelect.className = difficulty;
});

function checkWinner() {
    if (player1.score >= winningScore) {
        setGameState('gameover');
        return true;
    }
    if (player2.score >= winningScore) {
        setGameState('gameover');
        return true;
    }
    return false;
}

function update() {
    if (gameState !== 'playing') return;
    
    if (keys['w'] || keys['W']) {
        player1.y -= 7;
    }
    if (keys['s'] || keys['S']) {
        player1.y += 7;
    }
    // AI control for Player 2 with difficulty and random mistakes
    const difficultySettings = {
        easy: { speed: 5, mistakeChance: 0.15, deadZone: 20 },      // Keep as is - good balance
        medium: { speed: 5.5, mistakeChance: 0.20, deadZone: 25 },  // Slightly harder than easy
        hard: { speed: 6, mistakeChance: 0.15, deadZone: 20 },      // Challenging but beatable
        expert: { speed: 6.5, mistakeChance: 0.10, deadZone: 15 }    // Hard but not impossible
    };
    
    const settings = difficultySettings[difficulty];
    const paddleCenter = player2.y + paddleHeight / 2;
    const ballY = ball.y;
    
    // Random mistake - sometimes AI moves in wrong direction or not at all
    const makeMistake = Math.random() < settings.mistakeChance;
    
    if (!makeMistake) {
        // Normal AI behavior - follow the ball
        if (paddleCenter < ballY - settings.deadZone) {
            player2.y += settings.speed;
        } else if (paddleCenter > ballY + settings.deadZone) {
            player2.y -= settings.speed;
        }
    } else {
        // Make a random mistake
        const mistakeType = Math.random();
        if (mistakeType < 0.33) {
            // Move in wrong direction
            if (paddleCenter < ballY) {
                player2.y -= settings.speed;
            } else {
                player2.y += settings.speed;
            }
        } else if (mistakeType < 0.66) {
            // Don't move at all (freeze)
        } else {
            // Move randomly
            if (Math.random() < 0.5) {
                player2.y += settings.speed;
            } else {
                player2.y -= settings.speed;
            }
        }
    }
    
    if (mouseY > 0) {
        // Enhanced mouse control with higher movement ratio for addictive gameplay
        const targetY = mouseY - paddleHeight / 2;
        const mouseSpeed = 0.15; // Higher ratio for more responsive movement
        player1.y += (targetY - player1.y) * mouseSpeed;
    }

    player1.y = Math.max(0, Math.min(canvas.height - paddleHeight, player1.y));
    player2.y = Math.max(0, Math.min(canvas.height - paddleHeight, player2.y));

    ball.x += ball.velocityX;
    ball.y += ball.velocityY;

    if (ball.y - ball.radius < 0 || ball.y + ball.radius > canvas.height) {
        ball.velocityY = -ball.velocityY;
        playWallBounce();
    }

    if (ball.x - ball.radius < player1.x + paddleWidth &&
        ball.y > player1.y &&
        ball.y < player1.y + paddleHeight) {
        ball.velocityX = -ball.velocityX;
        ball.speed += 0.5;
        ball.velocityX = ball.velocityX > 0 ? ball.speed : -ball.speed;
        playPaddleHit();
    }

    if (ball.x + ball.radius > player2.x &&
        ball.y > player2.y &&
        ball.y < player2.y + paddleHeight) {
        ball.velocityX = -ball.velocityX;
        ball.speed += 0.5;
        ball.velocityX = ball.velocityX > 0 ? ball.speed : -ball.speed;
        playPaddleHit();
    }

    if (ball.x < 0) {
        player2.score++;
        updateScores();
        if (!checkWinner()) {
            resetBall();
        }
    }

    if (ball.x > canvas.width) {
        player1.score++;
        updateScores();
        if (!checkWinner()) {
            resetBall();
        }
    }
}

function draw() {
    ctx.fillStyle = '#1a1a1a';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Draw Player 1 paddle with cyan glow
    ctx.shadowColor = '#00ffff';
    ctx.shadowBlur = 20;
    ctx.fillStyle = '#00ffff';
    ctx.fillRect(player1.x, player1.y, paddleWidth, paddleHeight);
    
    // Draw Player 2 paddle with magenta glow
    ctx.shadowColor = '#ff00ff';
    ctx.shadowBlur = 20;
    ctx.fillStyle = '#ff00ff';
    ctx.fillRect(player2.x, player2.y, paddleWidth, paddleHeight);

    // Draw ball with rave-party green glow
    ctx.shadowColor = '#00ff00';
    ctx.shadowBlur = 25;
    ctx.beginPath();
    ctx.arc(ball.x, ball.y, ball.radius, 0, Math.PI * 2);
    ctx.fillStyle = '#00ff00';
    ctx.fill();
    ctx.closePath();

    // Reset shadow for center line
    ctx.shadowBlur = 0;
    ctx.setLineDash([5, 15]);
    ctx.beginPath();
    ctx.moveTo(canvas.width / 2, 0);
    ctx.lineTo(canvas.width / 2, canvas.height);
    ctx.strokeStyle = '#fff';
    ctx.stroke();
    ctx.setLineDash([]);
}

function gameLoop() {
    update();
    draw();
    animationId = requestAnimationFrame(gameLoop);
}

gameLoop();
setGameState('initial');