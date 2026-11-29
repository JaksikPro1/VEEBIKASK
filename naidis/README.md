# Kliendinäidised

Iga näidis on oma kaustas: `naidis/<firma-slug>/`. Avalik aadress on
`https://www.veebikask.ee/naidis/<firma-slug>`.

Näidised teeb agent „Lehtede tegija“ (juhend Google Drive'i kaustas
„SALES / Lehtede tegija“, fail AGENT-JUHEND.md).

Reeglid:
- Kõik näidised on Google'i eest peidetud (X-Robots-Tag noindex + meta robots).
  Neid ei lisata sitemap.xml-i ega lingita veebikask.ee lehtedelt.
- Kõik teed on absoluutsed: `/naidis/<slug>/stiil.css`, `/naidis/<slug>/pildid/...`.
  Suhtelised teed ei tööta, sest leht avaneb aadressil ilma lõpukaldkriipsuta.
- Ainult selle näidise kausta failid. Ülejäänud repot näidise jaoks ei muudeta.
