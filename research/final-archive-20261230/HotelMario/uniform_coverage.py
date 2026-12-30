from global_full import ALL,evalfull,L
import numpy as np,json
from collections import Counter
keys=[k for k,_ in L.items()];indices={k:np.array([i for i,(g,f,c)in enumerate(ALL)if g==k])for k in keys}
def result(y,h):
 ma=evalfull(y,h);bad={}
 for k,ix in indices.items():
  n=int((ma[ix]>=0).sum());nall=len(ix)
  if n<nall:
   bad[k]=dict(count=n,all=nall,text=L[k]['text'],miss=[ALL[i][1][0]['first']for i in ix if ma[i]<0],deficits=[int(ma[i])for i in ix if ma[i]<0])
 return dict(top=y,height=h,bottom=y+h,total=int((ma>=0).sum()),zero=sum(x['count']==0 for x in bad.values()),below_75=sum(x['count']/x['all']<.75 for x in bad.values()),minratio=min((x['count']/x['all'] for x in bad.values()),default=1),bad=bad)
options=[]
for h in range(26,51,2):
 for y in range(190,261-h):
  options.append(result(y,h))
options.sort(key=lambda q:(q['zero'],-q['minratio'],q['below_75'],-q['total'],q['height'],-q['bottom']))
for y,h in [(212,30),(222,30),(230,30),(214,36),(220,36),(224,36),(185,48),(190,42),(205,34)]:
 q=result(y,h);print(y,h,'total',q['total'],'zero',q['zero'],'below_75',q['below_75'],'worst',round(q['minratio'],3),'bad',[(k,x['count'],x['all'],min(x['deficits']))for k,x in q['bad'].items()])
print('BEST H<=36 bottom>=242',[(x['top'],x['height'],x['total'],x['zero'],x['below_75'],x['minratio'])for x in options if x['height']<=36 and x['bottom']>=242][:12])
print('BEST H<=40',[(x['top'],x['height'],x['total'],x['zero'],x['below_75'],x['minratio'])for x in options if x['height']<=40][:12])
from thin_fit import WORK
(WORK/'uniform_coverage_options.json').write_text(json.dumps(options,ensure_ascii=False,indent=1),encoding='utf8')
