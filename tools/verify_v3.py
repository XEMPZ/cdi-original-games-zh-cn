"""Validate a v3 original/translated raw CD-i disc pair without exporting original media."""
from pathlib import Path
import argparse, collections, hashlib, json
import numpy as np
from public_cdi import open_image, verify_sector
ROOT=Path(__file__).resolve().parents[1]

def verify(game, original, patched):
    row=json.loads((ROOT/'images-v3.json').read_text('utf-8'))[game]
    a,ash=open_image(original,row['original_sha256']); b,bsh=open_image(patched,row['target_sha256'])
    if a.shape!=b.shape or len(a)!=row['sectors']:
        raise ValueError('Sector count mismatch')
    h=[hashlib.sha256() for _ in range(4)]
    count=changes=head_changes=audio_changes=0
    forms=collections.Counter(); errors=[]
    for off in range(0,len(a),1024):
        x,y=a[off:off+1024],b[off:off+1024]
        xa,ya=(x[:,18]&4)!=0,(y[:,18]&4)!=0
        diff=np.any(x!=y,axis=1)
        count+=int(xa.sum()); changes+=int(diff.sum())
        head_changes+=int(np.any(x[:,:24]!=y[:,:24],axis=1).sum())
        audio_changes+=int(((xa!=ya)|(xa&diff)).sum())
        h[0].update(x[:,:24].tobytes()); h[1].update(y[:,:24].tobytes())
        h[2].update(x[xa].tobytes()); h[3].update(y[ya].tobytes())
        for j in np.flatnonzero(diff):
            raw=y[j].tobytes()
            forms['audio' if raw[18]&4 else ('form2' if raw[18]&32 else 'form1')]+=1
            if not raw[18]&4:
                err=verify_sector(raw)
                if err: errors.append([off+int(j),err])
    result=dict(original_sha256=ash,target_sha256=bsh,sectors=len(a),audio_sectors=count,
                changed_sectors=changes,header_changed_sectors=head_changes,audio_differences=audio_changes,
                original_header_sha256=h[0].hexdigest(),target_header_sha256=h[1].hexdigest(),
                original_audio_sha256=h[2].hexdigest(),target_audio_sha256=h[3].hexdigest(),
                changed_forms=dict(forms),edc_ecc_errors=errors)
    result['valid']=all(row[k]==v for k,v in result.items()) and not errors and not audio_changes
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--game',choices=['hotel','link','wand','za'],required=True)
    ap.add_argument('--original',required=True); ap.add_argument('--patched',required=True)
    ap.add_argument('--out',type=Path,help='Optional JSON report path; never overwrite existing file')
    a=ap.parse_args(); out=verify(a.game,a.original,a.patched)
    t=json.dumps(out,indent=2)+'\n'; print(t,end='')
    if a.out:
        with a.out.open('x',encoding='utf-8') as f:f.write(t)
    raise SystemExit(0 if out['valid'] else 1)
