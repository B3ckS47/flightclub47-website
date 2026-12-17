/* DC Flight Club 47 – kleine Helfer: Menü, Countdown, Einflug-Effekte, Adresse kopieren */
(function () {
  'use strict';

  // Menü am Handy
  var head = document.getElementById('kopf');
  var btn = head && head.querySelector('.menu-btn');
  if (btn) {
    btn.addEventListener('click', function () {
      var open = head.classList.toggle('open');
      btn.setAttribute('aria-expanded', open);
      btn.setAttribute('aria-label', open ? 'Menü schließen' : 'Menü öffnen');
    });
    head.querySelectorAll('.nav a').forEach(function (a) {
      a.addEventListener('click', function () { head.classList.remove('open'); btn.setAttribute('aria-expanded', 'false'); });
    });
  }

  // Countdown bis zum nächsten Anwurf
  var cd = document.querySelector('.countdown');
  if (cd) {
    var target = new Date(cd.getAttribute('data-target')).getTime();
    var cells = {};
    cd.querySelectorAll('[data-cd]').forEach(function (el) { cells[el.getAttribute('data-cd')] = el; });
    var set = function (el, v) {
      if (el.textContent === v) return;
      el.textContent = v;
      el.classList.remove('tick'); void el.offsetWidth; el.classList.add('tick');
    };
    var tick = function () {
      var left = Math.max(0, target - Date.now());
      if (left === 0) { cd.classList.add('live'); }
      var s = Math.floor(left / 1000);
      set(cells.d, String(Math.floor(s / 86400)).padStart(2, '0'));
      set(cells.h, String(Math.floor(s / 3600) % 24).padStart(2, '0'));
      set(cells.m, String(Math.floor(s / 60) % 60).padStart(2, '0'));
      set(cells.s, String(s % 60).padStart(2, '0'));
    };
    tick();
    setInterval(tick, 1000);
  }

  // Abschnitte fliegen beim Scrollen ein (wie Folien einer Präsentation)
  var items = document.querySelectorAll('[data-anim]');
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce || !('IntersectionObserver' in window)) {
    items.forEach(function (el) { el.classList.add('in'); });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
    items.forEach(function (el) { io.observe(el); });
  }

  // Adresse kopieren
  document.querySelectorAll('.copy-addr').forEach(function (b) {
    b.addEventListener('click', function () {
      var txt = b.getAttribute('data-addr');
      var done = function () { var old = b.textContent; b.textContent = 'Adresse kopiert'; setTimeout(function () { b.textContent = old; }, 2000); };
      if (navigator.clipboard) { navigator.clipboard.writeText(txt).then(done, done); } else { done(); }
    });
  });
})();
