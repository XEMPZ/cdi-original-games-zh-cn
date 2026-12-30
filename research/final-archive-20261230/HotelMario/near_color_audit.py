from global_full import ALL,evalfull,L,masks
from thin_fit import WORK,ROOT,A,o,groups,cov,enc,dec
import numpy as np,collections,re,json
fs=json.loads((A/'hotel_files.json').read_text('utf8'))
clips={}
for line in (ROOT.parent/'汉化技术报告/artifacts/hotel/index.txt').read_text('utf8').splitlines():
 m=re.match(r'voices/(.+)\.wav: (\S+) ch15 sectors (\d+)-(\d+)',line)
 if m:clips[m[1]]=(m[2],int(m[3]),int(m[4]))
def pal_for(k):
 c=next(x for x in cov if x['id']==k);nm,st,en=clips[c['clip']];return np.asarray(o[fs[nm][0]+st+24,24:24+384]).reshape(128,3).astype('i2')
def draw(k,f,y,h):
 r,ids,d,a,l=f;m=masks[k];a2=a.copy();a2[y:y+h]=m[0,0];cy=y+(h-16)//2;cx=(384-m.shape[1])//2;a2[cy:cy+16,cx:cx+m.shape[1]]=m
 return a2
def compress_near(a,cap,pal,y,h,fg,bg,key,threshold,pixcap,costcap):
 chunks=[enc(row[None,:])for row in a];used=sum(map(len,chunks))
 delta=np.abs(pal[:,None]-pal[None,:]);dist=delta.sum(2);mx=delta.max(2)
 allowed=[]
 for j,row in enumerate(a):
  if y<=j<y+h:continue
  edges=np.r_[0,np.flatnonzero(row[1:]!=row[:-1])+1,384]
  for lo,hi in zip(edges,edges[1:]):
   n=int(hi-lo);src=int(row[lo])
   if n>3 or src in [0,key,fg,bg]:continue
   for dst in set(([int(row[lo-1])]if lo else [])+([int(row[hi])]if hi<384 else [])):
    if dst in [0,key,fg,bg] or mx[src,dst]>threshold or not dist[src,dst] or dist[src,dst]>threshold*2:continue
    allowed.append((int(dist[src,dst])*n,int(dist[src,dst]),n,j,int(lo),int(hi),src,dst))
 allowed.sort();aa=a.copy();cost=0;changed=0;count=0
 for co,dd,n,j,lo,hi,src,dst in allowed:
  if cost+co>costcap or changed+n>pixcap:continue
  row=aa[j]
  if not np.all(row[lo:hi]==src):continue
  if not ((lo and row[lo-1]==dst)or (hi<384 and row[hi]==dst)):continue
  row[lo:hi]=dst;z=enc(row[None,:]);gain=len(chunks[j])-len(z)
  if gain<=0:row[lo:hi]=src;continue
  chunks[j]=z;used-=gain;cost+=co;changed+=n;count+=1
  if used<=cap:break
 diff=np.abs(pal[aa]-pal[a]);actualpix=int(np.any(diff,axis=2).sum());actualcost=int(diff.sum())
 return dict(ok=used<=cap,remaining_deficit=max(0,used-cap),eligible_run_pair_count=len(allowed),merge_count=count,pixels_changed=actualpix,total_RGB_L1=actualcost,max_channel_change=int(diff.max()),relative_pixels=actualpix/(384*280))
res=[]
for y,h in [(201,40),(206,36),(212,30)]:
 ma=evalfull(y,h)
 for i,v in enumerate(ma):
  if v>=0:continue
  k,f,c=ALL[i];r,ids,d,a,l=f;pal=pal_for(k);m=masks[k];aa=draw(k,f,y,h);fg,bg=int(r['fg']),int(r['bg']);key=int(a[100,0])
  out=compress_near(aa,len(d),pal,y,h,fg,bg,key,4,128,512)
  out.update(top=y,height=h,id=k,lsn=r['first'],initial_deficit=int(-v))
  res.append(out)
  print(y,h,k,r['first'],int(-v),out,flush=True)
(WORK/'near_color_audit.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf8')
