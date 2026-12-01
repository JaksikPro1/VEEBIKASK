/* Veebikask – jagatud skript */
(function () {
  'use strict';

  var vaikneRezhiim = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- 1. taustavärv muutub kerides ---------- */
  var sektsioonid = document.querySelectorAll('[data-toon]');
  if (sektsioonid.length && 'IntersectionObserver' in window) {
    var vaatleja = new IntersectionObserver(function (kirjed) {
      kirjed.forEach(function (k) {
        if (k.isIntersecting) {
          document.body.style.setProperty('--taust', k.target.dataset.toon);
        }
      });
    }, { rootMargin: '-45% 0px -45% 0px', threshold: 0 });
    sektsioonid.forEach(function (s) { vaatleja.observe(s); });
  }

  /* ---------- 2. puuduvad pildid -> kohatäide ---------- */
  document.querySelectorAll('img[data-puudu]').forEach(function (img) {
    img.addEventListener('error', function () {
      var asendus = document.createElement('div');
      asendus.className = 'puudu';
      asendus.innerHTML = 'PILT PUUDU<br>' + img.dataset.puudu +
        '<br><br>Tee lehest terve lehe ekraanipilt,<br>salvesta WebP-na ja pane see siia.';
      img.replaceWith(asendus);
    });
    if (img.complete && img.naturalWidth === 0) {
      img.dispatchEvent(new Event('error'));
    }
  });

  /* ---------- 3. portfoolio: pidev aeglane kerimine ---------- */
  document.querySelectorAll('.vaade.kasi').forEach(function (vp) {
    var raam = vp.closest('.raam');
    var riba = raam ? raam.querySelector('.riba span') : null;
    var raf = null, peatatud = 0, tagasi = false;
    var KIIRUS = 0.75;          // px kaadri kohta; hero on tunduvalt kiirem

    function joonista() {
      if (!riba) return;
      var max = vp.scrollHeight - vp.clientHeight;
      riba.style.width = (max > 0 ? (vp.scrollTop / max) * 100 : 0) + '%';
    }

    function samm() {
      var max = vp.scrollHeight - vp.clientHeight;
      if (!tagasi && Date.now() > peatatud && max > 0) {
        if (vp.scrollTop < max - 1) {
          vp.scrollTop += KIIRUS;
        } else {
          // põhja jõudnud: hetk pausi, siis sujuvalt algusesse
          tagasi = true;
          setTimeout(function () {
            vp.scrollTo({ top: 0, behavior: vaikneRezhiim ? 'auto' : 'smooth' });
            setTimeout(function () { tagasi = false; }, 900);
          }, 1400);
        }
      }
      raf = requestAnimationFrame(samm);
    }

    function kaivita() { if (!raf && !vaikneRezhiim) raf = requestAnimationFrame(samm); }
    function seiska() { if (raf) { cancelAnimationFrame(raf); raf = null; } }

    // kerib ainult siis, kui raam on ekraanil - ei raiska akut
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (kirjed) {
        kirjed.forEach(function (k) { k.isIntersecting ? kaivita() : seiska(); });
      }, { threshold: 0.15 }).observe(vp);
    } else {
      kaivita();
    }

    // kasutaja keerab ise -> automaatika ootab, vihje kaob
    function kasutajaKeris() {
      peatatud = Date.now() + 4000;
      if (raam) raam.classList.add('keritud');
    }
    vp.addEventListener('scroll', joonista);
    vp.addEventListener('wheel', kasutajaKeris, { passive: true });
    vp.addEventListener('touchstart', kasutajaKeris, { passive: true });
    vp.addEventListener('mouseenter', function () { peatatud = Date.now() + 1200; });

    joonista();
  });

  /* ---------- 4. aastaarv jaluses ---------- */
  var aasta = document.getElementById('aasta');
  if (aasta) aasta.textContent = new Date().getFullYear();

  /* ---------- 5. vorm ---------- */
  var vorm = document.getElementById('paringuvorm');
  if (!vorm) return;

  // millal vorm ekraanile ilmus - robot täidab sekunditega
  var avatud = Date.now();

  var vanaKast = document.getElementById('vanaleht');
  var vanaVali = document.getElementById('vana');

  vorm.querySelectorAll('input[name="tuup"]').forEach(function (r) {
    r.addEventListener('change', function () {
      var uuendus = r.value.indexOf('uuendus') !== -1 && r.checked;
      vanaKast.classList.toggle('peidus', !uuendus);
      if (vanaVali) vanaVali.required = uuendus;
    });
  });

  /* ---------- sooduskood ---------- */
  var KOODID = { 'JOULUD2026': 100 };   // kood -> soodustus eurodes
  var koodVali = document.getElementById('sooduskood');
  var koodNupp = document.getElementById('kood-nupp');
  var koodTeade = document.getElementById('kood-teade');
  var popup = document.getElementById('kood-popup');
  var paketiVali = document.getElementById('pakett');
  var aktiivneKood = '';
  var paketiTekstid = [];
  if (paketiVali) {
    for (var i = 0; i < paketiVali.options.length; i++) paketiTekstid.push(paketiVali.options[i].text);
  }

  function normKood(v) { return String(v || '').trim().toUpperCase().replace(/\s+/g, ''); }

  function uuendaPaketid(soodus) {
    if (!paketiVali) return;
    for (var i = 0; i < paketiVali.options.length; i++) {
      var o = paketiVali.options[i];
      o.text = paketiTekstid[i];
      if (!soodus) continue;
      o.text = o.text.replace(/alates (\d+) €/, function (_, h) {
        return 'alates ' + (Number(h) - soodus) + ' € (koodiga, enne ' + h + ' €)';
      });
    }
  }

  function avaPopup() {
    if (!popup) return;
    popup.classList.remove('peidus');
    document.body.style.overflow = 'hidden';
    var ok = document.getElementById('kood-ok');
    if (ok) ok.focus();
  }
  function suljePopup() {
    if (!popup || popup.classList.contains('peidus')) return;
    popup.classList.add('peidus');
    document.body.style.overflow = '';
    if (koodVali) koodVali.focus();
  }

  function kontrolliKoodi(naitaViga) {
    var k = normKood(koodVali.value);
    if (!k) {
      aktiivneKood = '';
      koodTeade.textContent = '';
      koodTeade.className = 'kood-teade';
      uuendaPaketid(0);
      return;
    }
    if (KOODID[k]) {
      if (aktiivneKood === k) return;
      aktiivneKood = k;
      koodVali.value = k;
      koodTeade.textContent = '✓ Kood ' + k + ' kehtib: −' + KOODID[k] + ' € mõlemalt paketilt.';
      koodTeade.className = 'kood-teade ok';
      uuendaPaketid(KOODID[k]);
      avaPopup();
    } else {
      aktiivneKood = '';
      uuendaPaketid(0);
      koodTeade.textContent = naitaViga ? 'Sellist sooduskoodi ei ole. Kontrolli, kas kirjutasid õigesti.' : '';
      koodTeade.className = 'kood-teade' + (naitaViga ? ' viga' : '');
    }
  }

  if (koodVali && koodNupp && koodTeade) {
    koodNupp.addEventListener('click', function () { kontrolliKoodi(true); });
    koodVali.addEventListener('input', function () { kontrolliKoodi(false); });
    koodVali.addEventListener('blur', function () { if (normKood(koodVali.value)) kontrolliKoodi(true); });
    koodVali.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); kontrolliKoodi(true); }
    });
  }
  if (popup) {
    document.getElementById('kood-ok').addEventListener('click', suljePopup);
    document.getElementById('kood-sulge').addEventListener('click', suljePopup);
    popup.addEventListener('click', function (e) { if (e.target === popup) suljePopup(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') suljePopup(); });
  }

  var teade = document.getElementById('teade');
  var nupp = document.getElementById('saada');

  function naita(tekst, ok) {
    teade.textContent = tekst;
    teade.className = 'teade ' + (ok ? 'ok' : 'viga');
  }

  vorm.addEventListener('submit', function (e) {
    e.preventDefault();

    if (!vorm.checkValidity()) {
      naita('Palun täida tärniga tähistatud väljad.', false);
      vorm.reportValidity();
      return;
    }

    var fd = new FormData(vorm);
    var andmed = {
      nimi: fd.get('nimi'),
      firma: fd.get('firma'),
      epost: fd.get('epost'),
      telefon: fd.get('telefon'),
      tuup: fd.get('tuup'),
      vana: fd.get('vana'),
      pakett: fd.get('pakett'),
      sooduskood: aktiivneKood ? aktiivneKood + ' (−' + KOODID[aktiivneKood] + ' €)'
        : (normKood(fd.get('sooduskood')) ? normKood(fd.get('sooduskood')) + ' (ei kehti)' : ''),
      lisad: fd.getAll('lisad'),
      sonum: fd.get('sonum'),
      veebisait: fd.get('veebisait'),  // meepott robotitele
      taitmisaeg: Math.round((Date.now() - avatud) / 1000)
    };

    nupp.disabled = true;
    nupp.textContent = 'Saadan…';

    fetch('/api/kontakt', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(andmed)
    })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (v) {
        if (!v.ok) throw new Error(v.j && v.j.viga ? v.j.viga : 'Saatmine ebaõnnestus');
        naita('Päring läks teele. Suunan sind edasi...', true);
        vorm.reset();
        vanaKast.classList.add('peidus');
        if (koodVali) kontrolliKoodi(false);
        setTimeout(function () { window.location.href = '/aitah'; }, 700);
      })
      .catch(function (err) {
        naita('Midagi läks viltu: ' + err.message +
          '. Helista +372 5693 8020 või kirjuta veebikask@gmail.com.', false);
      })
      .finally(function () {
        nupp.disabled = false;
        nupp.textContent = 'Saada päring';
      });
  });

  /* ---------- küpsiste nõusolek (Google Ads) ---------- */
  (function () {
    var vali = null;
    try { vali = localStorage.getItem('vk-kupsised'); } catch (e) {}
    if (vali === 'jah' || vali === 'ei') return;

    var riba = document.createElement('div');
    riba.className = 'kupsised';
    riba.setAttribute('role', 'region');
    riba.setAttribute('aria-label', 'Küpsiste nõusolek');
    riba.innerHTML =
      '<p>Kasutan Google Adsi küpsiseid, et näha, kas reklaam toob päringuid. ' +
      '<a href="/privaatsus">Loe lähemalt</a></p>' +
      '<div class="kupsised-nupud">' +
      '<button type="button" class="nupp teine" data-vastus="ei">Keeldu</button>' +
      '<button type="button" class="nupp" data-vastus="jah">Nõustun</button>' +
      '</div>';
    document.body.appendChild(riba);

    riba.addEventListener('click', function (e) {
      var nupp = e.target.closest('[data-vastus]');
      if (!nupp) return;
      var jah = nupp.dataset.vastus === 'jah';
      try { localStorage.setItem('vk-kupsised', jah ? 'jah' : 'ei'); } catch (err) {}
      if (jah && typeof window.gtag === 'function') {
        window.gtag('consent', 'update', {
          ad_storage: 'granted', ad_user_data: 'granted',
          ad_personalization: 'granted', analytics_storage: 'granted'
        });
      }
      riba.remove();
    });
  })();
})();
