import zipfile, json, sys
z = zipfile.ZipFile('/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/mona/MoNA-export-MSnLib-json.zip')
data = json.load(z.open(z.namelist()[0]))
print(len(data))
r = data[0]
def short(v):
    s = json.dumps(v)
    return s[:150]
print(list(r.keys()))
c = r['compound'][0]
print({k: short(v) for k, v in c.items() if k != 'molFile'})
print('metaData:'); 
for m in r['metaData']: print('  ', m.get('category'), m.get('name'), '=', short(m.get('value')))
print('spectrum', short(r['spectrum']))
print({k: short(v) for k, v in r.items() if k not in ('compound','metaData','spectrum')})
