/* Lodge OSINT domain record report: order form and report page (staging release 2026-12-15).
   The access key for a report lives only in this browser (localStorage) and in the emailed link's
   #fragment, which browsers never send to servers. API calls send it as a Bearer token. */
(function () {
  'use strict';
  var meta = document.querySelector('meta[name="lodge-api"]');
  var API = (meta ? meta.content.replace(/\/$/, '') : 'https://api.lodgeosint.com') + '/api/domain';
  var EMAIL_RE = /^[^@\s<>"]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,24}$/;
  var REF_RE = /^LD-\d{8}-[A-Z0-9]{5}$/;

  function ls(k, v) {
    try { if (v === undefined) return localStorage.getItem(k); if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { return null; }
  }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  function money(c) { return '$' + (c / 100).toFixed(c % 100 ? 2 : 0); }
  function newRef() {
    var a = new Uint8Array(12); (window.crypto || {}).getRandomValues ? crypto.getRandomValues(a) : a.forEach(function (_, i) { a[i] = Math.random() * 256; });
    return 'd' + Array.prototype.map.call(a, function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
  }
  function call(method, path, key, body) {
    var h = { 'Accept': 'application/json' };
    if (key) h.Authorization = 'Bearer ' + key;
    if (body) h['Content-Type'] = 'application/json';
    var ctl = window.AbortController ? new AbortController() : null;
    var t = setTimeout(function () { if (ctl) ctl.abort(); }, 25000);
    return fetch(API + path, { method: method, headers: h, body: body ? JSON.stringify(body) : undefined, signal: ctl ? ctl.signal : undefined })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, code: r.status, j: j }; }); })
      .then(function (x) { clearTimeout(t); return x; }, function (e) { clearTimeout(t); throw e; });
  }

  /* -------- price (all pages that show it) -------- */
  var priceEls = document.querySelectorAll('[data-dr-price]');
  var cfg = null;
  if (priceEls.length || document.querySelector('[data-dr-order]')) {
    call('GET', '/config').then(function (r) {
      if (!r.ok) return;
      cfg = r.j;
      priceEls.forEach(function (el) { el.textContent = money(cfg.price_cents); });
      document.querySelectorAll('[data-dr-flag]').forEach(function (el) { el.hidden = !!cfg.price_approved; });
      var note = document.querySelector('[data-dr-paynote]');
      if (note && cfg.mode === 'test') note.textContent = 'Card payment through Stripe Checkout, in Stripe test mode: use a Stripe test card, no money moves.';
      if (note && cfg.mode === 'live') note.textContent = 'Card payment through Stripe Checkout. Card details go to Stripe, not this site.';
      if (!cfg.open) {
        var f = document.querySelector('[data-dr-order]');
        if (f) { f.querySelector('button[type=submit]').disabled = true; showStatus(f, 'bad', cfg.paused
          ? 'New orders are paused for a short while. Nothing was charged. Please try again later, or use <button type="button" class="linkish" data-help-open="presale">Chat &amp; help</button>.'
          : 'Orders are closed right now. You can still <a href="/request.html?service=domain-review">ask William for a private quote</a>.'); }
      }
    }).catch(function () {});
  }

  function showStatus(form, kind, html) {
    var s = form.querySelector('.form-status');
    s.className = 'form-status show ' + kind; s.innerHTML = html; s.focus();
  }

  /* -------- order form -------- */
  var form = document.querySelector('[data-dr-order]');
  if (form) {
    var btn = form.querySelector('button[type=submit]');
    try { var d = JSON.parse(ls('lo-dr-draft') || 'null'); if (d) { form.elements.domain.value = d.domain || ''; form.elements.email.value = d.email || ''; } } catch (e) {}
    form.addEventListener('input', function () { ls('lo-dr-draft', JSON.stringify({ domain: form.elements.domain.value, email: form.elements.email.value })); });
    function err(name, msg) {
      var el = document.getElementById('dr-' + name + '-err'); if (el) el.textContent = msg || '';
      var inp = form.elements[name]; if (inp && inp.setAttribute) { if (msg) inp.setAttribute('aria-invalid', 'true'); else inp.removeAttribute('aria-invalid'); }
    }
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      ['domain', 'email', 'tos'].forEach(function (n) { err(n, ''); });
      form.querySelector('.form-status').className = 'form-status';
      var dom = form.elements.domain.value.trim(), em = form.elements.email.value.trim(), first = null;
      if (!/[a-z0-9-]\.[a-z]{2,}/i.test(dom)) { err('domain', 'Enter a domain like example.com.'); first = form.elements.domain; }
      if (!EMAIL_RE.test(em)) { err('email', 'Enter the email address the report link should go to.'); first = first || form.elements.email; }
      if (!form.elements.tos.checked) { err('tos', 'Please confirm how you’ll use the report.'); first = first || form.elements.tos; }
      if (first) { first.focus(); return; }
      var cref = ls('lo-dr-cref'); if (!cref) { cref = newRef(); ls('lo-dr-cref', cref); }
      btn.disabled = true; btn.textContent = 'Starting payment…';
      call('POST', '/orders', null, { domain: dom, email: em, tos_accepted: true, client_ref: cref, website: form.elements.website.value })
        .then(function (r) {
          if (r.ok && r.j.ref) {
            if (r.j.key) { ls('lo-dr-key-' + r.j.ref, r.j.key); }
            ls('lo-dr-last', r.j.ref); ls('lo-dr-cref', null); ls('lo-dr-draft', null);
            if (r.j.checkout_url) { location.href = r.j.checkout_url; return; }
            location.href = '/domain-report/view.html?r=' + encodeURIComponent(r.j.ref) + '&resume=1';
            return;
          }
          var dt = r.j && r.j.detail;
          if (r.code === 422 && dt && dt.field && dt.field !== 'form') { err(dt.field, dt.message); if (form.elements[dt.field]) form.elements[dt.field].focus(); }
          else showStatus(form, 'bad', '<strong>Payment was not started.</strong> ' + esc(dt && dt.message ? dt.message : 'The server could not take the order (error ' + r.code + ').') + ' Nothing was charged. You can try again.');
        })
        .catch(function () { showStatus(form, 'bad', '<strong>Payment was not started.</strong> The connection failed before the server answered. Nothing was charged; your entries are kept. Press the button to try again.'); })
        .then(function () { btn.disabled = false; btn.textContent = 'Continue to payment'; });
    });
  }

  /* -------- report page -------- */
  var view = document.querySelector('[data-dr-view]');
  if (!view) return;
  var qs = new URLSearchParams(location.search);
  var ref = (qs.get('r') || '').toUpperCase();
  var hashKey = (location.hash.match(/[#&]k=([A-Za-z0-9_-]{20,})/) || [])[1];
  var stateEl = view.querySelector('[data-dv-state]'), reportEl = view.querySelector('[data-dv-report]');
  var actions = view.querySelector('[data-dv-actions]'), titleEl = view.querySelector('[data-dv-title]');
  var wantHelp = qs.get('help') === '1';
  if (!REF_RE.test(ref)) { ref = ls('lo-dr-last') || ''; }
  if (hashKey && REF_RE.test(ref)) { ls('lo-dr-key-' + ref, hashKey); history.replaceState(null, '', location.pathname + location.search); }
  var key = REF_RE.test(ref) ? ls('lo-dr-key-' + ref) : null;

  function state(html) { stateEl.innerHTML = html; }
  if (!REF_RE.test(ref) || !key) {
    state('<div class="callout"><h3>Open your report link</h3><p>This report can only be opened with its private link. Use the link in the email we sent, on this device. ' +
      'If you can’t find it, choose <strong>Chat &amp; help</strong> below and William will resend it.</p></div>');
    return;
  }
  titleEl.textContent = 'Report ' + ref;
  var timer = null, polls = 0, lastStatus = '';

  function retryButton(label) {
    return '<button class="btn btn-solid" type="button" data-dv-retry>' + label + '</button>';
  }
  function bindRetry() {
    var b = stateEl.querySelector('[data-dv-retry]'); if (!b) return;
    b.addEventListener('click', function () {
      b.disabled = true; b.textContent = 'Starting…';
      call('POST', '/orders/' + ref + '/retry', key).then(function () { polls = 0; load(); }, function () { b.disabled = false; b.textContent = 'Try again'; });
    });
  }
  function bindRepay() {
    var b = stateEl.querySelector('[data-dv-repay]'); if (!b) return;
    b.addEventListener('click', function () {
      b.disabled = true; b.textContent = 'Starting payment…';
      call('POST', '/orders/' + ref + '/checkout', key).then(function (r) {
        if (r.ok && r.j.checkout_url) location.href = r.j.checkout_url;
        else if (r.ok && r.j.paid) load();
        else { b.disabled = false; b.textContent = 'Try payment again'; state(stateEl.innerHTML + '<p class="err">' + esc((r.j.detail && r.j.detail.message) || 'Payment could not be started.') + '</p>'); }
      }, function () { b.disabled = false; b.textContent = 'Try payment again'; });
    });
  }

  function render(v) {
    lastStatus = v.status;
    titleEl.textContent = 'Report for ' + v.domain;
    window.LodgeHelpContext = {
      kind: 'domain_report', order_ref: v.ref, order_key: key, label: 'domain report ' + v.ref,
      findings: v.result ? v.result.findings.map(function (f) { return { id: f.id, topic: f.topic }; }) : []
    };
    var paidJustNow = qs.get('paid') === '1';
    if (v.payment_status === 'unpaid') {
      if (paidJustNow && polls < 20) { state('<p><span class="spin" aria-hidden="true"></span> Confirming your payment with Stripe…</p>'); schedule(3000); return; }
      var canceled = qs.get('canceled') === '1' || /canceled/.test(v.message || '');
      state('<div class="callout"><h3>' + (canceled ? 'Payment canceled' : 'Waiting for payment') + '</h3><p>' +
        (canceled ? 'Nothing was charged. ' : '') + 'Your order for <strong>' + esc(v.domain) + '</strong> is saved. The report is built only after payment.</p>' +
        '<p style="margin-top:12px" data-help-avoid><button class="btn btn-solid" type="button" data-dv-repay>' + (canceled ? 'Try payment again' : 'Continue to payment') +
        '</button></p></div>');
      bindRepay();
      return;
    }
    actions.hidden = !v.result;
    if (v.status === 'queued' || v.status === 'running') {
      state('<p><span class="spin" aria-hidden="true"></span> ' + esc(v.message) + '</p>' + (paidJustNow ? '<p class="dv-note">Payment received for ' + esc(v.domain) + '. Thank you.</p>' : ''));
      schedule(polls < 20 ? 3000 : 10000);
    } else if (v.status === 'retry' || v.status === 'needs_attention') {
      state('<div class="callout"><h3>' + (v.status === 'retry' ? 'Some sources didn’t answer' : 'This report needs a hand') + '</h3><p>' + esc(v.message) + '</p>' +
        '<p style="margin-top:12px" data-help-avoid>' + retryButton('Try again now') + '</p></div>');
      bindRetry();
      if (v.status === 'retry') schedule(30000);
    } else if (v.status === 'done') {
      state(v.partial ? '<p class="dv-note">Some sources could not be checked. They are listed under Coverage gaps in the report.</p>' : '');
    }
    if (v.report_html && reportEl.getAttribute('data-sha') !== v.result_sha256) {
      reportEl.innerHTML = v.report_html;   /* server-rendered from the saved result; every value is escaped there */
      reportEl.setAttribute('data-sha', v.result_sha256);
      reportEl.querySelectorAll('.dr-finding').forEach(function (li) {
        var b = document.createElement('button');
        b.type = 'button'; b.className = 'dr-ask'; b.textContent = 'Ask about ' + li.id;
        b.setAttribute('data-help-open', 'finding'); b.setAttribute('data-help-finding', li.id);
        li.appendChild(b);
      });
      var rv = view.querySelector('[data-dv-review]');
      rv.href = '/request.html?service=domain-review&report=' + encodeURIComponent(v.ref);
      view.querySelector('[data-dv-review-note]').hidden = false;
      document.dispatchEvent(new CustomEvent('lodge-help-bind'));
    }
    if (wantHelp && window.LodgeHelp) { wantHelp = false; window.LodgeHelp.open('order'); }
  }
  function schedule(ms) { clearTimeout(timer); timer = setTimeout(load, ms); }
  function load() {
    polls++;
    call('GET', '/orders/' + ref, key).then(function (r) {
      if (r.code === 404) { state('<div class="callout"><h3>Report not found</h3><p>The link may be incomplete. Open it again from your email, or choose <strong>Chat &amp; help</strong>.</p></div>'); return; }
      if (!r.ok) { state('<p>Couldn’t load the report (error ' + r.code + '). Retrying…</p>'); schedule(8000); return; }
      render(r.j);
    }, function () { state('<p>Connection problem. Retrying…</p>'); schedule(8000); });
  }
  view.querySelector('[data-dv-pdf]').addEventListener('click', function () {
    var b = this; b.disabled = true; b.textContent = 'Preparing PDF…';
    fetch(API + '/orders/' + ref + '/report.pdf', { headers: { Authorization: 'Bearer ' + key } })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.blob(); })
      .then(function (blob) {
        var u = URL.createObjectURL(blob), a = document.createElement('a');
        a.href = u; a.download = 'LodgeOSINT-domain-report-' + ref + '.pdf'; document.body.appendChild(a); a.click();
        setTimeout(function () { URL.revokeObjectURL(u); a.remove(); }, 4000);
      })
      .catch(function () { alert('The PDF could not be downloaded. Please try again.'); })
      .then(function () { b.disabled = false; b.textContent = 'Download PDF'; });
  });
  load();
})();
