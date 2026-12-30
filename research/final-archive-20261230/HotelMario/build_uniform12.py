from global_full import ALL,L,masks,evalfull
from thin_fit import *
import shutil,struct,zlib
TOP=201;HT=40;CX=0;WIDTH=384
NAME='hotel_r11_uniform12_EXPERIMENTAL';dst=WORK/(NAME+'.bin');cue=dst.with_suffix('.cue')
assert not dst.exists()
changes={};reports=[];expected={}
for k,fr,cost in ALL:
 r,ids,d,a,l=fr;m=masks[k];fg,bg=int(r['fg']),int(r['bg'])
 band=np.full((HT,384),bg,'u1');cx=(384-m.shape[1])//2;cy=(HT-16)//2;band[cy:cy+16,cx:cx+m.shape[1]]=m
 new=d[:l[TOP]]+enc(band)+d[l[TOP+HT]:l[-1]];n=len(new);fit=n<=len(d)
 if not fit:
  # Preserve the exact same backdrop rectangle through missing-slot frames.
  # Text cannot fit; blank box avoids a rectangular flash; no partial/wrong words.
  band[:]=bg
  new=d[:l[TOP]]+enc(band)+d[l[TOP+HT]:l[-1]]
  assert len(new)<=len(d)
 q=new.ljust(len(d),b'\0');expected_a=a.copy();expected_a[TOP:TOP+HT]=band
 out,ll=dec(q);assert np.array_equal(expected_a,out) and ll[-1]==len(new)
 assert np.array_equal(out[:TOP],a[:TOP]) and np.array_equal(out[TOP+HT:],a[TOP+HT:])
 for i,s in enumerate(ids):assert s not in changes;changes[s]=q[i*2324:(i+1)*2324]
 reports.append(dict(id=k,first=r['first'],last=r['last'],fit=fit,empty_same_box=not fit,source_capacity=len(d),attempt_used=n,actual_used=len(new),margin=len(d)-len(new),target_sha=h(q),width=384,height=HT,top=TOP,fontsize=12,font='fusion-pixel-12'))
 expected[r['first']]=fit
assert len(reports)==1347 and sum(r['fit']for r in reports)==1338
shutil.copyfile(R9,dst) # style_base.R9 is explicitly current r10 source, not old r9
patch=bytearray();form=collections.Counter()
with dst.open('r+b')as f:
 for k,p in sorted(changes.items()):
  raw=old[k].tobytes();assert not raw[18]&4 and (raw[18]&32)
  if raw[24:2348]==p:continue
  x=ct.create_string_buffer(raw[:24]+p+raw[2348:]);lib.fix(x);z=x.raw[:2352]
  assert raw[:24]==z[:24]
  f.seek(k*2352);f.write(z)
  patch.extend(struct.pack('>I',k)+np.bitwise_xor(old[k],np.frombuffer(z,'u1')).tobytes());form['form2']+=1
cue.write_text('FILE "'+dst.name+'" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n',encoding='ascii')
p=zlib.compress(patch,6);dst.with_suffix('.from_r10.xor').write_bytes(p)
with (WORK/'uniform12_frames.csv').open('w',encoding='utf-8-sig',newline='')as f:
 wr=csv.DictWriter(f,fieldnames=reports[0]);wr.writeheader();wr.writerows(reports)
# Actual contiguous missing display times from frame timeline. Adjacent slots are not necessarily uniform length.
all_by_file=collections.defaultdict(list)
for r in rows:all_by_file[r['file']].append(r)
for g in all_by_file.values():g.sort(key=lambda r:int(r['first']))
covout=[];gaps=[]
for k,v in L.items():
 frs=groups[k];rr=[r for r in reports if r['id']==k]
 assert len(frs)==len(rr);cnt=sum(r['fit']for r in rr)
 if cnt<len(rr):
  for _,grp in itertools.groupby(range(len(rr)),lambda i:rr[i]['fit']):
   ix=list(grp)
   if rr[ix[0]]['fit']:continue
   ff=frs[ix[0]][0];lf=frs[ix[-1]][0];following=next((g for g in all_by_file[lf['file']]if int(g['first'])>int(lf['first'])),None)
   # Frame displayed when complete. Gap estimated by subsequent frame completion (source sector timestamps).
   start=float(ff['end_sec']);end=float(following['end_sec']) if following else float(lf['end_sec'])+0.1
   gaps.append(dict(id=k,zh=v['text'],first_lsn=ff['first'],last_lsn=lf['last'],frames=len(ix),phase=('initial' if ix[0]==0 else 'terminal' if ix[-1]==len(rr)-1 else 'interior'),start_file_seconds=start,end_file_seconds=end,gap_duration=round(end-start,5),cue_total_frames=len(rr),cue_caption_frames=cnt))
 covout.append(dict(id=k,zh=v['text'],eligible=len(rr),burn=cnt,failed=len(rr)-cnt,ratio=round(cnt/len(rr),5),width=384,height=HT,top=TOP,font='fusion-pixel-12'))
with (WORK/'uniform12_coverage.csv').open('w',encoding='utf-8-sig',newline='')as f:
 wr=csv.DictWriter(f,fieldnames=covout[0]);wr.writeheader();wr.writerows(covout)
(WORK/'uniform12_gaps.json').write_text(json.dumps(gaps,ensure_ascii=False,indent=2),encoding='utf8')
print('BIN',hashlib.file_digest(dst.open('rb'),'sha256').hexdigest(),'XOR',h(p),'changed',dict(form),'GAPS',gaps,flush=True)
