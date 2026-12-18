/* Struttura Mobili — interações. Funciona sem GSAP/Lenis (CDN opcional). */
(function () {
  var root = document.documentElement;
  root.classList.add('js');
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* Preloader */
  var pre = document.querySelector('.preloader');
  function loaded() { root.classList.add('is-loaded'); heroIn(); }
  if (pre && !reduce) {
    var count = pre.querySelector('.preloader__count'), n = 0;
    var t = setInterval(function () {
      n = Math.min(100, n + Math.ceil(Math.random() * 9));
      if (count) count.textContent = n + '%';
      if (n >= 100) { clearInterval(t); setTimeout(loaded, 250); }
    }, 45);
  } else { loaded(); }

  /* Entrada do hero (GSAP se disponível) */
  var heroDone = false;
  function heroIn() {
    if (heroDone) return; heroDone = true;
    if (reduce || !window.gsap) return;
    gsap.from('.hero__content > *', { y: 30, opacity: 0, duration: 1, stagger: .09, ease: 'power3.out' });
    gsap.from('.hero__media img', { scale: 1.08, opacity: 0, duration: 1.6, ease: 'power2.out' });
    gsap.from('.hero__badges li', { x: 30, opacity: 0, duration: .9, stagger: .12, delay: .4, ease: 'power3.out' });
  }

  /* Scroll suave */
  var lenis = null;
  window.addEventListener('load', function () {
    if (!reduce && window.Lenis) {
      lenis = new Lenis({ duration: 1.1, smoothWheel: true });
      (function raf(time) { lenis.raf(time); requestAnimationFrame(raf); })(performance.now());
    }
  });
  document.addEventListener('click', function (e) {
    var a = e.target.closest('a[href^="#"]');
    if (!a) return;
    var id = a.getAttribute('href');
    var el = id.length > 1 && document.querySelector(id);
    closeMenu();
    if (el && lenis) { e.preventDefault(); lenis.scrollTo(el, { offset: -90 }); }
  });

  /* Header */
  var header = document.querySelector('.header');
  function onScroll() { header.classList.toggle('is-scrolled', window.scrollY > 40 || header.classList.contains('menu-open')); }
  window.addEventListener('scroll', onScroll, { passive: true }); onScroll();
  var toggle = document.querySelector('.menu-toggle');
  function closeMenu() { header.classList.remove('menu-open'); toggle && toggle.setAttribute('aria-expanded', 'false'); onScroll(); }
  toggle && toggle.addEventListener('click', function () {
    var open = header.classList.toggle('menu-open');
    toggle.setAttribute('aria-expanded', String(open)); onScroll();
  });

  /* Reveal ao rolar */
  var els = document.querySelectorAll('[data-reveal]');
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -10% 0px' });
    els.forEach(function (el) { io.observe(el); });
  } else { els.forEach(function (el) { el.classList.add('is-in'); }); }

  /* Carrossel de tratamentos */
  var car = document.querySelector('.carousel');
  if (car) {
    var cards = car.querySelectorAll('.tcard'), num = document.querySelector('.carousel__count b');
    function step() { return cards[0] ? cards[0].getBoundingClientRect().width + 19 : 300; }
    document.querySelectorAll('.carousel__ctrl .round').forEach(function (b) {
      b.addEventListener('click', function () { car.scrollBy({ left: step() * +b.dataset.dir, behavior: 'smooth' }); });
    });
    car.addEventListener('scroll', function () {
      var i = Math.round(car.scrollLeft / step());
      if (car.scrollLeft + car.clientWidth >= car.scrollWidth - 4) i = cards.length - 1;
      if (num) num.textContent = String(Math.min(i + 1, cards.length)).padStart(2, '0');
    }, { passive: true });
  }

  /* Formulário → WhatsApp */
  var form = document.querySelector('.form[data-wa]');
  form && form.addEventListener('submit', function (e) {
    e.preventDefault();
    var f = new FormData(form);
    var msg = (form.dataset.intro || ('Olá, ' + form.dataset.prof + '! Vim pelo site e gostaria de um orçamento.')) +
      '\n\n*Nome:* ' + (f.get('nome') || '') +
      '\n*WhatsApp:* ' + (f.get('tel') || '') +
      '\n*Ambiente:* ' + (f.get('interesse') || '') +
      '\n*Etapa:* ' + (f.get('periodo') || '');
    window.open('https://wa.me/' + form.dataset.wa + '?text=' + encodeURIComponent(msg), '_blank', 'noopener');
  });

  /* Máscara simples de telefone */
  var tel = document.querySelector('input[name="tel"]');
  tel && tel.addEventListener('input', function () {
    var d = tel.value.replace(/\D/g, '').slice(0, 11);
    tel.value = d.length > 6 ? '(' + d.slice(0, 2) + ') ' + d.slice(2, d.length - 4) + '-' + d.slice(-4)
      : d.length > 2 ? '(' + d.slice(0, 2) + ') ' + d.slice(2) : d;
  });

  /* Balão do WhatsApp */
  var bubble = document.querySelector('.wa-float__bubble');
  var dismissed = false;
  try { dismissed = sessionStorage.getItem('wa-bubble') === '0'; } catch (e) {}
  if (bubble && !dismissed) setTimeout(function () { bubble.hidden = false; }, 4500);
  var close = document.querySelector('.wa-float__close');
  close && close.addEventListener('click', function () {
    bubble.hidden = true;
    try { sessionStorage.setItem('wa-bubble', '0'); } catch (e) {}
  });

  /* Ano no rodapé */
  document.querySelectorAll('[data-year]').forEach(function (el) { el.textContent = new Date().getFullYear(); });
})();
