// 批評の中身（家のサーバーの review.json）を読み書きする所。表（index.html）と、遊びながら付けるページ（play.html）が使う。
// 面は id で覚える。並べ替えても、入れた中身は同じ面に付いたまま。
// 入れた分はすぐ端末に残し、1.5秒ほどでサーバーへ送る。送れなかった分は、次に開いたときに送る。
const Review = (() => {
  const FILE = 'review.json', DRAFT = 'gpp-review-draft-v1', KEY = 'gpp-editor-key';
  // マップ（星を除いた面の出来）と星の置き方は★1〜4（救えない・直せば使える・ふつう・面白い）。
  // 2026-12-26 に作者が、わるいを「外す」と「直せば使える（fix）」に分けた。それまでに付けた bad・ok・good は名前のまま読める。
  // キーの overall は前の名前「総合」のまま。難しさは高さの違う棒3本（2026-12-11）
  const GRADE = ['bad', 'fix', 'ok', 'good'], LEVEL = ['easy', 'just', 'hard'];
  const TIPS = { bad: '救えない', fix: '直せば使える', ok: 'ふつう', good: '面白い', easy: 'やさしい', just: 'ちょうど', hard: 'むずかしい' };
  const self = { GRADE, LEVEL, TIPS, worlds: [], data: {}, onStatus() {}, onSaved() {} };
  const dirty = new Set();
  let timer = 0, saving = false;

  const filled = e => !!(e && (e.overall || e.star || e.difficulty || e.similar || e.say));
  const entry = id => self.data[id] || (self.data[id] = {});

  async function loadMaps() {
    const r = await fetch('../api/maps', { cache: 'no-store' });
    if (!r.ok) throw new Error('サーバーが ' + r.status + ' を返した');
    return r.json();
  }
  // 作者は★が3つのページのまま、SINCE から新しい4段階の数で付け始めた。
  // その間の点は、★2つが ok、★3つが good で入っている。押した数のまま fix・ok と読み直す。
  // 4段階のページで入れた点には scale: 4 を付けて、読み直さない。review_sheet.py にも同じものがある
  const SINCE = '2026-12-25T17:17:00', SHIFT = { ok: 'fix', good: 'ok' };
  function rescale(stages) {
    Object.values(stages).forEach(e => {
      if (e.scale === 4 || !(e.at >= SINCE)) return;
      ['overall', 'star'].forEach(k => { if (SHIFT[e[k]]) e[k] = SHIFT[e[k]]; });
      e.scale = 4;
    });
    return stages;
  }
  function parse(d) {
    try { const j = JSON.parse(d.files[FILE] || '{}'); return rescale(j.stages || {}); } catch (e) { return {}; }
  }

  // 面の並びと批評を読む。番号（number）は全部のワールドの通し番号で、ゲームに面を頼むときに使う
  async function start() {
    const d = await loadMaps();
    const cat = JSON.parse(d.files['catalog.json']);
    let number = 0;
    self.worlds = cat.worlds.map((w, i) => {
      const doors = w.hub && d.files[w.hub] ? (d.files[w.hub].match(/D/g) || []).length : w.stages.length;
      return { index: i + 1, hub: !!w.hub, stages: w.stages.map((s, j) => ({ id: s.id, name: s.name, theme: s.theme || '', number: ++number, door: j < doors,
        world: i + 1, file: s.file, star: (d.files[s.file] || '').includes('*') })) };
    });
    self.data = parse(d);
    try {
      const draft = rescale(JSON.parse(localStorage.getItem(DRAFT) || '{}'));
      Object.keys(draft).forEach(id => { self.data[id] = draft[id]; dirty.add(id); });
    } catch (e) { /* 下書きが壊れていたら捨てる */ }
    self.onStatus(dirty.size ? '送っていない分があります' : '保存済み');
    if (dirty.size) schedule();
  }

  function set(id, key, value) {
    const e = entry(id);
    if (value) e[key] = value; else delete e[key];
    e.at = new Date().toISOString();
    e.scale = 4;
    dirty.add(id);
    keepDraft();
    self.onStatus('送ります');
    schedule();
  }
  function keepDraft() {
    const draft = {}; dirty.forEach(id => { draft[id] = self.data[id]; });
    localStorage.setItem(DRAFT, JSON.stringify(draft));
  }
  function schedule() { clearTimeout(timer); timer = setTimeout(save, 1500); }

  // サーバーの今の review.json に、手元で変えた面だけを重ねて送る。ほかの端末で入れた面は消さない
  async function save() {
    if (saving) { schedule(); return; }
    if (!dirty.size) return;
    saving = true;
    const sending = new Set(dirty);
    let ok = false;
    try {
      for (let tries = 0; ; tries++) {
        const d = await loadMaps();
        const merged = parse(d);
        sending.forEach(id => { if (filled(self.data[id])) merged[id] = JSON.parse(JSON.stringify(self.data[id])); else delete merged[id]; });
        const headers = { 'Content-Type': 'application/json' };
        if (localStorage.getItem(KEY)) headers['X-Gpp-Key'] = localStorage.getItem(KEY);
        const body = JSON.stringify({ base: d.rev, note: 'review', files: [{ path: FILE, content: JSON.stringify({ version: 1, stages: merged }, null, 1) + '\n' }] });
        const r = await fetch('../api/save', { method: 'POST', headers, body });
        if (r.status === 409 && tries < 3) continue;
        const out = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(out.error || r.status);
        // 送っている間に変えた面は、次にまた送る。何も入っていない面はサーバーに無いのと同じ
        sending.forEach(id => {
          const mine = filled(self.data[id]) ? self.data[id] : null;
          if (JSON.stringify(mine) === JSON.stringify(merged[id] || null)) dirty.delete(id);
        });
        Object.keys(merged).forEach(id => { if (!dirty.has(id)) self.data[id] = merged[id]; });
        keepDraft();
        self.onStatus(dirty.size ? '送ります' : '保存済み');
        self.onSaved();
        ok = true;
        break;
      }
    } catch (e) {
      self.onStatus('送れませんでした。入れた分は端末に残っています（' + e.message + '）', true);
    } finally {
      saving = false;
      if (dirty.size) { clearTimeout(timer); timer = setTimeout(save, ok ? 1500 : 10000); }
    }
  }

  window.addEventListener('pagehide', () => { if (dirty.size) keepDraft(); });
  return Object.assign(self, { start, set, filled, get: id => self.data[id] || {} });
})();
