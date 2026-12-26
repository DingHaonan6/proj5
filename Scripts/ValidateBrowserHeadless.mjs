import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const indexHtml = readFileSync(resolve(projectRoot, "index.html"), "utf8");
const gameSource = readFileSync(resolve(projectRoot, "game.js"), "utf8");

function createElement(id) {
  return {
    id,
    hidden: false,
    textContent: "",
    innerHTML: "",
    addEventListener() {},
    classList: {
      add() {},
      remove() {},
    },
  };
}

function createCanvasContext() {
  const gradient = { addColorStop() {} };
  return new Proxy({
    createLinearGradient: () => gradient,
    createRadialGradient: () => gradient,
    measureText: () => ({ width: 0 }),
  }, {
    get(target, property) {
      if (!(property in target)) {
        target[property] = () => {};
      }
      return target[property];
    },
  });
}

const elements = new Map([
  ["game", { ...createElement("game"), width: 1280, height: 760, getContext: () => createCanvasContext() }],
  ["overlay", createElement("overlay")],
  ["overlayEyebrow", createElement("overlayEyebrow")],
  ["overlayTitle", createElement("overlayTitle")],
  ["overlaySubtitle", createElement("overlaySubtitle")],
  ["startButton", createElement("startButton")],
  ["connectionStatus", createElement("connectionStatus")],
  ["roundLabel", createElement("roundLabel")],
  ["miniName", createElement("miniName")],
  ["timer", createElement("timer")],
  ["p1Score", createElement("p1Score")],
  ["p2Score", createElement("p2Score")],
]);

let now = 1000;
const context = vm.createContext({
  console,
  document: {
    hidden: false,
    getElementById: (id) => elements.get(id),
    addEventListener() {},
  },
  window: { addEventListener() {} },
  navigator: { getGamepads: () => [] },
  performance: { now: () => now },
  requestAnimationFrame: () => 1,
  Math,
  Set,
  Map,
  Boolean,
  Number,
  String,
  Object,
  Array,
  JSON,
});

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

assert(/<script[^>]+src=["']game\.js["']/.test(indexHtml), "index.html 未引用 game.js");
vm.runInContext(gameSource, context, { filename: "game.js" });

const checks = vm.runInContext(`(() => {
  const names = [createRound(0).name, createRound(1).name, createRound(2).name];
  startMatch();
  const first = { screen: app.screen, id: app.round.id, players: app.round.players.length };
  app.screen = "playing";
  update(0.016);
  render();
  app.roundIndex = 1;
  beginRound();
  const second = { screen: app.screen, id: app.round.id, tiles: app.round.tiles.length };
  app.roundIndex = 2;
  beginRound();
  const third = { screen: app.screen, id: app.round.id, hasBall: Boolean(app.round.ball), goalScore: app.round.goalScore.length };
  app.screen = "playing";
  update(0.016);
  render();
  return { names, first, second, third };
})()`, context);

assert(JSON.stringify(checks.names) === JSON.stringify(["旋转扫把", "颜色快停", "滚球争夺"]), "三回合名称不匹配");
assert(checks.first.screen === "countdown" && checks.first.id === 0 && checks.first.players === 2, "第一回合初始化失败");
assert(checks.second.screen === "countdown" && checks.second.id === 1 && checks.second.tiles === 32, "第二回合初始化失败");
assert(checks.third.screen === "countdown" && checks.third.id === 2 && checks.third.hasBall && checks.third.goalScore === 2, "第三回合初始化失败");

console.log("[HEADLESS][PASS] index.html 引用 game.js");
console.log("[HEADLESS][PASS] 三回合初始化、更新与渲染路径");
console.log(JSON.stringify(checks));
