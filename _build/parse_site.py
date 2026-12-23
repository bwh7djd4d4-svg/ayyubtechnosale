"""Lenient parser for the catalog site: one record per phone post; never crashes on odd posts."""
import json, re, sys

def model(m):
    raw = m.replace('\xa0', ' ').strip()
    u = re.sub(r'^IPHONE\s*', '', raw.upper())
    if u.startswith('AIR'): return 'iPhone Air'
    g = re.match(r'(\d+)\s*(PRO\s*MAX|PROMAX|PRO|PLUS|MINI|E)?\s*$', u)
    if g:
        suf = {'PROMAX': 'Pro Max', 'PRO': 'Pro', 'PLUS': 'Plus', 'MINI': 'mini', 'E': 'e', '': ''}[(g.group(2) or '').replace(' ', '')]
        return f'iPhone {g.group(1)} {suf}'.strip()
    t = raw.title()
    return re.sub(r'^Ipad', 'iPad', re.sub(r'^Macbook', 'MacBook', t))

def parse(p):
    t = p['text']
    g = lambda e: (re.search(re.escape(e) + r'\s*(.+)', t) or [None, ''])[1].strip()
    price = re.sub(r'\D', '', g('💵'))
    if not price or int(price) < 50: return None
    bat = g('🔋'); m = re.match(r'(\d+)', bat); cyc = re.search(r'(\d+)\s*цикл', bat)
    down = re.search(r'\(40%\)\s*:?\s*(\d+)', t) or re.search(r'Бошига:?\s*(\d+)', t)
    cond = g('🛠').lower()
    return dict(id=p['id'].split('/')[1], date=p.get('date', '')[:10], name=model(g('📲') or g('📱')), mem=g('🧠'),
                bat=int(m.group(1)) if m else None, cycles=int(cyc.group(1)) if cyc else None,
                sim=(g('🌍') or g('↗️')).replace('без имейка', '').strip(), box=g('📦').lower().startswith('ест') or '✅' in g('📦'),
                new=cond.startswith('нов') or cond.startswith('yangi'), price=int(price), down=int(down.group(1)) if down else None,
                months={int(a): int(b) for a, b in re.findall(r'(\d)\s*ой\s*-?\s*(\d+)\s*\$', t)},
                phones=[x.strip() for x in re.findall(r'📞\s*([+\d ]+)', t)])

if __name__ == '__main__':
    out, bad = [], []
    for p in json.load(open(sys.argv[1])):
        try:
            d = parse(p)
        except Exception:
            d = None
        (out if d else bad).append(d or p['id'])
    json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
    print('parsed', len(out), 'skipped', len(bad), bad[:10])
