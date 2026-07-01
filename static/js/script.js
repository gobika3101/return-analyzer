// ── PARTICLES ─────────────────────────────────────────────────────
(function () {
  const containers = document.querySelectorAll('.particles');
  containers.forEach(c => {
    for (let i = 0; i < 40; i++) {
      const p = document.createElement('div');
      p.className = 'particle';
      p.style.cssText = `left:${Math.random()*100}%;animation-duration:${9+Math.random()*14}s;animation-delay:${-Math.random()*22}s;width:${1+Math.random()*1.5}px;height:${1+Math.random()*1.5}px;`;
      c.appendChild(p);
    }
  });
})();

// ── ANIMATE BARS ──────────────────────────────────────────────────
function animateBars() {
  setTimeout(() => {
    document.querySelectorAll('.issue-bar-fill').forEach(b => {
      b.style.width = b.dataset.w + '%';
    });
  }, 400);
}

// ── UPLOAD PAGE LOGIC ─────────────────────────────────────────────
const loadMsgs = [
  'Fetching product image...',
  'Running AI analysis...',
  'Detecting product category...',
  'Analyzing return patterns...',
  'Generating insights...',
  'Almost ready...'
];
let msgIdx = 0, msgTimer;

function cycleMsgs() {
  const el = document.getElementById('loadTxt');
  if (el) { el.textContent = loadMsgs[msgIdx % loadMsgs.length]; msgIdx++; }
  msgTimer = setTimeout(cycleMsgs, 2200);
}

function previewImage() {
  const url = (document.getElementById('urlInput') || {}).value || '';
  const wrap = document.getElementById('imgPreview');
  const ph   = document.getElementById('imgPH');
  if (!wrap) return;
  if (url.match(/\.(jpg|jpeg|png|webp|gif)/i) || url.includes('media-amazon') || url.includes('cdn') || url.includes('images')) {
    wrap.innerHTML = `<img src="${url}" onerror="this.parentElement.innerHTML='<div class=img-placeholder>🖼️</div>'" style="width:100%;height:100%;object-fit:contain">`;
  }
  // Platform badge
  const badge = document.getElementById('platBadge');
  if (badge) {
    const u = url.toLowerCase();
    if (u.includes('amazon')) {
      badge.style.cssText = 'display:flex;background:rgba(255,153,0,.1);border-color:rgba(255,153,0,.3);color:#ffa500';
      badge.innerHTML = '🛒 Amazon image detected';
    } else if (u.includes('flipkart')) {
      badge.style.cssText = 'display:flex;background:rgba(40,116,240,.1);border-color:rgba(40,116,240,.3);color:#4a90e2';
      badge.innerHTML = '🛍️ Flipkart image detected';
    } else if (u.includes('instagram') || u.includes('cdninstagram')) {
      badge.style.cssText = 'display:flex;background:rgba(225,48,108,.1);border-color:rgba(225,48,108,.3);color:#e1306c';
      badge.innerHTML = '📸 Instagram image detected';
    } else if (url.length > 10) {
      badge.style.cssText = 'display:flex;background:rgba(0,200,255,.1);border-color:rgba(0,200,255,.3);color:#00c8ff';
      badge.innerHTML = '🌐 Public image detected';
    } else {
      badge.style.display = 'none';
    }
  }
}

async function startAnalysis() {
  const urlEl  = document.getElementById('urlInput');
  const btnEl  = document.getElementById('analyzeBtn');
  const ldBar  = document.getElementById('loadBar');
  const errEl  = document.getElementById('errBox');
  const lFill  = document.getElementById('loadFill');
  if (!urlEl) return;
  const url = urlEl.value.trim();
  if (!url) { showErr('Please paste an image URL first.'); return; }

  btnEl.disabled = true; btnEl.textContent = 'Analyzing...';
  ldBar.style.display = 'block'; errEl.style.display = 'none';
  lFill.style.animation = 'none'; lFill.offsetHeight; lFill.style.animation = '';
  msgIdx = 0; cycleMsgs();

  try {
    const res  = await fetch('/api/process', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url })
    });
    const data = await res.json();
    if (data.error) { showErr(data.error); return; }
    window.location.href = '/analysis';
  } catch (e) {
    showErr('Connection error. Please try again.');
  } finally {
    clearTimeout(msgTimer);
    btnEl.disabled = false; btnEl.innerHTML = '🚀 &nbsp;START AI ANALYSIS';
    ldBar.style.display = 'none';
  }
}

function showErr(msg) {
  const e = document.getElementById('errBox');
  if (e) { e.textContent = msg; e.style.display = 'block'; }
}

// ── AGENT CHAT ────────────────────────────────────────────────────
function sendQuick(q) {
  const inp = document.getElementById('chatInput');
  if (inp) { inp.value = q; sendChat(); }
}

async function sendChat() {
  const inp = document.getElementById('chatInput');
  const box = document.getElementById('chatMsgs');
  if (!inp || !box) return;
  const q = inp.value.trim();
  if (!q) return;
  addMsg(q, 'user'); inp.value = '';
  addMsg('Thinking...', 'bot typing');
  try {
    const res  = await fetch('/api/agent', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: q })
    });
    const data = await res.json();
    removeTyping(); addMsg(data.answer || 'Sorry, try again.', 'bot');
  } catch {
    removeTyping(); addMsg('Connection error. Please try again.', 'bot');
  }
}

function addMsg(text, cls) {
  const box = document.getElementById('chatMsgs');
  if (!box) return;
  const d = document.createElement('div');
  d.className = 'msg ' + cls; d.innerHTML = text;
  box.appendChild(d); box.scrollTop = box.scrollHeight;
}

function removeTyping() {
  const t = document.querySelector('.msg.typing');
  if (t) t.remove();
}

// ── KEY BINDINGS ──────────────────────────────────────────────────
document.addEventListener('keydown', e => {
  if (e.key === 'Enter') {
    if (document.getElementById('urlInput'))  startAnalysis();
    if (document.getElementById('chatInput')) sendChat();
  }
});