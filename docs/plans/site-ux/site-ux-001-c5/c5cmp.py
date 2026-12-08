"""site-ux-001 C.5: the branch bundles differ from main's exactly as the plan allows."""
import json, os, sys, yaml
OUT = '/dev/shm/sux1-c5'
retired = yaml.safe_load(open(sys.argv[1]))  # python-concepts retired map old -> new
VERS = {'2.0.0', '2.1.0'}
def norm(o, book, side, stats):
    if isinstance(o, dict):
        d = {}
        for k, v in o.items():
            if k == 'schema_version' and v in VERS: v = 'X'
            if k == 'content_hash' and isinstance(v, str) and v.startswith('sha256:'): v = 'X'
            if k == '$schema' : continue
            if side == 'branch' and k == 'concepts' and set(v) == {'introduces', 'practices'} if isinstance(v, dict) else False:
                stats['entry.concepts'] += 1; continue
            if side == 'branch' and k == 'teaches':
                stats['teaches'] += 1; continue
            if side == 'main' and k == 'key' and isinstance(v, str) and v in retired:
                v = retired[v]; stats['rekeyed'] += 1
            if k == 'output' and book.startswith('aio-') and isinstance(v, str):
                # export-time execution (design 014 D7): wall-clock timings vary run to run
                v = __import__('re').sub(r'\d+(?:\.\d+)?', 'N', v)
            d[k] = norm(v, book, side, stats)
        return d
    if isinstance(o, list): return [norm(x, book, side, stats) for x in o]
    if isinstance(o, str) and side == 'main':
        for old, new in retired.items():
            if old in o: o = o.replace(old, new)
    return o
ok = True
for book in ['python-projects', 'python-concepts', 'usaco-bronze', 'acsl', 'aio-ml', 'aio-dl']:
    files = {}
    for side in ('main', 'branch'):
        root = f'{OUT}/{side}/{book}'
        for dp, _, fs in os.walk(root):
            for f in fs:
                rel = os.path.relpath(os.path.join(dp, f), root)
                files.setdefault(rel, {})[side] = os.path.join(dp, f)
    stats = {'entry.concepts': 0, 'teaches': 0, 'rekeyed': 0}; diffs = []
    for rel, sides in sorted(files.items()):
        if set(sides) != {'main', 'branch'}: diffs.append(f'only in {list(sides)}: {rel}'); continue
        if rel.endswith('.json'):
            a = norm(json.load(open(sides['main'])), book, 'main', {'entry.concepts':0,'teaches':0,'rekeyed':0} if True else stats)
            st = {'entry.concepts': 0, 'teaches': 0, 'rekeyed': 0}
            a = norm(json.load(open(sides['main'])), book, 'main', st)
            b = norm(json.load(open(sides['branch'])), book, 'branch', st)
            for k in st: stats[k] += st[k]
            if a != b: diffs.append(f'json differs: {rel}')
        elif open(sides['main'], 'rb').read() != open(sides['branch'], 'rb').read():
            diffs.append(f'bytes differ: {rel}')
    ok &= not diffs
    print(f"{book}: files {len(files)}; entry.concepts {stats['entry.concepts']}; teaches {stats['teaches']}; re-keyed {stats['rekeyed']}; unexpected {len(diffs)}")
    for d in diffs[:8]: print('   ', d)
print('C.5 RESULT:', 'PASS' if ok else 'FAIL')
