import csv
import hashlib
import io
import re
from collections import Counter, defaultdict
from zipfile import ZipFile
from PIL import Image
from common import *

def main():
    with ZipFile(CONFIG['archive']) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(bad)
        names = archive.namelist()
        images = [n for n in names if n.endswith('.jpg')]
        rows = []
        dims = defaultdict(Counter)
        for name in images:
            with Image.open(io.BytesIO(archive.read(name))) as im:
                im.load()
                size = 'x'.join(str(n) for n in im.size)
            typ = 'map' if name.startswith('maps/') else 'uav' if name.endswith('_uav.jpg') else 'block'
            dims[typ][size] += 1
            m = re.fullmatch(r'(visloc_\d+_s\d+)/k(\d+)_uav.jpg', name)
            if m:
                st, k = m.group(1), int(m.group(2))
                assert name.replace('_uav.jpg','_block.jpg') in names and f'maps/{st}.jpg' in names
                rows.append(dict(set=st,k=k,uav=name,region=f'maps/{st}.jpg'))
        rows.sort(key=lambda r:(r['set'],r['k']))
        keys = [(r['set'],r['k']) for r in rows]
        counts = Counter(s for s,k in keys)
        assert keys == [(s,k) for s,n in sorted(counts.items()) for k in range(n)]
        with archive.open('samples.csv') as stream:
            labels = list(csv.DictReader(io.TextIOWrapper(stream)))
        assert sorted((r['set'],int(r['k'])) for r in labels)==keys
        with writing(ROOT/'results/evaluation/labels.csv') as f:
            out=csv.DictWriter(f,fieldnames=['set','k','map_x','map_y','split','flight'])
            out.writeheader()
            out.writerows({k:r[k] for k in out.fieldnames} for r in labels)
        save(ROOT/'results/full_inputs.json',rows)
        # Use early, middle and late flights. Select frames without inspecting labels or matches.
        scenes=sorted(counts)
        pilot=[]
        for st in (scenes[0],scenes[len(scenes)//2],scenes[-1]):
            pilot.extend([r for r in rows if r['set']==st][:8])
        if len(pilot)!=CONFIG['pilot_frames']:
            raise ValueError('pilot sampling mismatch')
        save(ROOT/'results/pilot_inputs.json',pilot)
        with open(CONFIG['archive'],'rb') as f:
            digest=hashlib.file_digest(f,'sha256').hexdigest()
        save(ROOT/'results/audit.json',dict(sha256=digest,frames=len(rows),segments=len(counts),
             transitions=len(rows)-len(counts),files=len(names),image_dimensions=dims,
             flights=len(set(r['flight'] for r in labels)),splits=Counter(r['split'] for r in labels),
             max_segment=max(counts.values()),pilot=len(pilot)))
        pulse('audit',len(rows))
if __name__=='__main__':
    main()
