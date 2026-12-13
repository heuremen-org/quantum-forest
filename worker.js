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
const CITIES = JSON.parse(citiesTxt);
const QP = JSON.parse(qpagesTxt);
// 9 Dec 2026: quantum-forest.org serves the same Qubit Weather build and data (one source, updates on every fire),
// with a minimal header only: the qubit-forecast nav becomes one label, the build-log teaser line is removed and the live build banner hidden.
const FOREST = h => h === 'quantum-forest.org' || h === 'www.quantum-forest.org';
const weatherForest = weather
  .replace(/<nav>[\s\S]*?<\/nav>/, '<nav><a href="/" class="on">Quantum Forest \u00b7 Qubit Weather</a><a href="https://quantumqubitforecast.com">quantumqubitforecast.com</a></nav>')
  .replace(/<p class="sub">Next up:[\s\S]*?<\/p>/, '')
  .replace('</head>', '<style>#livebar{display:none}</style></head>');
const H = {'x-robots-tag': 'noindex, nofollow', 'cache-control': 'no-store', 'Access-Control-Allow-Origin': '*'};
export default { async fetch(req, env) {
  const u = new URL(req.url), p = u.pathname, forest = FOREST(u.hostname);
  if (forest && u.hostname.startsWith('www.')) return Response.redirect('https://quantum-forest.org' + p + u.search, 301);
  if (p === '/live') return new Response((await env.LIVE.get('live')) || '{"events":[]}', {headers: {...H, 'content-type': 'application/json'}});
  if (p === '/topology.json') return new Response(topo, {headers: {...H, 'content-type': 'application/json'}});
  if (p === '/train') return new Response((await env.LIVE.get('train')) || '{"runs":[]}', {headers: {...H, 'content-type': 'application/json'}});
  if (p === '/build') return build ? new Response(build, {headers: {...H, 'content-type': 'text/html; charset=utf-8'}}) : new Response('Not found', {status: 404, headers: H});
  if (p === '/' || p === '/weather') return new Response(forest ? weatherForest : weather, {headers: {...H, 'content-type': 'text/html; charset=utf-8'}});
  // 9 Dec 2026 : the cities page and its data, one bundle built with the weather page
  if (p === '/cities' || p === '/cities/') return new Response(cityTpl, {headers: {...H, 'content-type': 'text/html; charset=utf-8'}});
  { const m = p.match(/^\/cities\/([a-z_]+)\.json$/); if (m) return CITIES[m[1]] ? new Response(JSON.stringify(CITIES[m[1]]), {headers: {...H, 'content-type': 'application/json'}}) : new Response('Not found', {status: 404, headers: H}); }
  if (p === '/weather.json') return new Response(weatherJson, {headers: {...H, 'content-type': 'application/json'}});
  { const m = p.match(/^\/q\/(\d{1,3})$/); if (m) return QP[m[1]] ? new Response(QP[m[1]], {headers: {...H, 'content-type': 'text/html; charset=utf-8'}}) : new Response('Not found', {status: 404, headers: H}); }
  if (p === '/robots.txt') return new Response(robots, {headers: {...H, 'content-type': 'text/plain'}});
  if (p === '/schematic') return new Response(schematic, {headers: {...H, 'content-type': 'text/html; charset=utf-8'}});
  if (p === '/map') return Response.redirect(new URL('/schematic', req.url).toString(), 302);
  if (p === '/map-6dec') return new Response(page, {headers: {...H, 'content-type': 'text/html; charset=utf-8'}});
  return new Response('Not found', {status: 404, headers: H});
}};
