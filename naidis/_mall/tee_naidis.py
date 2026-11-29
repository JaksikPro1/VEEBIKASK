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
    teema = re.sub(r'\s', '%20', h.get('nupp2_teema', 'Hinnapäring'))

    ld = {'@context': 'https://schema.org', '@type': d.get('schema_tyyp', 'LocalBusiness'), 'name': d['nimi'],
          'legalName': d['nimi'], 'identifier': d['registrikood'], 'telephone': tel, 'email': epost,
          'areaServed': {'@type': 'City', 'name': d.get('jalus_koht', d['koht'])},
          'image': f'https://www.veebikask.ee{hp["src"]}',
          'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': 'Teenused', 'itemListElement': [
              {'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': c['pealkiri']}} for c in t['kaardid']]}}
    if d.get('asutatud'):
        ld['foundingDate'] = d['asutatud']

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
      <a href="#teenused">Teenused</a>
      <a href="#meist">Meist</a>
      <a href="#kontakt">Kontakt</a>
    </nav>
    <div class="pais__tegevus">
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
        <a class="nupp nupp--brand" href="{tel_href}">Helista {e(tel)}</a>
        <a class="nupp nupp--kontuur" href="mailto:{e(epost)}?subject={e(teema)}">{e(h.get('nupp2_tekst', 'Küsi pakkumist'))}</a>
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

  <section class="meist" id="meist" aria-labelledby="meist-pealkiri">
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

  <section class="kontakt" id="kontakt" aria-labelledby="kontakt-pealkiri">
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


# ---------- e-kiri ----------
PAKETID = {
    '01': ('Üheleheline koduleht', '250 €', '75 €'),
    '02': ('Mitmeleheline koduleht', '500 €', '100 €'),
}


def kiri(andmefail):
    d = json.load(open(andmefail, encoding='utf-8'))
    k = d.get('kiri', {})
    pakett = k.get('pakett', '01')
    nimi_pakett, hind, haldus = PAKETID[pakett]
    url = 'https://www.veebikask.ee/naidis/' + d['slug']
    muuja = k.get('muuja_kaasaytlev')  # nt "Angelikaga"; tühi = Jakob ise
    avalause = (f'Aitäh, et leidsite aega rääkida meie kolleegi {muuja}. Nagu lubatud, tegime teie ettevõttele tasuta kodulehe näidise.'
                if muuja else 'Nagu kõnes rääkisime, tegime teie ettevõttele tasuta kodulehe näidise.')
    subject = f"{d['nimi']} – teie kodulehe näidis on valmis"
    tekst = f"""Tere!

{avalause}

Vaata näidist: {url}

{nimi_pakett}: {hind} (ühekordne)
Haldus: {haldus} aastas – sisaldab domeeni, majutust ja kuni neli väiksemat muudatust aastas. Teie ei pea tegelema arvete, uuenduste ega paroolidega.
Hindadele käibemaksu ei lisandu.

Kui soovite tellida või midagi muuta, vastake sellele kirjale või helistage +372 5693 8020.

Lugupidamisega
Jakob
Veebikask OÜ
+372 5693 8020 · veebikask.ee"""
    F = "font-family:Arial,Helvetica,sans-serif;"
    html_ = f"""<div style="{F}font-size:15px;line-height:1.6;color:#1a1f1d;max-width:560px">
<p style="margin:0 0 14px">Tere!</p>
<p style="margin:0 0 22px">{e(avalause)}</p>
<p style="margin:0 0 26px"><a href="{url}" style="display:inline-block;background:#111111;color:#ffffff;text-decoration:none;font-weight:bold;padding:13px 24px;border-radius:6px">Vaata näidist&nbsp;&rarr;</a></p>
<table cellpadding="0" cellspacing="0" style="border-collapse:collapse;width:100%;margin:0 0 22px;{F}font-size:15px">
<tr><td style="padding:12px 14px;background:#f3f5f4;border-bottom:1px solid #e1e5e3"><b>{nimi_pakett}</b></td><td style="padding:12px 14px;background:#f3f5f4;border-bottom:1px solid #e1e5e3;text-align:right;white-space:nowrap"><b>{hind}</b> ühekordne</td></tr>
<tr><td style="padding:12px 14px;background:#f3f5f4"><b>Haldus</b><br><span style="color:#555">domeen, majutus ja kuni 4 väiksemat muudatust aastas – teie ei pea tegelema arvete, uuenduste ega paroolidega</span></td><td style="padding:12px 14px;background:#f3f5f4;text-align:right;white-space:nowrap;vertical-align:top"><b>{haldus}</b> aastas</td></tr>
</table>
<p style="margin:0 0 22px;color:#555;font-size:13px">Hindadele käibemaksu ei lisandu.</p>
<p style="margin:0 0 22px">Kui soovite tellida või midagi muuta, vastake sellele kirjale või helistage <a href="tel:+37256938020" style="color:#1a1f1d">+372&nbsp;5693&nbsp;8020</a>.</p>
<p style="margin:0">Lugupidamisega<br><b>Jakob</b><br>Veebikask OÜ<br><a href="tel:+37256938020" style="color:#1a1f1d;text-decoration:none">+372 5693 8020</a> · <a href="https://www.veebikask.ee" style="color:#1a1f1d">veebikask.ee</a></p>
</div>"""
    print(json.dumps({'to': k.get('kliendi_epost'), 'bcc': k.get('muuja_epost'), 'subject': subject,
                      'html': html_, 'text': tekst}, ensure_ascii=False, indent=1))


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
