// Mobiilimenüü avamine ja sulgemine
(function () {
  var nupp = document.querySelector('.menuu-nupp');
  var menuu = document.getElementById('menuu');
  if (!nupp || !menuu) return;
  function sulge() {
    nupp.setAttribute('aria-expanded', 'false');
    menuu.classList.remove('menuu--lahti');
  }
  nupp.addEventListener('click', function () {
    var lahti = nupp.getAttribute('aria-expanded') === 'true';
    nupp.setAttribute('aria-expanded', String(!lahti));
    menuu.classList.toggle('menuu--lahti', !lahti);
  });
  menuu.addEventListener('click', function (e) {
    if (e.target.closest('a')) sulge();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') sulge();
  });
})();
