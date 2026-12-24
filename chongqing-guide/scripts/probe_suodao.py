import json,urllib.request
UA={'User-Agent':'ChongqingTravelMap/1.0 (research)'}
for oid in ['W1499802147','N4145984991']:
  u='https://nominatim.openstreetmap.org/lookup?format=jsonv2&polygon_geojson=1&osm_ids='+oid
  try:
    req=urllib.request.Request(u,headers=UA)
    with urllib.request.urlopen(req,timeout=30) as r: j=json.loads(r.read().decode('utf-8'))
    for h in j:
      g=h.get('geojson',{}); print(oid,h.get('display_name','')[:40],'type',g.get('type'))
      if g.get('type')=='LineString': print('  endpoints',g['coordinates'][0],g['coordinates'][-1],'npts',len(g['coordinates']))
      elif g.get('type')=='Point': print('  point',g['coordinates'])
  except Exception as e: print('ERR',oid,repr(e)[:80])