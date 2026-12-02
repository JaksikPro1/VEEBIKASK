#!/usr/bin/env python3
"""Lisab näidisele venekeelse avalehe ja keelevahetaja RU / ET.

  python3 naidis/_mall/lisa_vene.py SLUG tolge.json     (tolge.json: {"eesti tekst": "vene tekst"})

Eestikeelne leht tõstetakse aadressile naidis/SLUG/et (sisu samaks, lisandub ainult vahetaja),
naidis/SLUG/index.html muutub venekeelseks. Pärast tee_naidis.py --uuenda tuleb see uuesti käivitada.
"""
import html, json, os, re, sys

JUUR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TELEFON = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 "
           "1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1C10.6 21 3 13.4 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z'/%3E%3C/svg%3E\")")
CSS = """
/* ---------- keelevahetaja ---------- */
.keel { display: inline-flex; gap: 2px; padding: 3px; border-radius: 999px; border: 1.5px solid rgba(255,255,255,.6); }
.keel a { display: inline-flex; align-items: center; justify-content: center; min-width: 2.5rem; min-height: 2.25rem; border-radius: 999px; font-size: .8125rem; font-weight: 700; text-decoration: none; }
.keel a[aria-current] { background: #fff; color: #0f1513; }
.pais--tahke .keel { border-color: var(--brand); }
.pais--tahke .keel a[aria-current] { background: var(--brand); color: #fff; }
.pais--menuu .keel { border-color: rgba(255,255,255,.6); }
.pais--menuu .keel a[aria-current] { background: #fff; color: #0f1513; }
@media (max-width: 1100px) and (min-width: 861px) { .pais__telefon-silt { display: none; } .pais__sisu { gap: 1.25rem; } .menuu { gap: 1.25rem; } }
@media (max-width: 560px) {
  .pais__tegevus { gap: .4rem; }
  .pais__telefon { font-size: 0; width: 2.75rem; padding: 0; justify-content: center; gap: 0; }
  .pais__telefon-silt { display: none; }
  .pais__telefon::before { content: ""; width: 20px; height: 20px; background: #fff; -webkit-mask: TEL center / contain no-repeat; mask: TEL center / contain no-repeat; }
  h1, h2, h3 { overflow-wrap: break-word; }
}
""".replace('TEL', TELEFON)


def main(slug, tolkefail):
    kaust = os.path.join(JUUR, 'naidis', slug)
    P = f'/naidis/{slug}'
    juur, etf = os.path.join(kaust, 'index.html'), os.path.join(kaust, 'et', 'index.html')
    algne = open(etf if os.path.exists(etf) else juur, encoding='utf-8').read()
    algne = re.sub(r'<div class="keel".*?</div>\n      ', '', algne, flags=re.S).replace(f'href="{P}/et" aria-label', f'href="{P}" aria-label')
    tolge = json.load(open(tolkefail, encoding='utf-8'))
    puudu = []

    def vaheta(h, keel):
        a = lambda k: ' aria-current="true"' if k == keel else ''
        v = (f'<div class="keel" role="group" aria-label="Язык / Keel"><a href="{P}" lang="ru" hreflang="ru"{a("ru")}>RU</a>'
             f'<a href="{P}/et" lang="et" hreflang="et"{a("et")}>ET</a></div>\n      ')
        assert '<a class="pais__telefon"' in h
        return h.replace('<a class="pais__telefon"', v + '<a class="pais__telefon"', 1)

    def tolgi(t):
        k = ' '.join(html.unescape(t).split())
        if k in tolge:
            ees, taga = t[:len(t) - len(t.lstrip())], t[len(t.rstrip()):]
            return ees + html.escape(tolge[k]) + taga
        if re.search(r'[A-Za-zÕÄÖÜõäöü]{3}', k) and '@' not in k:
            puudu.append(k)
        return t

    osad = re.split(r'(<script.*?</script>|<[^>]+>)', algne, flags=re.S)
    for i, o in enumerate(osad):
        if o.startswith('<script'):
            continue
        if o.startswith('<'):
            o = re.sub(r'\b(alt|aria-label)="([^"]*)"', lambda m: f'{m[1]}="{tolgi(m[2])}"', o)
            if 'name="description"' in o:
                o = re.sub(r'content="([^"]*)"', lambda m: f'content="{tolgi(m[1])}"', o)
            o = re.sub(r'\?subject=([^"]*)', lambda m: '?subject=' + tolgi(m[1].replace('%20', ' ')).replace(' ', '%20'), o)
            osad[i] = o
        elif o.strip():
            osad[i] = tolgi(o)
    ru = ''.join(osad).replace('<html lang="et">', '<html lang="ru">').replace(
        '</head>', '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@400..800&amp;display=swap">\n</head>')
    os.makedirs(os.path.dirname(etf), exist_ok=True)
    open(etf, 'w', encoding='utf-8').write(vaheta(algne, 'et').replace(f'href="{P}" aria-label', f'href="{P}/et" aria-label'))
    open(juur, 'w', encoding='utf-8').write(vaheta(ru, 'ru'))
    css = os.path.join(kaust, 'stiil.css')
    s = open(css, encoding='utf-8').read().split('\n/* ---------- keelevahetaja ---------- */')[0]
    open(css, 'w', encoding='utf-8').write(s + CSS)
    print(slug, 'tõlkimata:', sorted(set(puudu)))


if __name__ == '__main__':
    main(*sys.argv[1:3])
