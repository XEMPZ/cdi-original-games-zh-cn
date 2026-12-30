from build_fusion import *
import ast, itertools
def fixed_slot(d,a,l,m,bg,geom,verify=False):
 left,lo,right,hi=geom
 if hi>len(a):return None
 mh,mw=m.shape;x=(384-mw)//2;y=lo+(hi-lo-mh)//2
 assert left<=x and x+mw<=right and lo<=y and y+mh<=hi
 aa=a.copy();aa[lo:hi,left:right]=bg;aa[y:y+mh,x:x+mw]=m
 # Encode only rectangle's rows; if tight, losslessly reencode wider range without changing pixels.
 tail=d[l[-1]:]
 for route,(u,v) in enumerate(((lo,hi),(max(0,lo-5),min(len(a),hi+5)),(0,len(a)))):
  z=enc(aa[u:v])
  if len(a)<240:
   if len(z)>l[v]-l[u]:continue
   try:z=fill(z,l[v]-l[u])
   except AssertionError:continue
   cand=d[:l[u]]+z+d[l[v]:]
  else:
   nw=d[:l[u]]+z+d[l[v]:l[-1]]+tail.rstrip(b'\0')
   if len(nw)>len(d):continue
   cand=nw.ljust(len(d),b'\0')
  if len(cand)!=len(d):continue
  if verify:
   a2,ll=dec(cand,len(a));assert np.array_equal(a2,aa)
   return cand,dict(x=x,y=y,route=route,used=int(ll[-1]),changed_pixels=int(np.count_nonzero(a2!=a)),rect=geom)
  return True
 return None
def allframes(g):
 orig,_=orig_and_base(g);B=np.memmap(orig,'u1','r').reshape(-1,2352)
 oldr={int(x['first']):x for x in rows(N/(g+'_r8fusion_frames.csv'))}
 for r,text,h,fg,bg,expected in get_frames(g):
  ls=list(map(int,r['LSNs'].split()));d=b''.join(payload(B,k)for k in ls);assert sha(d)==r['source_sha']
  a,l=dec(d,h);m,t=pixel(text,fg,bg)
  yield g,r,ls,d,a,l,m,fg,bg,t,oldr[int(r['first'])]
def candidates():
 # Fixed width covers all actual templates, fixed height minimal 18.
 for h in range(18,35,2):
  for w in (344,352,360,368,376,384):
   for hi in (232,234,236,230,228,226):
    lo=hi-h;x=(384-w)//2
    yield (x,lo,x+w,hi)
def main():
 # Focus feasibility screening on every prior expanded-band frame, then validate all 8798.
 hard=[]
 for g in ('link','wand'):
  for r in allframes(g):
   if r[-1]['minimal']=='False' or len(r[4])<240:hard.append(r)
 print('hard',len(hard),flush=True)
 trial=[];winner=None
 for c in candidates():
  fails=[]
  for g,r,ls,d,a,l,m,fg,bg,t,old in hard:
   if fixed_slot(d,a,l,m,bg,c) is None:fails.append((g,r['first']))
  trial.append(dict(rect=c,hard_fails=len(fails),fail_examples=fails[:5]))
  if fails:continue
  print('hard pass',c,flush=True)
  failure=[]
  for g in ('link','wand'):
   for g,r,ls,d,a,l,m,fg,bg,t,old in allframes(g):
    if fixed_slot(d,a,l,m,bg,c)is None:failure.append((g,r['first']))
  trial[-1]['full_fails']=len(failure);trial[-1]['full_fail_examples']=failure[:20]
  print('full',c,len(failure),flush=True)
  if not failure:winner=c;break
 write_json('fixed_rect_feasibility.json',dict(winner=winner,trial=trial))
 print('WINNER',winner,'tested',len(trial),flush=True)
if __name__=='__main__':main()
