/* global navigator, requestAnimationFrame */
"use strict";

const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");
const W = canvas.width;
const H = canvas.height;
const TAU = Math.PI * 2;

const overlay = document.getElementById("overlay");
const overlayEyebrow = document.getElementById("overlayEyebrow");
const overlayTitle = document.getElementById("overlayTitle");
const overlaySubtitle = document.getElementById("overlaySubtitle");
const startButton = document.getElementById("startButton");
const connectionStatus = document.getElementById("connectionStatus");
const roundLabel = document.getElementById("roundLabel");
const miniName = document.getElementById("miniName");
const timerElement = document.getElementById("timer");
const p1Score = document.getElementById("p1Score");
const p2Score = document.getElementById("p2Score");

const COLORS = {
  white: "#f8fbff",
  muted: "#8e9ab8",
  lime: "#b9f227",
  red: "#ff5a69",
  redDark: "#b8294f",
  blue: "#55a8ff",
  blueDark: "#275bb9",
  cyan: "#6fe6e2",
  purple: "#a879ff",
  yellow: "#ffd35a",
};

const gameNames = ["旋转扫把", "颜色快停", "滚球争夺"];
const keys = new Set();
const justPressedKeys = new Set();
const previousPadButtons = new Map();

const app = {
  screen: "menu",
  roundIndex: 0,
  roundOrder: [0, 1, 2],
  scores: [0, 0],
  round: null,
  lastResult: null,
  countdown: 0,
  resultTimer: 0,
  lastTime: performance.now(),
  pads: [],
  padSlots: [null, null],
};

const keyboardMap = [
  { up: "KeyW", down: "KeyS", left: "KeyA", right: "KeyD", jump: "Space", crouch: "ShiftLeft" },
  { up: "ArrowUp", down: "ArrowDown", left: "ArrowLeft", right: "ArrowRight", jump: "Numpad0", crouch: "ShiftRight" },
];

document.addEventListener("keydown", function (event) {
  if (!event.repeat) {
    justPressedKeys.add(event.code);
  }
  keys.add(event.code);
  if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space"].includes(event.code)) {
    event.preventDefault();
  }
});

document.addEventListener("keyup", function (event) {
  keys.delete(event.code);
});

window.addEventListener("blur", function () {
  keys.clear();
  justPressedKeys.clear();
  app.lastTime = performance.now();
});

document.addEventListener("visibilitychange", function () {
  app.lastTime = performance.now();
  if (document.hidden) {
    keys.clear();
    justPressedKeys.clear();
  }
});

startButton.addEventListener("click", function () {
  advanceFromOverlay();
});

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function lerp(a, b, amount) {
  return a + (b - a) * amount;
}

function normalize(x, y) {
  const length = Math.hypot(x, y);
  if (length < 0.0001) {
    return { x: 0, y: 0 };
  }
  return { x: x / length, y: y / length };
}

function pointToSegmentDistance(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const lengthSquared = dx * dx + dy * dy;
  if (lengthSquared === 0) {
    return Math.hypot(px - x1, py - y1);
  }
  const t = clamp(((px - x1) * dx + (py - y1) * dy) / lengthSquared, 0, 1);
  const cx = x1 + t * dx;
  const cy = y1 + t * dy;
  return Math.hypot(px - cx, py - cy);
}

function roundedRect(x, y, width, height, radius) {
  const r = Math.min(radius, width / 2, height / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + width, y, x + width, y + height, r);
  ctx.arcTo(x + width, y + height, x, y + height, r);
  ctx.arcTo(x, y + height, x, y, r);
  ctx.arcTo(x, y, x + width, y, r);
  ctx.closePath();
}

function setFill(fill) {
  ctx.fillStyle = fill;
}

function refreshGamepads() {
  if (!navigator.getGamepads) {
    app.pads = [];
    return;
  }

  app.pads = Array.from(navigator.getGamepads()).filter(Boolean);
  const connected = new Set(app.pads.map(function (pad) {
    return pad.index;
  }));
  const used = new Set();

  for (let slot = 0; slot < app.padSlots.length; slot += 1) {
    if (app.padSlots[slot] !== null && connected.has(app.padSlots[slot])) {
      used.add(app.padSlots[slot]);
    } else {
      app.padSlots[slot] = null;
    }
  }

  for (let slot = 0; slot < app.padSlots.length; slot += 1) {
    if (app.padSlots[slot] !== null) {
      continue;
    }
    const available = app.pads.find(function (pad) {
      return !used.has(pad.index);
    });
    if (available) {
      app.padSlots[slot] = available.index;
      used.add(available.index);
    }
  }

  const count = app.padSlots.filter(function (index) {
    return index !== null;
  }).length;
  connectionStatus.textContent = count > 0
    ? "已连接 " + count + " 个手柄 · 键盘备用"
    : "未检测到手柄 · 可用键盘";
}

function getPadForPlayer(playerIndex) {
  const slot = app.padSlots[playerIndex];
  if (slot === null) {
    return null;
  }
  return app.pads.find(function (pad) {
    return pad.index === slot;
  }) || null;
}

function getPadButton(pad, index) {
  return Boolean(pad && pad.buttons[index] && pad.buttons[index].pressed);
}

function getPadButtonJustPressed(pad, index) {
  if (!pad) {
    return false;
  }
  const previous = previousPadButtons.get(pad.index) || [];
  return getPadButton(pad, index) && !previous[index];
}

function getAxis(pad, index) {
  if (!pad || typeof pad.axes[index] !== "number") {
    return 0;
  }
  const value = pad.axes[index];
  const deadZone = 0.18;
  if (Math.abs(value) < deadZone) {
    return 0;
  }
  const sign = value < 0 ? -1 : 1;
  return sign * ((Math.abs(value) - deadZone) / (1 - deadZone));
}

function readPlayerInput(playerIndex) {
  const map = keyboardMap[playerIndex];
  let x = (keys.has(map.right) ? 1 : 0) - (keys.has(map.left) ? 1 : 0);
  let y = (keys.has(map.down) ? 1 : 0) - (keys.has(map.up) ? 1 : 0);
  let jumpPressed = justPressedKeys.has(map.jump);
  let crouchHeld = keys.has(map.crouch);

  const pad = getPadForPlayer(playerIndex);
  const padX = getAxis(pad, 0);
  const padY = getAxis(pad, 1);
  if (Math.abs(padX) > 0 || Math.abs(padY) > 0) {
    x = padX;
    y = padY;
  }
  jumpPressed = jumpPressed || getPadButtonJustPressed(pad, 0);
  crouchHeld = crouchHeld || getPadButton(pad, 1);

  const direction = normalize(x, y);
  return {
    x: direction.x,
    y: direction.y,
    jumpPressed: jumpPressed,
    crouchHeld: crouchHeld,
    dashPressed: jumpPressed,
  };
}

function anyStartPressed() {
  if (justPressedKeys.has("Enter") || justPressedKeys.has("Space")) {
    return true;
  }
  return app.pads.some(function (pad) {
    return getPadButtonJustPressed(pad, 0) || getPadButtonJustPressed(pad, 9);
  });
}

function rememberPadButtons() {
  app.pads.forEach(function (pad) {
    previousPadButtons.set(pad.index, pad.buttons.map(function (button) {
      return Boolean(button.pressed);
    }));
  });
}

function makePlayer(index, x, y) {
  return {
    index: index,
    x: x,
    y: y,
    vx: 0,
    vy: 0,
    radius: 23,
    z: 0,
    vz: 0,
    crouched: false,
    color: index === 0 ? COLORS.red : COLORS.blue,
    darkColor: index === 0 ? COLORS.redDark : COLORS.blueDark,
    alive: true,
    hitFlash: 0,
    dashTimer: 0,
    dashCooldown: 0,
    lastDirection: { x: index === 0 ? 1 : -1, y: 0 },
    safeFlash: 0,
  };
}

function createRound(gameId) {
  if (gameId === 0) {
    const cx = W / 2;
    const cy = 398;
    return {
      id: gameId,
      name: gameNames[gameId],
      duration: 45,
      timeLeft: 45,
      arena: { cx: cx, cy: cy, outerRadius: 254, innerRadius: 108, wobble: 0.1 },
      speedMultiplier: 1,
      sweepers: [
        { angle: -0.3, speed: 1, height: "low", modeTimer: 4.2, length: 1 },
        { angle: 1.4, speed: -0.72, height: "high", modeTimer: 6.1, length: 0.96 },
      ],
      players: [makePlayer(0, cx - 150, cy + 5), makePlayer(1, cx + 150, cy - 5)],
    };
  }

  if (gameId === 2) {
    return {
      id: gameId,
      name: gameNames[gameId],
      duration: 45,
      timeLeft: 45,
      arena: { left: 170, right: 1110, top: 170, bottom: 670, goalWidth: 136 },
      goalScore: [0, 0],
      scoreFlash: 0,
      ball: { x: W / 2, y: 420, vx: 0, vy: 0, radius: 29 },
      players: [makePlayer(0, 360, 420), makePlayer(1, 920, 420)],
    };
  }

  const grid = { columns: 8, rows: 4, size: 104, gap: 9, left: 230, top: 212 };
  const round = {
    id: gameId,
    name: gameNames[gameId],
    duration: 38,
    timeLeft: 38,
    grid: grid,
    tiles: [],
    palette: [COLORS.red, COLORS.blue, COLORS.yellow, COLORS.cyan, COLORS.purple],
    targetColor: 0,
    wave: 0,
    waveLimit: 6,
    wavePhase: "announce",
    waveTimer: 2.5,
    players: [makePlayer(0, 520, 600), makePlayer(1, 760, 600)],
  };
  randomizeTiles(round);
  round.targetColor = chooseTargetColor(round);
  return round;
}

function randomizeTiles(round) {
  round.tiles = [];
  for (let row = 0; row < round.grid.rows; row += 1) {
    for (let column = 0; column < round.grid.columns; column += 1) {
      round.tiles.push(Math.floor(Math.random() * round.palette.length));
    }
  }
}

function chooseTargetColor(round) {
  const counts = round.palette.map(function (_, index) {
    return round.tiles.filter(function (color) {
      return color === index;
    }).length;
  });
  const valid = counts.map(function (count, index) {
    return count >= 3 ? index : null;
  }).filter(function (index) {
    return index !== null && index !== round.targetColor;
  });
  const options = valid.length > 0 ? valid : counts.map(function (_, index) {
    return index;
  });
  return options[Math.floor(Math.random() * options.length)];
}

function startMatch() {
  app.scores = [0, 0];
  app.roundIndex = 0;
  app.roundOrder = [0, 1, 2];
  beginRound();
}

function beginRound() {
  const gameId = app.roundOrder[app.roundIndex];
  app.round = createRound(gameId);
  app.countdown = 3.2;
  app.resultTimer = 0;
  app.lastResult = null;
  app.screen = "countdown";
}

function finishRound(winner, reason) {
  if (app.screen !== "playing") {
    return;
  }
  const scoresAdded = winner === -1 ? [1, 1] : winner === 0 ? [3, 1] : [1, 3];
  app.scores[0] += scoresAdded[0];
  app.scores[1] += scoresAdded[1];
  app.lastResult = { winner: winner, reason: reason, scoresAdded: scoresAdded, gameName: app.round.name };
  app.resultTimer = 0;
  app.screen = "roundResult";
}

function advanceFromOverlay() {
  if (app.screen === "menu") {
    startMatch();
  } else if (app.screen === "roundResult") {
    if (app.roundIndex + 1 < app.roundOrder.length) {
      app.roundIndex += 1;
      beginRound();
    } else {
      app.screen = "matchResult";
    }
  } else if (app.screen === "matchResult") {
    startMatch();
  }
}

function updatePlayerMovement(player, input, dt, bounds, allowVertical) {
  if (!player.alive) {
    return;
  }

  player.hitFlash = Math.max(0, player.hitFlash - dt);
  player.safeFlash = Math.max(0, player.safeFlash - dt);
  player.dashCooldown = Math.max(0, player.dashCooldown - dt);
  player.dashTimer = Math.max(0, player.dashTimer - dt);

  if (Math.abs(input.x) > 0 || Math.abs(input.y) > 0) {
    player.lastDirection = { x: input.x, y: input.y };
  }

  if (allowVertical) {
    player.crouched = input.crouchHeld && player.z <= 0.08;
    if (input.jumpPressed && player.z <= 0.02 && !player.crouched) {
      player.vz = 5.8;
      player.z = 0.03;
      player.crouched = false;
    }
    player.vz -= 15.5 * dt;
    player.z += player.vz * dt;
    if (player.z <= 0) {
      player.z = 0;
      player.vz = 0;
    }
  } else if (input.dashPressed && player.dashCooldown <= 0) {
    player.dashTimer = 0.16;
    player.dashCooldown = 0.95;
    player.hitFlash = 0.2;
  }

  const speed = player.dashTimer > 0 ? 700 : 250;
  const desiredX = player.dashTimer > 0 ? player.lastDirection.x * speed : input.x * speed;
  const desiredY = player.dashTimer > 0 ? player.lastDirection.y * speed : input.y * speed;
  const follow = Math.min(1, dt * 13);
  player.vx = lerp(player.vx, desiredX, follow);
  player.vy = lerp(player.vy, desiredY, follow);
  player.x += player.vx * dt;
  player.y += player.vy * dt;

  if (bounds.type === "ring") {
    const dx = player.x - bounds.cx;
    const dy = player.y - bounds.cy;
    const currentDistance = Math.hypot(dx, dy);
    const safeOuter = bounds.outerRadius - player.radius - 5;
    const safeInner = bounds.innerRadius + player.radius * 0.38;
    if (currentDistance > safeOuter + 24 || currentDistance < safeInner) {
      player.alive = false;
      player.fallReason = currentDistance < safeInner ? "掉进了内圈" : "滑出外圈";
      return;
    }
    if (currentDistance > safeOuter) {
      const direction = normalize(dx, dy);
      player.x = bounds.cx + direction.x * safeOuter;
      player.y = bounds.cy + direction.y * safeOuter;
      player.vx *= 0.22;
      player.vy *= 0.22;
    }
  } else if (bounds.type === "circle") {
    const dx = player.x - bounds.cx;
    const dy = player.y - bounds.cy;
    const maxDistance = bounds.radius - player.radius - 4;
    const currentDistance = Math.hypot(dx, dy);
    if (currentDistance > maxDistance) {
      const direction = normalize(dx, dy);
      player.x = bounds.cx + direction.x * maxDistance;
      player.y = bounds.cy + direction.y * maxDistance;
      player.vx *= 0.22;
      player.vy *= 0.22;
    }
  } else {
    player.x = clamp(player.x, bounds.left + player.radius, bounds.right - player.radius);
    player.y = clamp(player.y, bounds.top + player.radius, bounds.bottom - player.radius);
  }
}

function resolvePlayerCollision(first, second, pushStrength) {
  if (!first.alive || !second.alive) {
    return;
  }
  const dx = second.x - first.x;
  const dy = second.y - first.y;
  const currentDistance = Math.hypot(dx, dy);
  const minimumDistance = first.radius + second.radius;
  if (currentDistance >= minimumDistance) {
    return;
  }

  const direction = currentDistance < 0.001 ? { x: 1, y: 0 } : { x: dx / currentDistance, y: dy / currentDistance };
  const overlap = minimumDistance - currentDistance;
  first.x -= direction.x * overlap * 0.5;
  first.y -= direction.y * overlap * 0.5;
  second.x += direction.x * overlap * 0.5;
  second.y += direction.y * overlap * 0.5;

  const firstDash = first.dashTimer > 0;
  const secondDash = second.dashTimer > 0;
  if (firstDash !== secondDash) {
    const target = firstDash ? second : first;
    const sign = firstDash ? 1 : -1;
    target.x += direction.x * sign * pushStrength;
    target.y += direction.y * sign * pushStrength;
    target.hitFlash = 0.18;
  }
}

function updateSweepRound(round, dt) {
  round.timeLeft -= dt;
  const inputs = [readPlayerInput(0), readPlayerInput(1)];
  const bounds = {
    type: "ring",
    cx: round.arena.cx,
    cy: round.arena.cy,
    outerRadius: round.arena.outerRadius,
    innerRadius: round.arena.innerRadius,
  };

  updatePlayerMovement(round.players[0], inputs[0], dt, bounds, true);
  updatePlayerMovement(round.players[1], inputs[1], dt, bounds, true);
  resolvePlayerCollision(round.players[0], round.players[1], 42);

  const elapsed = round.duration - Math.max(0, round.timeLeft);
  round.speedMultiplier = 1 + clamp(elapsed / round.duration, 0, 1) * 2.2;
  if (elapsed > 16 && round.sweepers.length < 3) {
    round.sweepers.push({ angle: 2.55, speed: 0.58, height: "low", modeTimer: 5.3, length: 0.82 });
  }
  round.sweepers.forEach(function (sweeper) {
    sweeper.angle += dt * sweeper.speed * round.speedMultiplier;
    sweeper.modeTimer -= dt;
    if (sweeper.modeTimer <= 0) {
      sweeper.height = sweeper.height === "low" ? "high" : "low";
      sweeper.modeTimer = 4.8 + Math.random() * 1.8;
    }
  });

  if (elapsed > 1.4) {
    round.sweepers.forEach(function (sweeper) {
      const cos = Math.cos(sweeper.angle);
      const sin = Math.sin(sweeper.angle);
      const inner = round.arena.innerRadius - 8;
      const outer = round.arena.innerRadius + (round.arena.outerRadius - round.arena.innerRadius) * sweeper.length;
      const x1 = round.arena.cx + cos * inner;
      const y1 = round.arena.cy + sin * inner;
      const x2 = round.arena.cx + cos * outer;
      const y2 = round.arena.cy + sin * outer;
      const barHeight = sweeper.height === "low" ? 0.35 : 0.86;
      const barBottom = barHeight - 0.08;
      const barTop = barHeight + 0.08;
      round.players.forEach(function (player) {
        if (!player.alive || player.hitFlash > 0) {
          return;
        }
        const bodyHeight = player.crouched ? 0.56 : 1;
        const verticalOverlap = player.z < barTop && player.z + bodyHeight > barBottom;
        const horizontalOverlap = pointToSegmentDistance(player.x, player.y, x1, y1, x2, y2) < player.radius + 13;
        if (verticalOverlap && horizontalOverlap) {
          player.alive = false;
          player.fallReason = sweeper.height === "low" ? "低杆没有跳过去" : "高杆没有蹲下";
          player.vx = cos * 300;
          player.vy = sin * 300;
        }
      });
    });
  }

  round.players.forEach(function (player) {
    if (!player.alive) {
      return;
    }
    const radialDistance = Math.hypot(player.x - round.arena.cx, player.y - round.arena.cy);
    if (radialDistance < round.arena.innerRadius + player.radius * 0.38 ||
        radialDistance > round.arena.outerRadius + 22) {
      player.alive = false;
      player.fallReason = radialDistance < round.arena.innerRadius ? "掉进了内圈" : "滑出外圈";
    }
  });

  const alive = round.players.filter(function (player) {
    return player.alive;
  });
  if (alive.length === 1) {
    finishRound(alive[0].index, "对手离开了圆环");
  } else if (alive.length === 0) {
    finishRound(-1, "两人同时出局");
  } else if (round.timeLeft <= 0) {
    finishRound(-1, "时间到，双方都守住了圆环");
  }
}

function tileAt(round, x, y) {
  const grid = round.grid;
  const cell = grid.size + grid.gap;
  const column = Math.floor((x - grid.left) / cell);
  const row = Math.floor((y - grid.top) / cell);
  if (column < 0 || column >= grid.columns || row < 0 || row >= grid.rows) {
    return null;
  }
  const tileX = grid.left + column * cell;
  const tileY = grid.top + row * cell;
  if (x < tileX || x > tileX + grid.size || y < tileY || y > tileY + grid.size) {
    return null;
  }
  return { index: row * grid.columns + column };
}

function resolveColorWave(round) {
  round.players.forEach(function (player) {
    if (!player.alive) {
      return;
    }
    const tile = tileAt(round, player.x, player.y);
    const safe = tile && round.tiles[tile.index] === round.targetColor;
    if (safe) {
      player.safeFlash = 0.75;
    } else {
      player.alive = false;
      player.hitFlash = 0.7;
    }
  });
}

function startNextColorWave(round) {
  round.wave += 1;
  if (round.wave >= round.waveLimit) {
    finishRound(-1, "两人都撑到了最后");
    return;
  }
  randomizeTiles(round);
  round.targetColor = chooseTargetColor(round);
  round.wavePhase = "announce";
  round.waveTimer = 2.25;
}

function updateColorRound(round, dt) {
  round.timeLeft -= dt;
  const inputs = [readPlayerInput(0), readPlayerInput(1)];
  const bounds = {
    type: "rect",
    left: round.grid.left,
    right: round.grid.left + round.grid.columns * (round.grid.size + round.grid.gap) - round.grid.gap,
    top: round.grid.top,
    bottom: round.grid.top + round.grid.rows * (round.grid.size + round.grid.gap) - round.grid.gap,
  };

  if (round.wavePhase === "announce" || round.wavePhase === "warning") {
    updatePlayerMovement(round.players[0], inputs[0], dt, bounds);
    updatePlayerMovement(round.players[1], inputs[1], dt, bounds);
    resolvePlayerCollision(round.players[0], round.players[1], 28);
  }

  round.waveTimer -= dt;
  if (round.wavePhase === "announce" && round.waveTimer <= 0) {
    round.wavePhase = "warning";
    round.waveTimer = 1.55;
  } else if (round.wavePhase === "warning" && round.waveTimer <= 0) {
    resolveColorWave(round);
    round.wavePhase = "resolve";
    round.waveTimer = 0.78;
  } else if (round.wavePhase === "resolve" && round.waveTimer <= 0) {
    const alive = round.players.filter(function (player) {
      return player.alive;
    });
    if (alive.length === 1) {
      finishRound(alive[0].index, "对手站错了颜色");
      return;
    }
    if (alive.length === 0) {
      finishRound(-1, "两人同时站错颜色");
      return;
    }
    startNextColorWave(round);
  }

  if (round.timeLeft <= 0 && app.screen === "playing") {
    finishRound(-1, "时间到，双方都坚持到了最后");
  }
}

function updateBallRound(round, dt) {
  round.timeLeft -= dt;
  round.scoreFlash = Math.max(0, round.scoreFlash - dt);
  const inputs = [readPlayerInput(0), readPlayerInput(1)];
  const bounds = {
    type: "rect",
    left: round.arena.left,
    right: round.arena.right,
    top: round.arena.top,
    bottom: round.arena.bottom,
  };
  updatePlayerMovement(round.players[0], inputs[0], dt, bounds, false);
  updatePlayerMovement(round.players[1], inputs[1], dt, bounds, false);
  resolvePlayerCollision(round.players[0], round.players[1], 24);

  const ball = round.ball;
  ball.vx *= Math.max(0, 1 - dt * 2.2);
  ball.vy *= Math.max(0, 1 - dt * 2.2);
  ball.x += ball.vx * dt;
  ball.y += ball.vy * dt;

  round.players.forEach(function (player) {
    if (!player.alive) {
      return;
    }
    const dx = ball.x - player.x;
    const dy = ball.y - player.y;
    const distance = Math.hypot(dx, dy);
    const minimumDistance = ball.radius + player.radius * 0.82;
    if (distance < minimumDistance) {
      const direction = distance < 0.001 ? { x: player.index === 0 ? 1 : -1, y: 0 } : { x: dx / distance, y: dy / distance };
      const overlap = minimumDistance - distance;
      ball.x += direction.x * overlap;
      ball.y += direction.y * overlap;
      const push = 240 + Math.hypot(player.vx, player.vy) * 0.75 + (player.dashTimer > 0 ? 260 : 0);
      ball.vx += direction.x * push * dt * 8;
      ball.vy += direction.y * push * dt * 8;
      player.hitFlash = 0.08;
    }
  });

  const top = round.arena.top + ball.radius;
  const bottom = round.arena.bottom - ball.radius;
  if (ball.y < top) {
    ball.y = top;
    ball.vy = Math.abs(ball.vy) * 0.64;
  } else if (ball.y > bottom) {
    ball.y = bottom;
    ball.vy = -Math.abs(ball.vy) * 0.64;
  }

  if (ball.x <= round.arena.left - ball.radius * 0.2) {
    round.goalScore[1] += 1;
    round.scoreFlash = 0.8;
    ball.x = W / 2;
    ball.y = 420;
    ball.vx = 0;
    ball.vy = 0;
  } else if (ball.x >= round.arena.right + ball.radius * 0.2) {
    round.goalScore[0] += 1;
    round.scoreFlash = 0.8;
    ball.x = W / 2;
    ball.y = 420;
    ball.vx = 0;
    ball.vy = 0;
  }

  if (round.goalScore[0] >= 3 || round.goalScore[1] >= 3) {
    const winner = round.goalScore[0] > round.goalScore[1] ? 0 : 1;
    finishRound(winner, "先把球推进对方球门");
  } else if (round.timeLeft <= 0) {
    const winner = round.goalScore[0] === round.goalScore[1]
      ? -1
      : round.goalScore[0] > round.goalScore[1] ? 0 : 1;
    finishRound(winner, "时间到，比分 " + round.goalScore[0] + " : " + round.goalScore[1]);
  }
}

function startMatch() {
  app.scores = [0, 0];
  app.roundIndex = 0;
  app.roundOrder = [0, 1, 2];
  beginRound();
}

function beginRound() {
  const gameId = app.roundOrder[app.roundIndex];
  app.round = createRound(gameId);
  app.countdown = 3.2;
  app.resultTimer = 0;
  app.lastResult = null;
  app.screen = "countdown";
}

function finishRound(winner, reason) {
  if (app.screen !== "playing") {
    return;
  }
  const scoresAdded = winner === -1 ? [1, 1] : winner === 0 ? [3, 1] : [1, 3];
  app.scores[0] += scoresAdded[0];
  app.scores[1] += scoresAdded[1];
  app.lastResult = { winner: winner, reason: reason, scoresAdded: scoresAdded, gameName: app.round.name };
  app.resultTimer = 0;
  app.screen = "roundResult";
}

function advanceFromOverlay() {
  if (app.screen === "menu") {
    startMatch();
  } else if (app.screen === "roundResult") {
    if (app.roundIndex + 1 < app.roundOrder.length) {
      app.roundIndex += 1;
      beginRound();
    } else {
      app.screen = "matchResult";
    }
  } else if (app.screen === "matchResult") {
    startMatch();
  }
}

function update(dt) {
  refreshGamepads();

  if (app.screen === "menu") {
    if (anyStartPressed()) {
      startMatch();
    }
  } else if (app.screen === "countdown") {
    app.countdown -= dt;
    if (app.countdown <= 0) {
      app.screen = "playing";
    }
  } else if (app.screen === "playing") {
    if (app.round.id === 0) {
      updateSweepRound(app.round, dt);
    } else if (app.round.id === 1) {
      updateColorRound(app.round, dt);
    } else {
      updateBallRound(app.round, dt);
    }
    if (justPressedKeys.has("Escape")) {
      app.screen = "menu";
      app.round = null;
    }
  } else if (app.screen === "roundResult") {
    app.resultTimer += dt;
    if (anyStartPressed() && app.resultTimer > 0.35) {
      advanceFromOverlay();
    }
  } else if (app.screen === "matchResult" && anyStartPressed()) {
    advanceFromOverlay();
  }
}

function drawBackdrop() {
  const gradient = ctx.createLinearGradient(0, 0, W, H);
  gradient.addColorStop(0, "#121d3a");
  gradient.addColorStop(0.52, "#10172d");
  gradient.addColorStop(1, "#081822");
  setFill(gradient);
  ctx.fillRect(0, 0, W, H);

  ctx.save();
  ctx.globalAlpha = 0.14;
  ctx.strokeStyle = "#a3b5e8";
  ctx.lineWidth = 1;
  for (let x = 0; x < W; x += 42) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, H);
    ctx.stroke();
  }
  for (let y = 0; y < H; y += 42) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(W, y);
    ctx.stroke();
  }
  ctx.restore();
}

function drawBean(player, screenX, screenY, scale) {
  const radius = player.radius * scale;
  const bodyScale = player.crouched ? 0.72 : 1;
  const bodyHeight = radius * 1.1 * bodyScale;
  ctx.save();
  if (!player.alive) {
    ctx.globalAlpha = 0.34;
    ctx.translate(screenX, screenY);
    ctx.rotate(performance.now() / 220);
    ctx.scale(0.68, 0.68);
    ctx.translate(-screenX, -screenY);
  }

  ctx.shadowColor = player.color;
  ctx.shadowBlur = player.hitFlash > 0 ? 28 : 16;
  setFill("rgba(2, 7, 17, 0.42)");
  ctx.beginPath();
  ctx.ellipse(screenX, screenY + bodyHeight * 0.7, radius * 1.1, radius * 0.38, 0, 0, TAU);
  ctx.fill();
  ctx.shadowBlur = 0;

  const bodyGradient = ctx.createRadialGradient(screenX - radius * 0.3, screenY - bodyHeight * 0.42, 2, screenX, screenY, radius + 8);
  bodyGradient.addColorStop(0, "#ffffff");
  bodyGradient.addColorStop(0.18, player.color);
  bodyGradient.addColorStop(1, player.darkColor);
  setFill(bodyGradient);
  ctx.beginPath();
  ctx.ellipse(screenX, screenY, radius, bodyHeight, 0, 0, TAU);
  ctx.fill();

  setFill("#10172d");
  ctx.beginPath();
  ctx.arc(screenX - radius * 0.31, screenY - bodyHeight * 0.16, Math.max(2, radius * 0.13), 0, TAU);
  ctx.arc(screenX + radius * 0.31, screenY - bodyHeight * 0.16, Math.max(2, radius * 0.13), 0, TAU);
  ctx.fill();
  ctx.strokeStyle = "#10172d";
  ctx.lineWidth = Math.max(2, radius * 0.1);
  ctx.beginPath();
  ctx.arc(screenX, screenY + bodyHeight * 0.05, radius * 0.34, 0.2, Math.PI - 0.2);
  ctx.stroke();

  if (!player.crouched && player.alive) {
    ctx.globalAlpha = 0.85;
    ctx.strokeStyle = COLORS.white;
    ctx.lineWidth = Math.max(1, radius * 0.07);
    ctx.beginPath();
    ctx.arc(screenX, screenY, radius + 7 * scale, -Math.PI * 0.9, -Math.PI * 0.1);
    ctx.stroke();
  }
  ctx.restore();
}

function drawPlayer(player) {
  drawBean(player, player.x, player.y, 1);
}

function projectRingPoint(round, x, y, height) {
  const depth = (y - round.arena.cy) / round.arena.outerRadius;
  const perspective = 0.82 + (depth + 1) * 0.18;
  return {
    x: W / 2 + (x - round.arena.cx) * perspective * 1.16,
    y: 404 + depth * 118 - height * 112 * perspective,
    scale: perspective,
  };
}

function drawWavyRing(round, offset, fillStyle, strokeStyle) {
  const outerSteps = 72;
  const innerSteps = 72;
  ctx.beginPath();
  for (let index = 0; index <= outerSteps; index += 1) {
    const angle = (index / outerSteps) * TAU;
    const radius = round.arena.outerRadius + Math.sin(angle * 3 + 0.6) * 10 + Math.sin(angle * 7) * 4;
    const point = projectRingPoint(
      round,
      round.arena.cx + Math.cos(angle) * radius,
      round.arena.cy + Math.sin(angle) * radius,
      0
    );
    if (index === 0) {
      ctx.moveTo(point.x, point.y + offset);
    } else {
      ctx.lineTo(point.x, point.y + offset);
    }
  }
  for (let index = innerSteps; index >= 0; index -= 1) {
    const angle = (index / innerSteps) * TAU;
    const radius = round.arena.innerRadius + Math.sin(angle * 4 + 1.2) * 6 + Math.sin(angle * 7) * 2;
    const point = projectRingPoint(
      round,
      round.arena.cx + Math.cos(angle) * radius,
      round.arena.cy + Math.sin(angle) * radius,
      0
    );
    ctx.lineTo(point.x, point.y + offset);
  }
  ctx.closePath();
  ctx.fillStyle = fillStyle;
  ctx.fill("evenodd");
  if (strokeStyle) {
    ctx.strokeStyle = strokeStyle;
    ctx.lineWidth = 3;
    ctx.stroke();
  }
}

function drawSweepBar(round, sweeper) {
  const inner = round.arena.innerRadius - 8;
  const outer = round.arena.innerRadius + (round.arena.outerRadius - round.arena.innerRadius) * sweeper.length;
  const cos = Math.cos(sweeper.angle);
  const sin = Math.sin(sweeper.angle);
  const x1 = round.arena.cx + cos * inner;
  const y1 = round.arena.cy + sin * inner;
  const x2 = round.arena.cx + cos * outer;
  const y2 = round.arena.cy + sin * outer;
  const barHeight = sweeper.height === "low" ? 0.35 : 0.86;
  const groundStart = projectRingPoint(round, x1, y1, 0);
  const groundEnd = projectRingPoint(round, x2, y2, 0);
  const raisedStart = projectRingPoint(round, x1, y1, barHeight);
  const raisedEnd = projectRingPoint(round, x2, y2, barHeight);
  const color = sweeper.height === "low" ? COLORS.yellow : COLORS.cyan;
  const highlight = sweeper.height === "low" ? "#fff2a3" : "#d9ffff";

  ctx.save();
  ctx.lineCap = "round";
  ctx.strokeStyle = "rgba(1, 6, 16, 0.33)";
  ctx.lineWidth = 22 * ((groundStart.scale + groundEnd.scale) / 2);
  ctx.beginPath();
  ctx.moveTo(groundStart.x, groundStart.y + 5);
  ctx.lineTo(groundEnd.x, groundEnd.y + 5);
  ctx.stroke();

  ctx.strokeStyle = "rgba(230, 244, 255, 0.25)";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(groundStart.x, groundStart.y);
  ctx.lineTo(raisedStart.x, raisedStart.y);
  ctx.moveTo(groundEnd.x, groundEnd.y);
  ctx.lineTo(raisedEnd.x, raisedEnd.y);
  ctx.stroke();

  ctx.shadowColor = color;
  ctx.shadowBlur = 22;
  ctx.strokeStyle = color;
  ctx.lineWidth = 17 * ((raisedStart.scale + raisedEnd.scale) / 2);
  ctx.beginPath();
  ctx.moveTo(raisedStart.x, raisedStart.y);
  ctx.lineTo(raisedEnd.x, raisedEnd.y);
  ctx.stroke();
  ctx.shadowBlur = 0;
  ctx.strokeStyle = highlight;
  ctx.lineWidth = 4 * ((raisedStart.scale + raisedEnd.scale) / 2);
  ctx.stroke();
  ctx.restore();
}

function drawSweepRound(round) {
  const arena = round.arena;
  ctx.save();
  drawWavyRing(round, 22, "rgba(1, 6, 16, 0.74)", null);
  const ringGradient = ctx.createLinearGradient(0, 180, 0, 560);
  ringGradient.addColorStop(0, "#5371ae");
  ringGradient.addColorStop(0.48, "#294273");
  ringGradient.addColorStop(1, "#152744");
  drawWavyRing(round, 0, ringGradient, "rgba(170, 214, 255, 0.52)");

  const hole = projectRingPoint(round, arena.cx, arena.cy, 0);
  ctx.save();
  ctx.fillStyle = "rgba(2, 6, 15, 0.94)";
  ctx.shadowColor = "rgba(5, 241, 215, 0.42)";
  ctx.shadowBlur = 30;
  ctx.beginPath();
  ctx.ellipse(hole.x, hole.y + 4, 105, 44, 0, 0, TAU);
  ctx.fill();
  ctx.restore();

  round.sweepers.forEach(function (sweeper) {
    drawSweepBar(round, sweeper);
  });

  const orderedPlayers = round.players.slice().sort(function (first, second) {
    return first.y - second.y;
  });
  orderedPlayers.forEach(function (player) {
    const bodyHeight = player.crouched ? 0.56 : 1;
    const floor = projectRingPoint(round, player.x, player.y, 0);
    ctx.save();
    ctx.fillStyle = "rgba(2, 7, 17, 0.38)";
    ctx.beginPath();
    ctx.ellipse(floor.x, floor.y + 4, 30 * floor.scale, 10 * floor.scale, 0, 0, TAU);
    ctx.fill();
    ctx.restore();
    const body = projectRingPoint(round, player.x, player.y, player.z + bodyHeight * 0.5);
    drawBean(player, body.x, body.y, body.scale * 0.95);
  });

  const active = round.sweepers[0];
  const instruction = active.height === "low" ? "低杆 · 跳起来" : "高杆 · 蹲下来";
  ctx.fillStyle = "rgba(7, 13, 28, 0.78)";
  roundedRect(W / 2 - 112, 105, 224, 48, 16);
  ctx.fill();
  ctx.strokeStyle = active.height === "low" ? COLORS.yellow : COLORS.cyan;
  ctx.lineWidth = 2;
  roundedRect(W / 2 - 112, 105, 224, 48, 16);
  ctx.stroke();
  setFill(COLORS.white);
  ctx.font = "900 16px Inter, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(instruction, W / 2, 136);
  ctx.font = "700 11px Inter, sans-serif";
  ctx.fillStyle = COLORS.muted;
  ctx.fillText("扫把速度 ×" + round.speedMultiplier.toFixed(1), W / 2, 171);
  ctx.restore();
}

function drawColorRound(round) {
  const grid = round.grid;
  const cell = grid.size + grid.gap;
  ctx.save();
  ctx.fillStyle = "rgba(7, 14, 30, 0.72)";
  roundedRect(grid.left - 20, grid.top - 20, grid.columns * cell - grid.gap + 40, grid.rows * cell - grid.gap + 40, 28);
  ctx.fill();

  for (let row = 0; row < grid.rows; row += 1) {
    for (let column = 0; column < grid.columns; column += 1) {
      const index = row * grid.columns + column;
      const color = round.palette[round.tiles[index]];
      const x = grid.left + column * cell;
      const y = grid.top + row * cell;
      const isTarget = round.tiles[index] === round.targetColor;
      ctx.globalAlpha = round.wavePhase === "resolve" && !isTarget ? 0.22 : 1;
      setFill(color);
      roundedRect(x, y, grid.size, grid.size, 18);
      ctx.fill();
      ctx.globalAlpha = 0.3;
      setFill("#ffffff");
      roundedRect(x + 9, y + 9, grid.size - 18, 8, 4);
      ctx.fill();
      ctx.globalAlpha = 1;
    }
  }

  const targetX = W / 2 - 98;
  const targetY = 111;
  ctx.fillStyle = "rgba(7, 14, 30, 0.76)";
  roundedRect(targetX, targetY, 196, 54, 16);
  ctx.fill();
  ctx.strokeStyle = round.palette[round.targetColor];
  ctx.lineWidth = 2;
  roundedRect(targetX, targetY, 196, 54, 16);
  ctx.stroke();
  setFill(COLORS.white);
  ctx.font = "800 12px Inter, sans-serif";
  ctx.textAlign = "left";
  ctx.fillText("站到这个颜色", targetX + 18, targetY + 22);
  setFill(round.palette[round.targetColor]);
  ctx.beginPath();
  ctx.arc(targetX + 166, targetY + 27, 12, 0, TAU);
  ctx.fill();

  round.players.forEach(drawPlayer);
  ctx.restore();
}

function drawBallRound(round) {
  const arena = round.arena;
  ctx.save();
  const gradient = ctx.createLinearGradient(0, arena.top, 0, arena.bottom);
  gradient.addColorStop(0, "#4e7fbc");
  gradient.addColorStop(1, "#233c71");
  setFill(gradient);
  roundedRect(arena.left, arena.top, arena.right - arena.left, arena.bottom - arena.top, 34);
  ctx.fill();
  ctx.strokeStyle = "rgba(191, 226, 255, 0.72)";
  ctx.lineWidth = 4;
  roundedRect(arena.left, arena.top, arena.right - arena.left, arena.bottom - arena.top, 34);
  ctx.stroke();

  setFill(COLORS.red);
  ctx.fillRect(arena.left - 18, arena.top + 160, 18, 180);
  setFill(COLORS.blue);
  ctx.fillRect(arena.right, arena.top + 160, 18, 180);
  ctx.save();
  ctx.setLineDash([12, 14]);
  ctx.strokeStyle = "rgba(235, 248, 255, 0.26)";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(W / 2, arena.top + 18);
  ctx.lineTo(W / 2, arena.bottom - 18);
  ctx.stroke();
  ctx.restore();

  const ball = round.ball;
  const ballGradient = ctx.createRadialGradient(ball.x - 9, ball.y - 12, 4, ball.x, ball.y, ball.radius + 12);
  ballGradient.addColorStop(0, "#ffffff");
  ballGradient.addColorStop(0.25, "#ffe77d");
  ballGradient.addColorStop(1, "#e8782a");
  ctx.shadowColor = "#ffb43c";
  ctx.shadowBlur = 18;
  setFill(ballGradient);
  ctx.beginPath();
  ctx.arc(ball.x, ball.y, ball.radius, 0, TAU);
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.strokeStyle = "rgba(255, 255, 255, 0.7)";
  ctx.lineWidth = 3;
  ctx.stroke();

  round.players.forEach(function (player) {
    drawPlayer(player);
  });

  setFill("rgba(7, 13, 28, 0.78)");
  roundedRect(W / 2 - 140, 100, 280, 56, 16);
  ctx.fill();
  ctx.strokeStyle = round.scoreFlash > 0 ? COLORS.yellow : "rgba(175, 220, 255, 0.54)";
  ctx.lineWidth = 2;
  roundedRect(W / 2 - 140, 100, 280, 56, 16);
  ctx.stroke();
  setFill(COLORS.red);
  ctx.font = "900 20px Inter, sans-serif";
  ctx.textAlign = "right";
  ctx.fillText(String(round.goalScore[0]), W / 2 - 18, 136);
  setFill(COLORS.muted);
  ctx.textAlign = "center";
  ctx.font = "700 12px Inter, sans-serif";
  ctx.fillText("滚球争夺", W / 2, 136);
  setFill(COLORS.blue);
  ctx.textAlign = "left";
  ctx.font = "900 20px Inter, sans-serif";
  ctx.fillText(String(round.goalScore[1]), W / 2 + 18, 136);
  ctx.textAlign = "center";
  ctx.font = "700 11px Inter, sans-serif";
  ctx.fillStyle = COLORS.muted;
  ctx.fillText("把球推过对方颜色的球门", W / 2, 182);
  ctx.restore();
}

function drawMenuScene() {
  ctx.save();
  for (let index = 0; index < 3; index += 1) {
    ctx.strokeStyle = index % 2 ? COLORS.blue : COLORS.red;
    ctx.globalAlpha = 0.18 - index * 0.04;
    ctx.lineWidth = 12;
    ctx.beginPath();
    ctx.arc(640, 380, 160 + index * 55, 0, TAU);
    ctx.stroke();
  }
  ctx.globalAlpha = 0.85;
  drawPlayer(makePlayer(0, 390, 410));
  drawPlayer(makePlayer(1, 890, 410));
  ctx.restore();
}

function updateUi() {
  const currentRoundNumber = app.round ? app.roundIndex + 1 : 0;
  roundLabel.textContent = app.round ? "第 " + currentRoundNumber + " / " + app.roundOrder.length + " 轮" : "准备开始";
  miniName.textContent = app.round ? app.round.name : "小游戏合集";
  p1Score.textContent = String(app.scores[0]);
  p2Score.textContent = String(app.scores[1]);

  if (!app.round) {
    timerElement.textContent = "--";
  } else if (app.screen === "countdown") {
    timerElement.textContent = String(Math.max(1, Math.ceil(app.countdown)));
  } else {
    timerElement.textContent = Math.max(0, Math.ceil(app.round.timeLeft)).toString().padStart(2, "0");
  }

  if (app.screen === "menu") {
    overlay.classList.remove("hidden");
    overlayEyebrow.textContent = "双人本地街机";
    overlayTitle.textContent = "互不相让";
    overlaySubtitle.innerHTML = "两个手柄，同一块屏幕。<br>先用键盘也可以马上开局。";
    startButton.hidden = false;
    startButton.textContent = "开始对战";
  } else if (app.screen === "countdown") {
    overlay.classList.remove("hidden");
    overlayEyebrow.textContent = "ROUND " + (app.roundIndex + 1);
    overlayTitle.textContent = app.round.name;
    overlaySubtitle.innerHTML = "准备进入竞技场<br>开局倒计时 " + Math.max(1, Math.ceil(app.countdown));
    startButton.hidden = true;
  } else if (app.screen === "playing") {
    overlay.classList.add("hidden");
  } else if (app.screen === "roundResult") {
    overlay.classList.remove("hidden");
    overlayEyebrow.textContent = "本轮结算 · +" + app.lastResult.scoresAdded[0] + " / +" + app.lastResult.scoresAdded[1];
    overlayTitle.textContent = app.lastResult.winner === -1 ? "平局" : "PLAYER " + (app.lastResult.winner + 1) + " 获胜";
    overlaySubtitle.innerHTML = app.lastResult.reason + "<br>按 Enter、Space 或手柄 A 继续";
    startButton.hidden = false;
    startButton.textContent = app.roundIndex + 1 < app.roundOrder.length ? "下一轮" : "查看总结果";
  } else if (app.screen === "matchResult") {
    overlay.classList.remove("hidden");
    const winner = app.scores[0] === app.scores[1] ? -1 : app.scores[0] > app.scores[1] ? 0 : 1;
    overlayEyebrow.textContent = "MATCH COMPLETE";
    overlayTitle.textContent = winner === -1 ? "势均力敌" : "PLAYER " + (winner + 1) + " 赢下整场";
    overlaySubtitle.innerHTML = "最终比分　" + app.scores[0] + " : " + app.scores[1] + "<br>按 Enter、Space 或手柄 A 再来一局";
    startButton.hidden = false;
    startButton.textContent = "再来一局";
  }
}

function render() {
  drawBackdrop();
  if (app.screen === "menu") {
    drawMenuScene();
  } else if (app.round && app.round.id === 0) {
    drawSweepRound(app.round);
  } else if (app.round && app.round.id === 1) {
    drawColorRound(app.round);
  } else if (app.round) {
    drawBallRound(app.round);
  }
  updateUi();
}

function frame(now) {
  const dt = Math.min(0.05, Math.max(0, (now - app.lastTime) / 1000));
  app.lastTime = now;
  update(dt);
  render();
  rememberPadButtons();
  justPressedKeys.clear();
  requestAnimationFrame(frame);
}

render();
requestAnimationFrame(frame);
