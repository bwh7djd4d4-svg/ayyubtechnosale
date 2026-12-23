"""Daily rebuild (last 30 days of listings) of the AYYUB TECHNO SALE site from the whole Telegram channel.
Fetches every post of t.me/s/ayyubtechnosale, keeps the phone listings (photo + 💵 price),
downloads new photos, and writes index.html. A post deleted from the channel, or marked
"sotildi"/"продан"/"sold", disappears from the site. Run: python3 -I _build/update.py"""
import html, json, os, re, subprocess, sys
B = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(B)
sys.path.insert(0, B)
from parse_site import parse
SOLD = ('sotildi', 'sotilgan', 'продан', 'sold')

def fetch():
    posts, before = {}, None
    for _ in range(200):
        url = 'https://t.me/s/ayyubtechnosale' + (f'?before={before}' if before else '')
        s = subprocess.run(['curl', '-sS', '--max-time', '30', '-A', 'Mozilla/5.0', url],
                           capture_output=True, text=True).stdout
        ids = []
        for p in re.split(r'<div class="tgme_widget_message_wrap', s)[1:]:
            m = re.search(r'data-post="[^/]+/(\d+)"', p)
            if not m: continue
            n = int(m.group(1)); ids.append(n)
            imgs = re.findall(r"tgme_widget_message_photo_wrap[^>]*background-image:url\('([^']+)'\)", p)
            t = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', p, re.S)
            dt = re.search(r'<time datetime="([^"]+)"', p)
            txt = re.sub(r'<[^>]+>', '', html.unescape(re.sub(r'<br/?>', '\n', t.group(1)))) if t else ''
            if imgs and '💵' in txt and not any(w in txt.lower() for w in SOLD):
                posts[n] = dict(id=f'ayyubtechnosale/{n}', date=dt.group(1) if dt else '', imgs=imgs, text=txt)
        if not ids:
            return None if before is None else posts
        if before and min(ids) >= before: break
        before = min(ids)
    return posts

MAX_DAYS = 30   # only listings from the last 30 days: older phones are most likely sold
posts = fetch()
dp = os.path.join(B, 'data.json'); cp = os.path.join(B, 'post_count.txt')
prev = int(open(cp).read()) if os.path.exists(cp) else 0
if not posts or len(posts) < 0.8 * prev:
    sys.exit(f'channel read looks incomplete ({len(posts or {})} vs {prev}); site left unchanged')
open(cp, 'w').write(str(len(posts)))
import datetime
cut = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=MAX_DAYS)).isoformat()
posts = {n: p for n, p in posts.items() if p['date'] >= cut}
data = []
for n in sorted(posts):
    try:
        d = parse(posts[n])
    except Exception:
        d = None
    if d: data.append(d)
sf = os.path.join(B, 'sotilgan.txt')
manual = set(open(sf).read().split()) if os.path.exists(sf) else set()
data = [d for d in data if d['id'] not in manual]
os.makedirs(os.path.join(R, 'img'), exist_ok=True)
for d in data:
    f = os.path.join(R, 'img', f"{d['id']}.jpg")
    if not os.path.exists(f):
        tmp = f + '.tmp'
        subprocess.run(['curl', '-sS', '--max-time', '30', '-o', tmp, posts[int(d['id'])]['imgs'][0]])
        try:
            from PIL import Image
            im = Image.open(tmp).convert('RGB'); im.thumbnail((480, 640)); im.save(f, quality=72, optimize=True, progressive=True)
        except Exception:
            if os.path.exists(tmp): os.replace(tmp, f)
        if os.path.exists(tmp): os.remove(tmp)
data = [d for d in data if os.path.exists(os.path.join(R, 'img', f"{d['id']}.jpg"))]
json.dump(data, open(dp, 'w'), ensure_ascii=False, indent=1)
keep = {f"{d['id']}.jpg" for d in data}
for f in os.listdir(os.path.join(R, 'img')):
    if f not in keep: os.remove(os.path.join(R, 'img', f))
phones = next((d['phones'] for d in reversed(data) if d['phones']), [])
items = [{k: d.get(k) for k in ('id', 'date', 'name', 'mem', 'bat', 'cycles', 'sim', 'box', 'new', 'price', 'down', 'months')} for d in data]
tpl = open(os.path.join(B, 'template.html'), encoding='utf-8').read()
page = (tpl.replace('/*DATA*/[]', json.dumps(items, ensure_ascii=False))
           .replace('<!--PHONES-->', ''.join(f'<a class="ph" href="tel:{p.replace(" ", "")}">{html.escape(p)}</a>' for p in phones)))
open(os.path.join(R, 'index.html'), 'w', encoding='utf-8').write(page)
print('site:', len(items), 'listings')
