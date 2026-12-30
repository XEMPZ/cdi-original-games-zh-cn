"""Portable CD-i raw-disc research and validation (read-only). No game data included."""
from pathlib import Path
import argparse, csv, hashlib, json, re, struct, collections, bisect, sys
import numpy as np
from rl7_tools import decode_rl7

ROOT=Path(__file__).resolve().parents[1]
GAMES={'hotel':'HotelMario','link':'Link-Faces-of-Evil','wand':'Wand-of-Gamelon'}
SECTOR=2352

def cfg(game):
    return json.loads((ROOT/'images.json').read_text('utf-8'))[game]

def records(game,name):
    return ROOT/'research'/GAMES[game]/name

def shab(b):return hashlib.sha256(b).hexdigest()

def shafile(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def resolve_image(p):
    p=Path(p)
    if p.suffix.lower()=='.cue':
        s=p.read_text('utf-8-sig');names=re.findall(r'^\s*FILE\s+"([^"]+)"\s+BINARY\s*$',s,re.I|re.M)
        if len(names)!=1 or not re.search(r'^\s*TRACK\s+01\s+(?:CDI|MODE2)/2352\s*$',s,re.I|re.M):
            raise ValueError('Expected a single BINARY file and CDI/2352 or MODE2/2352 track; provide raw BIN instead if CUE syntax differs.')
        p=p.parent/names[0]
    if p.stat().st_size%SECTOR:raise ValueError('File length is not a multiple of 2352 bytes.')
    return p

def open_image(p,expected=None):
    p=resolve_image(p);h=shafile(p)
    if expected and h!=expected:raise ValueError('SHA256 mismatch; use the exact manifest edition, do not force patch application.')
    return np.memmap(p,dtype='u1',mode='r').reshape(-1,SECTOR),h

def payload(m,k):
    z=m[k];return bytes(z[24:2348] if z[18]&0x20 else z[24:2072])

# CD-ROM mode-2 EDC and GF(2^8) parity. Derived from standard CD sector geometry.
EDC=[];FW=[];RV=[0]*256
for x in range(256):
    v=x
    for _ in range(8):v=(v>>1)^(0xd8018001 if v&1 else 0)
    EDC.append(v);f=(x<<1)^(0x11d if x&0x80 else 0);FW.append(f);RV[x^f]=x

def edc(z):
    v=0
    for x in z:v=(v>>8)^EDC[(v^x)&255]
    return v

def parity(source,major,minor,mult,inc):
    size=major*minor;out=bytearray(major*2)
    for i in range(major):
        k=(i//2)*mult+(i&1);a=b=0
        for _ in range(minor):
            x=source[k];k=(k+inc)%size;a=FW[a^x];b^=x
        u=RV[FW[a]^b];out[i]=u;out[i+major]=u^b
    return bytes(out)

def verify_sector(raw):
    if len(raw)!=SECTOR:return ['sector_length']
    if raw[15]!=2:return ['not_mode2']
    errors=[]
    if raw[16:20]!=raw[20:24]:errors.append('duplicate_subheader')
    f2=bool(raw[18]&32)
    if f2:
        # CD-i Form2 EDC is sometimes deliberately omitted (all zero);
        # original/candidate whole-disc hash separately authenticates the expected state.
        if raw[2348:]!=bytes(4) and edc(raw[16:2348])!=int.from_bytes(raw[2348:],'little'):errors.append('form2_edc')
        return errors
    if edc(raw[16:2072])!=int.from_bytes(raw[2072:2076],'little'):errors.append('form1_edc')
    z=bytes(4)+raw[16:]
    if parity(z[:2064],86,24,2,86)!=raw[2076:2248]:errors.append('form1_ecc_p')
    if parity(z[:2236],52,43,86,88)!=raw[2248:2352]:errors.append('form1_ecc_q')
    return errors

def extents(game):
    return sorted((a,a+n,name)for name,(a,n) in json.loads(records(game,'disc_extents.json').read_text('utf8')).items())

def locate(fs,starts,k):
    i=bisect.bisect_right(starts,k)-1
    return fs[i][2] if i>=0 and k<fs[i][1] else '<unmapped>'

def verify_images(game,original,patched):
    c=cfg(game);a,ash=open_image(original,c['original_sha256']);b,bsh=open_image(patched,c['target_sha256'])
    if a.shape!=b.shape or len(a)!=c['sectors']:raise ValueError('Sector count mismatch.')
    source_header=hashlib.sha256();target_header=hashlib.sha256();source_audio=hashlib.sha256();target_audio=hashlib.sha256();changed=0;audio_count=0;bad_audio=[];bad_integrity=[];header_changes=[];forms=collections.Counter();header_offsets=collections.Counter();changed_files=collections.Counter();fs=extents(game);starts=[r[0]for r in fs]
    for off in range(0,len(a),1024):
        x=a[off:off+1024];y=b[off:off+1024];oa=(x[:,18]&4)!=0;pa=(y[:,18]&4)!=0;audio_count+=int(oa.sum())
        source_header.update(x[:,:24].tobytes());target_header.update(y[:,:24].tobytes());source_audio.update(x[oa].tobytes());target_audio.update(y[pa].tobytes())
        diff=np.any(x!=y,axis=1);heads=x[:,:24]!=y[:,:24];
        bad_audio.extend((off+np.flatnonzero((oa!=pa)|(oa&diff))).tolist())
        for i in np.flatnonzero(np.any(heads,axis=1)):
            k=off+int(i);header_changes.append(k);header_offsets.update(np.flatnonzero(heads[i]).tolist())
        for i in np.flatnonzero(diff):
            k=off+int(i);changed+=1;changed_files[locate(fs,starts,k)]+=1;z=y[i].tobytes();forms['audio'if z[18]&4 else ('form2'if z[18]&32 else 'form1')]+=1
            if z[18]&4:continue
            err=verify_sector(z)
            if err:bad_integrity.append({'lsn':k,'errors':err})
    so,ta,sa,aa=source_header.hexdigest(),target_header.hexdigest(),source_audio.hexdigest(),target_audio.hexdigest()
    valid=(not bad_audio and not bad_integrity and audio_count==c['original_audio_sectors'] and so==c['original_header_sha256'] and ta==c['target_header_sha256'] and sa==aa==c['original_audio_sha256'])
    return dict(game=game,valid=valid,sectors=len(a),original_sha256=ash,target_sha256=bsh,original_header_sha256=so,target_header_sha256=ta,header_changed_sectors=len(header_changes),header_byte_offsets=dict(header_offsets),header_changed_lsn=header_changes,original_audio_sha256=sa,target_audio_sha256=aa,audio_sectors=audio_count,bad_audio=bad_audio,changed_sectors=changed,changed_forms=dict(forms),changed_files=dict(sorted(changed_files.items())),bad_integrity=bad_integrity)

def audio_inventory(game,original):
    c=cfg(game);a,h=open_image(original,c['original_sha256']);fs=extents(game);starts=[r[0]for r in fs];groups=collections.defaultdict(list)
    for k in np.flatnonzero(a[:,18]&4):
        k=int(k);fn,ch,sm,ci=map(int,a[k,16:20]);groups[(locate(fs,starts,k),fn,ch,ci)].append((k,sm))
    out=[]
    for (name,fn,ch,ci),rr in groups.items():
        start=0
        for n,(k,sm)in enumerate(rr):
            if not (sm&0x81) and n+1<len(rr):continue
            z=rr[start:n+1];start=n+1;lo,hi=z[0][0],z[-1][0]
            out.append(dict(game=game,file=name,file_no=fn,channel=ch,coding=f'{ci:02x}',start_LSN=lo,end_LSN=hi,num_audio_sectors=len(z),physical_span_seconds=round((hi-lo+1)/75,3),eor=bool(sm&1),eof=bool(sm&128)))
    assert sum(x['num_audio_sectors']for x in out)==c['original_audio_sectors']
    return out

def verify_frames(game,patched):
    a,h=open_image(patched,cfg(game)['target_sha256']);rows=list(csv.DictReader(records(game,'frame_slots.csv').open(encoding='utf-8-sig')));errs=[];counter=0
    for r in rows:
        ls=list(map(int,r['LSNs'].split()));d=b''.join(payload(a,k)for k in ls)
        if len(d)!=int(r['capacity']) or shab(d)!=r['expected_payload_sha256']:
            errs.append((r['id'],r['first'],'capacity_or_hash'));continue
        try:
            _,lines=decode_rl7(d,int(r['height']))
            if r['new_used'] and lines[-1]!=int(r['new_used']):errs.append((r['id'],r['first'],'decoder_end'))
            counter+=1
        except ValueError:errs.append((r['id'],r['first'],'decode'))
    return dict(game=game,target_sha256=h,slots=len(rows),decoded=counter,errors=errs,valid=not errs)

def verify_hotel_afx(original):
    a,h=open_image(original,cfg('hotel')['original_sha256']);index=json.loads(records('hotel','afx_exact_85banks.json').read_text('utf8'));fs={name:(lo,hi)for lo,hi,name in extents('hotel')};groups=0;slots=0;unique=set();errors=[]
    for lv,stages in index.items():
        ml,mh=fs[f'cdi_{lv}_av.map'];avlo,avhi=fs[f'{lv}_av.rtf'];m=b''.join(payload(a,k)for k in range(ml,mh));m=m[:int.from_bytes(m[4:8],'big')]
        if m[:2]!=b'\x4a\xfc':raise ValueError('Not expected OS9 map module')
        for st in stages:
            groups+=1;pos=0x50+((st['stage']-1)*8+5)*12;ch,q,u,v,rs=struct.unpack_from('>4HI',m,pos);endrs=struct.unpack_from('>4HI',m,pos+12)[-1]
            expected=avlo+rs;end=avlo+endrs;assert ch==15 and q==65535 and u!=65535 and v==65535
            if (expected,end,pos,ml)!=(st['bank_lsn'],st['next_record'],st['map_offset'],st['map_lsn']):errors.append((lv,st['stage'],'map'))
            tab=struct.unpack('>16I',payload(a,st['table_lsn'])[:64]);sizes=[end-(tab[i-1]if i else 0)for i,end in enumerate(tab)]
            if sizes!=[x['size']for x in st['items']]:errors.append((lv,st['stage'],'cumulative_table'))
            seq=[k for k in range(expected,end)if a[k,17]==15 and (a[k,18]&0x2e)==34]
            raw=b''.join(payload(a,k)for k in seq)[:tab[-1]];offset=0
            for item in st['items']:
                slots+=1;q=raw[offset:offset+item['size']];offset+=item['size'];hh=shab(q)
                if hh!=item['sha256']:errors.append((lv,st['stage'],item['id'],'hash'))
                if q:unique.add(hh)
    return dict(game='hotel',original_sha256=h,groups=groups,slot_count=slots,unique_nonempty_samples=len(unique),errors=errors,valid=not errors and groups==85 and len(unique)==42)

def main():
    ap=argparse.ArgumentParser(description=__doc__);sp=ap.add_subparsers(dest='cmd',required=True)
    for mode in ('verify','inventory','frames'):
        p=sp.add_parser(mode);p.add_argument('--game',choices=GAMES,required=True)
        if mode in ('verify','inventory'):p.add_argument('--original',required=True)
        if mode in ('verify','frames'):p.add_argument('--patched',required=True)
        p.add_argument('--out',type=Path,help='Optional JSON or inventory CSV output, no audio/frame payloads')
    p=sp.add_parser('hotel-afx');p.add_argument('--original',required=True);p.add_argument('--out',type=Path)
    args=ap.parse_args()
    if args.cmd=='verify':out=verify_images(args.game,args.original,args.patched)
    elif args.cmd=='inventory':out=audio_inventory(args.game,args.original)
    elif args.cmd=='frames':out=verify_frames(args.game,args.patched)
    else:out=verify_hotel_afx(args.original)
    if args.out:
        if isinstance(out,list)and args.out.suffix.lower()=='.csv':
            with args.out.open('x',encoding='utf-8-sig',newline='')as f:w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
        else:args.out.open('x',encoding='utf8').write(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'records':len(out),'audio_sectors':sum(x['num_audio_sectors']for x in out)}if isinstance(out,list)else out,ensure_ascii=False,indent=2))
    if isinstance(out,dict)and not out.get('valid',True):sys.exit(1)
if __name__=='__main__':main()

