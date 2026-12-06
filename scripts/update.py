import datetime as dt, json, urllib.request, urllib.parse, xml.etree.ElementTree as ET, time
from pathlib import Path
JST=dt.timezone(dt.timedelta(hours=9))
def get(command, tag, **params):
    url='https://cal.syoboi.jp/db.php?'+urllib.parse.urlencode(dict(Command=command,**params))
    time.sleep(1)
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'animeotakubu/1.0 (github.com/fffkkkmm/animeotakubu)'}),timeout=60) as r: root=ET.fromstring(r.read())
    code=root.findtext('.//Result/Code')
    if code not in (None,'200','404'): raise RuntimeError(ET.tostring(root,encoding='unicode')[:500])
    return [{c.tag:c.text or '' for c in x} for x in root.iter(tag)]
channels=get('ChLookup','ChItem',Fields='ChID,ChName')
if not channels: raise RuntimeError('No channels returned')
ch={x['ChID']:x['ChName'] for x in channels}
now=dt.datetime.now(JST); start=now.replace(hour=0,minute=0,second=0,microsecond=0)-dt.timedelta(days=14)
programs=[]
for i in range(0,42,3):
    a=start+dt.timedelta(days=i); b=a+dt.timedelta(days=3)
    programs+=get('ProgLookup','ProgItem',Range=a.strftime('%Y%m%d_%H%M%S')+'-'+b.strftime('%Y%m%d_%H%M%S'),Fields='PID,TID,ChID,StTime,Count,Deleted')
if not programs: raise RuntimeError('No programs returned')
ids=sorted({p['TID'] for p in programs}); titles=[]
for i in range(0,len(ids),100): titles+=get('TitleLookup','TitleItem',TID=','.join(ids[i:i+100]),Fields='TID,Title,ShortTitle,TitleEN')
if not titles: raise RuntimeError('No titles returned')
def timestamp(s):
    try: return int(s)
    except ValueError: return int(dt.datetime.fromisoformat(s).replace(tzinfo=JST).timestamp())
rows={}
for p in programs:
    if p.get('Deleted') not in ('','0',None): continue
    try: rows[p['PID']]=dict(TID=p['TID'],ChName=ch[p['ChID']],StTime=timestamp(p['StTime']),Count=int(p['Count']))
    except (KeyError,ValueError): continue
if not rows: raise RuntimeError('No valid programs')
print(f'channels={len(ch)} programs={len(rows)} titles={len(titles)}')
Path('stations.json').write_text(json.dumps(dict(updatedAt=now.isoformat(),Programs=rows,Titles={t['TID']:t for t in titles}),ensure_ascii=False),encoding='utf-8')
query='''query($start:Int,$end:Int,$page:Int){Page(page:$page,perPage:50){pageInfo{hasNextPage} airingSchedules(airingAt_greater:$start,airingAt_lesser:$end,sort:TIME){airingAt episode media{id title{native romaji} synonyms coverImage{large} countryOfOrigin format isAdult externalLinks{site url}}}}}'''
items=[]; page=1
while True:
    payload=json.dumps(dict(query=query,variables=dict(start=int(start.timestamp()),end=int((start+dt.timedelta(days=42)).timestamp()),page=page))).encode()
    req=urllib.request.Request('https://graphql.anilist.co',data=payload,headers={'Content-Type':'application/json','Accept':'application/json','User-Agent':'animeotakubu/1.0'})
    with urllib.request.urlopen(req,timeout=60) as r: result=json.load(r)
    if result.get('errors'): raise RuntimeError(result['errors'])
    batch=result['data']['Page']
    items.extend(x for x in batch['airingSchedules'] if x.get('media') and x['media']['countryOfOrigin']=='JP' and not x['media']['isAdult'] and x['media']['format'] in ('TV','TV_SHORT','ONA'))
    if not batch['pageInfo']['hasNextPage']: break
    page+=1; time.sleep(2)
if not items: raise RuntimeError('No AniList schedules')
data=dict(updatedAt=now.isoformat(),items=items,stations=json.loads(Path('stations.json').read_text(encoding='utf-8')))
Path('schedule.js').write_text('window.ANIME_DATA = '+json.dumps(data,ensure_ascii=True,separators=(',',':'))+';\n',encoding='utf-8')
print('AniList schedules:',len(items))
