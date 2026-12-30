from build_fusion import *
from audit_r7 import verify_sector
import subprocess
for g in ('link','wand'):
 orig,_=orig_and_base(g);p=base(g);dst=N/'r9fixed'/f'{g}_r9fixed.bin'
 x=np.memmap(orig,'u1','r').reshape(-1,2352);c=np.memmap(p,'u1','r').reshape(-1,2352);a=np.memmap(dst,'u1','r').reshape(-1,2352)
 allow={int(k)for r in rows(N/'r9fixed'/(g+'_frames.csv'))for k in r['LSNs'].split()}
 maps={r['lsn']for r in json.loads((S/(g+'_map_bilingual_payload.json')).read_text('utf8'))['payload_sectors']}
 cards={k for r in json.loads((S/'r7a/card_qa.json').read_text('utf8'))['frames']for k in r['lsns']}if g=='wand'else set()
 assert not allow&(maps|cards)
 audio=0;chg=[];origchg=0;bad=[]
 for i in range(0,len(x),1024):
  b=x[i:i+1024];y=a[i:i+1024];z=c[i:i+1024];v=b[:,18]&4!=0
  audio+=int(v.sum());assert np.array_equal(b[:,:24],y[:,:24]);assert np.array_equal(b[v],y[v])
  for j in np.flatnonzero(np.any(b!=y,axis=1)):
   origchg+=1;err=verify_sector(y[j].tobytes())
   if err:bad.append((i+int(j),err))
  chg.extend((i+np.flatnonzero(np.any(z!=y,axis=1))).tolist())
 assert not bad and set(chg)<=allow and np.array_equal(a[sorted(maps)],c[sorted(maps)])
 if cards:assert np.array_equal(a[sorted(cards)],c[sorted(cards)])
 report=dict(original_sha=fsha(orig),base_sha=fsha(p),target_sha=fsha(dst),audio_sectors=audio,changed_from_base=len(chg),changed_from_original=origchg,all_audio_identical=True,all_sector_headers_identical=True,edc_ecc_errors=bad,all_edits_in_animation_only=True,map_sectors_unchanged=len(maps),time_card_sectors_unchanged=len(cards))
 write_json('r9fixed/'+g+'_independent_audit.json',report);print(g,report,flush=True)
 d=N/'r9fixed/patches'/g;d.mkdir(parents=True,exist_ok=True)
 for name,s,t in [('apply',orig,dst),('undo',dst,orig)]:
  q=d/(name+'.xdelta');subprocess.run(['xdelta3','-e','-1','-A','-s',str(s),str(t),str(q)],check=True)
  h=hashlib.sha256();pr=subprocess.Popen(['xdelta3','-d','-c','-s',str(s),str(q)],stdout=subprocess.PIPE)
  while z:=pr.stdout.read(4<<20):h.update(z)
  assert pr.wait()==0 and h.hexdigest()==fsha(t);print(g,name,q.stat().st_size,fsha(q),flush=True)

