// Cloudflare Pages Function: POST /api/coach
// 只允许本站调用：同源 + 显式白名单（env.ALLOWED_ORIGINS），并做限流与入参校验。
// 需要环境变量：DEEPSEEK_API_KEY；可选：ALLOWED_ORIGINS、DEEPSEEK_BASE、DEEPSEEK_MODEL、COACH_KV。

const DEFAULT_ORIGINS = ['https://2012hyl.github.io', 'http://localhost:8000', 'http://127.0.0.1:8000'];
const RATE_LIMIT = 60;           // 每 IP 每小时（个人使用，宽松些）
const MAX_BODY = 12 * 1024;      // 12KB
const mem = new Map();           // 无 KV 时的单 isolate 兜底


function corsHeaders(origin) {
  return {
    'Access-Control-Allow-Origin': origin,
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Access-Control-Max-Age': '86400',
    'Vary': 'Origin'
  };
}

function json(data, status, origin) {
  return new Response(JSON.stringify(data), {
    status: status || 200,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      ...(origin ? corsHeaders(origin) : {})
    }
  });
}

function bad(msg, status, origin) {
  return json({ ok: false, error: msg }, status || 400, origin);
}

function allowList(env) {
  const raw = String(env.ALLOWED_ORIGINS || '').split(',').map(s => s.trim()).filter(Boolean);
  return raw.length ? raw : DEFAULT_ORIGINS;
}

function originAllowed(request, env) {
  const url = new URL(request.url);
  const origin = request.headers.get('Origin') || '';
  if (!origin) return false;                       // 只认浏览器同源/白名单，curl 一类直接拒绝
  if (origin === url.origin) return true;          // Pages 自分域 / 预览域
  return allowList(env).includes(origin);
}

async function rateLimited(request, env) {
  const ip = request.headers.get('CF-Connecting-IP') || request.headers.get('X-Forwarded-For') || '0.0.0.0';
  const hour = new Date().toISOString().slice(0, 13);
  const key = `coach:${ip}:${hour}`;
  if (env.COACH_KV) {
    const n = parseInt(await env.COACH_KV.get(key) || '0', 10);
    if (n >= RATE_LIMIT) return true;
    await env.COACH_KV.put(key, String(n + 1), { expirationTtl: 3600 });
    return false;
  }
  const n = (mem.get(key) || 0) + 1;
  mem.set(key, n);
  if (mem.size > 4000) mem.clear();
  return n > RATE_LIMIT;
}

function clamp(n, lo, hi) {
  n = Number(n);
  if (!isFinite(n)) return lo;
  return Math.min(hi, Math.max(lo, Math.round(n)));
}

function cleanWord(w) {
  const s = String(w || '').trim().toLowerCase();
  return /^[a-z][a-z' -]{0,24}$/.test(s) ? s : '';
}

function sanitizeStats(input) {
  const s = input && typeof input === 'object' ? input : {};
  const out = {
    days: clamp(s.days, 1, 30),
    words: clamp(s.words, 0, 5000),
    firstTry: clamp(s.firstTry, 0, 100),
    recRate: clamp(s.recRate, 0, 100),
    spRate: clamp(s.spRate, 0, 100),
    rdN: clamp(s.rdN, 0, 5000),
    rdRate: s.rdRate == null ? null : clamp(s.rdRate, 0, 100),
    listenN: clamp(s.listenN, 0, 5000),
    skipRead: clamp(s.skipRead, 0, 5000),
    avgMs: s.avgMs == null ? null : clamp(s.avgMs, 0, 600000),
    activeDays: clamp(s.activeDays, 0, 30),
    todayWords: clamp(s.todayWords, 0, 500),
    learned: clamp(s.learned, 0, 5000),
    dueNow: clamp(s.dueNow, 0, 5000),
    streak: clamp(s.streak, 0, 999),
    daily: clamp(s.daily, 1, 50),
    reviewCap: clamp(s.reviewCap, 1, 40),
    errTop: [],
    weakWords: []
  };
  if (Array.isArray(s.errTop)) {
    for (const e of s.errTop.slice(0, 3)) {
      const name = String(e && e.name || '').trim().slice(0, 20);
      if (name) out.errTop.push({ name, n: clamp(e && e.n, 1, 500) });
    }
  }
  if (Array.isArray(s.weakWords)) {
    for (const w of s.weakWords.slice(0, 5)) {
      const cw = cleanWord(w);
      if (cw) out.weakWords.push(cw);
    }
  }
  return out;
}

function sanitizeReport(raw, weakWords) {
  const r = raw && typeof raw === 'object' ? raw : {};
  const plan = r.plan && typeof r.plan === 'object' ? r.plan : {};
  const focus = [];
  if (Array.isArray(plan.focus)) {
    for (const f of plan.focus.slice(0, 5)) {
      const cw = cleanWord(f);
      if (cw && (!weakWords.length || weakWords.includes(cw))) focus.push(cw);
    }
  }
  const summary = String(r.summary || '').trim().slice(0, 160);
  const diagnosis = String(r.diagnosis || '').trim().slice(0, 160);
  const note = String(plan.note || '').trim().slice(0, 80);
  if (!summary) throw new Error('empty summary');
  return {
    summary,
    diagnosis,
    plan: {
      newPerDay: clamp(plan.newPerDay, 5, 20),
      reviewCap: clamp(plan.reviewCap, 5, 40),
      focus: focus.slice(0, 3),
      note
    }
  };
}

async function callDeepSeek(env, stats) {
  const key = env.DEEPSEEK_API_KEY;
  if (!key) throw new Error('missing DEEPSEEK_API_KEY');
  const base = (env.DEEPSEEK_BASE || 'https://api.deepseek.com').replace(/\/+$/, '');
  const model = env.DEEPSEEK_MODEL || 'deepseek-chat';

  const system = [
    '你是中考英语背单词 App 的学习教练。',
    '只根据用户给的汇总数据写点评，不能编造数字；样本不足就直说。',
    '输出严格 JSON：{"summary":"","diagnosis":"","plan":{"newPerDay":8,"reviewCap":20,"focus":[],"note":""}}',
    'summary 不超过 80 字，diagnosis 不超过 80 字，note 不超过 40 字。',
    'plan.newPerDay 取 5-20，reviewCap 取 5-40；focus 最多 3 个英文词，只能从 weakWords 里选，没有就空数组。',
    '不要输出 Markdown，不要输出 JSON 以外的文字。'
  ].join('\n');

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 18000);
  let resp;
  try {
    resp = await fetch(base + '/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
      body: JSON.stringify({
        model,
        messages: [
          { role: 'system', content: system },
          { role: 'user', content: JSON.stringify(stats) }
        ],
        temperature: 0.3,
        max_tokens: 600,
        response_format: { type: 'json_object' }
      }),
      signal: controller.signal
    });
  } finally {
    clearTimeout(timer);
  }

  if (!resp.ok) {
    const t = await resp.text().catch(() => '');
    throw new Error('upstream ' + resp.status + ' ' + t.slice(0, 200));
  }
  const data = await resp.json();
  const content = data && data.choices && data.choices[0] && data.choices[0].message
    ? String(data.choices[0].message.content || '') : '';
  const m = content.match(/\{[\s\S]*\}/);
  if (!m) throw new Error('bad model output');
  return JSON.parse(m[0]);
}

export async function onRequest(context) {
  const { request, env } = context;
  const url = new URL(request.url);

  if (request.method === 'OPTIONS') {
    if (!originAllowed(request, env)) return new Response(null, { status: 403 });
    return new Response(null, { status: 204, headers: corsHeaders(request.headers.get('Origin')) });
  }
  if (request.method !== 'POST') return bad('method not allowed', 405);
  if (url.pathname !== '/api/coach') return bad('not found', 404);

  const origin = request.headers.get('Origin') || '';
  if (!originAllowed(request, env)) {
    return bad('origin not allowed', 403);         // 不带 CORS 头，浏览器侧直接失败
  }

  const ct = request.headers.get('Content-Type') || '';
  if (!ct.toLowerCase().includes('application/json')) return bad('content-type must be application/json', 415, origin);

  const text = await request.text();
  if (text.length > MAX_BODY) return bad('payload too large', 413, origin);

  if (await rateLimited(request, env)) return bad('rate limited, try later', 429, origin);

  let payload;
  try { payload = JSON.parse(text); } catch (e) { return bad('invalid json', 400, origin); }
  if (!payload || payload.v !== 1) return bad('unsupported payload', 400, origin);

  const stats = sanitizeStats(payload.stats);
  if (stats.words < 5) return bad('not enough samples', 422, origin);

  try {
    const raw = await callDeepSeek(env, stats);
    const report = sanitizeReport(raw, stats.weakWords);
    return json({ ok: true, report }, 200, origin);
  } catch (e) {
    return bad('coach unavailable: ' + String(e.message || e).slice(0, 120), 502, origin);
  }
}
