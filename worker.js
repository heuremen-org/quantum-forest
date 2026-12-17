// Run Forest map (quantumqubitforecast.com). Serves the generated map, its topology and robots. Built by build_forest_map.py.
import page from './dist/index.html';
import topo from './dist/topology.json.txt';
import robots from './dist/robots.txt';
import schematic from './dist/schematic.html';
import build from './dist/build.html.txt';
import weather from './dist/weather.html.txt';
import weatherJson from './dist/weather.json.txt';
import qpagesTxt from './dist/qpages.json.txt';
import cityTpl from './city_template.html';
import citiesTxt from './dist/cities.json.txt';
import forestBgJs from './forest_bg.js.txt';
const CITIES = JSON.parse(citiesTxt);
const QP = JSON.parse(qpagesTxt);
// 9 Dec 2026: quantum-forest.org serves the same Qubit Weather build and data (one source, updates on every fire),
// with a minimal header only: the qubit-forecast nav becomes one label, the build-log teaser line is removed and the live build banner hidden.
const FOREST = h => h === 'quantum-forest.org' || h === 'www.quantum-forest.org';
// 16 Dec 2026: the Science Series play kits are linked under the weather on quantum-forest.org only (his ask).
// 13 Dec 2026: Design's Quantum Forest scene sits behind the weather page on quantum-forest.org only (day or night by local time, N toggles, still under reduced motion).
const FOREST_CSS = 'html,body{height:auto;min-height:100%;background:#0a0820}#bg{position:fixed;left:0;top:0;image-rendering:pixelated;image-rendering:crisp-edges;z-index:0}'
  + '.vig{position:fixed;inset:0;z-index:1;pointer-events:none;background:radial-gradient(ellipse 62% 46% at 50% 36%,rgba(6,5,22,.6),rgba(6,5,22,.38) 55%,rgba(6,5,22,0) 85%),linear-gradient(to bottom,rgba(6,5,22,.45),rgba(6,5,22,0) 38%)}'
  + 'body.day .vig{background:radial-gradient(ellipse 62% 46% at 50% 36%,rgba(14,20,48,.5),rgba(14,20,48,.3) 55%,rgba(14,20,48,0) 85%),linear-gradient(to bottom,rgba(14,20,48,.35),rgba(14,20,48,0) 38%)}'
  + 'body{background:transparent}.fhero{position:relative;z-index:2;text-align:center;padding-top:12vh;height:68vh;box-sizing:border-box}.fhero h1{margin:0;font-size:clamp(40px,7vw,88px);letter-spacing:-.02em;color:#fff;text-shadow:0 2px 0 rgba(0,0,0,.35)}'
  + '.wrap{position:relative;z-index:2;background:rgba(12,12,20,.9);border:1px solid #3b3421;border-radius:8px;margin-bottom:40px}@media(max-width:640px){.wrap{border-radius:0;border-left:0;border-right:0}}';
const weatherForest = weather
  .replace(/<nav>[\s\S]*?<\/nav>/, '<nav><a href="/" class="on">Quantum Forest \u00b7 Qubit Weather</a><a href="https://quantumqubitforecast.com">quantumqubitforecast.com</a></nav>')
  .replace(/<p class="sub">Next up:[\s\S]*?<\/p>/, '')
  .replace('</head>', '<style>#livebar{display:none}' + FOREST_CSS + '</style></head>')
  .replace('<body>', '<body><canvas id="bg" aria-hidden="true"></canvas><div class="vig"></div><div class="fhero"><h1>Quantum Forest</h1></div>')
  .replace('</head>', '<style>.kits{position:relative;z-index:2;max-width:1100px;margin:0 auto 40px;padding:20px 24px;background:rgba(12,12,20,.9);border:1px solid #3b3421;border-radius:8px;color:#e8e4d8}.kits h2{margin:0 0 4px;font-size:22px}.kits p{margin:0 0 14px;color:#c9c2ad}.kg{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:12px}.kg a{display:block;padding:12px;border:1px solid #3b3421;border-radius:6px;text-decoration:none;color:#f2d27a}.kg a:hover{border-color:#f2d27a}.kg b{display:block}.kg span{display:block;color:#c9c2ad;font-size:14px;margin-top:4px}.kf{margin:14px 0 0}.kf a{color:#f2d27a}</style></head>')
  .replace('</body>', '<section class="kits"><h2>The Heuremen Science Series</h2><p>Science you can play with, from the people behind this forest.</p><div class="kg"><a href="https://quantumplaykit.com"><b>Quantum Play Kit</b><span>Name a real qubit and play with its data.</span></a><a href="https://cosmicplaykit.com"><b>Cosmic Play Kit</b><span>Stars, planets and orbits.</span></a><a href="https://periodicplaykit.com"><b>Periodic Play Kit</b><span>Build atoms and molecules.</span></a><a href="https://newtonianplaykit.com"><b>Newtonian Play Kit</b><span>Forces, motion and gravity.</span></a><a href="https://genomeplaykit.com"><b>Genome Play Kit</b><span>DNA, genes and how life is written.</span></a></div><p class="kf"><a href="https://heuremen.com">heuremen.com</a></p></section><script>' + forestBgJs + '</script></body>');
const H = {'x-robots-tag': 'noindex, nofollow', 'cache-control': 'no-store', 'Access-Control-Allow-Origin': '*'};
// 16 Dec 2026: the public weather pages are indexable for search; data, build and internal map pages keep H (noindex)
const HP = {'cache-control': 'no-store', 'Access-Control-Allow-Origin': '*'};
export default { async fetch(req, env) {
  const u = new URL(req.url), p = u.pathname, forest = FOREST(u.hostname);
  if (forest && u.hostname.startsWith('www.')) return Response.redirect('https://quantum-forest.org' + p + u.search, 301);
  if (p === '/live') return new Response((await env.LIVE.get('live')) || '{"events":[]}', {headers: {...H, 'content-type': 'application/json'}});
  if (p === '/topology.json') return new Response(topo, {headers: {...H, 'content-type': 'application/json'}});
  if (p === '/train') return new Response((await env.LIVE.get('train')) || '{"runs":[]}', {headers: {...H, 'content-type': 'application/json'}});
  if (p === '/build') return build ? new Response(build, {headers: {...H, 'content-type': 'text/html; charset=utf-8'}}) : new Response('Not found', {status: 404, headers: H});
  if (p === '/' || p === '/weather') return new Response(forest ? weatherForest : weather, {headers: {...HP, 'content-type': 'text/html; charset=utf-8'}});
  // 9 Dec 2026 : the cities page and its data, one bundle built with the weather page
  if (p === '/cities' || p === '/cities/') return new Response(cityTpl, {headers: {...HP, 'content-type': 'text/html; charset=utf-8'}});
  { const m = p.match(/^\/cities\/([a-z_]+)\.json$/); if (m) return CITIES[m[1]] ? new Response(JSON.stringify(CITIES[m[1]]), {headers: {...H, 'content-type': 'application/json'}}) : new Response('Not found', {status: 404, headers: H}); }
  if (p === '/weather.json') return new Response(weatherJson, {headers: {...H, 'content-type': 'application/json'}});
  { const m = p.match(/^\/q\/(\d{1,3})$/); if (m) return QP[m[1]] ? new Response(QP[m[1]], {headers: {...HP, 'content-type': 'text/html; charset=utf-8'}}) : new Response('Not found', {status: 404, headers: H}); }
  if (p === '/sitemap.xml') { const o = 'https://' + u.hostname.replace(/^www\./, ''); const L = ['/', '/cities'].concat(Object.keys(QP).map(k => '/q/' + k)); return new Response('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + L.map(x => '<url><loc>' + o + x + '</loc></url>').join('\n') + '\n</urlset>\n', {headers: {...HP, 'content-type': 'application/xml'}}); }
  if (p === '/robots.txt') return new Response(robots, {headers: {...H, 'content-type': 'text/plain'}});
  if (p === '/schematic') return new Response(schematic, {headers: {...H, 'content-type': 'text/html; charset=utf-8'}});
  if (p === '/map') return Response.redirect(new URL('/schematic', req.url).toString(), 302);
  if (p === '/map-6dec') return new Response(page, {headers: {...H, 'content-type': 'text/html; charset=utf-8'}});
  return new Response('Not found', {status: 404, headers: H});
}};
