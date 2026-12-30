from global_full import ALL,L,masks,evalfull
from thin_fit import *
import re,shutil,sys,zlib,struct
sys.path.insert(0,str(next(ROOT.glob('tools/07-form1*'))));import mode2_form1_checker as ecc
W=WORK
name='hotel_r12_uniform12_full';target=W/(name+'.bin');base=W/'hotel_r11_uniform12_EXPERIMENTAL.bin'
assert not target.exists()
hold={34512:34519,69577:69569,69585:69592,85732:85724,85739:85724,140075:140069,140084:140069,140090:140069,103056:102890}
fs=json.loads((A/'hotel_files.json').read_text('utf8'));clips={}
for line in (ROOT.parent/'汉化技术报告/artifacts/hotel/index.txt').read_text('utf8').splitlines():
 m=re.match(r'voices/(.+)\.wav: (\S+) ch15 sectors (\d+)-(\d+)',line)
 if m:clips[m[1]]=(m[2],int(m[3]),int(m[4]))
records=[];changes={}
for k,f,_ in ALL:
 r,ids,d,a,li=f;i=int(r['first'])
 if i not in hold:continue
 j=hold[i];rr=next(x for x in rows if int(x['first'])==j);assert r['file']==rr['file']
 dd=payload(o,list(map(int,rr['LSNs'].split())));p,pl=dec(dd)
 bb=p.copy()
 if i==103056:bb=a.copy();bb[21:30]=p[21:30]
 m=masks[k];band=np.full((40,384),m[0,0],'u1');cx=(384-m.shape[1])//2;band[12:28,cx:cx+m.shape[1]]=m
 bb[201:241]=band
 zz=enc(bb);assert len(zz)<=len(d),(i,len(zz),len(d));zz=zz.ljust(len(d),b'\0');assert np.array_equal(dec(zz)[0],bb)
 for n,s in enumerate(ids):changes[s]=zz[n*2324:(n+1)*2324]
 cv=next(x for x in cov if x['id']==k);nm,st,en=clips[cv['clip']];start=fs[nm][0]+st
 pal=np.asarray(o[start+24,24:24+384]).reshape(128,3).astype('i2')
 diff=bb!=a;diff[201:241]=False
 rgb=np.abs(pal[bb]-pal[a]);rgb[201:241]=0
 rec=dict(id=k,lsn=i,donor=j,shift_sec=(j-i)/75,mode='9 real source rows (21:30)' if i==103056 else 'same-shot real frame hold',outside_pixels=int(diff.sum()),outside_fraction=float(diff.sum()/(384*240)),rgb_mae=float(rgb.sum()/(384*240*3)),rgb_max=int(rgb.max()),new_used=len(enc(bb)),capacity=len(d))
 records.append(rec)
 if i==103056:
  ims=[Image.fromarray(pal[x].astype('u1')) for x in [a,bb]];res=Image.new('RGB',(768,280));res.paste(ims[0],(0,0));res.paste(ims[1],(384,0));res.save(W/'H42_exact_local_rows_preview.png')
 print(rec,flush=True)
shutil.copyfile(base,target)
with target.open('r+b')as fh:
 for s,p in changes.items():
  raw=bytearray(o[s].tobytes());raw[24:2348]=p
  raw[2348:2352]=ecc.crc32_edc_table(raw[16:2348]).to_bytes(4,'little')
  fh.seek(s*2352);fh.write(raw)
target.with_suffix('.cue').write_text('FILE "'+target.name+'" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n',encoding='ascii')
t=np.memmap(target,'u1','r').reshape(-1,2352)
assert np.array_equal(t[:,:24],old[:,:24]);audio=(o[:,18]&4)!=0;assert np.array_equal(t[audio],o[audio])
ch=np.flatnonzero(np.any(t!=old,axis=1));patch=bytearray()
for s in ch:
 raw=t[s].tobytes();assert raw[18]&32 and not raw[18]&4;assert raw[2348:]==bytes(4) or ecc.crc32_edc_table(raw[16:2348])==int.from_bytes(raw[2348:],'little')
 patch.extend(struct.pack('>I',s)+np.bitwise_xor(old[s],t[s]).tobytes())
target.with_suffix('.from_r10.xor').write_bytes(zlib.compress(patch,6))
count=0
for k,f,_ in ALL:
 r,ids,d,a,li=f;i=int(r['first']);m=masks[k];band=np.full((40,384),m[0,0],'u1');cx=(384-m.shape[1])//2;band[12:28,cx:cx+m.shape[1]]=m
 bb,ll=dec(payload(t,ids));assert np.array_equal(bb[201:241],band)
 if i not in hold:assert np.array_equal(bb[:201],a[:201]) and np.array_equal(bb[241:],a[241:])
 count+=1
assert count==1347
rep=dict(sha=hashlib.file_digest(target.open('rb'),'sha256').hexdigest(),frames=count,subtitles='1347/1347',audio_sectors=int(audio.sum()),headers_identical=True,sector_count=len(t),changed_form2=len(ch),held_frames=records,edc_errors=0,full_canvas=[0,201,384,40],font='Fusion Pixel 12px')
(W/'uniform12_full_static.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf8');print(rep,flush=True)
