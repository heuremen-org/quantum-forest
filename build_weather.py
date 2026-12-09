"""Qubit Weather (quantumqubitforecast.com/weather): every qubit of Rigetti Cepheus-1-108Q as measured by our twice-daily Braket rounds
(freezer/rounds/<stamp>/result.json), against Rigetti's published readout fidelity at the time of the round. Measured data only.
Writes dist/weather.json (compact, all completed rounds) and dist/weather.html.txt. Run after every round (Forest bus or by hand)."""
import json, os, glob
H = os.path.dirname(os.path.abspath(__file__)); import sys as _s0; _s0.path.insert(0, H); import qf_paths; R = qf_paths.FREEZER_ROUNDS
rounds = []
for d in sorted(glob.glob(os.path.join(R, '*'))):
    p = os.path.join(d, 'result.json')
    if not os.path.exists(p): continue
    dev = json.load(open(p)).get('devices', {}).get('rigetti_cepheus')
    if not dev or dev.get('state') != 'COMPLETED' or not dev.get('qubits'): continue
    qs = {}
    for q, v in dev['qubits'].items():
        call = v.get('verdict_vs_readout_fidelity')
        qs[q] = dict(e=v.get('meas_err_avg'), e01=v.get('meas_err_0_to_1'), e10=v.get('meas_err_1_to_0'), lo=(v.get('ci_avg') or [None, None])[0],
                     hi=(v.get('ci_avg') or [None, None])[1], pub=v.get('pub_err_from_readout_fidelity'), call=call)
    rounds.append(dict(stamp=os.path.basename(d), ended=dev['times'].get('ended'), shots=dev.get('shots_each'), tally=dev.get('tally'),
                       ruler=dev.get('ruler'), published_at=dev.get('published_updated_at_submit'), qubits=qs))
# 9 Dec 2026 (ruling DECEMBER_CEPHEUS_WINDOW_v1_RULING_PUBLISH_1): the Cepheus forecast window replaces the paused freezer rounds
# from 10:58Z. window_weather.py reads only the exporter's public file and returns nothing until the ruling note and its hash agree.
import sys as _sw; _sw.path.insert(0, H); import window_weather as _ww
_wr, _wmeta = _ww.rounds()
for _r in _wr:
    _r['label'] = _r['stamp']; _r['stamp'] = (_r['ended'] or '').replace('-', '').replace(':', '')[:15] + 'Z'
rounds += _wr
rounds.sort(key=lambda r: r['stamp'])
# 9 Dec 2026 : freezer words re-derived with decide() at +/- 0.02; the change note travels with the data
try: _wn = json.load(open(qf_paths.FREEZER_SUMMARY)).get('words_note')
except Exception: _wn = None
json.dump(dict(device='Rigetti Cepheus-1-108Q (Amazon Braket)', rounds=rounds, window=_wmeta, words_note=_wn), open(os.path.join(H, 'dist', 'weather.json'), 'w'))
open(os.path.join(H, 'dist', 'weather.json.txt'), 'w').write(open(os.path.join(H, 'dist', 'weather.json')).read())
# 9 Dec 2026 : the Standard's public name gate (ledger/name_gate.py RX: no plural, no version number) on the text this page renders;
# a hit stops the build, so forest_bus.rebuild_weather never deploys it (sh() fails on a non-zero exit)
import re as _re, ast as _ast
_tree = _ast.parse(open(qf_paths.NAME_GATE).read()) if qf_paths.NAME_GATE else None
_rx = [] if _tree is None else eval(compile(_ast.Expression([n.value for n in _tree.body if isinstance(n, _ast.Assign) and getattr(n.targets[0], 'id', '') == 'RX'][0]), 'name_gate RX', 'eval'), {'re': _re})
_txt = open(os.path.join(H, 'dist', 'weather.json')).read()
_hits = [m.group(0) for r in _rx for m in r.finditer(_txt)]
if _hits: raise SystemExit('REFUSED (name gate): %s in weather.json text' % sorted(set(_hits))[:3])
page = open(os.path.join(H, 'weather_template.html')).read()
C = json.load(open(os.path.join(H, 'copy', 'build.json')))
page = page.replace('__BANNER__', C['banner'].replace('&','&amp;').replace('<','&lt;')).replace('__CTA__', C['banner_cta'])
open(os.path.join(H, 'dist', 'weather.html.txt'), 'w').write(page)
print('weather: %d completed rounds; latest %s tally %s' % (len(rounds), rounds[-1]['stamp'] if rounds else None, rounds[-1]['tally'] if rounds else None))

# 7 Dec 2026: one page per qubit (/q/<n>), builder; bundled as one json the worker serves
import subprocess, glob as _g
_qd = os.path.join(H, 'dist', 'q'); os.makedirs(_qd, exist_ok=True)
subprocess.run(['python3', '-I', os.path.join(H, 'build_qubit_pages.py'), os.path.join(H, 'dist', 'weather.json'), _qd, '--template', os.path.join(H, 'qubit_template.html')], check=True)
_qp = {os.path.basename(f)[2:-5]: open(f).read() for f in _g.glob(os.path.join(_qd, 'q_*.html'))}
open(os.path.join(H, 'dist', 'qpages.json.txt'), 'w').write(json.dumps(_qp)); print('qubit pages:', len(_qp))

# 9 Dec 2026 : Qubit Weather cities (seven IBM chips plus Cepheus), same build, served at /cities.
# IBM figures are IBM's published calibration, not our measurement (each city JSON says so); Cepheus is our measurement.
_fz = sorted(_g.glob(os.path.join(qf_paths.REGIME_FREEZE, '20*', 'FREEZE.json')))
_cd = os.path.join(H, 'dist', 'cities'); os.makedirs(_cd, exist_ok=True)
if _fz:
    subprocess.run(['python3', '-I', os.path.join(H, 'build_city_weather.py'), qf_paths.IBM_PROPS, _fz[-1], _cd, '--cepheus', os.path.join(H, 'dist', 'weather.json')], check=True, stdout=subprocess.DEVNULL)
_cb = {os.path.basename(f)[:-5]: json.load(open(f)) for f in _g.glob(os.path.join(_cd, '*.json'))}
_ctxt = json.dumps(_cb)
_chits = [m.group(0) for r in _rx for m in r.finditer(_ctxt)]
if _chits: raise SystemExit('REFUSED (name gate): %s in the cities text' % sorted(set(_chits))[:3])
open(os.path.join(H, 'dist', 'cities.json.txt'), 'w').write(_ctxt); print('cities:', len(_cb) - (1 if 'index' in _cb else 0))
