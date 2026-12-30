from global_full import ALL,L,masks,evalfull
from thin_fit import *
import sys,zlib
sys.path.insert(0,str(next(ROOT.glob('tools/07-form1*'))));import mode2_form1_checker as ecc
NAME='hotel_r11_uniform12_EXPERIMENTAL';target=WORK/(NAME+'.bin');t=np.memmap(target,'u1','r').reshape(-1,2352)
assert t.shape==old.shape==o.shape==(156100,2352) and np.array_equal(t[:,:24],old[:,:24])
audio=(o[:,18]&4)!=0;assert np.array_equal(t[audio],o[audio])
changed=np.flatnonzero(np.any(t!=old,axis=1));xp=np.frombuffer(zlib.decompress((WORK/(NAME+'.from_r10.xor')).read_bytes()),dtype=[('s','>u4'),('x','u1',(2352,))])
assert np.array_equal(changed,xp['s']) and np.array_equal(t[changed]^xp['x'],old[changed])
bad=[]
for i in changed:
 z=t[i].tobytes();assert z[18]&32 and not z[18]&4 and z[16:20]==z[20:24]
 if z[2348:]!=bytes(4) and ecc.crc32_edc_table(z[16:2348])!=int.from_bytes(z[2348:],'little'):bad.append(int(i))
assert not bad
# Both restored original English HUD ranges, + all prior source module untouched.
assert np.array_equal(t[2272:2330],old[2272:2330])
org=o[2272:2330,24:2072].tobytes();cur=t[2272:2330,24:2072].tobytes()
for a,b in [(0x15152,0x152ea),(0x155be,0x157d4)]:assert org[a:b]==cur[a:b]
ma=evalfull(201,40);frames=[]
for i,(k,f,_)in enumerate(ALL):
 r,ids,d,a,l=f;z=payload(t,ids);bb,ll=dec(z);assert not z[ll[-1]:].strip(b'\0')
 assert np.array_equal(bb[:201],a[:201]) and np.array_equal(bb[241:],a[241:])
 fit=ma[i]>=0;m=masks[k];expected=np.full((40,384),m[0,0],'u1')
 if fit:
  x=(384-m.shape[1])//2;expected[12:28,x:x+m.shape[1]]=m
 assert np.array_equal(bb[201:241],expected)
 frames.append(dict(id=k,first=r['first'],fit=bool(fit),same_black_rectangle=True,outside_pixels_changed=0,original_capacity=len(d),used=ll[-1],margin=len(d)-ll[-1]))
assert len(frames)==1347 and sum(x['fit']for x in frames)==1338
with (WORK/'uniform12_independent_pixel_audit.csv').open('w',encoding='utf-8-sig',newline='')as f:
 wr=csv.DictWriter(f,fieldnames=frames[0]);wr.writeheader();wr.writerows(frames)
report=dict(sha=hashlib.file_digest(target.open('rb'),'sha256').hexdigest(),source_r10_sha=hashlib.file_digest(R9.open('rb'),'sha256').hexdigest(),original_sha=hashlib.file_digest(ORIG.open('rb'),'sha256').hexdigest(),audio_sectors=int(audio.sum()),audio_sha=h(t[audio].tobytes()),same_audio=True,sector_count=len(t),all_24byte_headers_r10=True,form2_modified=len(changed),form1_modified=0,bad_edc=bad,patch_inverse_correct=True,all_frames=1347,successful_caption=1338,empty_identical_bar_frames=9,all_74_lines_have_caption=True,zero_pixels_outside_bar=True,frame_min_margin=min(r['margin']for r in frames),uniform_rect=[0,201,384,40],uniform_font='Fusion Pixel 12px',other_ui_unchanged=True)
(WORK/'uniform12_verified.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(report)
