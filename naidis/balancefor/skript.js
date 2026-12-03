// Veebikask näidise mall. Päis, mobiilimenüü ja sisu ilmumine kerimisel.
(function () {
  var juur = document.documentElement;
  juur.classList.add('js');

  // Päis muutub kerimisel tahkeks
  var pais = document.getElementById('pais');
  function kontrolliPaist() {
    if (!pais) return;
    pais.classList.toggle('pais--tahke', window.scrollY > 40);
  }
  kontrolliPaist();
  window.addEventListener('scroll', kontrolliPaist, { passive: true });

  // Mobiilimenüü
  var nupp = document.querySelector('.menuu-nupp');
  var menuu = document.getElementById('menuu');
  function seaMenuu(lahti) {
    if (!nupp || !menuu) return;
    nupp.setAttribute('aria-expanded', String(lahti));
    menuu.classList.toggle('menuu--lahti', lahti);
    pais.classList.toggle('pais--menuu', lahti);
  }
  if (nupp && menuu) {
    nupp.addEventListener('click', function () {
      seaMenuu(nupp.getAttribute('aria-expanded') !== 'true');
    });
    menuu.addEventListener('click', function (e) {
      if (e.target.closest('a')) seaMenuu(false);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') seaMenuu(false);
    });
  }

  // Hinnapäringu vorm: avab e-posti rakenduse valmis kirjaga (serverit pole)
  var vorm = document.getElementById('paringuvorm');
  if (vorm) {
    vorm.addEventListener('submit', function (e) {
      e.preventDefault();
      function vaartus(n) { return vorm.elements[n].value.trim(); }
      function silt(n) { return vorm.elements[n].parentNode.querySelector('span').textContent; }
      var read = ['teenus', 'nimi', 'firma', 'telefon'].filter(vaartus).map(function (n) {
        return silt(n) + ': ' + vaartus(n);
      });
      if (vaartus('sonum')) read.push('', silt('sonum') + ':', vaartus('sonum'));
      var teema = vorm.dataset.teema + ': ' + vaartus('teenus') + ' – ' + (vaartus('firma') || vaartus('nimi'));
      var sisu = [vorm.dataset.algus, ''].concat(read).join('\n').replace(/\r?\n/g, '\r\n');
      var url = 'mailto:' + vorm.dataset.epost + '?subject=' + encodeURIComponent(teema) + '&body=' + encodeURIComponent(sisu);
      var varu = vorm.querySelector('.vorm__varu');
      varu.querySelector('a').href = url;
      varu.hidden = false;
      window.location.href = url;
    });
  }

  // Sisu ilmub kerimisel
  var osad = document.querySelectorAll('.ilmu');
  var vahendatud = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!('IntersectionObserver' in window) || vahendatud) {
    osad.forEach(function (el) { el.classList.add('nahtav'); });
    return;
  }
  var vaatleja = new IntersectionObserver(function (kirjed) {
    kirjed.forEach(function (k) {
      if (k.isIntersecting) {
        k.target.classList.add('nahtav');
        vaatleja.unobserve(k.target);
      }
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  osad.forEach(function (el) { vaatleja.observe(el); });
})();
