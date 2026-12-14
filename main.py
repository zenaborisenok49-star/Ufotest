<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>F-Token Clicker Deluxe</title>
<style>
  * {
    box-sizing: border-box;
    user-select: none;
    -webkit-user-select: none;
    -webkit-tap-highlight-color: transparent;
    touch-action: manipulation;
    margin: 0;
    padding: 0;
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
  }

  body {
    background-color: #120b00;
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: 100vh;
    overflow: hidden;
    padding: 10px;
    background-image: radial-gradient(circle at center, #2a1a00 0%, #120b00 100%);
  }

  .game-screen {
    width: 720px;
    height: 1610px;
    max-width: 98vw;
    max-height: 96vh;
    background: linear-gradient(180deg, #b86b00 0%, #d98200 50%, #995200 100%);
    border-radius: 20px;
    box-shadow: 0 0 40px rgba(0, 0, 0, 0.85), inset 0 0 30px rgba(255, 190, 0, 0.3);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: center;
    padding: 14px 16px;
    position: relative;
    transition: width 0.3s cubic-bezier(0.25, 0.8, 0.25, 1), height 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
    overflow: hidden;
  }

  .game-screen.level-up-flash {
    animation: flashGreen 0.4s ease-out;
  }

  @keyframes flashGreen {
    0% { box-shadow: inset 0 0 100px rgba(0, 255, 0, 0.8); }
    100% { box-shadow: inset 0 0 30px rgba(255, 190, 0, 0.3); }
  }

  .dark-gold {
    color: #3d2400;
    text-shadow: 0 1px 1px rgba(255, 215, 0, 0.45);
    font-weight: 900;
  }

  .top-bar {
    width: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    z-index: 10;
  }

  .header-row {
    width: 100%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
  }

  .left-controls {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  #fps-counter {
    font-size: 18px;
    letter-spacing: 1px;
    background: rgba(255, 225, 150, 0.35);
    padding: 4px 10px;
    border-radius: 8px;
    border: 1px solid rgba(61, 36, 0, 0.3);
    min-width: 55px;
    text-align: center;
    font-variant-numeric: tabular-nums;
  }

  #sound-btn, #res-select {
    background: linear-gradient(180deg, #ffd24c 0%, #e09600 100%);
    border: 2px solid #5c3700;
    border-radius: 8px;
    padding: 4px 8px;
    font-size: 14px;
    font-weight: 800;
    color: #3d2400;
    cursor: pointer;
    transition: transform 0.1s, filter 0.1s;
  }
  
  #sound-btn:active { transform: scale(0.9); }
  #sound-btn:hover { filter: brightness(1.1); }

  #score-display {
    font-size: 48px;
    line-height: 1;
    margin-top: 2px;
    transition: transform 0.1s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  }

  .score-pop {
    transform: scale(1.1);
  }

  .level-box {
    width: 100%;
    max-width: 440px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .level-header {
    display: flex;
    justify-content: space-between;
    font-size: 13px;
  }

  .xp-track {
    width: 100%;
    height: 14px;
    background: rgba(61, 36, 0, 0.45);
    border-radius: 999px;
    overflow: hidden;
    border: 1px solid #4a2800;
    box-shadow: inset 0 2px 4px rgba(0,0,0,0.5);
  }

  .xp-fill {
    width: 0%;
    height: 100%;
    background: linear-gradient(90deg, #ffe666 0%, #fff7b2 100%);
    transition: width 0.15s ease-out;
    box-shadow: 0 0 10px rgba(255, 255, 0, 0.5);
  }

  .arena-4-3 {
    width: 100%;
    max-width: 520px;
    aspect-ratio: 4 / 3;
    max-height: 45%;
    border: 2px solid rgba(61, 36, 0, 0.25);
    border-radius: 18px;
    background: rgba(255, 170, 0, 0.12);
    display: flex;
    justify-content: center;
    align-items: center;
    position: relative;
    overflow: hidden;
    margin: 6px 0;
    box-shadow: inset 0 0 20px rgba(0,0,0,0.1);
  }

  .token-btn {
    width: 60%;
    height: 60%;
    cursor: pointer;
    transition: transform 0.08s cubic-bezier(0.25, 0.8, 0.25, 1);
    filter: drop-shadow(0 15px 25px rgba(40, 20, 0, 0.6));
    will-change: transform;
  }

  .token-btn:active, .token-btn.clicked {
    transform: scale(0.85);
  }

  .particle {
    position: absolute;
    width: 8px;
    height: 8px;
    background: #ffcc00;
    border-radius: 50%;
    pointer-events: none;
    opacity: 1;
    transform: translate(0, 0) scale(1);
    transition: transform 0.6s cubic-bezier(0.25, 0.46, 0.45, 0.94), opacity 0.6s ease-out;
    box-shadow: 0 0 10px #ffcc00;
    z-index: 5;
  }

  .bottom-panel {
    width: 100%;
    max-width: 520px;
    background: rgba(255, 235, 190, 0.95);
    border-radius: 16px;
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.3);
    z-index: 10;
  }

  .stats-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    text-align: center;
    gap: 4px;
    background: rgba(61, 36, 0, 0.1);
    padding: 6px;
    border-radius: 10px;
  }

  .stat-label {
    font-size: 11px;
    opacity: 0.85;
    text-transform: uppercase;
  }

  .stat-value {
    font-size: 18px;
    font-variant-numeric: tabular-nums;
  }

  .upgrades {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }

  .upg-btn {
    background: linear-gradient(180deg, #ffd24c 0%, #e09600 100%);
    border: 2px solid #5c3700;
    border-radius: 12px;
    padding: 10px 6px;
    cursor: pointer;
    text-align: center;
    transition: filter 0.1s, transform 0.1s;
    box-shadow: 0 4px 0 #5c3700;
  }

  .upg-btn:hover:not(:disabled) {
    filter: brightness(1.1);
  }

  .upg-btn:active:not(:disabled) {
    transform: translateY(4px);
    box-shadow: 0 0 0 #5c3700;
  }

  .upg-btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
    filter: grayscale(0.5);
    box-shadow: 0 4px 0 #3d2400;
  }

  .upg-title {
    font-size: 14px;
    display: block;
    pointer-events: none;
  }

  .upg-cost {
    font-size: 13px;
    display: block;
    margin-top: 4px;
    pointer-events: none;
    color: #6b4000;
  }

  .floating-num {
    position: absolute;
    pointer-events: none;
    font-size: 28px;
    font-weight: 900;
    color: #fff3b0;
    text-shadow: 0 2px 4px #3d2400, 0 0 10px rgba(255,255,0,0.5);
    animation: floatUp 0.8s cubic-bezier(0.25, 0.46, 0.45, 0.94) forwards;
    z-index: 20;
  }

  .floating-num.crit {
    font-size: 36px;
    color: #ff3300;
    text-shadow: 0 2px 4px #000, 0 0 15px #ff3300;
  }

  @keyframes floatUp {
    0% { opacity: 1; transform: translateY(0) scale(0.8); }
    20% { transform: translateY(-20px) scale(1.2); }
    100% { opacity: 0; transform: translateY(-90px) scale(1); }
  }
</style>
</head>
<body>

<div class="game-screen" id="game-container">
  <div class="top-bar">
    <div class="header-row">
      <div class="left-controls">
        <div id="fps-counter" class="dark-gold">60</div>
        <button id="sound-btn" title="Вкл/Выкл звук">🔊</button>
      </div>
      <select id="res-select" title="Выбор разрешения">
        <option value="720x1610" selected>720 × 1610</option>
        <option value="640x480">640 × 480 (4:3)</option>
        <option value="800x600">800 × 600 (4:3)</option>
        <option value="1024x768">1024 × 768 (4:3)</option>
        <option value="1280x960">1280 × 960 (4:3)</option>
        <option value="1920x1080">1920 × 1080 (Full HD)</option>
      </select>
    </div>

    <div id="score-display" class="dark-gold">0</div>

    <div class="level-box">
      <div class="level-header">
        <span class="dark-gold" id="level-label">Уровень 1 (x1)</span>
        <span class="dark-gold" id="xp-label">0 / 25 кликов</span>
      </div>
      <div class="xp-track">
        <div class="xp-fill" id="xp-fill"></div>
      </div>
    </div>
  </div>

  <div class="arena-4-3" id="arena">
    <svg class="token-btn" id="coin" viewBox="0 0 200 200" preserveAspectRatio="xMidYMid meet">
      <defs>
        <radialGradient id="goldGrad" cx="40%" cy="35%" r="65%">
          <stop offset="0%" stop-color="#fff48f"/>
          <stop offset="45%" stop-color="#ffcc00"/>
          <stop offset="85%" stop-color="#d47a00"/>
          <stop offset="100%" stop-color="#8a4700"/>
        </radialGradient>
        <linearGradient id="rimGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#ffe680"/>
          <stop offset="50%" stop-color="#c97a00"/>
          <stop offset="100%" stop-color="#703b00"/>
        </linearGradient>
      </defs>

      <path d="M 100 18 A 82 82 0 1 1 32 145 L 48 135 A 63 63 0 1 0 100 37 Z" fill="url(#rimGrad)" stroke="#4a2800" stroke-width="2"/>
      <path d="M 22 75 A 82 82 0 0 0 26 130 L 44 123 A 63 63 0 0 1 40 82 Z" fill="url(#rimGrad)" stroke="#4a2800" stroke-width="2"/>
      <polygon points="40,152 55,142 66,156 50,166" fill="url(#rimGrad)" stroke="#4a2800" stroke-width="2"/>

      <circle cx="100" cy="100" r="62" fill="#3d1e00"/>

      <polygon points="52,52 75,65 65,75" fill="#fff2a6" stroke="#4a2800" stroke-width="1.5"/>
      <polygon points="148,52 135,75 125,65" fill="#ffd24c" stroke="#4a2800" stroke-width="1.5"/>
      <polygon points="148,148 125,135 135,125" fill="#b86b00" stroke="#4a2800" stroke-width="1.5"/>
      <polygon points="52,148 65,125 75,135" fill="#ffd24c" stroke="#4a2800" stroke-width="1.5"/>

      <polygon points="100,4 111,48 89,48" fill="url(#rimGrad)" stroke="#4a2800" stroke-width="2"/>
      <polygon points="100,196 111,152 89,152" fill="url(#rimGrad)" stroke="#4a2800" stroke-width="2"/>
      <polygon points="4,100 48,89 48,111" fill="url(#rimGrad)" stroke="#4a2800" stroke-width="2"/>
      <polygon points="196,100 152,89 152,111" fill="url(#rimGrad)" stroke="#4a2800" stroke-width="2"/>

      <circle cx="100" cy="100" r="54" fill="url(#rimGrad)" stroke="#4a2800" stroke-width="2.5"/>
      <circle cx="100" cy="100" r="46" fill="url(#goldGrad)" stroke="#7a4200" stroke-width="2"/>

      <ellipse cx="76" cy="76" rx="10" ry="7" transform="rotate(-35 76 76)" fill="#ffffff" opacity="0.75"/>

      <path d="M 83 68 H 121 V 82 H 98 V 93 H 117 V 107 H 98 V 133 H 83 Z" fill="#ffffff" stroke="#b86b00" stroke-width="1.5"/>
    </svg>
  </div>

  <div class="bottom-panel">
    <div class="stats-grid">
      <div>
        <div class="stat-label dark-gold">Кликов</div>
        <div class="stat-value dark-gold" id="total-clicks">0</div>
      </div>
      <div>
        <div class="stat-label dark-gold">За клик</div>
        <div class="stat-value dark-gold" id="click-power">+1</div>
      </div>
      <div>
        <div class="stat-label dark-gold">Автоклик</div>
        <div class="stat-value dark-gold" id="auto-cps">0 /с</div>
      </div>
    </div>

    <div class="upgrades">
      <button class="upg-btn" id="btn-power">
        <span class="upg-title dark-gold">Сила +1</span>
        <span class="upg-cost dark-gold" id="cost-power">Цена: 15</span>
      </button>
      <button class="upg-btn" id="btn-auto">
        <span class="upg-title dark-gold">Авто +1/с</span>
        <span class="upg-cost dark-gold" id="cost-auto">Цена: 50</span>
      </button>
    </div>
  </div>
</div>

<script>
  // --- Состояние игры ---
  let score = 0;
  let totalClicks = 0;
  let clickPower = 1;
  let autoCps = 0;
  let level = 1;
  let xp = 0;
  let xpNeeded = 25;
  let powerCost = 15;
  let autoCost = 50;
  let soundEnabled = true;
  
  // Для плавного автоклика
  let lastTime = performance.now();
  let autoClickAccumulator = 0;

  // --- DOM Элементы ---
  const container = document.getElementById('game-container');
  const resSelect = document.getElementById('res-select');
  const soundBtn = document.getElementById('sound-btn');
  const scoreEl = document.getElementById('score-display');
  const levelLabel = document.getElementById('level-label');
  const xpLabel = document.getElementById('xp-label');
  const xpFill = document.getElementById('xp-fill');
  const clicksEl = document.getElementById('total-clicks');
  const powerEl = document.getElementById('click-power');
  const autoEl = document.getElementById('auto-cps');
  const costPowerEl = document.getElementById('cost-power');
  const costAutoEl = document.getElementById('cost-auto');
  const btnPower = document.getElementById('btn-power');
  const btnAuto = document.getElementById('btn-auto');
  const coin = document.getElementById('coin');
  const arena = document.getElementById('arena');
  const fpsEl = document.getElementById('fps-counter');

  // --- Аудио (Web Audio API) ---
  let audioCtx = null;
  function initAudio() {
    if (!audioCtx) {
      audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioCtx.state === 'suspended') audioCtx.resume();
  }

  function playSound(type) {
    if (!soundEnabled) return;
    initAudio();
    const now = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();

    if (type === 'levelup') {
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(440, now);
      osc.frequency.exponentialRampToValueAtTime(880, now + 0.1);
      osc.frequency.exponentialRampToValueAtTime(1200, now + 0.2);
      gain.gain.setValueAtTime(0.3, now);
      gain.gain.exponentialRampToValueAtTime(0.01, now + 0.3);
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.start(now); osc.stop(now + 0.3);
    } else if (type === 'buy') {
      osc.type = 'square';
      osc.frequency.setValueAtTime(600, now);
      osc.frequency.exponentialRampToValueAtTime(300, now + 0.1);
      gain.gain.setValueAtTime(0.1, now);
      gain.gain.exponentialRampToValueAtTime(0.01, now + 0.1);
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.start(now); osc.stop(now + 0.1);
    } else {
      osc.type = 'sine';
      const baseFreq = 300 + Math.random() * 50;
      osc.frequency.setValueAtTime(baseFreq, now);
      osc.frequency.exponentialRampToValueAtTime(100, now + 0.05);
      gain.gain.setValueAtTime(0.2, now);
      gain.gain.exponentialRampToValueAtTime(0.01, now + 0.05);
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.start(now); osc.stop(now + 0.05);
    }
  }

  // --- UI Обновление ---
  let lastScoreStr = "";
  function updateUI() {
    const currentScore = Math.floor(score);
    const scoreStr = currentScore.toLocaleString('ru-RU');
    
    if (scoreStr !== lastScoreStr) {
      scoreEl.textContent = scoreStr;
      lastScoreStr = scoreStr;
      
      // Анимация пульсации счета
      scoreEl.classList.remove('score-pop');
      void scoreEl.offsetWidth;
      scoreEl.classList.add('score-pop');
      setTimeout(() => scoreEl.classList.remove('score-pop'), 100);
    }

    const totalGain = clickPower * level;
    levelLabel.textContent = `Уровень ${level} (x${level})`;
    xpLabel.textContent = `${xp} / ${xpNeeded} кликов`;
    xpFill.style.width = Math.min(100, (xp / xpNeeded) * 100) + '%';

    clicksEl.textContent = totalClicks.toLocaleString('ru-RU');
    powerEl.textContent = '+' + totalGain.toLocaleString('ru-RU');
    autoEl.textContent = (autoCps * level).toLocaleString('ru-RU') + ' /с';
    costPowerEl.textContent = 'Цена: ' + powerCost.toLocaleString('ru-RU');
    costAutoEl.textContent = 'Цена: ' + autoCost.toLocaleString('ru-RU');

    btnPower.disabled = currentScore < powerCost;
    btnAuto.disabled = currentScore < autoCost;
  }

  // --- Визуальные эффекты ---
  function spawnFloatingText(x, y, amount, isCrit = false) {
    const el = document.createElement('div');
    el.className = 'floating-num' + (isCrit ? ' crit' : '');
    el.textContent = '+' + amount.toLocaleString('ru-RU');
    
    // Координаты относительно арены
    const rect = arena.getBoundingClientRect();
    const relX = x - rect.left;
    const relY = y - rect.top;
    
    el.style.left = (relX - 20) + 'px';
    el.style.top = (relY - 30) + 'px';
    
    arena.appendChild(el);
    setTimeout(() => el.remove(), 800);
  }

  function spawnParticles(x, y) {
    const rect = arena.getBoundingClientRect();
    const relX = x - rect.left;
    const relY = y - rect.top;
    
    for (let i = 0; i < 6; i++) {
      const p = document.createElement('div');
      p.className = 'particle';
      p.style.left = relX + 'px';
      p.style.top = relY + 'px';
      
      const angle = Math.random() * Math.PI * 2;
      const distance = 40 + Math.random() * 60;
      const tx = Math.cos(angle) * distance;
      const ty = Math.sin(angle) * distance;
      
      p.style.transform = `translate(${tx}px, ${ty}px) scale(0)`;
      
      arena.appendChild(p);
      
      requestAnimationFrame(() => {
        p.style.transform = `translate(${tx}px, ${ty}px) scale(1)`;
        p.style.opacity = '0';
      });
      
      setTimeout(() => p.remove(), 600);
    }
  }

  // --- Игровая логика ---
  function handleClick(e) {
    initAudio(); // Разблокировка звука при первом клике
    const gain = clickPower * level;
    
    // Шанс крита 10%
    const isCrit = Math.random() < 0.1;
    const finalGain = isCrit ? gain * 5 : gain;
    
    score += finalGain;
    totalClicks += 1;
    xp += 1;

    let leveledUp = false;
    if (xp >= xpNeeded) {
      xp -= xpNeeded;
      level += 1;
      xpNeeded = Math.round(xpNeeded * 1.45);
      leveledUp = true;
      
      container.classList.add('level-up-flash');
      setTimeout(() => container.classList.remove('level-up-flash'), 400);
    }

    playSound(leveledUp ? 'levelup' : 'click');
    spawnFloatingText(e.clientX, e.clientY, finalGain, isCrit);
    spawnParticles(e.clientX, e.clientY);
    
    // Визуальный отклик кнопки
    coin.classList.add('clicked');
    setTimeout(() => coin.classList.remove('clicked'), 80);

    updateUI();
  }

  coin.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    handleClick(e);
  });

  btnPower.addEventListener('click', () => {
    const currentScore = Math.floor(score);
    if (currentScore >= powerCost) {
      score -= powerCost;
      clickPower += 1;
      powerCost = Math.round(powerCost * 1.6);
      playSound('buy');
      updateUI();
    }
  });

  btnAuto.addEventListener('click', () => {
    const currentScore = Math.floor(score);
    if (currentScore >= autoCost) {
      score -= autoCost;
      autoCps += 1;
      autoCost = Math.round(autoCost * 1.7);
      playSound('buy');
      updateUI();
    }
  });

  soundBtn.addEventListener('click', () => {
    soundEnabled = !soundEnabled;
    soundBtn.textContent = soundEnabled ? '🔊' : '🔇';
    if (soundEnabled) playSound('buy');
  });

  resSelect.addEventListener('change', (e) => {
    const [w, h] = e.target.value.split('x');
    container.style.width = w + 'px';
    container.style.height = h + 'px';
  });

  // --- Главный цикл (Game Loop) ---
  let frames = 0;
  let fpsLastTime = performance.now();

  function gameLoop(now) {
    // Delta time в секундах
    const dt = (now - lastTime) / 1000;
    lastTime = now;

    // Плавный автоклик
    if (autoCps > 0) {
      autoClickAccumulator += (autoCps * level) * dt;
      if (autoClickAccumulator >= 1) {
        const gain = Math.floor(autoClickAccumulator);
        score += gain;
        autoClickAccumulator -= gain;
        updateUI();
      }
    }

    // Счетчик FPS
    frames++;
    if (now - fpsLastTime >= 500) {
      const fps = Math.round((frames * 1000) / (now - fpsLastTime));
      fpsEl.textContent = fps;
      frames = 0;
      fpsLastTime = now;
    }

    requestAnimationFrame(gameLoop);
  }

  // Инициализация
  updateUI();
  requestAnimationFrame(gameLoop);
</script>
</body>
</html>
