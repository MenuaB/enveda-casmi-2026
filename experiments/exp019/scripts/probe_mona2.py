import zipfile, json, collections
base = '/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/mona/'
for fn in ('MoNA-export-MSnLib-json.zip', 'MoNA-export-CASMI_2012-json.zip', 'MoNA-export-CASMI_2016-json.zip'):
    z = zipfile.ZipFile(base + fn)
    data = json.load(z.open(z.namelist()[0]))
    print('=====', fn, len(data))
    names = collections.Counter(); adducts = collections.Counter(); modes = collections.Counter(); inst = collections.Counter()
    nsmi = 0; ms = collections.Counter(); lic = collections.Counter(); srcl = collections.Counter(); cecnt = collections.Counter()
    for r in data:
        md = {m['name'].lower(): m['value'] for m in r['metaData']}
        for k in md: names[k] += 1
        adducts[md.get('precursor type')] += 1
        modes[md.get('ionization mode')] += 1
        inst[md.get('instrument type')] += 1
        ms[md.get('ms level')] += 1
        lic[str(md.get('license'))] += 1
        srcl[md.get('source library')] += 1
        cm = {m['name'].lower(): m['value'] for m in r['compound'][0]['metaData']}
        nsmi += 'smiles' in cm
        ce = str(md.get('collision energy'))
        cecnt[ce[:20]] += 1
    print('smiles in compound.metaData:', nsmi)
    print('adducts', adducts.most_common(25)); print('modes', modes); print('inst', inst.most_common(8)); print('ms', ms)
    print('licence', lic.most_common(5)); print('source library top', srcl.most_common(8)); print('ce', cecnt.most_common(8))
    print('meta names', names.most_common(40))
    print('record keys: library =', json.dumps(data[0]['library'])[:400])
    print('spectrum example', data[0]['spectrum'][:120])
