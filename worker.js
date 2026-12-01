// Cloudflare Worker veebikask.ee jaoks.
// Staatilised lehed serveerib Cloudflare otse (vt wrangler.jsonc ja .assetsignore).
// See fail teenindab ainult hinnapäringu vormi: POST /api/kontakt.
// Sama loogika mis api/kontakt.js (Vercel), aga Resendi API-t kutsutakse otse fetch'iga.
//
// Vajalikud muutujad (Cloudflare > Workers > veebikask > Settings > Variables and secrets):
//   RESEND_API_KEY   saladus (Secret), Resendi API võti
//   SAATJA           nt "Veebikase vorm <vorm@veebikask.ee>"
//   SAAJA            nt "veebikask@gmail.com"

function puhasta(v, maxPikkus = 2000) {
  if (typeof v !== 'string') return '';
  return v.trim().slice(0, maxPikkus)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

// Lihtne kiiruspiirang: sama IP kuni 5 päringut 10 minuti jooksul.
// Töötab ühe instantsi piires. Tõsisema kaitse jaoks lisa Cloudflare Turnstile.
const logi = new Map();
function liiga_tihti(ip) {
  const nyyd = Date.now();
  const aken = 10 * 60 * 1000;
  const kirjed = (logi.get(ip) || []).filter((t) => nyyd - t < aken);
  kirjed.push(nyyd);
  logi.set(ip, kirjed);
  if (logi.size > 5000) logi.clear();
  return kirjed.length > 5;
}


function json(andmed, staatus = 200, lisapaised = {}) {
  return new Response(JSON.stringify(andmed), {
    status: staatus,
    headers: { 'Content-Type': 'application/json; charset=utf-8', ...lisapaised }
  });
}

async function kontakt(request, env) {
  if (request.method !== 'POST') {
    return json({ viga: 'Ainult POST' }, 405, { Allow: 'POST' });
  }

  const ip = request.headers.get('cf-connecting-ip') || 'tundmatu';
  if (liiga_tihti(ip)) {
    return json({ viga: 'Liiga palju päringuid. Proovi mõne minuti pärast uuesti.' }, 429);
  }

  let keha;
  try {
    keha = JSON.parse((await request.text()) || '{}');
  } catch (e) {
    return json({ viga: 'Vigane päring' }, 400);
  }
  if (!keha || typeof keha !== 'object') keha = {};

  // Meepott: robotid täidavad peidetud välja, päris inimene ei näe seda.
  if (keha.veebisait) {
    return json({ ok: true });
  }

  // Ajakontroll: inimene ei jõua vormi 4 sekundiga täita.
  // Vastame 200-ga, et robot ei saaks aru, mille otsa ta komistas.
  if (typeof keha.taitmisaeg === 'number' && keha.taitmisaeg < 4) {
    return json({ ok: true });
  }

  const nimi = puhasta(keha.nimi, 120);
  const epost = puhasta(keha.epost, 160);
  const sonum = puhasta(keha.sonum, 5000);

  if (!nimi || !epost || !sonum) {
    return json({ viga: 'Nimi, e-post ja sõnum on kohustuslikud' }, 400);
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(epost)) {
    return json({ viga: 'E-posti aadress ei ole korrektne' }, 400);
  }

  // Lihtsad rämpsposti tunnused. Vastame 200-ga, aga kirja ei saada,
  // et robot ei saaks aru, mille otsa ta komistas.
  const telefonKontroll = String(keha.telefon || '').replace(/[\s()-]/g, '');
  const kahtlane =
    /555\d{6,7}$/.test(telefonKontroll) ||
    (sonum.match(/https?:\/\//g) || []).length >= 3 ||
    /\b(seo services|backlinks|guest post|casino|loan offer|bitcoin)\b/i.test(sonum);
  if (kahtlane) {
    console.warn('Rämpspost filtreeritud:', epost);
    return json({ ok: true });
  }

  const firma = puhasta(keha.firma, 160) || '–';
  const telefon = puhasta(keha.telefon, 60) || '–';
  const tuup = puhasta(keha.tuup, 60) || '–';
  const vana = puhasta(keha.vana, 300) || '–';
  const pakett = puhasta(keha.pakett, 80) || '–';
  const sooduskood = puhasta(keha.sooduskood, 60) || '–';
  const lisad = Array.isArray(keha.lisad)
    ? keha.lisad.map((x) => puhasta(x, 80)).filter(Boolean)
    : [];

  const rida = (silt, vaartus) =>
    `<tr>
       <td style="padding:8px 14px;border-bottom:1px solid #e6ecf5;color:#5b6b80;white-space:nowrap;vertical-align:top">${silt}</td>
       <td style="padding:8px 14px;border-bottom:1px solid #e6ecf5;color:#0c1b33"><b>${vaartus}</b></td>
     </tr>`;

  const html = `
  <div style="font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:640px">
    <h2 style="color:#0c1b33;margin:0 0 4px">Uus hinnapäring</h2>
    <p style="color:#5b6b80;margin:0 0 20px;font-size:14px">Veebikask · ${new Date().toLocaleString('et-EE')}</p>
    <table style="width:100%;border-collapse:collapse;font-size:15px;border:1px solid #e6ecf5;border-radius:8px">
      ${rida('Nimi', nimi)}
      ${rida('Ettevõte', firma)}
      ${rida('E-post', `<a href="mailto:${epost}">${epost}</a>`)}
      ${rida('Telefon', telefon !== '–' ? `<a href="tel:${telefon.replace(/\s/g, '')}">${telefon}</a>` : '–')}
      ${rida('Tüüp', tuup)}
      ${rida('Vana leht', vana !== '–' ? `<a href="${vana}">${vana}</a>` : '–')}
      ${rida('Pakett', pakett)}
      ${rida('Sooduskood', sooduskood)}
      ${rida('Lisad', lisad.length ? lisad.join(', ') : '–')}
    </table>
    <h3 style="color:#0c1b33;margin:26px 0 8px">Sõnum</h3>
    <div style="background:#f4f7fc;border-left:3px solid #1b3be0;padding:14px 18px;
                white-space:pre-wrap;line-height:1.6;color:#26364d;font-size:15px">${sonum}</div>
  </div>`;

  const tekst =
`Uus hinnapäring – Veebikask

Nimi: ${nimi}
Ettevõte: ${firma}
E-post: ${epost}
Telefon: ${telefon}
Tüüp: ${tuup}
Vana leht: ${vana}
Pakett: ${pakett}
Sooduskood: ${sooduskood}
Lisad: ${lisad.length ? lisad.join(', ') : '–'}

Sõnum:
${sonum}`;

  try {
    const vastus = await fetch('https://api.resend.com/emails', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${env.RESEND_API_KEY}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        from: env.SAATJA,
        to: [env.SAAJA],
        reply_to: epost,
        subject: `Hinnapäring – ${nimi}${firma !== '–' ? ' (' + firma + ')' : ''}${sooduskood !== '–' && !sooduskood.includes('ei kehti') ? ' – SOODUSKOOD' : ''}`,
        html,
        text: tekst
      })
    });
    if (!vastus.ok) {
      console.error('Resend viga:', vastus.status, await vastus.text());
      return json({ viga: 'E-kirja saatmine ebaõnnestus' }, 502);
    }
    return json({ ok: true });
  } catch (e) {
    console.error(e);
    return json({ viga: 'Serveri viga' }, 500);
  }
}

// Ümbersuunamised on samad mis Vercelis (308 = püsiv), et Google'i jaoks midagi ei muutuks:
//   veebikask.ee/...      -> www.veebikask.ee/...
//   /leht.html, /leht/    -> /leht
//   /index.html           -> /
function suunamine(url) {
  const uus = new URL(url);
  if (uus.hostname === 'veebikask.ee') {
    uus.hostname = 'www.veebikask.ee';
    uus.protocol = 'https:';
  }
  let tee = uus.pathname;
  if (tee.endsWith('/index.html')) tee = tee.slice(0, -'index.html'.length);
  else if (tee.endsWith('.html')) tee = tee.slice(0, -'.html'.length);
  if (tee.length > 1 && tee.endsWith('/')) tee = tee.replace(/\/+$/, '') || '/';
  uus.pathname = tee;
  if (uus.href === url.href) return null;
  return Response.redirect(uus.href, 308);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const r = suunamine(url);
    if (r) return r;

    if (url.pathname === '/api/kontakt') {
      return kontakt(request, env);
    }

    const vastus = await env.ASSETS.fetch(request);
    // workers.dev testaadress ja kliendinäidised (/naidis/...) ei tohi Google'isse minna
    if (url.hostname.endsWith('.workers.dev') || url.pathname.startsWith('/naidis/')) {
      const uus = new Response(vastus.body, vastus);
      uus.headers.set('X-Robots-Tag', 'noindex');
      return uus;
    }
    return vastus;
  }
};
