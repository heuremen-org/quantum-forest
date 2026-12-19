"""Qubit Weather cities: one JSON per chip ("city") plus index.json.

Usage: python3 build_city_weather.py SNAPSHOT_ROOT FREEZE.json OUTDIR [--cepheus WEATHER_JSON]

SNAPSHOT_ROOT holds IBM's published calibration snapshots, either as
  <root>/<chip>/<YYYY-MM-DD>T<HH-MM-SS>Z.json[.gz]   (the layout FREEZE.json names), or
  <root>/<chip>__<YYYYMMDD>T<HHMMSS>.json[.gz]         (the one-chip builder's layout).
FREEZE.json is the daily freeze (see NOTES.md for the parts read).
--cepheus points at the existing Cepheus weather.json (our own measured rounds); without it
the Cepheus city is listed in index.json with no figures.

Standard library only. Missing data is written as the string "no figure"; nothing is filled in.
"""
import datetime, glob, gzip, json, math, os, re, sys

NO = 'no figure'
IBM_CHIPS = ['ibm_boston', 'ibm_chicago', 'ibm_fez', 'ibm_kingston', 'ibm_marrakesh', 'ibm_phoenix', 'ibm_pittsburgh']
CEPHEUS = 'rigetti_cepheus'
# metric key -> (IBM parameter name, where it lives, unit wanted, lower is better)
METRICS = {
    'readout_error': ('readout_error', 'qubit', '', True),
    't1_us': ('T1', 'qubit', 'us', False),
    't2_us': ('T2', 'qubit', 'us', False),
    'gate_error_sx': ('gate_error', 'sx', '', True),
}
TO_US = {'us': 1.0, 'µs': 1.0, 'μs': 1.0, 'ns': 1e-3, 'ms': 1e3, 's': 1e6}
HEADLINE_METRIC = 'readout_error'

NEW = re.compile(r'^(\d{4})-(\d{2})-(\d{2})T(\d{2})-(\d{2})-(\d{2})Z$')
OLD = re.compile(r'^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})$')


def num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return v if math.isfinite(v) else None


def iso(m):
    y, mo, d, h, mi, s = m.groups()
    return '%s-%s-%sT%s:%s:%sZ' % (y, mo, d, h, mi, s)


def snapshots(root, chip):
    """[(iso_stamp, path)] for this chip, oldest first. Stamp from the file name (UTC)."""
    out = {}
    for p in glob.glob(os.path.join(root, chip, '*.json')) + glob.glob(os.path.join(root, chip, '*.json.gz')):
        base = os.path.basename(p).split('.json')[0]
        m = NEW.match(base)
        if m:
            out.setdefault(iso(m), p)
    for p in glob.glob(os.path.join(root, '*.json')) + glob.glob(os.path.join(root, '*.json.gz')):
        base = os.path.basename(p).split('.json')[0]
        if '__' not in base:
            continue
        c, st = base.rsplit('__', 1)
        m = OLD.match(st)
        if c == chip and m:
            out.setdefault(iso(m), p)
    return sorted(out.items())


def load(path):
    op = gzip.open if path.endswith('.gz') else open
    with op(path, 'rt', encoding='utf-8') as f:
        return json.load(f)


def latest_param(entries, name):
    """(value, unit) of the named parameter; latest date wins if repeated."""
    hits = [p for p in entries if isinstance(p, dict) and p.get('name') == name]
    if not hits:
        return None, None
    hits.sort(key=lambda p: str(p.get('date') or ''))
    return num(hits[-1].get('value')), hits[-1].get('unit')


def read_snapshot(j, chip, warn, tag):
    """{qubit_str: {metric: value or NO}}, n_qubits. Values exactly as IBM published, T1/T2 in us."""
    qubits = j.get('qubits') if isinstance(j.get('qubits'), list) else []
    sx = {}
    for g in j.get('gates') or []:
        if isinstance(g, dict) and g.get('gate') == 'sx' and isinstance(g.get('qubits'), list) and len(g['qubits']) == 1:
            sx.setdefault(str(g['qubits'][0]), []).extend(p for p in g.get('parameters') or [] if isinstance(p, dict))
    out = {}
    for i, entries in enumerate(qubits):
        entries = entries if isinstance(entries, list) else []
        row = {}
        for key, (pname, where, unit, _) in METRICS.items():
            v, u = latest_param(entries if where == 'qubit' else sx.get(str(i), []), pname)
            if v is not None and unit == 'us':
                if u in TO_US:
                    v = v * TO_US[u]
                else:
                    warn.append('%s %s q%d: %s unit %r not understood, written as no figure' % (chip, tag, i, pname, u))
                    v = None
            row[key] = NO if v is None else v
        out[str(i)] = row
    return out, len(qubits)


def compare(now, then, key):
    lower_better = METRICS[key][3]
    c = dict(worse=0, better=0, same=0, not_compared=0)
    for q, row in now.items():
        a, b = row.get(key), (then.get(q) or {}).get(key)
        if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
            c['not_compared'] += 1
        elif a == b:
            c['same'] += 1
        elif (a > b) == lower_better:
            c['worse'] += 1
        else:
            c['better'] += 1
    return c


def headline_text(city, n):
    short = city[4:] if city.startswith('ibm_') else city.split('_')[-1]
    if n is None:
        return '%s: %s' % (short, NO)
    return '%s: %d qubit%s worse than yesterday' % (short, n, '' if n == 1 else 's')


# ---------- FREEZE.json ----------
CHIP_KEYS = ('backend', 'backend_name', 'chip', 'device', 'city')
QUBIT_KEYS = ('qubit', 'q', 'qubit_index', 'index')
PARAM_KEYS = ('param', 'parameter', 'name', 'metric', 'quantity', 'field')
VALUE_KEYS = ('forecast', 'value', 'predicted', 'prediction', 'point', 'median', 'yhat')
LABEL_KEYS = ('regime', 'call', 'label', 'class', 'state')
TARGET_KEYS = ('target_utc', 'target', 'for_record', 'predicts', 'valid_for', 'target_date')


def _first(d, keys):
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return None


def _qubit(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str):
        m = re.fullmatch(r'q?(\d+)', v.strip())
        return m.group(1) if m else None
    return None


def _cell(v):
    """A forecast leaf -> {'value': number|NO, 'label': str|NO[, 'target': str]}; None if not a forecast leaf."""
    if num(v) is not None:
        return {'value': v, 'label': NO}
    if isinstance(v, str):
        return {'value': NO, 'label': v}
    if isinstance(v, dict):
        val, lab, tgt = _first(v, VALUE_KEYS), _first(v, LABEL_KEYS), _first(v, TARGET_KEYS)
        if num(val) is None and not isinstance(lab, str):
            return None
        c = {'value': val if num(val) is not None else NO, 'label': lab if isinstance(lab, str) else NO}
        if isinstance(tgt, str):
            c['target'] = tgt
        return c
    return None


def adapt_regime_rows(F):
    """9 Dec 2026 (, integrating ): the real IBM_PUBLISHED_REGIME_v1 freeze rows are
    {chip, qubit, quantity, probs: {ABOVE, BELOW, CONSISTENT}, reference, margin, label}: a forecast of whether IBM's next published
    value lands above, below or within margin of the reference, not a point value. Each row becomes a label-only cell
    ("CONSISTENT 83% vs 297.1 +/- 128.9"); no number is invented as a forecast value."""
    rows = F.get('forecasts')
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict) or 'probs' not in rows[0]:
        return F
    out = []
    for r in rows:
        pr = r.get('probs') or {}
        if not pr:
            continue
        top = max(pr, key=lambda k: pr[k])
        ref, mar = r.get('reference'), r.get('margin')
        lab = '%s %d%%' % (top, round(100 * pr[top])) + (' vs %.4g +/- %.3g' % (ref, mar) if num(ref) is not None and num(mar) is not None else '')
        out.append({'chip': r.get('chip'), 'qubit': r.get('qubit'), 'quantity': r.get('quantity'), 'label': lab})
    G = dict(F); G['forecasts'] = out
    return G


def read_forecasts(F, cities, warn):
    """{city: {qubit: {param: cell}}}. Reads list-of-rows or nested chip/qubit/param shapes."""
    out, unread = {}, 0
    fc = F.get('forecasts')

    def put(chip, q, param, cell):
        out.setdefault(chip, {}).setdefault(q, {})[param] = cell

    def walk(node, chip=None, q=None, param=None):
        nonlocal unread
        if isinstance(node, list):
            for x in node:
                walk(x, chip, q, param)
            return
        if isinstance(node, dict):
            c = _first(node, CHIP_KEYS)
            c = c if isinstance(c, str) and c in cities else chip
            qq = _qubit(_first(node, QUBIT_KEYS)) or q
            p = _first(node, PARAM_KEYS)
            p = p if isinstance(p, str) and p not in cities else param
            cell = _cell(node)
            if cell and c and qq is not None and p:
                put(c, qq, p, cell)
                return
            for k, v in node.items():
                if k in CHIP_KEYS + QUBIT_KEYS + PARAM_KEYS + VALUE_KEYS + LABEL_KEYS + TARGET_KEYS:
                    continue
                if k in cities:
                    walk(v, k, qq, p)
                elif c is not None and qq is None and _qubit(k) is not None:
                    walk(v, c, _qubit(k), p)
                elif c is not None and qq is not None:
                    cl = _cell(v)
                    if cl:
                        put(c, qq, k, cl)
                    else:
                        walk(v, c, qq, k)
                else:
                    walk(v, c, qq, p)
            return
        cell = _cell(node)
        if cell and chip and q is not None and param:
            put(chip, q, param, cell)
        else:
            unread += 1

    if fc is None:
        warn.append('FREEZE.json has no forecasts field; every forecast is written as no figure')
    else:
        walk(fc)
    if unread:
        warn.append('FREEZE.json forecasts: %d values could not be tied to a chip, qubit and parameter and were left out' % unread)
    return out


def freeze_meta(F):
    nf = F.get('not_frozen')
    return {
        'day': F.get('day') if isinstance(F.get('day'), str) else NO,
        'frozen_at_utc': F.get('cut_utc') if isinstance(F.get('cut_utc'), str) else NO,
        'target': F.get('label') if isinstance(F.get('label'), str) else NO,
        'model_sha256': (F.get('model') or {}).get('sha256') or NO,
        'forecast_count': F.get('forecast_count') if num(F.get('forecast_count')) is not None else NO,
        'no_forecast_count': F.get('no_forecast_count') if num(F.get('no_forecast_count')) is not None else NO,
    }, nf


def not_frozen_for(nf, city):
    """Entries of not_frozen that name this city, as given (strings or small dicts)."""
    hits = []
    for x in (nf if isinstance(nf, list) else [nf] if nf else []):
        s = json.dumps(x, ensure_ascii=False)
        if city in s:
            hits.append(x)
    if isinstance(nf, dict) and city in nf:
        hits.append({city: nf[city]})
    return hits


# ---------- cities ----------
def ibm_city(root, chip, fmeta, fcs, nf, warn):
    snaps = snapshots(root, chip)
    now = then = None
    for st, p in reversed(snaps):
        try:
            j = load(p)
        except (OSError, ValueError, EOFError) as ex:  # 18 Dec 2026: a gz still being written raises EOFError; the 20:52Z tick died on it (launchd down)
            warn.append('%s: unreadable (%s), trying the one before' % (p, ex.__class__.__name__))
            continue
        if j.get('backend_name') not in (None, chip):
            warn.append('%s: backend_name %r is not %s, skipped' % (p, j.get('backend_name'), chip))
            continue
        if now is None:
            now = (st, j)
            continue
        if st[:10] < now[0][:10]:
            then = (st, j)
            break
    city = {'city': chip, 'maker': 'IBM', 'source': "IBM's published calibration, not our measurement"}
    if now is None:
        city['now'] = {'snapshot_utc': NO, 'published_at': NO, 'n_qubits': NO, 'qubits': {}}
        q_now = {}
    else:
        q_now, n = read_snapshot(now[1], chip, warn, now[0])
        city['now'] = {'snapshot_utc': now[0], 'published_at': now[1].get('last_update_date') or NO,
                       'n_qubits': n, 'qubits': q_now,
                       'no_figure_count': {k: sum(1 for r in q_now.values() if r[k] == NO) for k in METRICS}}
    # yesterday = last snapshot of the previous UTC calendar day only
    yday = None
    if now is not None and then is not None:
        d = datetime.date.fromisoformat(now[0][:10]) - datetime.timedelta(days=1)
        if then[0][:10] == d.isoformat():
            yday = then
    if yday is None:
        city['yesterday'] = {'snapshot_utc': NO}
        city['changes'] = {k: NO for k in METRICS}
        n_worse = None
    else:
        q_then, _ = read_snapshot(yday[1], chip, warn, yday[0])
        city['yesterday'] = {'snapshot_utc': yday[0]}
        city['changes'] = {k: compare(q_now, q_then, k) for k in METRICS}
        n_worse = city['changes'][HEADLINE_METRIC]['worse']
    city['headline'] = {'text': headline_text(chip, n_worse), 'metric': HEADLINE_METRIC,
                        'worse': NO if n_worse is None else n_worse}
    f = fcs.get(chip, {})
    cut = fmeta['frozen_at_utc']
    city['forecast'] = dict(fmeta, source="our model's frozen forecast, not a measurement",
                            status='ok' if f else 'none for this chip',
                            not_frozen=not_frozen_for(nf, chip),
                            now_snapshot_after_freeze=(NO if now is None or cut == NO else now[0] > cut),
                            qubits=f)
    city['last_check'] = {'status': 'empty', 'score': NO}
    return city


def cepheus_city(path, fmeta, fcs, nf, warn):
    city = {'city': CEPHEUS, 'maker': 'Rigetti', 'source': 'our measurement', 'existing_page': '/weather'}
    R = []
    if path:
        try:
            R = [r for r in (load(path).get('rounds') or []) if isinstance(r, dict) and isinstance(r.get('qubits'), dict)]
        except (OSError, ValueError) as ex:
            warn.append('cepheus %s: unreadable (%s)' % (path, ex.__class__.__name__))

    def rows(r):
        out = {}
        for q, v in r['qubits'].items():
            v = v if isinstance(v, dict) else {}
            out[q] = {'readout_error': num(v.get('e')) if num(v.get('e')) is not None else NO,
                      'readout_error_lo': num(v.get('lo')) if num(v.get('lo')) is not None else NO,
                      'readout_error_hi': num(v.get('hi')) if num(v.get('hi')) is not None else NO,
                      't1_us': NO, 't2_us': NO, 'gate_error_sx': NO}
        return out
    if not R:
        city['now'] = {'snapshot_utc': NO, 'qubits': {}}
        city['yesterday'] = {'snapshot_utc': NO}
        city['changes'] = {k: NO for k in METRICS}
        n_worse = None
    else:
        now = R[-1]
        q_now = rows(now)
        city['now'] = {'snapshot_utc': now.get('ended') or now.get('stamp') or NO, 'round': now.get('stamp') or NO,
                       'n_qubits': len(q_now), 'qubits': q_now}
        day = str(now.get('stamp') or '')[:8]
        try:
            yd = (datetime.date(int(day[:4]), int(day[4:6]), int(day[6:8])) - datetime.timedelta(days=1)).strftime('%Y%m%d')
        except ValueError:
            yd = None
        prev = [r for r in R[:-1] if str(r.get('stamp') or '')[:8] == yd] if yd else []
        if not prev:
            city['yesterday'] = {'snapshot_utc': NO}
            city['changes'] = {k: NO for k in METRICS}
            n_worse = None
        else:
            q_then = rows(prev[-1])
            c = dict(worse=0, better=0, same=0, not_compared=0)   # interval wholly above / below yesterday's interval
            for q, a in q_now.items():
                b = q_then.get(q)
                vals = [a['readout_error_lo'], a['readout_error_hi']] + ([b['readout_error_lo'], b['readout_error_hi']] if b else [NO, NO])
                if any(not isinstance(x, (int, float)) for x in vals):
                    c['not_compared'] += 1
                elif a['readout_error_lo'] > b['readout_error_hi']:
                    c['worse'] += 1
                elif a['readout_error_hi'] < b['readout_error_lo']:
                    c['better'] += 1
                else:
                    c['same'] += 1
            city['yesterday'] = {'snapshot_utc': prev[-1].get('ended') or prev[-1].get('stamp') or NO}
            city['changes'] = {k: NO for k in METRICS}
            city['changes']['readout_error'] = c
            n_worse = c['worse']
    city['headline'] = {'text': headline_text(CEPHEUS, n_worse), 'metric': 'readout_error (95% interval wholly above yesterday\'s)',
                        'worse': NO if n_worse is None else n_worse}
    f = fcs.get(CEPHEUS, {})
    city['forecast'] = dict(fmeta, source="our model's frozen forecast, not a measurement",
                            status='ok' if f else 'none for this chip', not_frozen=not_frozen_for(nf, CEPHEUS), qubits=f)
    city['last_check'] = {'status': 'empty', 'score': NO}
    return city


def write(path, obj):
    # 19 Dec 2026: two overlapping builds shared one '.tmp' name; one renamed it away and the other crashed (FileNotFoundError, agent down).
    # A per-process name keeps each write atomic and private.
    tmp = '%s.%d.tmp' % (path, os.getpid())
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, path)


def main(argv):
    args = argv[1:]
    ceph = None
    if '--cepheus' in args:
        i = args.index('--cepheus')
        ceph = args[i + 1] if i + 1 < len(args) else None
        args = args[:i] + args[i + 2:]
    if len(args) != 3:
        sys.stderr.write(__doc__)
        return 2
    root, freeze, outdir = args
    os.makedirs(outdir, exist_ok=True)
    warn = []
    try:
        F = load(freeze)
    except (OSError, ValueError) as ex:
        warn.append('FREEZE.json unreadable (%s); every forecast is written as no figure' % ex.__class__.__name__)
        F = {}
    fmeta, nf = freeze_meta(F)
    fcs = read_forecasts(adapt_regime_rows(F), set(IBM_CHIPS + [CEPHEUS]), warn)
    index = {'cities': [], 'freeze': fmeta}
    for chip in IBM_CHIPS + [CEPHEUS]:
        c = ibm_city(root, chip, fmeta, fcs, nf, warn) if chip != CEPHEUS else cepheus_city(ceph, fmeta, fcs, nf, warn)
        write(os.path.join(outdir, chip + '.json'), c)
        index['cities'].append({'city': chip, 'maker': c['maker'], 'source': c['source'], 'file': chip + '.json',
                                'headline': c['headline']['text'], 'now_snapshot_utc': c['now']['snapshot_utc'],
                                'forecast': c['forecast']['status']})
        print('%-16s now %-22s yesterday %-22s forecast qubits %-4d | %s' % (
            chip, c['now']['snapshot_utc'], c['yesterday']['snapshot_utc'], len(c['forecast']['qubits']), c['headline']['text']))
    write(os.path.join(outdir, 'index.json'), index)
    for w in warn:
        sys.stderr.write('warning: ' + w + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
