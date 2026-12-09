"""window_weather.py: Qubit Weather rounds from the Cepheus forecast window (9 Dec 2026). Reads only the window's public export,
PUBLIC/weather_window.json under qf_paths.WINDOW_DIR, which the window rewrites after each completed fire and publishes only under its
ruling note (the note and its sha256 must agree, or no window data reaches the page).
Per fire and usable qubit: P(1|0) from R0 and P(0|1) from T1 at d = 0, each with its 95 % Wilson interval on 1,000 shots, and the readout
error with its 95 % interval and the word against the published figure, as the export gives them (displayed, never recomputed).
One copy per preparation, so there is no copies-disagree branch. Source 'window'; the switch from the earlier rounds is marked at 10:58Z."""
import hashlib, json, os
import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import qf_paths
D = qf_paths.WINDOW_DIR
PUB = os.path.join(D, 'PUBLIC', 'weather_window.json')
RULING = os.path.join(D, 'DECEMBER_CEPHEUS_WINDOW_v1_RULING_PUBLISH_1')
SWITCH_UTC = '2026-12-09T10:58:00Z'

def ruling_ready():
    # the ruling note and its sha256 file must both exist and agree; until then no window data reaches the page
    md, sh = RULING + '.md', RULING + '.sha256'
    if not (os.path.isfile(md) and os.path.isfile(sh)): return False
    return open(sh).read().split()[0] == hashlib.sha256(open(md, 'rb').read()).hexdigest()

def rounds():
    if not ruling_ready() or not os.path.isfile(PUB): return [], None
    w = json.load(open(PUB)); out = []
    for f in w.get('fires', []):
        qd = {}
        # the exporter words compare measured READOUT FIDELITY with Rigetti's published one (Standard 2.2.0 decide()). The page's calls are
        # about ERROR (ABOVE = reads worse than published), so the fidelity word is mirrored: fidelity ABOVE -> error BELOW, and the reverse.
        FLIP = {'ABOVE': 'BELOW', 'BELOW': 'ABOVE', 'CANNOT_TELL': 'CANNOT_TELL', 'TOO_WIDE_TO_RESOLVE': 'TOO_WIDE_TO_RESOLVE', 'CONSISTENT': 'CONSISTENT'}
        for q in f.get('qubits', []):
            e01, e10 = q['p1_given_0'], q['p0_given_1']
            if 'readout_error' in q:
                # 9 Dec (window_publish.py df7e76ed): the exporter's word is on readout ERROR, the freezer rounds' way; displayed as given, never flipped
                e, ci, pe, call = q['readout_error'], q.get('readout_error_ci95'), q.get('pub_readout_error'), q.get('word')
                lo, hi = (ci[0], ci[1]) if ci else (None, None)
            else:
                # older export: the word is on readout FIDELITY, so it is mirrored onto the page's error calls
                fid, ci, pf = q.get('readout_fidelity'), q.get('readout_fidelity_ci95'), q.get('pub_readout_fidelity')
                e = (1 - fid) if fid is not None else (e01 + e10) / 2
                lo, hi = ((1 - ci[1]), (1 - ci[0])) if ci else (None, None)
                pe = (1 - pf) if pf is not None else None; call = FLIP.get(q.get('word'))
            qd[str(q['qubit'])] = dict(e=e, e01=e01, e10=e10, ci01=q.get('p1_given_0_wilson95'), ci10=q.get('p0_given_1_wilson95'),
                                       lo=lo, hi=hi, pub=pe, call=call, reason=q.get('word_reason'))
        tally = {'usable qubits': len(qd)}
        for v in qd.values():
            if v['call']: tally[v['call']] = tally.get(v['call'], 0) + 1
        nocmp = not any(v['call'] for v in qd.values())
        out.append(dict(stamp=f['fire'], ended=f.get('sent_utc'), shots=1000, source='window', split=f.get('split'), switch_utc=SWITCH_UTC,
                        tally=tally, ruler='95% interval on 1,000 shots per preparation', published_at=f.get('published_at_send'),
                        comparison=None if not nocmp else 'published comparison not available for this fire', qubits=qd))
    return out, dict(source=w.get('source'), circuits=w.get('circuits'), differs=w.get('differs_from_freezer'), interval=w.get('interval'), ruling=w.get('ruling'), published_comparison=w.get('published_comparison'),
                band_reason=(lambda t: t[t.find('a 2-point gap'):t.find(' (RULING_PUBLISH_1_SIZE)')] if 'a 2-point gap' in t else None)(w.get('published_comparison') or ''))

if __name__ == '__main__':
    r, meta = rounds(); print('ruling ready:', ruling_ready(), '| fires:', [x['stamp'] for x in r])
    for x in r: print(x['stamp'], x['ended'], x['tally'], 'median e %.4f' % sorted(v['e'] for v in x['qubits'].values())[len(x['qubits']) // 2])
