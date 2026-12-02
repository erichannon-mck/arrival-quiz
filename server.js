// Zero-dependency server (Node built-ins only)
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = process.env.PORT || 3000;
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || 'changeme';
const DATA_DIR = process.env.DATA_DIR || path.join(__dirname, 'data');
const RESULTS_FILE = path.join(DATA_DIR, 'results.json');
const SHOES_DIR = path.join(__dirname, 'shoes');
const PUBLIC_DIR = path.join(__dirname, 'public');
const EXTRA_NAMES = ['Tym','Jonathan','Vani','Megan','Kumari','Roman','James','Lara','Sahil','Arvind'];
const MIME = { '.html':'text/html', '.jpg':'image/jpeg', '.jpeg':'image/jpeg', '.png':'image/png', '.webp':'image/webp', '.gif':'image/gif' };

fs.mkdirSync(DATA_DIR, { recursive: true });

// Shoes in shoes/order.json order (else alphabetical); number = position (1-based); filename (no extension) = correct answer.
function loadShoes() {
  const files = fs.readdirSync(SHOES_DIR).filter(f => /\.(jpe?g|png|webp|gif)$/i.test(f))
    .sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));
  let order = [];
  try { order = JSON.parse(fs.readFileSync(path.join(SHOES_DIR, 'order.json'), 'utf8')); } catch {}
  const ordered = [...order.filter(f => files.includes(f)), ...files.filter(f => !order.includes(f))];
  return ordered
    .map((file, i) => ({ number: i + 1, file, answer: path.parse(file).name.trim() }));
}
function allNames() {
  const m = new Map();
  [...loadShoes().map(s => s.answer), ...EXTRA_NAMES].forEach(n => m.set(n.toLowerCase(), n));
  return [...m.values()].sort((a, b) => a.localeCompare(b));
}
const readResults = () => { try { return JSON.parse(fs.readFileSync(RESULTS_FILE, 'utf8')); } catch { return []; } };
const writeResults = r => fs.writeFileSync(RESULTS_FILE, JSON.stringify(r, null, 2));

const send = (res, code, body, type = 'application/json') => {
  res.writeHead(code, { 'Content-Type': type });
  res.end(typeof body === 'string' || Buffer.isBuffer(body) ? body : JSON.stringify(body));
};
const sendFile = (res, file) => fs.readFile(file, (e, d) =>
  e ? send(res, 404, 'Not found', 'text/plain') : send(res, 200, d, MIME[path.extname(file).toLowerCase()] || 'application/octet-stream'));
const readBody = req => new Promise(resolve => {
  let s = ''; req.on('data', c => { s += c; if (s.length > 1e6) req.destroy(); });
  req.on('end', () => { try { resolve(JSON.parse(s || '{}')); } catch { resolve({}); } });
});
// Rank by score only; ties share the same rank (1, 2, 2, 4 ...)
function rankResults() {
  const r = readResults().sort((a, b) => b.score - a.score || a.at.localeCompare(b.at));
  return r.map(x => ({ ...x, rank: 1 + r.filter(y => y.score > x.score).length }));
}
const played = (results, name) => results.some(r => r.player.toLowerCase() === name.toLowerCase());

http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  const p = url.pathname, m = req.method;

  if (m === 'GET' && p === '/api/config') return send(res, 200, { count: loadShoes().length, names: allNames() });

  if (m === 'GET' && p.startsWith('/shoe/')) {   // image by number so the filename (answer) isn't exposed
    const shoe = loadShoes().find(s => s.number === Number(p.slice(6)));
    return shoe ? sendFile(res, path.join(SHOES_DIR, shoe.file)) : send(res, 404, 'Not found', 'text/plain');
  }

  if (m === 'POST' && p === '/api/start') {
    const name = String((await readBody(req)).name || '').trim().slice(0, 40);
    if (!name) return send(res, 400, { error: 'Please enter your name.' });
    if (played(readResults(), name)) return send(res, 409, { error: 'That name has already played. Please use a different name.' });
    return send(res, 200, { ok: true });
  }

  if (m === 'POST' && p === '/api/submit') {
    const b = await readBody(req);
    const player = String(b.name || '').trim().slice(0, 40);
    const answers = b.answers || {};
    if (!player) return send(res, 400, { error: 'Name required.' });
    const results = readResults();
    if (played(results, player)) return send(res, 409, { error: 'That name has already played.' });
    let score = 0;
    const shoes = loadShoes();
    const detail = shoes.map(s => {
      const given = String(answers[s.number] || '');
      const correct = given.toLowerCase() === s.answer.toLowerCase();
      if (correct) score++;
      return { number: s.number, given, correct };
    });
    results.push({ player, score, total: shoes.length, detail, at: new Date().toISOString() });
    writeResults(results);
    return send(res, 200, { score, total: shoes.length });
  }

  if (p.startsWith('/api/admin/')) {
    if (req.headers['x-admin-password'] !== ADMIN_PASSWORD) return send(res, 401, { error: 'Unauthorized' });
    if (m === 'GET' && p === '/api/admin/results') {
      return send(res, 200, { results: rankResults(), shoes: loadShoes().map(s => ({ number: s.number, answer: s.answer })) });
    }
    if (m === 'DELETE' && p === '/api/admin/results') { writeResults([]); return send(res, 200, { ok: true }); }
    if (m === 'DELETE' && p.startsWith('/api/admin/results/')) {
      const who = decodeURIComponent(p.slice('/api/admin/results/'.length)).toLowerCase();
      writeResults(readResults().filter(r => r.player.toLowerCase() !== who));
      return send(res, 200, { ok: true });
    }
  }

  if (m === 'GET' && p === '/api/leaderboard')   // public: names and scores only
    return send(res, 200, rankResults().map(({ rank, player, score, total }) => ({ rank, player, score, total })));
  if (m === 'GET' && p === '/leaderboard') return sendFile(res, path.join(PUBLIC_DIR, 'leaderboard.html'));
  if (m === 'GET' && p === '/admin') return sendFile(res, path.join(PUBLIC_DIR, 'admin.html'));
  if (m === 'GET' && (p === '/' || p === '/index.html')) return sendFile(res, path.join(PUBLIC_DIR, 'index.html'));
  send(res, 404, 'Not found', 'text/plain');
}).listen(PORT, () => console.log(`Shoe game running on port ${PORT}`));
