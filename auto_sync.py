import csv, io, json, os, time, urllib.request, urllib.parse
BASE='https://dramahusky-pinterest.akessleretsy.workers.dev'
TOKEN=os.environ['SYNC_TOKEN']
def request(path, data):
    req=urllib.request.Request(BASE+'/api/'+path, json.dumps(data).encode(), {'Authorization':'Bearer '+TOKEN,'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
with urllib.request.urlopen('https://dramahusky.com/meta-feed.csv',timeout=90) as r:
    rows=csv.DictReader(io.StringIO(r.read().decode('utf-8-sig')))
    products={}
    for raw in rows:
        row={k.strip().lower():v for k,v in raw.items() if k}
        def pick(*keys): return next((row[k].strip() for k in keys if row.get(k) and row[k].strip()),'')
        link=pick('link','url','product_url'); image=pick('image_link','image_url','image'); title=pick('title','name')
        u=urllib.parse.urlsplit(link)
        if u.scheme!='https' or u.hostname not in ('dramahusky.com','www.dramahusky.com') or not image.startswith('https://') or not title: continue
        link=urllib.parse.urlunsplit((u.scheme,u.netloc,u.path,'',''))
        products[link]=dict(link=link,image=image,title=title,description=pick('description'))
items=list(products.values())
if not items: raise RuntimeError('No valid products; queue unchanged')
for i in range(0,len(items),5):
    result=request('automation-sync',{'products':items[i:i+5]})
    if result.get('count')!=len(items[i:i+5]): raise RuntimeError('Partial import')
    time.sleep(.25)
print('Imported',len(items)); print(request('automation-queue',{}))
