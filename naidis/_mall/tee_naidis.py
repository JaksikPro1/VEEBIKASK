#!/usr/bin/env python3
"""Veebikask – näidislehe tegija.

Paneb ühelehelise näidise kokku andmefailist (JSON), nii et agent ei pea HTML-i
ega CSS-i ise kirjutama. Kujundus on _mall/ kaustas (sama mis V.O.Tamm v2).

Kasutus (repo juurest):
  python3 naidis/_mall/tee_naidis.py naidis/_mall/naide.json          # teeb naidis/<slug>/
  python3 naidis/_mall/tee_naidis.py andmed.json --uuenda              # kirjutab olemasoleva üle
  python3 naidis/_mall/tee_naidis.py andmed.json --kiri                # prindib Gmaili mustandi (JSON: subject, html, text)
  python3 naidis/_mall/tee_naidis.py --lisa-pilt FAIL VALDKOND ROLL "ALT" "AUTOR" "URL" [LITSENTS]
      # töötleb uue pangapildi ja lisab selle naidis/_pildipank/VALDKOND/ kausta
      # ROLL: hero | teenus | riba | kontakt

Andmefaili kuju: vaata naidis/_mall/naide.json.
Pildid viidatakse pildipanga kaudu: "raamatupidamine/teenus-palgad-kalkulaator.webp".
"""
import html, json, os, re, shutil, sys
from PIL import Image, ImageOps

JUUR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MALL = os.path.join(JUUR, 'naidis', '_mall')
PANK = os.path.join(JUUR, 'naidis', '_pildipank')
MAX_BAIT = 400 * 1024


def e(t):
    return html.escape(str(t), quote=True)


def viga(t):
    sys.exit('VIGA: ' + t)


# ---------- värvid ----------
def hex2rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb2hex(c):
    return '#%02x%02x%02x' % tuple(max(0, min(255, round(x))) for x in c)


def heledus(c):
    def f(v):
        v /= 255; return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def kontrast(a, b):
    la, lb = sorted([heledus(a), heledus(b)], reverse=True); return (la + 0.05) / (lb + 0.05)


def sega(c, teine, osa):
    return tuple(c[i] * (1 - osa) + teine[i] * osa for i in range(3))


def varvid(brand):
    c = hex2rgb(brand)
    while kontrast(c, (255, 255, 255)) < 4.6:  # valge tekst brändivärvil peab olema loetav
        c = sega(c, (0, 0, 0), 0.06)
    return rgb2hex(c), rgb2hex(sega(c, (0, 0, 0), 0.25)), rgb2hex(sega(c, (255, 255, 255), 0.55))


# ---------- pildid ----------
def tootle(src, siht, laius):
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert('RGB')
        w = min(laius, im.width)  # ei suurenda kunagi
        while True:
            h = round(im.height * w / im.width)
            v = im.resize((w, h), Image.LANCZOS) if w != im.width else im.copy()
            v.save(siht, 'WEBP', quality=78, method=6)  # metaandmeid ei salvestata
            if os.path.getsize(siht) <= MAX_BAIT or w < 600:
                return w, h
            w = int(w * 0.85)


def lisa_pilt(fail, valdkond, roll, alt, autor, url, litsents='Unsplash License'):
    if roll not in ('hero', 'teenus', 'riba', 'kontakt'):
        viga('roll peab olema hero, teenus, riba või kontakt')
    kaust = os.path.join(PANK, valdkond); os.makedirs(kaust, exist_ok=True)
    nimi = re.sub(r'[^a-z0-9-]+', '-', os.path.splitext(os.path.basename(fail))[0].lower()).strip('-')
    nimi = f'{roll}-{nimi}' if not nimi.startswith(roll) else nimi
    siht = os.path.join(kaust, nimi + '.webp')
    w, h = tootle(fail, siht, 2000 if roll == 'hero' else (1800 if roll == 'riba' else 1400))
    if roll in ('hero', 'riba'):
        tootle(fail, os.path.join(kaust, nimi + '-1000.webp'), 1000)
    jf = os.path.join(kaust, 'pildid.json')
    andmed = json.load(open(jf, encoding='utf-8')) if os.path.exists(jf) else []
    andmed = [a for a in andmed if a['fail'] != nimi + '.webp']
    andmed.append({'fail': nimi + '.webp', 'roll': roll, 'alt': alt, 'laius': w, 'korgus': h,
                   'autor': autor, 'allikas': url, 'litsents': litsents})
    json.dump(andmed, open(jf, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'Lisatud: {valdkond}/{nimi}.webp ({w}x{h}, {os.path.getsize(siht) // 1024} KB)')


def pangapilt(viide):
    valdkond, fail = viide.rsplit('/', 1)
    jf = os.path.join(PANK, valdkond, 'pildid.json')
    if not os.path.exists(jf):
        viga(f'pildipangas pole kausta {valdkond}')
    for a in json.load(open(jf, encoding='utf-8')):
        if a['fail'] == fail:
            return dict(a, kaust=os.path.join(PANK, valdkond))
    viga(f'pilti {viide} pole pildipangas (vaata {valdkond}/pildid.json)')


HINNAD_CSS = '''
.hinnad { padding-block: var(--vahe); background: var(--hall); }
.hinnad__ruudustik { display: grid; grid-template-columns: minmax(0,1fr) minmax(0,1.2fr); gap: 2.5rem clamp(2rem, 6vw, 6rem); align-items: start; }
.hinnad h2 { font-size: clamp(2.25rem, 4.6vw, 4rem); letter-spacing: -0.04em; margin-bottom: 1.5rem; }
.hinnad__tekst { color: var(--tekst-2); font-size: 1.125rem; max-width: 30rem; }
.hinnad__read { border-top: 1px solid var(--tekst); }
.hinnad__read li { display: flex; justify-content: space-between; align-items: baseline; gap: 1.5rem; padding: 1.25rem 0; border-bottom: 1px solid var(--joon); font-size: 1.125rem; }
.hinnad__read b { white-space: nowrap; color: var(--brand); }
.hinnad__markus { color: var(--tekst-2); margin: 1.25rem 0 2rem; }
@media (max-width: 860px) { .hinnad__ruudustik { grid-template-columns: 1fr; } }
@media (max-width: 480px) { .hinnad__read li { flex-direction: column; gap: .25rem; } }
'''


# ---------- HTML ----------
def tee(andmefail, uuenda=False):
    d = json.load(open(andmefail, encoding='utf-8'))
    for k in ('slug', 'nimi', 'logo_nimi', 'logo_ala', 'title', 'description', 'brand', 'telefon',
              'epost', 'registrikood', 'koht', 'hero', 'teenused', 'meist', 'koostoo', 'kontakt'):
        if k not in d:
            viga(f'andmefailist puudub "{k}"')
    slug = d['slug']
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', slug):
        viga('slug: ainult väiketähed, numbrid ja sidekriipsud')
    sihtkaust = os.path.join(JUUR, 'naidis', slug)
    if os.path.exists(sihtkaust) and not uuenda:
        viga(f'naidis/{slug} on juba olemas (kasuta teist slugi, nt {slug}-2, või --uuenda)')
    if os.path.exists(sihtkaust):
        shutil.rmtree(sihtkaust)
    os.makedirs(os.path.join(sihtkaust, 'pildid'))
    shutil.copytree(os.path.join(MALL, 'fondid'), os.path.join(sihtkaust, 'fondid'))
    shutil.copy(os.path.join(MALL, 'skript.js'), sihtkaust)

    brand, brand_tume, brand_hele = varvid(d['brand'])
    css = open(os.path.join(MALL, 'stiil.css'), encoding='utf-8').read()
    css = css.replace('{{slug}}', slug).replace('{{nimi}}', d['nimi']).replace('{{brand}}', brand) \
             .replace('{{brand_tume}}', brand_tume).replace('{{brand_hele}}', brand_hele)
    open(os.path.join(sihtkaust, 'stiil.css'), 'w', encoding='utf-8').write(css)
    taht = e(d['logo_nimi'].strip()[0].upper())
    open(os.path.join(sihtkaust, 'favicon.svg'), 'w').write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="{brand}"/>'
        f'<text x="16" y="22.5" font-family="Arial,Helvetica,sans-serif" font-size="18" font-weight="700" fill="#ffffff" text-anchor="middle">{taht}</text></svg>')

    P = f'/naidis/{slug}'
    allikad = []

    def pilt(viide, alt=None, suur=False):
        a = pangapilt(viide)
        shutil.copy(os.path.join(a['kaust'], a['fail']), os.path.join(sihtkaust, 'pildid', a['fail']))
        vaike = a['fail'].replace('.webp', '-1000.webp')
        on_vaike = suur and os.path.exists(os.path.join(a['kaust'], vaike))
        if on_vaike:
            shutil.copy(os.path.join(a['kaust'], vaike), os.path.join(sihtkaust, 'pildid', vaike))
        allikad.append((a['fail'], a['autor'], a['allikas'], a.get('litsents', '')))
        return {'src': f"{P}/pildid/{a['fail']}", 'vaike': f'{P}/pildid/{vaike}' if on_vaike else None,
                'w': a['laius'], 'h': a['korgus'], 'alt': alt or a['alt']}

    tel = d['telefon']; tel_href = 'tel:' + re.sub(r'[^\d+]', '', tel)
    epost = d['epost']
    h = d['hero']; hp = pilt(h['pilt'], h.get('alt'), True)
    t = d['teenused']; m = d['meist']; mp = pilt(m['pilt'], m.get('alt'), True)
    k = d['koostoo']; kt = d['kontakt']; kp = pilt(kt['pilt'], kt.get('alt'))
    if len(t['kaardid']) not in (2, 4):
        viga('teenuseid peab olema 2 või 4 (ruudustik on kahe kaupa)')
    if len(k['etapid']) != 3:
        viga('koostöö etappe peab olema 3')

    def srcset(p, laius):
        if p['vaike']:
            return f' srcset="{p["vaike"]} 1000w, {p["src"]} {p["w"]}w" sizes="100vw"'
        return ''

    hero_src = hp['vaike'] or hp['src']
    faktid = ''.join(f'\n        <li><span>{e(a)}</span>{e(b)}</li>' for a, b in h.get('faktid', []))
    kaardid = ''
    for kaart in t['kaardid']:
        kp_ = pilt(kaart['pilt'], kaart.get('alt'))
        kaardid += f'''
        <article class="teenus ilmu">
          <div class="pildiraam">
            <img src="{kp_['src']}" width="{kp_['w']}" height="{kp_['h']}" loading="lazy" decoding="async"
                 alt="{e(kp_['alt'])}">
          </div>
          <h3>{e(kaart['pealkiri'])}</h3>
          <p>{e(kaart['tekst'])}</p>
        </article>
'''
    etapid = ''.join(f'''
        <div class="etapp ilmu">
          <h3>{e(et['pealkiri'])}</h3>
          <p>{e(et['tekst'])}</p>
        </div>''' for et in k['etapid'])
    arv = (f'\n        <p class="koostoo__arv"><span class="koostoo__number">{e(k["arv"])}</span> {e(k["arv_tekst"])}</p>'
           if k.get('arv') else '')

    ld = {'@context': 'https://schema.org', '@type': d.get('schema_tyyp', 'LocalBusiness'), 'name': d['nimi'],
          'legalName': d['nimi'], 'identifier': d['registrikood'], 'telephone': tel, 'email': epost,
          'areaServed': {'@type': 'City', 'name': d.get('jalus_koht', d['koht'])},
          'image': f'https://www.veebikask.ee{hp["src"]}',
          'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': 'Teenused', 'itemListElement': [
              {'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': c['pealkiri']}} for c in t['kaardid']]}}
    if d.get('asutatud'):
        ld['foundingDate'] = d['asutatud']

    # hinnapäringu vorm (kõigil näidistel); d['paring'] = {valikud, pealkiri, tekst} on valikuline
    pq = d.get('paring', {})
    valikud = pq.get('valikud') or [c['pealkiri'] for c in t['kaardid']]
    if 'Muu' not in valikud:
        valikud = valikud + ['Muu']
    options = ''.join(f'\n          <option>{e(v)}</option>' for v in valikud)
    paring = f'''<section class="paring" id="paring" aria-labelledby="paring-pealkiri">
    <div class="konteiner paring__ruudustik">
      <div class="ilmu">
        <p class="silt">Hinnapakkumine</p>
        <h2 id="paring-pealkiri">{e(pq.get('pealkiri', 'Küsige hinnapakkumist'))}</h2>
        <p class="paring__tekst">{e(pq.get('tekst', 'Valige teenus, lisage oma andmed ja saatke päring e-kirjaga.'))}</p>
      </div>
      <form class="vorm ilmu" id="paringuvorm" action="mailto:{e(epost)}" method="post" enctype="text/plain"
            data-epost="{e(epost)}" data-teema="Hinnapäring" data-algus="Tere! Soovin hinnapakkumist.">
        <label class="vali vali--lai"><span>Teenus</span><select name="teenus">{options}
        </select></label>
        <label class="vali"><span>Nimi</span><input name="nimi" type="text" autocomplete="name" required></label>
        <label class="vali"><span>Firma nimi</span><input name="firma" type="text" autocomplete="organization"></label>
        <label class="vali vali--lai"><span>Telefon</span><input name="telefon" type="tel" autocomplete="tel" required></label>
        <label class="vali vali--lai"><span>Sõnum</span><textarea name="sonum" rows="4"></textarea></label>
        <div class="vali--lai">
          <button class="nupp nupp--brand vorm__nupp" type="submit">Saada päring</button>
          <p class="vorm__markus">Avaneb Teie e-posti rakendus, kus kiri on juba valmis. Saatke see sealt ära.</p>
          <p class="vorm__markus vorm__varu" hidden><a href="mailto:{e(epost)}">Kui kiri ei avanenud, vajutage siia</a></p>
        </div>
      </form>
    </div>
  </section>

  '''

    hk = d.get('hinnakiri')   # valikuline: {pealkiri, tekst, read: [[teenus, hind]], markus, nupp}
    hinnad = ''
    if hk:
        read = ''.join(f'\n          <li><span>{e(a)}</span><b>{e(b)}</b></li>' for a, b in hk['read'])
        hinnad = f'''<section class="hinnad" id="hinnad" aria-labelledby="hinnad-pealkiri">
    <div class="konteiner hinnad__ruudustik">
      <div class="ilmu">
        <p class="silt">Hinnakiri</p>
        <h2 id="hinnad-pealkiri">{e(hk['pealkiri'])}</h2>
        <p class="hinnad__tekst">{e(hk['tekst'])}</p>
      </div>
      <div class="ilmu">
        <ul class="hinnad__read">{read}
        </ul>
        <p class="hinnad__markus">{e(hk['markus'])}</p>
        <a class="nupp nupp--brand" href="#paring">{e(hk.get('nupp', 'Küsi hinnapakkumist'))}</a>
      </div>
    </div>
  </section>

  '''

    leht = f'''<!doctype html>
<html lang="et">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{e(d['title'])}</title>
<meta name="description" content="{e(d['description'])}">
<meta name="theme-color" content="#0f1513">
<link rel="icon" href="{P}/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{P}/fondid/intertight-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" as="image" href="{hero_src}"{f' imagesrcset="{hp["vaike"]} 1000w, {hp["src"]} {hp["w"]}w" imagesizes="100vw"' if hp['vaike'] else ''}>
<link rel="stylesheet" href="{P}/stiil.css">
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=2)}
</script>
</head>
<body>
<a class="vahele" href="#sisu">Liigu sisu juurde</a>

<header class="pais" id="pais">
  <div class="pais__sisu">
    <a class="logo" href="{P}" aria-label="{e(d['nimi'])}, avaleht">
      <span class="logo__nimi">{e(d['logo_nimi'])}</span>
      <span class="logo__ala">{e(d['logo_ala'])}</span>
    </a>
    <nav class="menuu" id="menuu" aria-label="Peamenüü">
      <a href="#teenused">Teenused</a>{chr(10) + '      <a href="#hinnad">Hinnad</a>' if hk else ''}
      <a href="#meist">Meist</a>
      <a href="#kontakt">Kontakt</a>
    </nav>
    <div class="pais__tegevus">
      <a class="pais__paring" href="#paring">Küsi hinnapakkumist</a>
      <a class="pais__telefon" href="{tel_href}"><span class="pais__telefon-silt">Helista</span> {e(tel)}</a>
      <button class="menuu-nupp" type="button" aria-expanded="false" aria-controls="menuu">
        <span class="menuu-nupp__jooned" aria-hidden="true"></span>
        <span class="peidetud">Menüü</span>
      </button>
    </div>
  </div>
</header>

<main id="sisu">

  <section class="hero" aria-labelledby="hero-pealkiri">
    <img class="hero__pilt"
         src="{hero_src}"{srcset(hp, 2000)} width="{hp['w']}" height="{hp['h']}" fetchpriority="high"
         alt="{e(hp['alt'])}">
    <div class="hero__sisu konteiner">
      <p class="silt silt--hele">{e(h['silt'])}</p>
      <h1 id="hero-pealkiri">{e(h['pealkiri'])}</h1>
      <p class="hero__tekst">{e(h['tekst'])}</p>
      <div class="nupud">
        <a class="nupp nupp--brand" href="#paring">Küsi hinnapakkumist</a>
        <a class="nupp nupp--kontuur" href="{tel_href}">Helista {e(tel)}</a>
      </div>{f"""
      <ul class="hero__faktid" aria-label="Lühidalt">{faktid}
      </ul>""" if faktid else ''}
    </div>
  </section>

  <section class="teenused" id="teenused" aria-labelledby="teenused-pealkiri">
    <div class="konteiner">
      <div class="pealkirjarida ilmu">
        <div>
          <p class="silt">Teenused</p>
          <h2 id="teenused-pealkiri">{e(t['pealkiri'])}</h2>
        </div>
        <p class="pealkirjarida__tekst">{e(t['tekst'])}</p>
      </div>

      <div class="teenused__ruudustik">{kaardid}      </div>
    </div>
  </section>

  {hinnad}<section class="meist" id="meist" aria-labelledby="meist-pealkiri">
   <div class="riba">
    <img class="riba__pilt"
         src="{mp['vaike'] or mp['src']}"{srcset(mp, 1800)} width="{mp['w']}" height="{mp['h']}" loading="lazy" decoding="async"
         alt="{e(mp['alt'])}">
    <div class="riba__sisu konteiner ilmu">
      <p class="silt silt--hele">Meist</p>
      <h2 id="meist-pealkiri">{e(m['pealkiri'])}</h2>
      <p>{e(m['tekst'])}</p>
    </div>
   </div>

   <div class="koostoo">
    <div class="konteiner koostoo__ruudustik">
      <div class="koostoo__vasak ilmu">
        <p class="silt silt--hele">Koostöö</p>
        <h2 id="koostoo-pealkiri">{e(k['pealkiri'])}</h2>{arv}
      </div>
      <div class="koostoo__parem">{etapid}
      </div>
    </div>
   </div>
  </section>

  {paring}<section class="kontakt" id="kontakt" aria-labelledby="kontakt-pealkiri">
    <div class="kontakt__ruudustik">
      <div class="kontakt__tekst konteiner-pool ilmu">
        <p class="silt silt--hele">Kontakt</p>
        <h2 id="kontakt-pealkiri">{e(kt['pealkiri'])}</h2>
        <a class="kontakt__telefon" href="{tel_href}">{e(tel)}</a>
        <a class="kontakt__epost" href="mailto:{e(epost)}">{e(epost)}</a>
        <p class="kontakt__koht">{e(d['koht'])}</p>
      </div>
      <div class="kontakt__pilt">
        <img src="{kp['src']}" width="{kp['w']}" height="{kp['h']}" loading="lazy" decoding="async"
             alt="{e(kp['alt'])}">
      </div>
    </div>
  </section>
</main>

<footer class="jalus">
  <div class="konteiner jalus__sisu">
    <p class="jalus__nimi">{e(d['nimi'])}</p>
    <ul class="jalus__info">
      <li>Äriregistri kood {e(d['registrikood'])}</li>
      <li><a href="{tel_href}">{e(tel)}</a></li>
      <li><a href="mailto:{e(epost)}">{e(epost)}</a></li>
      <li>{e(d.get('aadress') or d.get('jalus_koht', d['koht']))}</li>
    </ul>
  </div>
</footer>

<aside class="naidisriba" aria-label="Näidise info">
  <p>Tasuta näidis – valmistanud Veebikask OÜ · <a href="tel:+37256938020">+372 5693 8020</a> · <a href="https://www.veebikask.ee">veebikask.ee</a></p>
</aside>

<script src="{P}/skript.js" defer></script>
</body>
</html>
'''
    if d.get('teenused_nimi'):
        leht = leht.replace('>Teenused</a>', f">{e(d['teenused_nimi'])}</a>").replace('<p class="silt">Teenused</p>', f'<p class="silt">{e(d["teenused_nimi"])}</p>')
    if hk:
        open(os.path.join(sihtkaust, 'stiil.css'), 'a', encoding='utf-8').write(HINNAD_CSS)
    if d.get('mitmeleheline'):
        leht = mitmeleht(d, leht, sihtkaust, P, pilt)
    open(os.path.join(sihtkaust, 'index.html'), 'w', encoding='utf-8').write(leht)

    rida = ['# Piltide allikad', '', '| Fail | Autor | Allikas | Litsents |', '| --- | --- | --- | --- |']
    for f, a, u, l in dict.fromkeys(allikad):
        rida.append(f'| {f} | {a} | {u} | {l} |')
    open(os.path.join(sihtkaust, 'pildid', 'ALLIKAD.md'), 'w', encoding='utf-8').write('\n'.join(rida) + '\n')

    # ---------- kontroll ----------
    vead = []
    if len(re.findall(r'<h1[ >]', leht)) != 1: vead.append('h1 ei ole täpselt üks')
    if '—' in json.dumps(d, ensure_ascii=False): vead.append('tekstis on pikk mõttekriips (U+2014)')
    if re.search(r'\[[A-ZÕÄÖÜ ]{3,}\]|\{\{', leht): vead.append('lehele jäi kohatäide')
    for tekst in re.findall(r', (?:ja|ning|või|ega) ', json.dumps(d, ensure_ascii=False)):
        vead.append('koma rinnastava sidesõna ees: ' + tekst.strip()); break
    for src in set(re.findall(r'(?:src|href)="(/naidis/[^"]+)"', leht)):
        if not os.path.exists(os.path.join(JUUR, src.lstrip('/'))) and src != P:
            vead.append('puudub fail ' + src)
    for f in os.listdir(os.path.join(sihtkaust, 'pildid')):
        if f.endswith('.webp') and os.path.getsize(os.path.join(sihtkaust, 'pildid', f)) > MAX_BAIT:
            vead.append('pilt üle 400 KB: ' + f)
    print(f'Valmis: naidis/{slug}/  (brand {brand}, {len(allikad)} pilti)')
    print('Aadress: https://www.veebikask.ee/naidis/' + slug)
    if vead:
        print('KONTROLL – PARANDA:'); [print(' -', v) for v in vead]; sys.exit(2)
    print('Kontroll: kõik korras.')


# ---------- mitmeleheline (500 EUR pakett) ----------
def mitmeleht(d, leht, sihtkaust, P, pilt):
    """Jagab ühelehelise lehe neljaks: avaleht, teenused, meist, kontakt. Tagastab avalehe."""
    def koht(m):
        return leht.index(m)
    i_main, i_t, i_m, i_k, i_l = (koht('<main id="sisu">'), koht('<section class="teenused"'), koht('<section class="meist"'),
                                  koht('<section class="paring"'), koht('</main>'))  # vorm käib koos kontaktiga
    nimed = {'teenused': d.get('teenused_nimi', 'Teenused'), 'meist': 'Meist', 'kontakt': 'Kontakt'}
    pea, jalg = leht[:i_main] + '<main id="sisu">\n\n  ', leht[i_l:]
    for k in nimed:
        pea = pea.replace(f'href="#{k}"', f'href="{P}/{k}"'); jalg = jalg.replace(f'href="#{k}"', f'href="{P}/{k}"')
    hero, teen, meist, kont = leht[i_main + 16:i_t].strip() + '\n\n  ', leht[i_t:i_m], leht[i_m:i_k], leht[i_k:i_l]
    css = os.path.join(sihtkaust, 'stiil.css')
    open(css, 'a', encoding='utf-8').write('\n.hero--ala { min-height: 56vh; }\n.lisa { padding: clamp(3.5rem, 8vw, 6rem) 0; }\n.lisa__plokk { display: grid; grid-template-columns: minmax(0,1fr) minmax(0,1.6fr); gap: 1rem 3rem; padding: 2rem 0; border-top: 1px solid var(--joon); }\n@media (max-width: 760px) { .lisa__plokk { grid-template-columns: 1fr; } }\n')
    lk = d['lehed']
    pea = pea.replace('href="#hinnad"', f'href="{P}/teenused#hinnad"')

    def alahero(k):
        a = lk[k]; im = pilt(a['pilt'], None, True)
        return (f'<section class="hero hero--ala" aria-labelledby="hero-pealkiri">\n'
                f'    <img class="hero__pilt" src="{im["vaike"] or im["src"]}" width="{im["w"]}" height="{im["h"]}" fetchpriority="high" alt="{e(im["alt"])}">\n'
                f'    <div class="hero__sisu konteiner"><p class="silt silt--hele">{e(nimed[k])}</p><h1 id="hero-pealkiri">{e(a["pealkiri"])}</h1>'
                f'<p class="hero__tekst">{e(a["tekst"])}</p></div>\n  </section>\n\n  ')

    def plokid(read):
        sisu = ''.join(f'<div class="lisa__plokk ilmu"><h3>{e(a)}</h3><p>{e(b)}</p></div>' for a, b in read)
        return f'<section class="lisa"><div class="konteiner">{sisu}</div></section>\n\n  '

    sisud = {'teenused': alahero('teenused') + plokid(lk['teenused']['plokid']) + teen,
             'meist': alahero('meist') + plokid(lk['meist']['plokid']) + meist,
             'kontakt': alahero('kontakt') + plokid(lk['kontakt']['plokid']) + kont}
    for k, sisu in sisud.items():
        h = pea + sisu + jalg
        if k != 'kontakt':
            h = h.replace('href="#paring"', f'href="{P}/kontakt#paring"')
        h = re.sub(r'<title>.*?</title>', f'<title>{e(nimed[k])} – {e(d["nimi"])}</title>', h, count=1)
        h = re.sub(r'<link rel="preload" as="image"[^>]*>\n', '', h)
        os.makedirs(os.path.join(sihtkaust, k))
        open(os.path.join(sihtkaust, k, 'index.html'), 'w', encoding='utf-8').write(h)
    return pea + hero + teen + kont + jalg


# ---------- e-kiri ----------
PAKETID = {
    '01': ('Üheleheline koduleht', '250 €', '75 €'),
    '02': ('Mitmeleheline koduleht', '500 €', '100 €'),
}


def kontrolli_kirja(html_, tekst, url):
    """Katkestab, kui kirjas on Google'i ümbersuunamine või vale link (nt Gmaili vaatest kopeeritud HTML)."""
    if 'google.com/url' in (html_ + tekst).lower():
        viga('kirjas on google.com/url ümbersuunamine – mustandit ei tehta, link peab olema ' + url)
    valed = [h for h in re.findall(r'href\s*=\s*["\']([^"\']*)', html_) if h != url]
    if valed:
        viga('kirjas on vale link ' + ', '.join(valed) + ' – lubatud ainult ' + url)


def kiri(andmefail):
    """Kliendikiri Jakobi parandatud Riia Kohviku mustandi (02.12.2026) järgi.
    Ajasõna ('eile', 'täna') ei kasutata. Link on nähtav aadress ise.
    Allkirja ei kirjutata (Gmail lisab selle ise). Link on alati otse
    https://www.veebikask.ee/naidis/<slug>, mitte kunagi google.com/url ümbersuunamine.
    NB (katsetatud 02.12.2026): Gmaili connector (create_draft, update_draft, send_message)
    mähib IGA veebiaadressi ise google.com/url sisse, ka lihttekstis. Siinne kontroll seda
    ei näe: pärast mustandi tegemist tuleb link Gmailis üle kontrollida / käsitsi asendada."""
    d = json.load(open(andmefail, encoding='utf-8'))
    k = d.get('kiri', {})
    pakett = k.get('pakett', '01')
    nimi_pakett, hind, haldus = PAKETID[pakett]
    hind = k.get('hind') or hind          # erihind, nt '250 €' mitmelehelisele
    haldus = k.get('haldus') or haldus    # erihaldus alates 2. aastast, nt '50 €'
    url = 'https://www.veebikask.ee/naidis/' + d['slug']
    nimi = d['nimi']
    if k.get('keel') == 'ru':
        pakett_ru = 'Одностраничный сайт' if pakett == '01' else 'Многостраничный сайт'
        subject = 'Звонок – мы сделали для вас образец сайта'
        tervitus = 'Здравствуйте!'
        avalause = k.get('avalause') or f'Спасибо, что нашли время поговорить с нами. Мы бесплатно сделали образец сайта для {nimi}.'
        if k.get('vene_leht'):  # leht tehtud lisa_vene.py-ga
            avalause += ' Сайт открывается на русском языке, и его можно переключить на эстонский.'
        link_algus = 'Посмотреть можно здесь: '
        miks_pealkiri = 'Почему стоит выбрать Veebikask:'
        miks = [f'Выгодная цена: {hind} один раз, без ежемесячной платы.',
                'Вам ничего не нужно делать самим. Тексты, фотографии и всё остальное делаем мы.',
                'Образец уже готов, поэтому вы видите, что получите, ещё до покупки.',
                'Сайт будет готов быстро.']
        hinnarida = f'{pakett_ru}: {hind} (разовый платёж)'
        tasuta = 'Обслуживание в первый год бесплатно'
        tasuta_lisa = f' (домен, хостинг и до 4 небольших изменений). Далее {haldus} в год.'
        kaibemaks = 'Налог с оборота к ценам не добавляется.'
        lopp = 'Если хотите заказать сайт или что-то изменить, ответьте на это письмо или позвоните: +372 5693 8020.'
    else:
        subject = 'Kõne – tegime Teile kodulehe näidise'
        tervitus = 'Tere!'
        avalause = k.get('avalause') or f'Aitäh, et leidsite aega meiega rääkida. Tegime ettevõttele {nimi} tasuta kodulehe näidise.'
        link_algus = 'Saate vaadata siit: '
        miks_pealkiri = 'Miks valida Veebikask:'
        miks = [f'Soodne hind: {hind} ühe korra, ilma kuutasuta.',
                'Teil ei ole vaja ise midagi teha. Teksti, pildid ja kõik muu teeme meie.',
                'Näidis on juba valmis, nii näete enne ostmist, mida saate.',
                'Leht saab kiiresti valmis.']
        hinnarida = f'{nimi_pakett}: {hind} (ühekordne)'
        tasuta = 'Esimese aasta haldus on tasuta'
        tasuta_lisa = f' (domeen, majutus ja kuni 4 väiksemat muudatust). Edasi {haldus} aastas.'
        kaibemaks = 'Hindadele käibemaksu ei lisandu.'
        lopp = 'Kui soovite tellida või midagi muuta, vastake sellele kirjale või helistage +372 5693 8020.'
    tervitus = k.get('tervitus') or tervitus
    miks_pealkiri = k.get('miks_pealkiri') or miks_pealkiri
    miks = k.get('miks') or miks
    lisa = [k['lisa']] if k.get('lisa') else []
    tekst = '\n\n'.join([tervitus, avalause, f'{link_algus}{url}',
                          '\n'.join([miks_pealkiri] + ['• ' + m for m in miks]), *lisa,
                          '\n'.join([hinnarida, tasuta + tasuta_lisa, kaibemaks]), lopp])
    # Lihtne kiri: ilma nupu, tabeli ja taustavärvita (Gmail eemaldab need ja nupp muutub nähtamatuks)
    P = '<p>'
    html_ = ''.join(P + x + '</p>' for x in [
        e(tervitus), e(avalause), f'{e(link_algus)}<a href="{url}">{url}</a>.',
        '<br>'.join([f'<b>{e(miks_pealkiri)}</b>'] + ['• ' + e(m) for m in miks]),
        *[e(x) for x in lisa],
        '<br>'.join([e(hinnarida), f'<b>{e(tasuta)}</b>{e(tasuta_lisa)}', e(kaibemaks)]),
        e(lopp)])
    kontrolli_kirja(html_, tekst, url)
    print(json.dumps({'to': k.get('kliendi_epost'), 'bcc': None, 'subject': subject,
                      'includeSignature': True, 'html': html_, 'text': tekst}, ensure_ascii=False))


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(1)
    if a[0] == '--lisa-pilt':
        if len(a) < 7: viga('--lisa-pilt FAIL VALDKOND ROLL "ALT" "AUTOR" "URL" [LITSENTS]')
        lisa_pilt(*a[1:9])
    elif '--kiri' in a:
        kiri(a[0])
    else:
        tee(a[0], uuenda='--uuenda' in a)
