/* LodgeOSINT research pages: reveal, mobile menu, research-request form.
   Privacy: form contents are sent only to api.lodgeosint.com, never to analytics
   or into a URL. Only the service id is read from / written to the query string. */
(function () {
  'use strict';
  var API_META = document.querySelector('meta[name="lodge-api"]');
  var API = (API_META ? API_META.content.replace(/\/$/, '') : 'https://api.lodgeosint.com') + '/api/inquiry';
  var CONTACT = 'hello@lodgeosint.com';

  /* reveal on scroll (content is visible without JS; see .js .reveal in lodge.css) */
  var els = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -8% 0px' });
    els.forEach(function (el) { io.observe(el); });
  } else { els.forEach(function (el) { el.classList.add('in'); }); }

  /* close the mobile menu after choosing a link or pressing Escape */
  document.querySelectorAll('details.menu').forEach(function (d) {
    d.addEventListener('click', function (e) { if (e.target.closest('a')) d.removeAttribute('open'); });
    d.addEventListener('keydown', function (e) { if (e.key === 'Escape') { d.removeAttribute('open'); d.querySelector('summary').focus(); } });
  });
  document.addEventListener('click', function (e) {
    document.querySelectorAll('details.menu[open]').forEach(function (d) { if (!d.contains(e.target)) d.removeAttribute('open'); });
  });

  /* ---------------- research request form ---------------- */
  var params = new URLSearchParams(location.search);
  var wanted = (params.get('service') || '').replace(/[^a-z-]/g, '');
  var source = params.get('from') === 'osintcompass' ? 'osintcompass' : 'lodgeosint';
  var EMAIL_RE = /^[^@\s<>"]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,24}$/;

  function store(k, v) { try { if (v === null) sessionStorage.removeItem(k); else sessionStorage.setItem(k, v); } catch (e) {} }
  function load(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }
  function newRef() {
    if (window.crypto && crypto.getRandomValues) {
      var a = new Uint8Array(16); crypto.getRandomValues(a);
      return Array.prototype.map.call(a, function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
    }
    return 'r' + Date.now().toString(36) + Math.random().toString(36).slice(2, 12);
  }

  document.querySelectorAll('form[data-inquiry]').forEach(function (form) {
    var id = form.id;
    var status = form.querySelector('.form-status');
    var btn = form.querySelector('button[type=submit]');
    var sel = form.elements.service;
    var refKey = 'lo-inq-ref-' + id;
    var draftKey = 'lo-inq-draft-' + id;
    var fields = ['email', 'question', 'service', 'links', 'deadline'];

    /* preselect the service from ?service= (OSINTCompass and the services page link here) and
       pre-fill its example question, which the visitor edits. Only the service id is in the URL. */
    var ex = {};
    try { ex = JSON.parse((document.getElementById('svc-examples') || {}).textContent || '{}'); } catch (e) {}
    if (wanted && ex._legacy && ex._legacy[wanted]) wanted = ex._legacy[wanted];
    var prefill = '';
    if (wanted && sel.querySelector('option[value="' + wanted + '"]')) {
      sel.value = wanted;
      if (ex[wanted] && ex[wanted].ask) prefill = ex[wanted].ask;
      var note = document.querySelector('[data-svc-note]');
      if (note) { note.textContent = 'Service selected: ' + sel.options[sel.selectedIndex].text + '. The question below is an example; edit it to fit.'; note.hidden = false; }
    }

    /* keep a draft for this tab so a reload or failed send never loses the text */
    try {
      var d = JSON.parse(load(draftKey) || 'null');
      if (d) fields.forEach(function (f) { if (d[f] && !form.elements[f].value && !(f === 'service' && wanted)) form.elements[f].value = d[f]; });
    } catch (e) {}
    /* A domain report's "Ask William to review" link: ?service=domain-review&report=LD-...&finding=F3.
       The report key stays in this browser (localStorage) and is sent so the server can verify the link. */
    var repRef = (params.get('report') || '').toUpperCase();
    var repKey = null, repFinding = (params.get('finding') || '').replace(/[^F0-9]/g, '').slice(0, 4);
    if (/^LD-\d{8}-[A-Z0-9]{5}$/.test(repRef)) {
      try { repKey = localStorage.getItem('lo-dr-key-' + repRef); } catch (e) {}
      var rn = document.querySelector('[data-svc-note]');
      if (rn) {
        rn.textContent = repKey ? 'Linked to your domain report ' + repRef + (repFinding ? ', finding ' + repFinding : '') + '. William will see the report; you don’t need to re-enter the domain.'
          : 'Report ' + repRef + ' was opened on another device, so it can’t be linked automatically. Mention the reference below and William will match it.';
        rn.hidden = false;
      }
      if (!prefill) prefill = 'Please review my domain report ' + repRef + (repFinding ? ', especially finding ' + repFinding : '') + '. What I want to know: ';
    } else { repRef = ''; }
    var consentBox = form.querySelector('[data-consent]');
    function syncConsent() { if (consentBox) consentBox.hidden = sel.value !== 'personal-footprint'; }
    sel.addEventListener('change', syncConsent); syncConsent();
    if (prefill && !form.elements.question.value) form.elements.question.value = prefill;
    form.addEventListener('input', function () {
      var o = {}; fields.forEach(function (f) { o[f] = form.elements[f].value; });
      store(draftKey, JSON.stringify(o));
    });

    function setErr(name, msg) {
      var el = document.getElementById(id + '-' + name + '-err');
      var input = form.elements[name];
      if (el) el.textContent = msg || '';
      if (input && input.setAttribute) { if (msg) input.setAttribute('aria-invalid', 'true'); else input.removeAttribute('aria-invalid'); }
    }
    function clearErrs() { fields.concat(['form', 'consent']).forEach(function (f) { setErr(f, ''); }); }
    function show(kind, html) {
      status.className = 'form-status show ' + kind;
      status.innerHTML = html;
      status.focus();
    }
    function fail(msg) {
      show('bad', '<strong>Your request has not been sent.</strong> ' + msg +
        ' Your text is still in the form. You can press Send again, or email <a href="mailto:' + CONTACT + '">' + CONTACT + '</a>.');
    }

    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      clearErrs();
      status.className = 'form-status';
      var email = form.elements.email.value.trim();
      var q = form.elements.question.value.trim();
      var first = null;
      if (!EMAIL_RE.test(email)) { setErr('email', 'Enter an email address William can reply to, like name@example.com.'); first = first || form.elements.email; }
      if (q.length < 15) { setErr('question', 'Describe your question in at least a sentence.'); first = first || form.elements.question; }
      var links = form.elements.links.value.trim();
      if (links && links.split(/[\s,]+/).some(function (l) { return l && !/^https?:\/\/\S{3,}$/i.test(l); })) {
        setErr('links', 'Use full web addresses that start with https://, one per line.'); first = first || form.elements.links;
      }
      var consent = '';
      if (consentBox && !consentBox.hidden) {
        var ck = form.querySelector('input[name=consent]:checked'); consent = ck ? ck.value : '';
        if (!consent) { setErr('consent', 'Choose whose information this is about.'); first = first || form.querySelector('input[name=consent]'); }
      }
      if (first) { first.focus(); return; }

      var ref = load(refKey); if (!ref) { ref = newRef(); store(refKey, ref); }
      var payload = {
        email: email, question: q, service: sel.value, links: links,
        deadline: form.elements.deadline.value.trim(), client_ref: ref, source: source,
        website: form.elements.website.value
      };
      if (consent) payload.consent = consent;
      if (repRef) { payload.order_ref = repRef; payload.order_key = repKey || ''; payload.finding = repFinding; }
      btn.disabled = true; btn.textContent = 'Sending…';
      var ctl = window.AbortController ? new AbortController() : null;
      var timer = setTimeout(function () { if (ctl) ctl.abort(); }, 20000);
      fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), signal: ctl ? ctl.signal : undefined })
        .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, code: r.status, j: j }; }); })
        .then(function (res) {
          if (res.ok && res.j && res.j.ok) {
            store(refKey, null); store(draftKey, null);
            form.querySelectorAll('.field, .submit-row').forEach(function (n) { n.hidden = true; });
            show('good', '<h2>Request received.</h2><p>Your reference is <strong class="mono">' + String(res.j.ref).replace(/[^A-Z0-9-]/g, '') +
              '</strong>. William will reply to <strong>' + email.replace(/[<>&"]/g, '') + '</strong> with a scope and price. ' +
              'If nothing arrives, check your spam folder or write to <a href="mailto:' + CONTACT + '">' + CONTACT + '</a> and quote the reference.</p>' +
              '<p style="margin-top:12px"><a href="/samples/two-websites.html">Read a sample report</a> · <a href="/services.html">Browse services</a></p>');
            if (window.umami && umami.track) { try { umami.track('research_request_sent', { service: sel.value, source: source }); } catch (e) {} }
            return;
          }
          var d = res.j && res.j.detail;
          if (res.code === 422 && d && d.field && d.field !== 'form') { setErr(d.field, d.message); var el = form.elements[d.field]; if (el) el.focus(); return; }
          if (res.code === 422 && Array.isArray(d)) { fail('One of the fields was too long or not in the expected format.'); return; }
          fail(d && d.message ? d.message : 'The server could not accept it right now (error ' + res.code + ').');
        })
        .catch(function () { fail('The connection failed or timed out before the server confirmed it.'); })
        .then(function () { clearTimeout(timer); btn.disabled = false; btn.textContent = 'Get a private quote'; });
    });
  });
})();
