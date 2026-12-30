from global_full import ALL,L,masks,evalfull
from thin_fit import *
a=evalfull(201,40);T=201;H=40
for i,ma in enumerate(a):
 if ma>=0:continue
 k,f,c=ALL[i];r,ids,d,p,li=f;m=masks[k];g=groups[k];ix=next(j for j,f2 in enumerate(g)if f2[0]['first']==r['first'])
 print('FAIL',k,r['first'],'capacity',len(d),'deficit',int(-ma))
 for j,fr in enumerate(g):
  if abs(j-ix)>6:continue
  rr,ids2,d2,p2,li2=fr
  band=np.full((H,384),m[0,0],'u1');x=(384-m.shape[1])//2;band[(H-16)//2:(H+16)//2,x:x+m.shape[1]]=m
  z=d2[:li2[T]]+enc(band)+d2[li2[T+H]:li2[-1]]
  diff=p2!=p;diff[T:T+H]=False
  print('  ',j-ix,rr['first'],'origcap',len(d2),'newlen',len(z),'fits',len(z)<=len(d),'diff pixels',int(diff.sum()),'source time shift',round((int(rr['first'])-int(r['first']))/75,3))
