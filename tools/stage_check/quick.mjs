// stage.py と search.py を Node で動くように写したもの。同じ答えを数十倍の速さで出す。
// 小さい仕掛け（ワールド7のパーツ）をたくさん試すために作った。答えの元は stage.py と SurfaceMotor.cs。
// 動きを変えるときは3つとも直し、quick_same.py で答えが同じことを確かめる。
//
//   node tools/stage_check/quick.mjs <マップ.txt> [...]            解けるか・詰む状態・遊ぶ人から見た場面の数
//   node tools/stage_check/quick.mjs --graph <マップ.txt>          場面のつながりを全部出す
//   node tools/stage_check/quick.mjs --drop <マップ.txt>           スイッチ・箱・ボタンを1つずつ外しても解けるか
//   node tools/stage_check/quick.mjs --play <マップ.txt> 2 1 3     選んだ順に進めた後の場面と、そこで選べることを出す（詰みかどうかは出さない）
//   node tools/stage_check/quick.mjs --live <マップ.txt>           箱が動いている間に動く手も入れて探す（急げば抜けられる道が無いかを見る）
//   node tools/stage_check/quick.mjs --sure <書き出すファイル> <マップ.txt> [...]   当たりが少しずれても通る手順を書く（StageReplay.cs が読む）
//   node tools/stage_check/quick.mjs --check <マップ.txt> [...]    小さい仕掛けをまとめて確かめる（world7.py が呼ぶ）
//   node tools/stage_check/quick.mjs --json <マップ.txt>           quick_same.py が読む形で出す
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SKIN = 0.02, PROBE = 0.04, HALF = 0.4, DT = 0.02;
const JUMP_H = 3.3, T_APEX = 0.36, JUMP_D = 6.3;
const GR = 2 * JUMP_H / (T_APEX * T_APEX), JUMP = 2 * JUMP_H / T_APEX, MOVE = JUMP_D / (2 * T_APEX);
const ZJUMP = 9.0, MINV = 3.0, BOOST = 1.1, MAXFALL = 24.0, CORNER = 0.3;
const LIP_EDGE = 0.03, FALL_HALF = 0.5, REGRAB_TRAVEL = 0.005, REGRAB_TICKS = 3, NUDGE_TICKS = 3, SLOW = 0.25;
const BOX_HALF = 0.5, BTN_HALF = 0.4, SW_HALF = 0.45, WALL_CHECK = 0.45;
const COOLDOWN = 1.0, BTN_COOLDOWN = 0.5, GRAVITY_PAUSE = 0.15, ONEWAY_TOL = 0.005;
const WALK_STEPS = 2, AIR_LIMIT = 500;
const DIRV = { '^': [0, 1], 'v': [0, -1], '<': [-1, 0], '>': [1, 0] };
const ONEWAY = { 'T': [0, 1], 'U': [0, -1], '[': [-1, 0], ']': [1, 0] };
const PAD = 4;

// Python の round と同じ（ちょうど半分は偶数へ）
function pround(x) {
  const f = Math.floor(x), d = x - f;
  if (d < 0.5) return f;
  if (d > 0.5) return f + 1;
  return f % 2 === 0 ? f : f + 1;
}

export class World {
  constructor(text, spikeHalf = 0.3, near = 0) {      // near はスイッチとボタンの当たりを太らせる幅
    const rows = text.replace(/\r/g, '').replace(/\n+$/, '').split('\n');
    this.rows = rows; this.spikeHalf = spikeHalf;
    this.H = rows.length; this.W = Math.max(...rows.map(r => r.length));
    this.GW = this.W + PAD * 2; this.GH = this.H + PAD * 2;
    this.solid = new Uint8Array(this.GW * this.GH);
    this.oneway = new Uint8Array(this.GW * this.GH);   // 1 T, 2 U, 3 [, 4 ]
    this.spikeAt = new Uint8Array(this.GW * this.GH);
    this.owx = [0, 0, 0, -1, 1]; this.owy = [0, 1, -1, 0, 0];
    this.spikes = []; this.falls = []; this.trig = []; this.toggles = []; this.boxes = [];
    this.goal = null; this.start = null; this.anyOneway = false;
    rows.forEach((line, r) => {
      for (let x = 0; x < line.length; x++) {
        const c = line[x], y = this.H - 1 - r, i = this.at(x, y);
        if (c === '#' || c === '=') this.solid[i] = 1;
        else if (DIRV[c]) this.trig.push({ x, y, sw: true, c, dx: DIRV[c][0], dy: DIRV[c][1], half: SW_HALF + near });
        else if (ONEWAY[c]) { this.oneway[i] = 'TU[]'.indexOf(c) + 1; this.anyOneway = true; }
        else if (c === 'X') { this.spikes.push(x, y); this.spikeAt[i] = 1; }
        else if (c === '_') this.falls.push(x, y);
        else if (c === 'G') this.goal = [x, y];
        else if (c === 'S') this.start = [x, y];
        else if (c === 'B') this.boxes.push(x, y);
        else if (c >= '0' && c <= '9') this.trig.push({ x, y, sw: false, c, ch: c.charCodeAt(0) - 48, half: BTN_HALF + near });
        else if (c >= 'a' && c <= 'j') this.toggles.push({ x, y, ch: c.charCodeAt(0) - 97, init: true });
        else if (c >= 'k' && c <= 't') this.toggles.push({ x, y, ch: c.charCodeAt(0) - 107, init: false });
      }
    });
    this.trig.sort((a, b) => a.x - b.x || a.y - b.y);
    this.sws = this.trig.map((t, i) => i).filter(i => this.trig[i].sw);
  }
  at(x, y) { return (y + PAD) * this.GW + x + PAD; }
  inside(x, y) { return x >= -PAD && y >= -PAD && x < this.W + PAD && y < this.H + PAD; }
  // 動かない壁だけを相手にした隙間。当たらなければ -1
  gap(ox, oy, dx, dy, dist, hs) {
    const D = dist + SKIN; let best = -1;
    const horiz = dx !== 0, sg = horiz ? dx : dy, oa = horiz ? ox : oy, op = horiz ? oy : ox;
    const lead = oa + sg * hs, trail = oa - sg * hs, e = lead + sg * D;
    const a0 = Math.min(trail, e), a1 = Math.max(trail, e);
    const ta0 = Math.floor(a0 - 0.5), ta1 = Math.ceil(a1 + 0.5), tp0 = Math.floor(op - hs - 0.5), tp1 = Math.ceil(op + hs + 0.5);
    for (let tp = tp0; tp <= tp1; tp++) {
      if (Math.abs(op - tp) >= hs + 0.5 - 1e-6) continue;
      for (let ta = ta0; ta <= ta1; ta++) {
        const tx = horiz ? ta : tp, ty = horiz ? tp : ta;
        if (!this.inside(tx, ty)) continue;
        const i = this.at(tx, ty);
        if (!this.solid[i]) {
          const f = this.oneway[i];
          if (!f) continue;
          const fx = this.owx[f], fy = this.owy[f];
          if (dx * fx + dy * fy > -0.5 || ox * fx + oy * fy - hs < tx * fx + ty * fy + 0.5 - ONEWAY_TOL) continue;
        }
        const gap = (ta - sg * 0.5 - lead) * sg, far = (ta + sg * 0.5 - trail) * sg;
        if (far <= 1e-6 || gap > D) continue;
        const g = gap > 0 ? gap : 0;
        if (best < 0 || g < best) best = g;
      }
    }
    return best;
  }
}

// 半分の大きさ hs の箱を動かすとき、1つの四角に当たるまでの隙間。当たらなければ -1
function rectGap1(oa, op, sg, D, hs, lead, trail, ca, cp, hr) {
  if (Math.abs(op - cp) >= hs + hr - 1e-6) return -1;
  const gap = (ca - sg * hr - lead) * sg, far = (ca + sg * hr - trail) * sg;
  if (far <= 1e-6 || gap > D) return -1;
  if (gap < -1e-9) {
    const a = hs + hr - Math.abs(oa - ca), p = hs + hr - Math.abs(op - cp);
    if (a > p || (oa - ca) * sg >= 0) return -1;
    return 0;
  }
  return gap > 0 ? gap : 0;
}

const NONE = [];
export class P {
  constructor(w) {
    this.w = w;
    if (!w) return;
    this.x = w.start[0]; this.y = w.start[1]; this.gr = false; this.nx = 0; this.ny = 1; this.vx = 0; this.vy = 0;
    this.sx = 0; this.sy = 0;                       // 入っているスイッチの合計
    this.on = new Array(w.trig.length).fill(0);
    this.cool = null; this.maxCool = -Infinity;     // 触れた時刻
    this.inside = NONE; this.t = 0; this.h = 0; this.jq = null; this.slow = false; this.dead = false; this.won = false;
    this.coy = 0; this.cx = 0; this.cy = 1; this.lx = 0; this.ly = 1; this.leftt = 0; this.ndx = 0; this.ndy = 0; this.nudt = 0;
    const n = w.boxes.length / 2;
    this.nb = n; this.b = w.boxes.slice(); this.bv = new Array(n * 2).fill(0); this.snap = NONE; this.binside = NONE;
    this.tog = 0;                                   // 切り替わっているチャンネル（ビット）
    this.pend = NONE;                               // 閉まるのを待っている壁の番号
    this.walls = this.wallRects();                  // 閉じている壁 [x, y, ...]
    this.moving = false; this.lastg = false; this.lgx = 0; this.lgy = 0; this.pause = 0; this.waited = 0;
    this.ev = NONE;                                 // この手で起きたこと
  }
  clone() {
    const q = new P(null);
    q.w = this.w; q.x = this.x; q.y = this.y; q.gr = this.gr; q.nx = this.nx; q.ny = this.ny; q.vx = this.vx; q.vy = this.vy;
    q.sx = this.sx; q.sy = this.sy; q.on = this.on; q.cool = this.cool; q.maxCool = this.maxCool; q.inside = this.inside;
    q.t = this.t; q.h = this.h; q.jq = this.jq; q.slow = this.slow; q.dead = this.dead; q.won = this.won;
    q.coy = this.coy; q.cx = this.cx; q.cy = this.cy; q.lx = this.lx; q.ly = this.ly; q.leftt = this.leftt; q.ndx = this.ndx; q.ndy = this.ndy; q.nudt = this.nudt;
    q.nb = this.nb; q.b = this.nb ? this.b.slice() : this.b; q.bv = this.nb ? this.bv.slice() : this.bv; q.snap = this.snap; q.binside = this.binside;
    q.tog = this.tog; q.pend = this.pend; q.walls = this.walls; q.moving = this.moving; q.lastg = this.lastg; q.lgx = this.lgx; q.lgy = this.lgy; q.pause = this.pause;
    q.waited = 0; q.ev = NONE;
    return q;
  }
  st(nx, ny, gx, gy) { return (gx === 0 && gy === 0) || gx * nx + gy * ny < -0.01; }
  // プレイヤーの当たり。当たるまでの距離か -1。当たった面の向きはいつも -d
  cast(ox, oy, dx, dy, dist) {
    const hs = HALF - SKIN, g0 = this.w.gap(ox, oy, dx, dy, dist, hs);
    let r = g0 < 0 ? -1 : Math.max(0, g0 - SKIN);
    if (!this.dynOn) return r;
    const g = this.dynGap(ox, oy, dx, dy, dist, hs, -1);
    if (g < 0) return r;
    const t = Math.max(0, g - SKIN);
    return r < 0 || t < r ? t : r;
  }
  // 閉じている切り替え壁と箱（前のコマの位置）への隙間
  dynGap(ox, oy, dx, dy, dist, hs, skip) {
    const D = dist + SKIN, horiz = dx !== 0, sg = horiz ? dx : dy, oa = horiz ? ox : oy, op = horiz ? oy : ox;
    const lead = oa + sg * hs, trail = oa - sg * hs;
    let best = -1;
    const wl = this.walls, sn = this.snap;
    for (let i = 0; i < wl.length; i += 2) {
      const g = rectGap1(oa, op, sg, D, hs, lead, trail, horiz ? wl[i] : wl[i + 1], horiz ? wl[i + 1] : wl[i], 0.5);
      if (g >= 0 && (best < 0 || g < best)) best = g;
    }
    for (let i = 0; i < sn.length; i += 2) {
      if (i === skip) continue;
      const g = rectGap1(oa, op, sg, D, hs, lead, trail, horiz ? sn[i] : sn[i + 1], horiz ? sn[i + 1] : sn[i], BOX_HALF);
      if (g >= 0 && (best < 0 || g < best)) best = g;
    }
    return best;
  }
  onCovered() {
    if (!this.gr) return false;
    const w = this.w, nx = pround(this.nx), ny = pround(this.ny), tx = ny, ty = -nx;
    const d = pround(this.x * nx + this.y * ny - HALF - 0.5), along = this.x * tx + this.y * ty;
    const lo = along - HALF + LIP_EDGE, hi = along + HALF - LIP_EDGE;
    let found = false;
    for (let k = Math.floor(lo + 0.5); k <= Math.floor(hi + 0.5); k++) {
      if (k + 0.5 <= lo || k - 0.5 >= hi) continue;
      const cx = nx * d + tx * k, cy = ny * d + ty * k;
      for (let i = 0; i < this.b.length; i += 2) if (pround(this.b[i]) === cx && pround(this.b[i + 1]) === cy) return false;
      let hard = w.inside(cx, cy) && w.solid[w.at(cx, cy)];
      if (!hard) for (let i = 0; i < this.walls.length; i += 2) if (this.walls[i] === cx && this.walls[i + 1] === cy) { hard = 1; break; }
      if (hard) {
        if (!(w.inside(cx + nx, cy + ny) && w.spikeAt[w.at(cx + nx, cy + ny)])) return false;
        found = true;
      }
    }
    return found;
  }
  sup(px, py, nx, ny) { return this.cast(px, py, -nx, -ny, PROBE) >= 0; }
  launch(nx, ny, walk, diag, gx, gy) {
    const zero = gx === 0 && gy === 0;
    if (diag && (!zero || this.slow)) { walk = MOVE * (this.slow ? SLOW : 1) * (diag > 0 ? 1 : -1); diag = 0; }
    let ux, uy, sp;
    if (zero) { ux = nx; uy = ny; sp = ZJUMP; } else { const m = Math.hypot(gx, gy); ux = -gx / m; uy = -gy / m; sp = JUMP; }
    const sx = uy, sy = -ux;
    let vx, vy;
    if (diag && zero) {
      vx = ux + sx * diag; vy = uy + sy * diag; const m = Math.hypot(vx, vy), k = sp * BOOST / m; vx *= k; vy *= k;
    } else { vx = ux * sp + sx * walk; vy = uy * sp + sy * walk; }
    const o = vx * nx + vy * ny;
    if (o < 1) { vx += nx * (1 - o); vy += ny * (1 - o); }
    this.vx = vx; this.vy = vy;
  }
  wallRects() {
    const w = this.w, out = [];
    for (let i = 0; i < w.toggles.length; i++) {
      const t = w.toggles[i];
      if (t.init !== !!(this.tog >> t.ch & 1) && !this.pend.includes(i)) out.push(t.x, t.y);
    }
    return out;
  }
  occupied(cx, cy) {
    if (Math.abs(this.x - cx) < HALF + WALL_CHECK && Math.abs(this.y - cy) < HALF + WALL_CHECK) return true;
    for (let i = 0; i < this.b.length; i += 2)
      if (Math.abs(this.b[i] - cx) < BOX_HALF + WALL_CHECK && Math.abs(this.b[i + 1] - cy) < BOX_HALF + WALL_CHECK) return true;
    return false;
  }
  press(ch) {
    const w = this.w;
    this.tog ^= 1 << ch;
    const now = !!(this.tog >> ch & 1);
    let pend = this.pend.slice();
    for (let i = 0; i < w.toggles.length; i++) {
      const t = w.toggles[i];
      if (t.ch !== ch) continue;
      if (t.init !== now) { if (this.occupied(t.x, t.y) && !pend.includes(i)) pend.push(i); }
      else pend = pend.filter(k => k !== i);
    }
    this.pend = pend.length ? pend.sort((a, b) => a - b) : NONE;
    this.walls = this.wallRects();
  }
  boxStep(i, gx, gy) {
    const j = i * 2;
    let x = this.b[j], y = this.b[j + 1], vx = this.bv[j] + gx * DT, vy = this.bv[j + 1] + gy * DT;
    if (gx !== 0 || gy !== 0) {
      const m = Math.hypot(gx, gy), ax = gx / m, ay = gy / m, f = vx * ax + vy * ay;
      if (f > MAXFALL) { const k = -(f - MAXFALL); vx += ax * k; vy += ay * k; }
    }
    const hs = BOX_HALF - SKIN;
    for (let ax = 0; ax < 2; ax++) {
      const dl = (ax === 0 ? vx : vy) * DT, dist = Math.abs(dl);
      if (dist < 1e-6) continue;
      const dx = ax === 0 ? (dl > 0 ? 1 : -1) : 0, dy = ax === 1 ? (dl > 0 ? 1 : -1) : 0;
      let gp = this.w.gap(x, y, dx, dy, dist, hs);
      const b = this.dynGap(x, y, dx, dy, dist, hs, j);
      if (b >= 0 && (gp < 0 || b < gp)) gp = b;
      // プレイヤー（前のコマの位置）にも当たる
      const horiz = ax === 0, sg = horiz ? dx : dy, oa = horiz ? x : y, op = horiz ? y : x;
      const m = rectGap1(oa, op, sg, dist + SKIN, hs, oa + sg * hs, oa - sg * hs, horiz ? this.x : this.y, horiz ? this.y : this.x, HALF);
      if (m >= 0 && (gp < 0 || m < gp)) gp = m;
      if (gp < 0) { x += dx * dist; y += dy * dist; continue; }
      const mv = Math.max(0, gp - SKIN);
      x += dx * mv; y += dy * mv;
      if (ax === 0) vx = 0; else vy = 0;
    }
    const moved = Math.abs(x - this.b[j]) + Math.abs(y - this.b[j + 1]) > 1e-5;
    this.b[j] = x; this.b[j + 1] = y; this.bv[j] = vx; this.bv[j + 1] = vy;
    return moved;
  }
  step() {
    const w = this.w;
    let gx = this.sx * GR, gy = -GR + this.sy * GR;
    if (gx * gx + gy * gy < 0.01) { gx = 0; gy = 0; }
    const walk = this.h * MOVE * (this.slow ? SLOW : 1);
    this.dynOn = this.walls.length > 0 || this.nb > 0;
    if (this.nb) {
      this.snap = this.b.slice(); this.moving = false;
      for (let i = 0; i < this.nb; i++) if (this.boxStep(i, gx, gy)) this.moving = true;
    }
    if (this.lastg && (gx !== this.lgx || gy !== this.lgy)) this.pause = GRAVITY_PAUSE;
    this.lastg = true; this.lgx = gx; this.lgy = gy;
    if (this.pause > 1e-9) { this.pause -= DT; this.t += DT; this.triggers(); return; }
    if (this.gr) this.grounded(walk, gx, gy); else this.air(walk, gx, gy);
    this.jq = null; this.coy = Math.max(0, this.coy - DT); this.leftt = Math.max(0, this.leftt - 1); this.nudt = Math.max(0, this.nudt - 1);
    this.t += DT; this.triggers();
  }
  grounded(walk, gx, gy) {
    const nx = this.nx, ny = this.ny, tx = ny, ty = -nx;
    if (!this.st(nx, ny, gx, gy) || !this.sup(this.x, this.y, nx, ny)) {
      this.gr = false; this.vx = 0; this.vy = 0; this.lx = nx; this.ly = ny; this.leftt = REGRAB_TICKS + 1; return;
    }
    if (this.jq !== null) { this.launch(nx, ny, walk, this.jq, gx, gy); this.gr = false; return; }
    if (walk === 0) return;
    const k = walk > 0 ? 1 : -1, dx = tx * k, dy = ty * k, dist = Math.abs(walk) * DT;
    const r = this.cast(this.x, this.y, dx, dy, dist);
    if (r >= 0) {
      this.x += dx * r; this.y += dy * r;
      if (this.st(-dx, -dy, gx, gy)) { this.nx = -dx; this.ny = -dy; }
      return;
    }
    const x0 = this.x, y0 = this.y;
    this.x += dx * dist; this.y += dy * dist;
    if (this.sup(this.x, this.y, nx, ny)) return;
    if (!(gx === 0 && gy === 0) && this.st(dx, dy, gx, gy)) {
      const px = this.x - nx * (SKIN + 0.03), py = this.y - ny * (SKIN + 0.03), q = this.cast(px, py, -dx, -dy, dist + 0.05);
      if (q >= 0) { this.x = px - dx * q; this.y = py - dy * q; this.nx = dx; this.ny = dy; return; }
    }
    let lo = 0, hi = dist;
    for (let i = 0; i < 16; i++) { const m = (lo + hi) * 0.5; if (this.sup(x0 + dx * m, y0 + dy * m, nx, ny)) lo = m; else hi = m; }
    this.x = x0 + dx * hi; this.y = y0 + dy * hi;
    this.gr = false; this.vx = dx * Math.abs(walk); this.vy = dy * Math.abs(walk);
    this.coy = 0.1; this.cx = nx; this.cy = ny; this.lx = nx; this.ly = ny; this.leftt = REGRAB_TICKS + 1;
  }
  air(walk, gx, gy) {
    const zero = gx === 0 && gy === 0;
    if (this.jq !== null && this.coy > 0) { this.launch(this.cx, this.cy, walk, this.jq, gx, gy); this.coy = 0; }
    if (zero) {
      const sp = Math.hypot(this.vx, this.vy);
      if (sp < 0.05) {
        for (const [ax, ay] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) if (this.sup(this.x, this.y, ax, ay)) { this.land(ax, ay); return; }
      } else if (sp < MINV) { const k = MINV / sp; this.vx *= k; this.vy *= k; }
    }
    this.vx += gx * DT; this.vy += gy * DT;
    if (!zero) {
      const m = Math.hypot(gx, gy), ax = gx / m, ay = gy / m, f = this.vx * ax + this.vy * ay;
      if (f > MAXFALL) { const k = -(f - MAXFALL); this.vx += ax * k; this.vy += ay * k; }
    }
    const dlx = this.vx * DT, dly = this.vy * DT;
    if (this.axis(dlx, 0, gx, gy)) return;
    this.axis(0, dly, gx, gy);
  }
  axis(dlx, dly, gx, gy) {
    const dist = Math.abs(dlx) + Math.abs(dly);
    if (dist < 1e-6) return false;
    const dx = dlx / dist, dy = dly / dist, r = this.cast(this.x, this.y, dx, dy, dist);
    if (r < 0) { this.x += dlx; this.y += dly; return false; }
    const rx = -dx, ry = -dy, regrab = this.leftt > 0 && r < REGRAB_TRAVEL && rx * this.lx + ry * this.ly > 0.5;
    if (this.st(rx, ry, gx, gy) && !regrab) { this.x += dx * r; this.y += dy * r; this.land(rx, ry); return true; }
    if (regrab) { this.x += dx * r; this.y += dy * r; return false; }
    if (this.nudt > 0 && dx * this.ndx + dy * this.ndy < -0.5) this.nudt = NUDGE_TICKS + 1;
    else if (this.corner(dx, dy, dist)) return false;
    this.x += dx * r; this.y += dy * r;
    const aw = gx * rx + gy * ry;
    if (aw > 0.01 || (Math.abs(aw) <= 0.01 && this.vx * gx + this.vy * gy > 0)) {
      const k = -(this.vx * rx + this.vy * ry); this.vx += rx * k; this.vy += ry * k;
    }
    return false;
  }
  corner(dx, dy, dist) {
    const sx = dy, sy = -dx;
    let off = 0.1;
    while (off <= CORNER + 1e-4) {
      for (let sg = -1; sg <= 1; sg += 2) {
        const hx = sx * sg, hy = sy * sg;
        if (this.cast(this.x, this.y, hx, hy, off) >= 0) continue;
        const cx = this.x + hx * off, cy = this.y + hy * off;
        if (this.cast(cx, cy, dx, dy, dist) >= 0) continue;
        this.x = cx + dx * dist; this.y = cy + dy * dist; this.ndx = hx; this.ndy = hy; this.nudt = NUDGE_TICKS + 1; return true;
      }
      off += 0.1;
    }
    return false;
  }
  land(nx, ny) { this.gr = true; this.nx = nx; this.ny = ny; this.vx = 0; this.vy = 0; }
  fire(i, who) {
    const t = this.w.trig[i];
    if (who < 0) {
      if (this.t - (this.cool ? this.cool[i] : -99) < (t.sw ? COOLDOWN : BTN_COOLDOWN)) return;
      this.cool = this.cool ? this.cool.slice() : new Array(this.w.trig.length).fill(-99);
      this.cool[i] = this.t; if (this.t > this.maxCool) this.maxCool = this.t;
    }
    if (t.sw) {
      const k = this.on[i] ? -1 : 1;
      this.sx += k * t.dx; this.sy += k * t.dy; this.on = this.on.slice(); this.on[i] = this.on[i] ? 0 : 1;
      this.ev = this.ev.concat([[i, who, this.on[i]]]);
    } else {
      this.press(t.ch);
      this.ev = this.ev.concat([[i, who, this.tog >> t.ch & 1]]);
    }
  }
  triggers() {
    const w = this.w, T = w.trig, x = this.x, y = this.y;
    let now = NONE;
    for (let i = 0; i < T.length; i++) {
      const t = T[i], r = HALF + t.half;
      if (Math.abs(x - t.x) < r && Math.abs(y - t.y) < r) { if (now === NONE) now = [i]; else now.push(i); }
    }
    const before = this.inside;
    if (now !== NONE) for (const i of now) if (!before.includes(i)) this.fire(i, -1);
    this.inside = now;
    if (this.nb) {
      let bn = NONE;
      for (let b = 0; b < this.nb; b++) {
        const bx = this.b[b * 2], by = this.b[b * 2 + 1];
        for (let i = 0; i < T.length; i++) {
          const t = T[i], r = BOX_HALF + t.half;
          if (Math.abs(bx - t.x) < r && Math.abs(by - t.y) < r) { if (bn === NONE) bn = [b * 1000 + i]; else bn.push(b * 1000 + i); }
        }
      }
      const was = this.binside;
      if (bn !== NONE) for (const c of bn) if (!was.includes(c)) this.fire(c % 1000, Math.floor(c / 1000));
      this.binside = bn;
    }
    if (this.pend.length) {
      const left = this.pend.filter(i => this.occupied(w.toggles[i].x, w.toggles[i].y));
      if (left.length !== this.pend.length) { this.pend = left.length ? left : NONE; this.walls = this.wallRects(); }
    }
    const s = w.spikes, sr = HALF + w.spikeHalf;
    for (let i = 0; i < s.length; i += 2) if (Math.abs(x - s[i]) < sr && Math.abs(y - s[i + 1]) < sr) { this.dead = true; break; }
    if (s.length && !this.dead && this.onCovered()) this.dead = true;
    const f = w.falls;
    for (let i = 0; i < f.length; i += 2) if (Math.abs(x - f[i]) < HALF + FALL_HALF && Math.abs(y - f[i + 1]) < HALF + FALL_HALF) this.dead = true;
    if (w.goal && Math.abs(x - w.goal[0]) < HALF + 0.5 && Math.abs(y - w.goal[1]) < HALF + 0.5) this.won = true;
  }
}

// ---------------------------------------------------------------- 探す（search.py と同じ）
export function keyOf(p) {
  const w = p.w;
  let s = String.fromCharCode(pround(p.x * 4) + 64, pround(p.y * 4) + 64, (pround(p.nx) + 1) * 3 + pround(p.ny) + 1, pround(p.sx) + 32, pround(p.sy) + 32);
  let bits = 0, n = 0;
  for (const i of w.sws) { bits = bits << 1 | (p.on[i] ? 1 : 0); if (++n === 15) { s += String.fromCharCode(bits); bits = 0; n = 0; } }
  if (n) s += String.fromCharCode(bits);
  if (!p.nb && !w.toggles.length) return s;
  for (let i = 0; i < p.b.length; i++) s += String.fromCharCode(pround(p.b[i] * 4) + 64);
  s += String.fromCharCode(p.tog);
  for (const i of p.pend) s += String.fromCharCode(i + 1);
  return s;
}
// プレイヤーの場所を除いた、面の様子だけの鍵
export function worldKey(p) {
  let s = '';
  for (const i of p.w.sws) s += p.on[i] ? '1' : '0';
  s += '|' + p.tog + '|';
  for (let i = 0; i < p.b.length; i++) s += pround(p.b[i] * 4) + ',';
  return s + '|' + p.pend.join(',');
}
export function settle(p) {
  let still = 0;
  for (let k = 0; k < AIR_LIMIT; k++) {
    if (p.dead) return null;
    if (p.won) return p;
    if (p.gr && !p.nb && p.pause <= 1e-9) return cooled(p);
    p.step();
    still = p.moving || !p.gr || p.pause > 1e-9 ? 0 : still + 1;
    if (p.nb && still >= 2 && !p.dead) return cooled(p);
  }
  return null;
}
function cooled(p) {
  if (!p.cool) return p;
  const wait = p.maxCool + COOLDOWN - p.t;
  if (wait <= 0) return p;
  p.h = 0; p.waited = wait;
  const n = Math.trunc(wait / DT) + 2;
  for (let i = 0; i < n; i++) { p.step(); if (p.dead) return null; if (p.won) return p; }
  return p;
}
// 手の番号: 0 左へ歩く 1 右へ歩く 2 真上に跳ぶ 3 左へ跳ぶ 4 右へ跳ぶ 5 Q 6 E 7 ゆっくり左 8 ゆっくり右 9 ゆっくり左へ跳ぶ 10 ゆっくり右へ跳ぶ
export const NAMES = ['L', 'R', 'J', 'JL', 'JR', 'QL', 'QR', 'sL', 'sR', 'sJL', 'sJR', '待'];
const KIND = ['walk', 'walk', 'jump', 'jumpwalk', 'jumpwalk', 'diag', 'diag', 'walk', 'walk', 'jumpwalk', 'jumpwalk'];
const VAL = [-1, 1, 0, -1, 1, -1, 1, -1, 1, -1, 1];
export function actionsOf(p, slow = true) {
  const zero = p.sx === 0 && p.sy === 1, a = zero ? [0, 1, 2, 3, 4, 5, 6] : [0, 1, 2, 3, 4];
  if (slow) a.push(7, 8, 9, 10);
  return a;
}
export function apply(p, a) {
  const q = p.clone(), kind = KIND[a], v = VAL[a];
  q.slow = a >= 7;
  if (kind === 'walk') {
    q.h = v;
    const n = q.slow ? WALK_STEPS * 4 : WALK_STEPS;
    for (let i = 0; i < n; i++) { q.step(); if (q.dead) return null; if (q.won || !q.gr) break; }
  } else {
    q.h = kind === 'jumpwalk' ? v : 0; q.jq = kind === 'diag' ? v : 0; q.step(); q.h = 0;
  }
  return settle(q);
}
export function begin(text, spikeHalf = 0.3, near = 0) {
  const w = new World(text, spikeHalf, near);
  if (!w.start || !w.goal) return null;
  return settle(new P(w));
}
export function search(text, { slow = true, limit = 150000, spikeHalf = 0.3 } = {}) {
  const start = begin(text, spikeHalf);
  if (!start) return { path: null, nodes: 0, status: 'no start' };
  const seen = new Map([[keyOf(start), 0]]), st = [start], from = [-1], act = [-1];
  for (let h = 0; h < st.length && seen.size < limit; h++) {
    const p = st[h];
    for (const a of actionsOf(p, slow)) {
      const q = apply(p, a);
      if (!q) continue;
      if (q.won) { const out = [a]; for (let k = h; from[k] >= 0; k = from[k]) out.push(act[k]); return { path: out.reverse(), nodes: seen.size + 1, status: 'ok' }; }
      const k = keyOf(q);
      if (seen.has(k)) continue;
      seen.set(k, st.length); st.push(q); from.push(h); act.push(a);
    }
    st[h] = null;
  }
  return { path: null, nodes: seen.size, status: seen.size >= limit ? 'limit' : 'exhausted' };
}
// 箱が止まるのを待たずに動く手も入れて探す。箱の速さと、続けて踏めない残り時間も状態に入れるので、状態の数は増える
function liveKey(p) {
  let s = keyOf(p);
  if (p.nb) for (let i = 0; i < p.bv.length; i++) s += String.fromCharCode(pround(p.bv[i] / 2) + 64);
  if (p.cool && p.maxCool + COOLDOWN > p.t) for (let i = 0; i < p.cool.length; i++) {
    const left = p.cool[i] + (p.w.trig[i].sw ? COOLDOWN : BTN_COOLDOWN) - p.t;
    s += String.fromCharCode(left > 0 ? 1 + Math.ceil(left * 5) : 0);
  }
  return s;
}
function settleLive(p) {
  for (let k = 0; k < AIR_LIMIT; k++) {
    if (p.dead) return null;
    if (p.won || (p.gr && p.pause <= 1e-9)) return p;
    p.step();
  }
  return null;
}
export function searchLive(text, { slow = true, limit = 300000, spikeHalf = 0.3 } = {}) {
  const start = begin(text, spikeHalf);
  if (!start) return { path: null, nodes: 0, status: 'no start' };
  const seen = new Set([liveKey(start)]), st = [start], from = [-1], act = [-1], evs = [NONE];
  for (let h = 0; h < st.length && seen.size < limit; h++) {
    const p = st[h];
    for (const a of [...actionsOf(p, slow), 11]) {
      const q = p.clone(), kind = a === 11 ? 'wait' : KIND[a], v = a === 11 ? 0 : VAL[a];
      q.slow = a >= 7 && a < 11;
      if (kind === 'walk' || kind === 'wait') {
        q.h = v;
        const n = kind === 'wait' ? 5 : q.slow ? WALK_STEPS * 4 : WALK_STEPS;
        for (let i = 0; i < n && !q.dead && !q.won; i++) { q.step(); if (!q.gr) break; }
      } else { q.h = kind === 'jumpwalk' ? v : 0; q.jq = kind === 'diag' ? v : 0; q.step(); q.h = 0; }
      const r = settleLive(q);
      if (!r) continue;
      if (r.won) {
        const out = [a], ev = r.ev.map(e => eventName(r.w, e)); let all = [ev];
        for (let k = h; from[k] >= 0; k = from[k]) { out.push(act[k]); all.push(evs[k].map(e => eventName(r.w, e))); }
        return { path: out.reverse(), events: all.reverse().flat(), nodes: seen.size, status: 'ok' };
      }
      const k = liveKey(r);
      if (seen.has(k)) continue;
      seen.add(k); st.push(r); from.push(h); act.push(a); evs.push(r.ev);
    }
    st[h] = null;
  }
  return { path: null, nodes: seen.size, status: seen.size >= limit ? 'limit' : 'exhausted' };
}
export function summarize(p) {
  const out = [];
  for (const a of p || []) { const n = NAMES[a]; if (out.length && out[out.length - 1][0] === n) out[out.length - 1][1]++; else out.push([n, 1]); }
  return out.map(([n, c]) => n + (c > 1 ? c : '')).join(' ');
}

// 足場のふちに立っているか。本物の跳びは計算より約0.17マス手前に降りるので、ふちに降りる手順は落ちる（search.shaky と同じ）
function shaky(p) {
  if (!p.gr) return false;
  const w = p.w, tx = p.ny, ty = -p.nx;
  for (const s of [-0.25, 0.25]) {
    const x = pround(p.x - p.nx * 0.6 + tx * s), y = pround(p.y - p.ny * 0.6 + ty * s);
    let hard = w.inside(x, y) && w.solid[w.at(x, y)];
    for (let i = 0; !hard && i < p.walls.length; i += 2) hard = p.walls[i] === x && p.walls[i + 1] === y;
    if (!hard && w.inside(x, y)) { const f = w.oneway[w.at(x, y)]; hard = f && w.owx[f] === pround(p.nx) && w.owy[f] === pround(p.ny); }
    if (!hard) return true;
  }
  return false;
}
// スイッチとボタンの当たりを ±0.1 変えた3つの世界で同じ手を打ち、触れる物も着く所も同じになる手順を探す（world3.py の sure_plan と同じ）
export function surePlan(text, { limit = 60000, near = 0.1, close = 0.3 } = {}) {
  const trio = [0, near, -near].map(d => begin(text, 0.45, d));
  if (trio.some(p => !p)) return null;
  const heap = [], push = e => { heap.push(e); let i = heap.length - 1; while (i) { const j = i - 1 >> 1; if (less(heap[j], heap[i])) break; [heap[i], heap[j]] = [heap[j], heap[i]]; i = j; } };
  const less = (a, b) => a[0] < b[0] || (a[0] === b[0] && a[1] <= b[1]);
  const pop = () => { const top = heap[0], e = heap.pop(); if (heap.length) { heap[0] = e; let i = 0; for (;;) { let k = i, l = i * 2 + 1; if (l < heap.length && !less(heap[k], heap[l])) k = l; if (l + 1 < heap.length && !less(heap[k], heap[l + 1])) k = l + 1; if (k === i) break; [heap[i], heap[k]] = [heap[k], heap[i]]; i = k; } } return top; };
  const sk = keyOf(trio[0]), best = new Map([[sk, 0]]), came = new Map([[sk, null]]), hit = q => q.ev.map(e => q.w.trig[e[0]].c + e[2]).join();
  let tick = 0; push([0, 0, trio]);
  while (heap.length && best.size < limit) {
    const [cost, , t] = pop(), pk = t[0].won ? 'won' : keyOf(t[0]);
    if (t[0].won) { const out = []; for (let k = 'won'; came.get(k); k = came.get(k)[0]) out.push(came.get(k)[1]); return out.reverse(); }
    if (cost > best.get(pk)) continue;
    for (const a of actionsOf(t[0])) {
      const q = t.map(p => apply(p, a));
      if (q.some(p => !p) || q.some(p => hit(p) !== hit(q[0]) || p.won !== q[0].won)) continue;
      if (!q[0].won && q.some(p => pround(p.nx) !== pround(q[0].nx) || pround(p.ny) !== pround(q[0].ny) || Math.abs(p.x - q[0].x) > close || Math.abs(p.y - q[0].y) > close)) continue;
      const walk = KIND[a] === 'walk', c = cost + (walk ? 1 : 30) + (!walk && !q[0].won && shaky(q[0]) ? 200 : 0), k = q[0].won ? 'won' : keyOf(q[0]);
      if (!best.has(k) || c < best.get(k)) { best.set(k, c); came.set(k, [pk, a]); push([c, ++tick, q]); }
    }
  }
  return null;
}
// 手順を StageReplay.cs と replay.cs が読む形の1行にする
export function replayLine(name, text, plan) {
  const code = ['w', 'w', 'j', 'jw', 'jw', 'd', 'd', 'sw', 'sw', 'sjw', 'sjw'];
  let p = begin(text); const out = [name];
  for (const a of plan) {
    const q = apply(p, a);
    out.push([code[a], VAL[a], p.x.toFixed(3), p.y.toFixed(3), q.x.toFixed(3), q.y.toFixed(3), q.waited.toFixed(2), p.t.toFixed(3)].join());
    p = q;
  }
  return p.won ? out.join(';') : null;
}

// ---------------------------------------------------------------- 遊ぶ人から見た場面
// 届く状態を全部調べ、「この先に起こせることが同じ」状態を1つの場面にまとめる。
// 場面が変わるのは、スイッチ・ボタン・箱が動いたときと、戻れない所へ降りたとき。歩き方の違いは数えない。
export function explore(text, { slow = true, limit = 60000, spikeHalf = 0.3 } = {}) {
  const start = begin(text, spikeHalf);
  if (!start) return null;
  const seen = new Map([[keyOf(start), 0]]), st = [start], edges = [];     // edges[i] = [[行き先, 手, 起きたこと], ...]。行き先 -1 はゴール
  let deaths = 0;
  for (let h = 0; h < st.length; h++) {
    if (st.length > limit) return { full: false, states: st.length };
    const p = st[h], e = [];
    for (const a of actionsOf(p, slow)) {
      const q = apply(p, a);
      if (!q) { deaths++; continue; }
      if (q.won) { e.push([-1, a, q.ev]); continue; }
      const k = keyOf(q);
      let j = seen.get(k);
      if (j === undefined) { j = st.length; seen.set(k, j); st.push(q); }
      e.push([j, a, q.ev]);
    }
    edges.push(e);
  }
  return { full: true, w: start.w, st, edges, deaths };
}

export function scenes(text, opt = {}) {
  const x = explore(text, opt);
  if (!x || !x.full) return x;
  const n = x.st.length, wk = x.st.map(worldKey);
  // 何も起きない手（同じ様子のまま動くだけ）でつながる所を、行き来できる組にまとめる（Tarjan）
  const quiet = x.edges.map((e, i) => { const s = new Set(); for (const [j] of e) if (j >= 0 && j !== i && wk[j] === wk[i]) s.add(j); return [...s]; });
  const comp = new Int32Array(n).fill(-1), low = new Int32Array(n), num = new Int32Array(n).fill(-1), onst = new Uint8Array(n);
  let nc = 0, clock = 0; const stack = [];
  for (let r = 0; r < n; r++) {
    if (num[r] >= 0) continue;
    const call = [[r, 0]]; num[r] = low[r] = clock++; stack.push(r); onst[r] = 1;
    while (call.length) {
      const f = call[call.length - 1], v = f[0];
      if (f[1] < quiet[v].length) {
        const u = quiet[v][f[1]++];
        if (num[u] < 0) { num[u] = low[u] = clock++; stack.push(u); onst[u] = 1; call.push([u, 0]); }
        else if (onst[u]) low[v] = Math.min(low[v], num[u]);
      } else {
        call.pop();
        if (call.length) { const u = call[call.length - 1][0]; low[u] = Math.min(low[u], low[v]); }
        if (low[v] === num[v]) { let u; do { u = stack.pop(); onst[u] = 0; comp[u] = nc; } while (u !== v); nc++; }
      }
    }
  }
  // 組は、行き先が先に番号を取る（逆の順）。小さい番号から順に「ここから起こせること」を集めれば足りる
  const members = Array.from({ length: nc }, () => []);
  for (let i = 0; i < n; i++) members[comp[i]].push(i);
  const world = new Map(), wid = members.map(m => { const k = wk[m[0]]; if (!world.has(k)) world.set(k, world.size); return world.get(k); });
  const acts = members.map(m => { const a = []; for (const i of m) for (const [j, act, ev] of x.edges[i]) if (j < 0 || wk[j] !== wk[i]) a.push([j, act, ev, i]); return a; });
  const down = members.map((m, c) => { const s = new Set(); for (const i of m) for (const j of quiet[i]) if (comp[j] !== c) s.add(comp[j]); return [...s]; });
  let cls = wid.slice(), count = new Set(cls).size;
  for (;;) {
    const reach = new Array(nc), ids = new Map(), next = new Array(nc);
    for (let c = 0; c < nc; c++) {
      const s = new Set();
      for (const [j] of acts[c]) s.add(j < 0 ? -1 : cls[comp[j]]);
      for (const d of down[c]) for (const v of reach[d]) s.add(v);
      reach[c] = s;
      const sig = wid[c] + ':' + [...s].sort((a, b) => a - b).join(',');
      if (!ids.has(sig)) ids.set(sig, ids.size);
      next[c] = ids.get(sig);
    }
    cls = next;
    if (ids.size === count) break;
    count = ids.size;
  }
  // 場面どうしのつながり。例として1手だけ覚える
  const S = Array.from({ length: count }, (_, i) => ({ id: i, size: 0, states: [], to: new Map(), ways: new Map(), winWays: 0, quiet: new Set(), win: false, stuck: true, dist: Infinity }));
  for (let c = 0; c < nc; c++) {
    const s = S[cls[c]];
    s.size += members[c].length; s.states.push(...members[c]);
    for (const d of down[c]) if (cls[d] !== cls[c]) s.quiet.add(cls[d]);
  }
  for (let c = 0; c < nc; c++) for (const [j, act, ev, i] of acts[c]) {
    const s = S[cls[c]];
    if (j < 0 && !ev.length) { s.win = true; s.winWays++; continue; }
    const t = j < 0 ? -1 : cls[comp[j]];
    s.ways.set(t, (s.ways.get(t) || 0) + 1);
    const label = ev.map(e => eventName(x.w, e)).join(' ') || '待っていた壁が閉まる';
    if (!s.to.has(t)) s.to.set(t, new Map());
    const m = s.to.get(t);
    if (!m.has(label)) m.set(label, { from: i, act, ev });
  }
  // ゴールまでに「起こすこと」の回数（0-1 の幅優先を、ゴールから逆に）
  const back = S.map(() => []);
  for (const s of S) { for (const t of s.to.keys()) if (t >= 0) back[t].push([s.id, 1]); for (const t of s.quiet) back[t].push([s.id, 0]); }
  const dq = [];
  for (const s of S) { if (s.win) { s.dist = 0; dq.unshift(s.id); } else if (s.to.has(-1)) { s.dist = 1; dq.push(s.id); } }
  while (dq.length) {
    const t = dq.shift();
    for (const [f, c] of back[t]) if (S[t].dist + c < S[f].dist) { S[f].dist = S[t].dist + c; if (c) dq.push(f); else dq.unshift(f); }
  }
  for (const s of S) s.stuck = !isFinite(s.dist);
  return { full: true, w: x.w, st: x.st, edges: x.edges, deaths: x.deaths, scenes: S, start: cls[comp[0]], worlds: world.size };
}
export function eventName(w, [i, who, on]) {
  const t = w.trig[i];
  return (who < 0 ? '' : '箱' + (w.boxes.length > 2 ? who + 1 : '') + 'が') + t.c + (t.sw ? (on ? '入' : '切') : '') + '(' + t.x + ',' + t.y + ')';
}
// 場面をたどってゴールまでの道を数える。同じ場面には戻らない道だけ。長さは最短より more 回多い所まで
export function routes(g, more = 2, cap = 2000) {
  const S = g.scenes, out = [], best = S[g.start].dist;
  if (!isFinite(best)) return out;
  const seen = new Set(), went = [];
  const go = (s, left) => {
    if (out.length >= cap) return;
    if (S[s].win) { const r = went.map(x => x[0]); r.ways = went.map(x => x[1]).concat(S[s].winWays); out.push(r); return; }
    if (S[s].dist > left) return;
    seen.add(s);
    for (const [t, m] of S[s].to) {
      const label = m.keys().next().value;
      const n = S[s].ways.get(t);
      if (t < 0) { const r = went.map(x => x[0]).concat(label); r.ways = went.map(x => x[1]).concat(n); out.push(r); continue; }
      if (seen.has(t) || S[t].dist > left - 1) continue;
      went.push([label, n]); go(t, left - 1); went.pop();
    }
    for (const t of S[s].quiet) if (!seen.has(t) && S[t].dist <= left) go(t, left);
    seen.delete(s);
  };
  go(g.start, best + more);
  const uniq = new Map();
  for (const r of out) { const k = r.join(' → '), o = uniq.get(k); if (!o || Math.min(...o.ways) < Math.min(...r.ways)) uniq.set(k, r); }
  return [...uniq.values()].sort((a, b) => a.length - b.length);
}
export function gravityName(p) {
  if (p.sx === 0 && p.sy === 1) return '無重力';
  const gy = -1 + p.sy, gx = p.sx, v = gy < 0 ? '下' : gy > 0 ? '上' : '', h = gx < 0 ? '左' : gx > 0 ? '右' : '';
  return (h && v ? h + v : h || v) + (Math.abs(gx) > 1 || Math.abs(gy) > 1 ? '(' + gx + ',' + gy + ')' : '');
}
export function drawScene(g, s) {
  const w = g.w, rows = w.rows.map(r => r.split('')), p = g.st[s.states[0]];
  const put = (x, y, c) => { const r = w.H - 1 - y; if (rows[r] && rows[r][x] !== undefined) rows[r][x] = c; };
  rows.forEach((r, k) => r.forEach((c, x) => { if (c === 'S' || c === 'B') rows[k][x] = ' '; }));
  for (const t of w.toggles) put(t.x, t.y, '.');
  for (let i = 0; i < p.walls.length; i += 2) put(p.walls[i], p.walls[i + 1], '%');
  for (const i of s.states) { const q = g.st[i], x = pround(q.x), y = pround(q.y), r = w.H - 1 - y; if (rows[r][x] === ' ' || rows[r][x] === '.') rows[r][x] = 'o'; }
  for (let i = 0; i < p.b.length; i += 2) put(pround(p.b[i]), pround(p.b[i + 1]), 'B');
  return rows.map(r => r.join('')).join('\n');
}
export function describe(g, s) {
  const p = g.st[s.states[0]], on = g.w.trig.map((t, i) => t.sw && p.on[i] ? t.c + '(' + t.x + ',' + t.y + ')' : '').filter(Boolean).join(' ');
  let tog = ''; for (let c = 0; c < 10; c++) if (p.tog >> c & 1) tog += c;
  let box = ''; for (let i = 0; i < p.b.length; i += 2) box += '(' + pround(p.b[i]) + ',' + pround(p.b[i + 1]) + ')';
  return '重力 ' + gravityName(p) + (on ? '  入 ' + on : '') + (g.w.toggles.length ? '  押した番号 ' + (tog || 'なし') : '') + (box ? '  箱 ' + box : '');
}
export function dropEach(text, opt = {}) {
  const lines = text.replace(/\r/g, '').replace(/\n+$/, '').split('\n'), H = lines.length, out = [];
  lines.forEach((line, r) => { for (let x = 0; x < line.length; x++) if ('<>^vB'.includes(line[x]) || (line[x] >= '0' && line[x] <= '9')) {
    const d = lines.slice(); d[r] = line.slice(0, x) + ' ' + line.slice(x + 1);
    out.push([line[x], x, H - 1 - r, search(d.join('\n'), opt).status]);
  } });
  return out;
}
export function deadEnds(g) {
  const n = g.st.length, back = Array.from({ length: n }, () => []), good = new Uint8Array(n), q = [];
  g.edges.forEach((e, i) => { for (const [j] of e) { if (j < 0) { if (!good[i]) { good[i] = 1; q.push(i); } } else back[j].push(i); } });
  while (q.length) for (const i of back[q.pop()]) if (!good[i]) { good[i] = 1; q.push(i); }
  return n - good.reduce((a, b) => a + b, 0);
}

// 小さい仕掛けのマップを1つ確かめる。直した方がよい所を problems に並べる
export function check(text) {
  const rows = text.split('\n'), W = Math.max(...rows.map(r => r.length)), H = rows.length, bad = [];
  if (rows.some(r => r.length !== W)) bad.push('行の長さがそろっていない');
  if (W + H > 36) bad.push('一画面より大きい');
  if (rows.some((r, i) => (i === 0 || i === H - 1) ? /[^#]/.test(r) : r[0] !== '#' || r[r.length - 1] !== '#')) bad.push('外側が壁で閉じていない');
  if ((text.match(/S/g) || []).length !== 1 || (text.match(/G/g) || []).length !== 1) bad.push('S と G が1つずつでない');
  if (text.includes('*')) bad.push('星がある');
  const out = { size: `${W}×${H}`, things: (text.match(/[<>^vB0-9]/g) || []).length, problems: bad, spare: [] };
  if (!search(text).path) { bad.push('解けない'); return out; }
  const g = scenes(text);
  if (g && g.full) {
    const start = g.scenes[g.start]; let best = null;
    for (const r of routes(g, 1)) { const m = Math.min(...r.ways); const rank = Math.min(m, 5) * 100 - r.length; if (!best || rank > best.rank || rank === best.rank && m > best.ways) best = { route: [...r], ways: m, rank }; }
    Object.assign(out, { events: start.dist, scenes: g.scenes.length, stuck: g.scenes.filter(c => c.stuck).length }, best && { route: best.route, ways: best.ways });
    if (best && best.ways < 5) bad.push(`細かい位置合わせが要る（行き方の数 ${best.ways}）`);
    if (text.includes('B')) { const l = searchLive(text); if (l.path && l.events.length < start.dist) bad.push('急ぐだけで近道できる: ' + l.events.join(' → ')); }
  }
  out.spare = dropEach(text).filter(d => d[3] === 'ok').map(d => `${d[0]}(${d[1]},${d[2]})`);
  if (text.includes('X') && !search(text, { spikeHalf: 0.45 }).path) bad.push('トゲの余裕が無い');
  if (!surePlan(text)) bad.push('当たりが少しずれると通らない');
  return out;
}

export function load(file) { return fs.readFileSync(file, 'utf8').replace(/\r/g, '').replace(/\n+$/, '').replace(/_/g, 'X'); }

function report(file, flags) {
  const text = load(file), t0 = Date.now(), s = search(text), g = scenes(text);
  if (flags.has('--json')) { console.log(JSON.stringify({ file, status: s.status, nodes: s.nodes, path: summarize(s.path), states: g && g.full ? g.st.length : null, dead: g && g.full ? deadEnds(g) : null })); return; }
  const name = path.basename(file), size = g ? g.w && g.w.W + '×' + g.w.H : '';
  if (!g || !g.full) { console.log(`${name}: ${s.status}  状態が多すぎて場面は数えない（${g ? g.states : 0}）  ${Date.now() - t0}ms`); return; }
  const S = g.scenes, stuck = S.filter(c => c.stuck).length, start = S[g.start];
  console.log(`${name} ${size}  ${s.path ? '解ける' : '解けない(' + s.status + ')'}  起こすこと最短 ${isFinite(start.dist) ? start.dist : '-'} 回  場面 ${S.length}（うち詰み ${stuck}）  状態 ${g.st.length}（うち詰み ${deadEnds(g)}）  ${Date.now() - t0}ms`);
  if (s.path) {
    const fat = search(text, { spikeHalf: 0.45 }), rs = routes(g, 1);
    if (text.includes('X')) console.log('  トゲを太らせても ' + (fat.path ? '解ける' : '解けない'));
    console.log(`  手 ${summarize(s.path)}`);
    console.log(`  道（最短＋1回まで） ${rs.length} 通り`);
    for (const r of rs.slice(0, 8)) console.log('    ' + r.join(' → ') + '   （行き方の数 ' + r.ways.join('・') + '）');
  }
  if (flags.has('--drop')) for (const [c, x, y, st] of dropEach(text)) console.log(`  ${c}(${x},${y}) を外すと ${st === 'ok' ? '解ける（要らない）' : '解けない'}`);
  if (flags.has('--graph')) {
    // 始まりから近い順に番号を付け直して出す
    const order = [], q = [g.start], seen = new Set(q);
    while (q.length) { const i = q.shift(); order.push(i); for (const t of [...S[i].to.keys(), ...S[i].quiet]) if (t >= 0 && !seen.has(t)) { seen.add(t); q.push(t); } }
    const id = new Map(order.map((v, k) => [v, k]));
    for (const i of order) {
      const c = S[i];
      console.log(`\n場面${id.get(i)}  ${describe(g, c)}  ${c.stuck ? '詰み' : 'ゴールまであと' + c.dist + '回'}${c.win ? '（そのまま歩いてゴールへ行ける）' : ''}`);
      console.log(drawScene(g, c));
      for (const [t, m] of c.to) console.log(`   ${[...m.keys()].slice(0, 3).join(' / ')} → ${t < 0 ? 'ゴール' : '場面' + id.get(t) + (S[t].stuck ? '（詰み）' : '')}`);
      for (const t of c.quiet) console.log(`   戻れない所へ降りる → 場面${id.get(t)}${S[t].stuck ? '（詰み）' : ''}`);
    }
  }
}
// 答えを知らない人が、文字だけで遊ぶための形。詰みやゴールまでの回数は出さない
function playText(file, picks) {
  const g = scenes(load(file)), S = g.scenes;
  const options = s => {
    const o = [];
    for (const [t, m] of S[s].to) for (const label of [...m.keys()].slice(0, 1)) o.push({ t, label });
    for (const t of S[s].quiet) o.push({ t, label: '低い所か別の足場へ移る（何も起きない。元の所へは戻れない）' });
    return o.sort((a, b) => a.label < b.label ? -1 : a.label > b.label ? 1 : a.t - b.t);
  };
  let cur = g.start;
  for (const [i, n] of picks.entries()) {
    const o = options(cur)[n - 1];
    if (!o) { console.log(`${i + 1}手め: ${n} は選べない`); return; }
    console.log(`${i + 1}手め: ${o.label}`);
    if (o.t < 0) { console.log('ゴールに着いた'); return; }
    cur = o.t;
  }
  console.log(describe(g, S[cur]));
  console.log(drawScene(g, S[cur]));
  console.log('o は今の様子のまま立てる所。% は閉じている壁、. は開いている壁');
  if (S[cur].win) { console.log('ここからはゴールまで歩くか跳べば着く（クリア）'); return; }
  options(cur).forEach((o, i) => console.log(`  ${i + 1}. ${o.label}`));
  if (!options(cur).length) console.log('  できることがもう無い（やり直し）');
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2), flags = new Set(args.filter(a => a.startsWith('--')));
  const rest = args.filter(a => !a.startsWith('--'));
  if (flags.has('--sure')) {
    const cat = JSON.parse(fs.readFileSync('Assets/Maps/catalog.json', 'utf8')), names = new Map(cat.worlds.flatMap(w => w.stages).map(s => [path.resolve('Assets/Maps', s.file), s.name]));
    const lines = []; let missing = 0;
    for (const f of rest.slice(1)) {
      const name = names.get(path.resolve(f)) || path.basename(f, '.txt'), text = load(f), plan = surePlan(text), line = plan && replayLine(name, text, plan);
      console.log(`${name}: ${line ? '手順あり  ' + summarize(plan) : '手順が見つからない（細かい位置合わせが要る）'}`);
      if (line) lines.push(line); else missing++;
    }
    fs.mkdirSync(path.dirname(path.resolve(rest[0])), { recursive: true });
    fs.writeFileSync(rest[0], lines.join('\n') + '\n');
    if (missing) process.exitCode = 1;
  }
  else if (flags.has('--check')) {
    const all = rest.map(f => ({ file: f, ...check(load(f)) }));
    if (flags.has('--json')) console.log(JSON.stringify(all));
    else for (const c of all) {
      console.log(`${path.basename(c.file)}  ${c.size}  物${c.things}  起こす${c.events ?? '?'}回  ${c.problems.length ? '×' + c.problems.join('、') : 'よし'}${c.spare.length ? '  無くても解ける物 ' + c.spare.join(' ') : ''}`);
      if (c.route) console.log(`    ${c.route.join(' → ')}`);
    }
    if (all.some(c => c.problems.length)) process.exitCode = 1;
  }
  else if (flags.has('--play')) playText(rest[0], rest.slice(1).map(Number));
  else if (flags.has('--live')) for (const f of rest) {
    const t0 = Date.now(), r = searchLive(load(f)), s = search(load(f));
    console.log(`${path.basename(f)}: 急ぐ手も入れて ${r.status === 'ok' ? '解ける' : r.status}（状態 ${r.nodes}、${Date.now() - t0}ms）`);
    if (r.path) console.log(`  起きたこと ${r.events.join(' → ') || 'なし'}\n  手 ${summarize(r.path)}`);
    console.log(`  待つ手だけでは ${s.status}`);
  }
  else for (const f of rest) report(f, flags);
}
