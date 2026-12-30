from thin_fit import *
WOP=json.loads((WORK/'wording_options.json').read_text('utf8'));L=json.loads((WORK/'layout_fusion.json').read_text('utf8'));L['hotel12']=WOP['hotel12'][1];L['hotel13']=WOP['hotel13'][1]
ALL=[];masks={}
for k,v in L.items():
 fr=groups[k];m=glyph_mask(v['text'],int(fr[0][0]['fg']),int(fr[0][0]['bg']),'fusion');masks[k]=m
 # Fixed 16px base mask and full width rectangle; same for every frame of this cue.
 fixed=np.full((16,384),m[0,0],dtype='u1');x=(384-m.shape[1])//2;fixed[:,x:x+m.shape[1]]=m
 cost=len(enc(fixed))
 for f in fr:ALL.append((k,f,cost))
capacity=np.array([len(f[2])for k,f,cost in ALL]);lines=np.array([f[4]for k,f,cost in ALL]);cost=np.array([cost for k,f,cost in ALL]);used=lines[:,-1]
def evalfull(top,ht):
 margin=capacity-used+lines[:,top+ht]-lines[:,top]-cost-2*(ht-16)
 return margin
best=None;full=[];stats=[]
for ht in range(16,101,2):
 for top in range(max(140,260-ht-65),261-ht):
  ma=evalfull(top,ht);n=int((ma>=0).sum());rank=(n,-ht,top,min(ma));stats.append((n,ht,top,int(min(ma))))
  if best is None or rank>best[0]:best=(rank,ht,top,ma)
  if n==len(ALL):full.append((ht,top,int(min(ma))))
 if full:break
rank,ht,top,ma=best
print('FULL WIDTH SEARCH',len(stats),'best',rank,'height',ht,'top',top,'bottom',top+ht,'all feasible',len(full))
print('FAIL',[(ALL[i][0],ALL[i][1][0]['first'],int(v))for i,v in enumerate(ma) if v<0])
print('tightest',[(ALL[i][0],ALL[i][1][0]['first'],int(ma[i]))for i in np.argsort(ma)[:12]])
( WORK/'full_width_search.json').write_text(json.dumps(dict(candidate_count=len(stats),best=dict(width=384,height=ht,top=top,count=rank[0],eligible=len(ALL),minmargin=int(min(ma)),fail=[(ALL[i][0],ALL[i][1][0]['first'],int(v))for i,v in enumerate(ma) if v<0]),full=full,stats=stats),indent=1),encoding='utf8')
