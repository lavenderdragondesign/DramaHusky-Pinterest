import csv
import io
import json
import os
import time
import urllib.request
import urllib.parse

BASE = 'https://dramahusky-pinterest.akessleretsy.workers.dev'
TOKEN = os.environ['SYNC_TOKEN']
FEED = 'https://dramahusky.com/meta-feed.csv'

def request(path, data):
    req = urllib.request.Request(
        BASE + '/api/' + path,
        json.dumps(data).encode(),
        {
            'Authorization': 'Bearer ' + TOKEN,
            'Content-Type': 'application/json',
            'User-Agent': 'DramaHusky-Pinterest-Sync/1.3.1'
        }
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

print('Downloading DramaHusky catalog...')

req = urllib.request.Request(
    FEED,
    headers={
        'User-Agent': 'DramaHusky-Pinterest-Sync/1.3.1',
        'Accept': 'text/csv,*/*'
    }
)

with urllib.request.urlopen(req, timeout=90) as r:
    rows = csv.DictReader(
        io.StringIO(r.read().decode('utf-8-sig'))
    )
    products = {}

    for raw in rows:
        row = {
            k.strip().lower(): v
            for k, v in raw.items() if k
        }

        def pick(*keys):
            return next(
                (
                    row[k].strip()
                    for k in keys
                    if row.get(k) and row[k].strip()
                ),
                ''
            )

        link = pick('link', 'url', 'product_url')
        image = pick('image_link', 'image_url', 'image')
        title = pick('title', 'name')

        u = urllib.parse.urlsplit(link)

        if (
            u.scheme != 'https'
            or u.hostname not in (
                'dramahusky.com',
                'www.dramahusky.com'
            )
            or not image.startswith('https://')
            or not title
        ):
            continue

        link = urllib.parse.urlunsplit(
            (u.scheme, u.netloc, u.path, '', '')
        )

        products[link] = dict(
            link=link,
            image=image,
            title=title,
            description=pick('description')
        )

items = list(products.values())

if not items:
    raise RuntimeError(
        'No valid products; queue unchanged'
    )

print(f'Found {len(items)} valid products.')

for i in range(0, len(items), 5):
    batch = items[i:i + 5]

    result = request(
        'automation-sync',
        {'products': batch}
    )

    if result.get('count') != len(batch):
        raise RuntimeError('Partial import')

    print(f'Imported {i + len(batch)}/{len(items)}')
    time.sleep(0.25)

print('Catalog import complete.')
print('Updating Pinterest RSS queue...')

result = request('automation-queue', {})

print(json.dumps(result, indent=2))
print('DramaHusky synchronization complete!')
