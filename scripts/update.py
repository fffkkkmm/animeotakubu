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
