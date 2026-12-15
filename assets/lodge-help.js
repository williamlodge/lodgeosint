/* Lodge OSINT "Chat & help" panel (staging release 2026-12-15). Self-contained: brings its own styles so
   it also works on the hand-built $5 pages. Messages go to William by email; he replies by email.
   "Chat live" appears only when /api/help/config says a staffed live channel is on.
   A message is reported as sent only after the server confirms it saved it; otherwise the draft
   stays in this browser and a Retry button is offered. */
(function () {
  'use strict';
  if (window.LodgeHelp) return;
  var meta = document.querySelector('meta[name="lodge-api"]');
  var BASE = (meta ? meta.content : (window.LODL_API || 'https://api.lodgeosint.com')).replace(/\/$/, '');
  var EMAIL_RE = /^[^@\s<>"]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,24}$/;
  var DRAFT = 'lo-help-draft';
  var path = location.pathname;

  var CSS = [
    '.lh-launch{position:fixed;right:max(16px,env(safe-area-inset-right));bottom:calc(16px + env(safe-area-inset-bottom));z-index:900;display:inline-flex;align-items:center;gap:10px;min-height:48px;padding:12px 18px;border:1px solid #231f20;border-radius:999px;background:#231f20;color:#f2f5f0;font:600 13px/1 "IBM Plex Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;cursor:pointer;box-shadow:4px 4px 0 #d4ff00;transition:bottom .2s,top .2s,opacity .2s}',
    '.lh-launch:hover{background:#d4ff00;color:#231f20}',
    '.lh-launch .lh-dot{width:9px;height:9px;border-radius:50%;background:#d4ff00;box-shadow:0 0 0 3px rgba(212,255,0,.25)}',
    '.lh-launch:hover .lh-dot{background:#231f20}',
    '.lh-launch.lh-hide,.lh-launch.lh-away{opacity:0;visibility:hidden;pointer-events:none}',
    '.lh-launch:focus-visible,.lh-panel :focus-visible{outline:3px solid #231f20;outline-offset:3px;box-shadow:0 0 0 6px #d4ff00}',
    '.lh-backdrop{position:fixed;inset:0;background:rgba(5,5,5,.45);z-index:950}',
    '.lh-panel{position:fixed;z-index:960;right:max(16px,env(safe-area-inset-right));bottom:calc(16px + env(safe-area-inset-bottom));width:min(420px,calc(100vw - 32px));max-height:min(680px,calc(100vh - 32px));overflow:auto;background:#fdfdf9;color:#231f20;border:1px solid #231f20;box-shadow:8px 8px 0 #d4ff00;font:16px/1.5 "Instrument Sans",-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}',
    '@media (max-width:640px){.lh-panel{left:0;right:0;bottom:0;width:100%;max-height:88vh;border-left:0;border-right:0;box-shadow:0 -6px 0 #d4ff00;padding-bottom:env(safe-area-inset-bottom)}.lh-launch{padding:12px 16px}}',
    '.lh-head{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:16px 18px;border-bottom:1px solid rgba(35,31,32,.16);position:sticky;top:0;background:#fdfdf9}',
    '.lh-head h2{font:600 19px/1.2 "Instrument Sans",sans-serif;margin:0}',
    '.lh-x{min-width:44px;min-height:44px;border:1px solid #231f20;background:transparent;font-size:22px;line-height:1;cursor:pointer}',
    '.lh-body{padding:16px 18px 20px}',
    '.lh-body p{margin:0 0 12px}',
    '.lh-small{font-size:14px;color:rgba(35,31,32,.74)}',
    '.lh-opts{list-style:none;margin:0 0 14px;padding:0;display:grid;gap:8px}',
    '.lh-opt{width:100%;text-align:left;min-height:48px;padding:12px 14px;border:1px solid #231f20;background:#fff;font:inherit;cursor:pointer;display:flex;justify-content:space-between;gap:10px;align-items:center}',
    '.lh-opt:hover{background:#d4ff00}',
    '.lh-opt span{font-size:13px;color:rgba(35,31,32,.7)}',
    '.lh-live{border-style:dashed}',
    '.lh-f{margin:0 0 14px;display:flex;flex-direction:column;gap:6px}',
    '.lh-f label,.lh-f legend{font-weight:600;font-size:15px}',
    '.lh-f input,.lh-f textarea,.lh-f select{font:inherit;font-size:16px;padding:12px;border:1px solid #231f20;background:#fff;color:#231f20;border-radius:0;width:100%}',
    '.lh-f textarea{min-height:130px;resize:vertical}',
    '.lh-err{color:#9b1c1c;font-size:14px;min-height:0}',
    '.lh-ctx{border-left:3px solid #a8cc00;background:#f2f5f0;padding:10px 12px;font-size:14.5px;margin:0 0 14px}',
    '.lh-ctx label{display:flex;gap:8px;align-items:flex-start;margin-top:6px}',
    '.lh-reply{background:#f2f5f0;border:1px solid rgba(35,31,32,.16);padding:10px 12px;font-size:14.5px;margin:0 0 14px}',
    '.lh-send{width:100%;min-height:52px;border:1px solid #231f20;background:#231f20;color:#f2f5f0;font:600 13px "IBM Plex Mono",monospace;letter-spacing:.12em;text-transform:uppercase;cursor:pointer}',
    '.lh-send:hover{background:#d4ff00;color:#231f20}',
    '.lh-send[disabled]{opacity:.55;cursor:progress}',
    '.lh-back{border:0;background:none;font:inherit;text-decoration:underline;cursor:pointer;padding:8px 0;margin:0 0 8px;min-height:44px}',
    '.lh-status{margin:0 0 14px}',
    '.lh-status.bad{border:1px solid #9b1c1c;background:#fff4f4;padding:12px;color:#5c1010}',
    '.lh-status.good{border:1px solid #231f20;background:#f4fbd5;padding:14px}',
    '.lh-status .lh-retry{margin-top:10px;min-height:44px;padding:10px 16px;border:1px solid #9b1c1c;background:#fff;font:600 13px "IBM Plex Mono",monospace;cursor:pointer}',
    '.lh-hp{position:absolute;left:-9999px}',
    '.lh-mono{font-family:"IBM Plex Mono",monospace}',
    '.lh-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}',
    '@media (prefers-reduced-motion:reduce){.lh-launch{transition:none}}'
  ].join('\n');

  /* options shown first, by page; "Something else" is always last */
  var T = {
    presale: ['Question before buying', 'No account or order needed'],
    which: ['Which service fits my question', 'Tell William what you need to know'],
    price: ['Pricing or payment', ''],
    order: ['Get help with this order', 'Linked to your order'],
    report: ['Question about my report', ''],
    finding: ['Question about a finding', 'Pick the finding'],
    article: ['Question about this article', ''],
    privacy: ['Privacy or my data', ''],
    else: ['Something else', 'Write your own message']
  };
  function optionsFor() {
    if (/^\/domain-report\/view/.test(path)) return ['order', 'finding', 'report'];
    if (/^\/domain-report/.test(path)) return ['presale', 'price', 'which'];
    if (/^\/samples\/domain-report/.test(path)) return ['presale', 'which'];
    if (/^\/status/.test(path)) return ['order', 'presale'];
    if (/^\/(order|username-report|sample|methodology)/.test(path)) return ['presale', 'price', 'order'];
    if (/^\/blog\/./.test(path)) return ['article', 'which'];
    if (/^\/request/.test(path)) return ['which', 'price', 'privacy'];
    if (/^\/privacy/.test(path)) return ['privacy', 'which'];
    return ['which', 'presale', 'price'];
  }

  function el(tag, attrs, html) {
    var e = document.createElement(tag);
    for (var k in attrs || {}) { if (k === 'text') e.textContent = attrs[k]; else e.setAttribute(k, attrs[k]); }
    if (html) e.innerHTML = html;
    return e;
  }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { return null; } }
  function newRef() { var a = new Uint8Array(12); if (window.crypto && crypto.getRandomValues) crypto.getRandomValues(a); else for (var i = 0; i < 12; i++) a[i] = Math.random() * 256; return 'h' + Array.prototype.map.call(a, function (b) { return ('0' + b.toString(16)).slice(-2); }).join(''); }

  var style = el('style'); style.textContent = CSS; document.head.appendChild(style);

  var launch = el('button', { type: 'button', 'class': 'lh-launch', 'aria-haspopup': 'dialog', 'aria-controls': 'lh-panel', 'aria-expanded': 'false' },
    '<span class="lh-dot" aria-hidden="true"></span>Chat &amp; help');
  var backdrop = el('div', { 'class': 'lh-backdrop', hidden: '' });
  var panel = el('div', { id: 'lh-panel', 'class': 'lh-panel', role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'lh-title', hidden: '' });
  panel.innerHTML = '<div class="lh-head"><h2 id="lh-title" tabindex="-1">Chat &amp; help</h2><button type="button" class="lh-x" aria-label="Close help">×</button></div><div class="lh-body" id="lh-body"></div>';
  document.body.appendChild(launch); document.body.appendChild(backdrop); document.body.appendChild(panel);
  var body = panel.querySelector('#lh-body'), title = panel.querySelector('#lh-title');
  var cfg = { live_chat: false };
  fetch(BASE + '/api/help/config', { headers: { Accept: 'application/json' } }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { if (j) cfg = j; }).catch(function () {});

  var lastFocus = null, current = null;

  function context() {
    if (window.LodgeHelpContext && window.LodgeHelpContext.order_ref) return window.LodgeHelpContext;
    var u = document.getElementById('uuid'), e = document.getElementById('email');   /* $5 status page */
    if (/^\/status/.test(path) && u && e && /^[0-9a-f-]{36}$/.test(u.value.trim()) && EMAIL_RE.test(e.value.trim()))
      return { kind: 'username_report', order_ref: u.value.trim(), order_key: e.value.trim(), label: '$5 username report ' + u.value.trim().slice(0, 8) + '…', email: e.value.trim(), findings: [] };
    return null;
  }

  function showOptions() {
    current = null;
    title.textContent = 'Chat & help';
    var opts = optionsFor().filter(function (t) { return t !== 'order' || context() || /^\/status/.test(path); });
    var html = '<p>What can we help with? Questions before you buy are welcome; you don’t need an account or an order number.</p><ul class="lh-opts">';
    opts.concat(['else']).forEach(function (t) {
      html += '<li><button type="button" class="lh-opt" data-topic="' + t + '">' + esc(T[t][0]) + (T[t][1] ? '<span>' + esc(T[t][1]) + '</span>' : '') + '</button></li>';
    });
    html += '</ul>';
    if (cfg.live_chat && cfg.live_chat_url) html += '<p><a class="lh-opt lh-live" href="' + esc(cfg.live_chat_url) + '">Chat live<span>Someone is online now</span></a></p>';
    html += '<p class="lh-small"><strong>Message William.</strong> He reads every message himself and replies by email.</p>';
    body.innerHTML = html;
    body.querySelectorAll('.lh-opt[data-topic]').forEach(function (b) { b.addEventListener('click', function () { showForm(b.getAttribute('data-topic')); }); });
  }

  function draft() { try { return JSON.parse(ls(DRAFT) || 'null') || {}; } catch (e) { return {}; } }
  function saveDraft(f) {
    var d = draft();
    d.email = f.elements.email.value; d.message = f.elements.message.value; d.topic = current; d.page = path;
    if (f.elements.finding) d.finding = f.elements.finding.value;
    if (!d.client_ref) d.client_ref = newRef();
    ls(DRAFT, JSON.stringify(d));
    return d;
  }

  function showForm(topic, finding) {
    current = topic;
    var ctx = context(), d = draft();
    if (d.page && d.page !== path && !d.message) d = {};
    title.textContent = T[topic][0];
    var ctxHtml = '';
    if (ctx && (topic === 'order' || topic === 'finding' || topic === 'report' || topic === 'else')) {
      ctxHtml = '<div class="lh-ctx">This message will be linked to your <strong>' + esc(ctx.label) + '</strong> so William can see which order it is. Report contents are not copied into any email.' +
        '<label><input type="checkbox" name="link" checked> Link my order</label></div>';
    } else if (topic === 'order') {
      ctxHtml = '<div class="lh-ctx">Enter your order ID and delivery email above first, so the message can be linked to your order. Or just describe it below.</div>';
    }
    var fsel = '';
    if (ctx && ctx.findings && ctx.findings.length && (topic === 'finding' || topic === 'report' || topic === 'order')) {
      fsel = '<div class="lh-f"><label for="lh-finding">Finding <span class="lh-small">(optional)</span></label><select id="lh-finding" name="finding"><option value="">None selected</option>' +
        ctx.findings.map(function (f) { return '<option value="' + esc(f.id) + '">' + esc(f.id + ' · ' + f.topic) + '</option>'; }).join('') + '</select></div>';
    }
    body.innerHTML = '<button type="button" class="lh-back">← All help options</button>' +
      '<form class="lh-form" novalidate><div class="lh-status" role="alert" aria-live="assertive" tabindex="-1"></div>' + ctxHtml + fsel +
      '<div class="lh-f"><label for="lh-email">Your email</label><input id="lh-email" name="email" type="email" autocomplete="email" inputmode="email" required aria-describedby="lh-email-err"><span class="lh-err" id="lh-email-err"></span></div>' +
      '<div class="lh-f"><label for="lh-msg">Your message</label><textarea id="lh-msg" name="message" maxlength="4000" required aria-describedby="lh-msg-hint lh-msg-err"></textarea>' +
      '<span class="lh-small" id="lh-msg-hint">Please don’t include passwords or card numbers.</span><span class="lh-err" id="lh-msg-err"></span></div>' +
      '<div class="lh-hp" aria-hidden="true"><label>Leave empty <input name="website" tabindex="-1" autocomplete="off"></label></div>' +
      '<p class="lh-reply"><strong>How you’ll get a reply:</strong> William replies by email to the address above, from hello@lodgeosint.com. Nothing is posted publicly. You’ll get a reference number as soon as the message is saved.</p>' +
      '<button class="lh-send" type="submit">Send to William</button></form>';
    var f = body.querySelector('form');
    if (d.email) f.elements.email.value = d.email;
    else if (ctx && ctx.email) f.elements.email.value = ctx.email;
    if (d.message && (d.topic === topic || !d.topic)) f.elements.message.value = d.message;
    if (f.elements.finding) f.elements.finding.value = finding || d.finding || '';
    f.addEventListener('input', function () { saveDraft(f); });
    body.querySelector('.lh-back').addEventListener('click', showOptions);
    f.addEventListener('submit', function (ev) { ev.preventDefault(); send(f); });
    (f.elements.email.value ? f.elements.message : f.elements.email).focus();
  }

  function setErr(f, n, m) { var e = f.querySelector('#lh-' + n + '-err'); if (e) e.textContent = m || ''; var i = n === 'msg' ? f.elements.message : f.elements[n]; if (i) { if (m) i.setAttribute('aria-invalid', 'true'); else i.removeAttribute('aria-invalid'); } }

  function send(f) {
    var st = f.querySelector('.lh-status'), btn = f.querySelector('.lh-send');
    setErr(f, 'email', ''); setErr(f, 'msg', ''); st.className = 'lh-status'; st.innerHTML = '';
    var email = f.elements.email.value.trim(), msg = f.elements.message.value.trim(), bad = null;
    if (!EMAIL_RE.test(email)) { setErr(f, 'email', 'Enter an email address William can reply to.'); bad = f.elements.email; }
    if (msg.length < 4) { setErr(f, 'msg', 'Type your message.'); bad = bad || f.elements.message; }
    if (bad) { bad.focus(); return; }
    var d = saveDraft(f), ctx = context(), link = f.elements.link ? f.elements.link.checked : false;
    var payload = { kind: 'help', topic: current, page: path.slice(0, 190), email: email, question: msg, client_ref: d.client_ref,
                    service: 'other', source: 'help', website: f.elements.website.value };
    if (ctx && link) { payload.order_ref = ctx.order_ref; payload.order_key = ctx.order_key; payload.finding = f.elements.finding ? f.elements.finding.value : ''; }
    btn.disabled = true; btn.textContent = 'Sending…';
    var ctl = window.AbortController ? new AbortController() : null, t = setTimeout(function () { if (ctl) ctl.abort(); }, 20000);
    fetch(BASE + '/api/inquiry', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), signal: ctl ? ctl.signal : undefined })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, code: r.status, j: j }; }); })
      .then(function (res) {
        if (res.ok && res.j && res.j.ok && res.j.ref) {
          ls(DRAFT, null);
          var linked = res.j.order_linked ? ' It is linked to your ' + esc(ctx ? ctx.label : 'order') + '.' : '';
          body.innerHTML = '<div class="lh-status good" role="status" tabindex="-1"><p><strong>Message saved and sent to William.</strong></p>' +
            '<p>Your reference is <strong class="lh-mono">' + esc(String(res.j.ref).replace(/[^A-Z0-9-]/g, '')) + '</strong>.' + linked + '</p>' +
            '<p>William will reply by email to <strong>' + esc(email) + '</strong>. If you don’t see it, check spam, or write to hello@lodgeosint.com and quote the reference.</p></div>' +
            '<button type="button" class="lh-send" data-close>Close</button>';
          body.querySelector('.lh-status').focus();
          body.querySelector('[data-close]').addEventListener('click', close);
          return;
        }
        var dt = res.j && res.j.detail;
        if (res.code === 422 && dt && dt.field === 'email') { setErr(f, 'email', dt.message); f.elements.email.focus(); return; }
        if (res.code === 422 && dt && dt.field === 'question') { setErr(f, 'msg', dt.message); f.elements.message.focus(); return; }
        fail(st, dt && dt.message ? dt.message : 'The server could not save it right now (error ' + res.code + ').', f);
      })
      .catch(function () { fail(st, 'The connection failed before the server confirmed it was saved.', f); })
      .then(function () { clearTimeout(t); if (btn.isConnected) { btn.disabled = false; btn.textContent = 'Send to William'; } });
  }
  function fail(st, why, f) {
    st.className = 'lh-status bad';
    st.innerHTML = '<strong>Not sent.</strong> ' + esc(why) + ' Your message is kept on this device.<br><button type="button" class="lh-retry">Retry sending</button>';
    st.querySelector('.lh-retry').addEventListener('click', function () { send(f); });
    st.focus();
  }

  function open(topic, finding) {
    lastFocus = document.activeElement;
    backdrop.hidden = false; panel.hidden = false; launch.setAttribute('aria-expanded', 'true');
    document.documentElement.style.overflow = 'hidden';
    if (topic && T[topic]) showForm(topic, finding); else showOptions();
    if (!topic) title.focus();
  }
  function close() {
    backdrop.hidden = true; panel.hidden = true; launch.setAttribute('aria-expanded', 'false');
    document.documentElement.style.overflow = '';
    (lastFocus && lastFocus.focus ? lastFocus : launch).focus();
  }
  launch.addEventListener('click', function () { open(); });
  panel.querySelector('.lh-x').addEventListener('click', close);
  backdrop.addEventListener('click', close);
  panel.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { e.preventDefault(); close(); return; }
    if (e.key !== 'Tab') return;
    var f = Array.prototype.filter.call(panel.querySelectorAll('button,a[href],input:not([tabindex="-1"]),select,textarea,[tabindex="0"]'),
      function (n) { return !n.disabled && n.offsetParent !== null; });
    if (!f.length) return;
    if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
    else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
  });
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-help-open]');
    if (!b) return;
    e.preventDefault();
    open(b.getAttribute('data-help-open'), b.getAttribute('data-help-finding') || '');
  });

  /* keep the launcher clear of checkout buttons and other marked controls */
  var ticking = false;
  function place() {
    ticking = false;
    launch.classList.remove('lh-away');
    var lr = launch.getBoundingClientRect(), hit = false;
    document.querySelectorAll('[data-help-avoid], button[type=submit], .lh-avoid').forEach(function (n) {
      if (hit || n.offsetParent === null || panel.contains(n)) return;
      var r = n.getBoundingClientRect();
      if (r.bottom > lr.top - 8 && r.top < lr.bottom + 8 && r.right > lr.left - 8 && r.left < lr.right + 8) hit = true;
    });
    if (hit) launch.classList.add('lh-away');   /* pages with checkout controls also carry an inline Chat & help link */
  }
  function queue() { if (!ticking) { ticking = true; requestAnimationFrame(place); } }
  /* on a phone, step aside while someone is typing (the on-screen keyboard is up) */
  document.addEventListener('focusin', function (e) {
    var t = e.target;
    if (window.innerWidth <= 640 && t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) && !panel.contains(t)) launch.classList.add('lh-hide');
  });
  document.addEventListener('focusout', function () { setTimeout(function () {
    var a = document.activeElement;
    if (!a || !/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) launch.classList.remove('lh-hide');
  }, 50); });
  window.addEventListener('scroll', queue, { passive: true });
  window.addEventListener('resize', queue);
  document.addEventListener('lodge-help-bind', queue);
  if (window.MutationObserver) new MutationObserver(queue).observe(document.body, { childList: true, subtree: true });
  queue();

  window.LodgeHelp = { open: open, close: close };
  if (/[?&]help=1/.test(location.search) && !/^\/domain-report\/view/.test(path)) open();
})();
