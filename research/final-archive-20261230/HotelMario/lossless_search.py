from thin_fit import *
import time
WOP=json.loads((WORK/'wording_options.json').read_text('utf8'));L=json.loads((WORK/'layout_fusion.json').read_text('utf8'));L['hotel12']=WOP['hotel12'][1];L['hotel13']=WOP['hotel13'][1]
fs=json.loads((A/'hotel_files.json').read_text('utf8'))
clips={}
for line in (ROOT.parent/'汉化技术报告/artifacts/hotel/index.txt').read_text('utf8').splitlines():
 m=re.match(r'voices/(.+)\.wav: (\S+) ch15 sectors (\d+)-(\d+)',line)
 if m:clips[m[1]]=(m[2],int(m[3]),int(m[4]))
ALL=[];original_lines=[];canonical_lines=[];merged_lines=[];capacity=[];cost=[];gain=[];palmap={};exactpix=[]
for k,v in L.items():
 fr=groups[k];fg,bg=int(fr[0][0]['fg']),int(fr[0][0]['bg']);m=glyph_mask(v['text'],fg,bg,'fusion')
 # literal full width cost fixed per cue
 mm=np.full((16,384),bg,'u1');x=(384-m.shape[1])//2;mm[:,x:x+m.shape[1]]=m;c=len(enc(mm))
 covrow=next(x for x in cov if x['id']==k);nm,st,end=clips[covrow['clip']];pal=np.array(o[fs[nm][0]+st+24,24:24+384]).reshape(128,3)
 for f in fr:
  r,ids,d,a,l=f;canon=enc(a);aa,ll=dec(canon);assert np.array_equal(a,aa)
  # exact RGB equal merging. Exclude transparent index 0 plus observed border key and preserve subtitle FG/BG as-is.
  key=int(a[100,0]);mp=np.arange(128,dtype='u1');modes=set([0,key,fg,bg])
  vals={}
  for i,z in enumerate(pal):
   if i in modes:continue
   g=tuple(z);vals.setdefault(g,i);mp[i]=vals[g]
  b=mp[a];assert np.array_equal(pal[b],pal[a]) and np.array_equal(a==0,b==0) and np.array_equal(a==key,b==key)
  z=enc(b);bb,zz=dec(z);assert np.array_equal(b,bb)
  ALL.append((k,r['first'],key));original_lines.append(l);canonical_lines.append(ll);merged_lines.append(zz);capacity.append(len(d));cost.append(c);gain.append((l[-1]-ll[-1],ll[-1]-zz[-1]));exactpix.append(np.count_nonzero(a!=b))
O=np.array(original_lines);C=np.array(canonical_lines);M=np.array(merged_lines);CAP=np.array(capacity);COST=np.array(cost);G=np.array(gain)
print('EXACT Canonical gain',G[:,0].sum(),'frames',int((G[:,0]>0).sum()),'max',int(G[:,0].max()))
print('Exact identical RGB merge gain',G[:,1].sum(),'frames',int((G[:,1]>0).sum()),'max',int(G[:,1].max()),'changed indexes',sum(exactpix))
for arr,nm in [(O,'source'),(C,'canonical'),(M,'exactRGB')]:
 r=[]
 for ht in range(16,61,2):
  for y in range(198,261-ht):
   ma=CAP-arr[:,-1]+arr[:,y+ht]-arr[:,y]-COST-2*(ht-16)
   n=int((ma>=0).sum())
   r.append((n,ht,y,int(min(ma))))
 print(nm,'best 30px',sorted([x for x in r if x[1]==30],key=lambda x:(-x[0],-x[2]))[:5])
 print(nm,'best bottom end >=250 h<=36',sorted([x for x in r if x[1]+x[2]>=250 and x[1]<=36],key=lambda x:(-x[0],x[1],-x[2]))[:6])
 if nm=='exactRGB':
  (WORK/'lossless_search.json').write_text(json.dumps(dict(canonical_gain=int(G[:,0].sum()),canonical_frames=int((G[:,0]>0).sum()),rgb_gain=int(G[:,1].sum()),rgb_frames=int((G[:,1]>0).sum()),sameRGB_changed_indices=int(sum(exactpix)),stats=r),indent=1),encoding='utf8')
np.savez_compressed(WORK/'lossless_arrays.npz',original=O,canonical=C,merged=M,cap=CAP,cost=COST,gains=G)
