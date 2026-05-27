// Stable Baseline Ms. Pac-Man (no audio dependencies)

const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');

// Grid
const TILE_SIZE = 20;
const ROWS = 31;
const COLS = 27;
canvas.width = COLS * TILE_SIZE;
canvas.height = ROWS * TILE_SIZE;

// Map (1 = Wall, 0 = Pellet, 3 = Power Pellet, 2 = Empty, 5 = Tunnel)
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
let map = JSON.parse(JSON.stringify(mapOriginal));

// State
const message = document.getElementById('message');
const scoreEl = document.getElementById('score');
const livesEl = document.getElementById('lives');
const state = { score: 0, lives: 3, started: false, paused: true, gameOver: false };

function createCharacter(speed) {
  return { x: 0, y: 0, px: 0, py: 0, dir: {x:0,y:0}, next: {x:0,y:0}, speed, radius: TILE_SIZE*0.45 };
}
const pacman = { ...createCharacter(1.7), mouth: 0, opening: true };
const ghosts = [
  { ...createCharacter(1.6), color: 'red'    },
  { ...createCharacter(1.6), color: 'pink'   },
  { ...createCharacter(1.6), color: 'cyan'   },
  { ...createCharacter(1.6), color: 'orange' }
];

function initPositions() {
  // Pac-Man center start
  pacman.x = 13; pacman.y = 17;
  pacman.px = pacman.x*TILE_SIZE + TILE_SIZE/2;
  pacman.py = pacman.y*TILE_SIZE + TILE_SIZE/2;
  pacman.dir = {x:0,y:0};
  pacman.next = {x:-1,y:0};

  // Start ghosts just outside the door to avoid house logic
  const starts = [ {x:13,y:9}, {x:11,y:9}, {x:15,y:9}, {x:13,y:7} ];
  ghosts.forEach((g,i)=>{
    g.x = starts[i].x; g.y = starts[i].y;
    g.px = g.x*TILE_SIZE + TILE_SIZE/2;
    g.py = g.y*TILE_SIZE + TILE_SIZE/2;
    g.dir = {x:0,y:0};
    g.next = {x:0,y:0};
  });
}

function isWall(x,y) {
  if (x<0||x>=COLS||y<0||y>=ROWS) return true;
  return map[y][x] === 1 || map[y][x] === 4; // Treat door as wall in baseline
}

function atCenter(c, tol=3) {
  const cx = c.x*TILE_SIZE + TILE_SIZE/2;
  const cy = c.y*TILE_SIZE + TILE_SIZE/2;
  return Math.abs(c.px-cx) < tol && Math.abs(c.py-cy) < tol;
}

function moveChar(c, isPac=false) {
  // Tunnel wrap
  if (c.x<=0 && c.dir.x===-1) { c.x = COLS-1; c.px = c.x*TILE_SIZE + TILE_SIZE/2; }
  else if (c.x>=COLS-1 && c.dir.x===1) { c.x = 0; c.px = c.x*TILE_SIZE + TILE_SIZE/2; }

  if (atCenter(c)) {
    // snap
    c.px = c.x*TILE_SIZE + TILE_SIZE/2;
    c.py = c.y*TILE_SIZE + TILE_SIZE/2;

    // desired turn if possible
    const nx = c.x + c.next.x;
    const ny = c.y + c.next.y;
    if (!isWall(nx,ny)) c.dir = { ...c.next };

    // block straight ahead
    const fx = c.x + c.dir.x;
    const fy = c.y + c.dir.y;
    if (isWall(fx,fy)) c.dir = {x:0,y:0};
  }

  // move
  c.px += c.dir.x * c.speed;
  c.py += c.dir.y * c.speed;

  // tile index from pixels
  c.x = Math.max(0, Math.min(COLS-1, Math.floor(c.px / TILE_SIZE)));
  c.y = Math.max(0, Math.min(ROWS-1, Math.floor(c.py / TILE_SIZE)));
}

function updatePacman() {
  const prevX = pacman.x, prevY = pacman.y;
  moveChar(pacman, true);
  if (pacman.x!==prevX || pacman.y!==prevY) {
    const t = map[pacman.y][pacman.x];
    if (t===0 || t===3) {
      state.score += (t===0?10:50);
      map[pacman.y][pacman.x] = 2;
      scoreEl.textContent = state.score;
    }
  }
}

function availableDirs(g) {
  const dirs = [ {x:0,y:-1}, {x:1,y:0}, {x:0,y:1}, {x:-1,y:0} ];
  const opp = { x: -g.dir.x, y: -g.dir.y };
  return dirs.filter(d=>!(d.x===opp.x && d.y===opp.y)).filter(d=>!isWall(g.x+d.x, g.y+d.y));
}

function updateGhosts() {
  ghosts.forEach(g => {
    if (atCenter(g)) {
      // choose direction: simple chase bias 60%
      const choices = availableDirs(g);
      if (choices.length===0) g.next = {x: -g.dir.x, y: -g.dir.y};
      else {
        let pick = choices[0];
        if (Math.random() < 0.6) {
          // pick the dir minimizing distance to Pac-Man
          let best = choices[0], bestD = Infinity;
          choices.forEach(d => {
            const tx = g.x + d.x, ty = g.y + d.y;
            const dist = Math.hypot(tx - pacman.x, ty - pacman.y);
            if (dist < bestD) { bestD = dist; best = d; }
          });
          pick = best;
        } else {
          pick = choices[Math.floor(Math.random()*choices.length)];
        }
        g.next = pick;
      }
    }
    moveChar(g);
  });
}

function checkCollisions() {
  for (const g of ghosts) {
    const d = Math.hypot(pacman.px - g.px, pacman.py - g.py);
    if (d < pacman.radius + TILE_SIZE/2.2) {
      // lose a life
      state.lives--; livesEl.textContent = state.lives;
      if (state.lives <= 0) {
        state.gameOver = true; state.paused = true; state.started = false;
        message.textContent = 'GAME OVER - PRESS SPACE';
        message.style.display = 'block';
      } else {
        // reset positions only
        initPositions();
        state.paused = true; // brief ready pause
        message.textContent = 'READY!';
        message.style.display = 'block';
        setTimeout(()=>{ state.paused = false; message.style.display='none'; }, 800);
      }
      return;
    }
  }
}

function drawMaze() {
  for (let r=0;r<ROWS;r++) {
    for (let c=0;c<COLS;c++) {
      const t = map[r][c];
      const x = c*TILE_SIZE, y = r*TILE_SIZE;
      if (t===1) {
        ctx.fillStyle = '#0033cc';
        ctx.fillRect(x,y,TILE_SIZE,TILE_SIZE);
      } else if (t===0) {
        ctx.fillStyle = '#fff';
        ctx.beginPath(); ctx.arc(x+TILE_SIZE/2, y+TILE_SIZE/2, TILE_SIZE/8, 0, Math.PI*2); ctx.fill();
      } else if (t===3) {
        ctx.fillStyle = '#fff';
        ctx.beginPath(); ctx.arc(x+TILE_SIZE/2, y+TILE_SIZE/2, TILE_SIZE/3, 0, Math.PI*2); ctx.fill();
      } else if (t===4) {
        ctx.fillStyle = 'pink';
        ctx.fillRect(x, y+TILE_SIZE*0.4, TILE_SIZE, TILE_SIZE*0.2);
      }
    }
  }
}

function drawPacman() {
  // mouth animation
  pacman.opening ? pacman.mouth += 0.07 : pacman.mouth -= 0.07;
  if (pacman.mouth >= 0.5) pacman.opening = false;
  if (pacman.mouth <= 0) pacman.opening = true;

  ctx.save();
  ctx.translate(pacman.px, pacman.py);
  const angle = Math.atan2(pacman.dir.y, pacman.dir.x);
  ctx.rotate(angle);
  ctx.fillStyle = 'yellow';
  ctx.beginPath();
  ctx.arc(2, 0, pacman.radius, pacman.mouth*Math.PI, (2-pacman.mouth)*Math.PI);
  ctx.lineTo(0,0);
  ctx.fill();
  ctx.restore();
}

function drawGhosts() {
  ghosts.forEach(g=>{
    ctx.fillStyle = g.color;
    ctx.beginPath();
    ctx.arc(g.px, g.py, TILE_SIZE/2.2, 0, Math.PI*2);
    ctx.fill();
  });
}

function update() {
  if (!state.started || state.paused || state.gameOver) return;
  updatePacman();
  updateGhosts();
  checkCollisions();
}

function draw() {
  ctx.fillStyle = 'black';
  ctx.fillRect(0,0,canvas.width, canvas.height);
  drawMaze();
  drawPacman();
  drawGhosts();
}

function loop() {
  update();
  draw();
  requestAnimationFrame(loop);
}

// Input
window.addEventListener('keydown', (e)=>{
  if (e.key === ' ') {
    if (!state.started) {
      state.started = true; state.paused = true; message.textContent = 'READY!'; message.style.display='block';
      setTimeout(()=>{ state.paused = false; message.style.display='none'; }, 800);
    } else if (state.gameOver) {
      // reset everything
      state.score = 0; scoreEl.textContent = 0;
      state.lives = 3; livesEl.textContent = 3;
      map = JSON.parse(JSON.stringify(mapOriginal));
      state.gameOver = false;
      initPositions();
      state.paused = true; message.textContent = 'READY!'; message.style.display='block';
      setTimeout(()=>{ state.paused = false; message.style.display='none'; }, 800);
    }
    e.preventDefault(); return;
  }
  if (state.paused || !state.started || state.gameOver) return;
  switch (e.key) {
    case 'ArrowUp': case 'w': pacman.next = {x:0,y:-1}; break;
    case 'ArrowDown': case 's': pacman.next = {x:0,y:1}; break;
    case 'ArrowLeft': case 'a': pacman.next = {x:-1,y:0}; break;
    case 'ArrowRight': case 'd': pacman.next = {x:1,y:0}; break;
  }
});

// Boot
(() => {
  scoreEl.textContent = state.score;
  livesEl.textContent = state.lives;
  initPositions();
  message.style.display = 'block';
  loop();
})();
