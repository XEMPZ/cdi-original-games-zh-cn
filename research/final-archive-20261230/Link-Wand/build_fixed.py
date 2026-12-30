from fixed_feasibility import *
D=N/'r9fixed';D.mkdir(exist_ok=True)
G=tuple(json.loads((N/'fixed_rect_fine.json').read_text('utf8'))['winner']);assert G==(0,202,384,232)
def build_fixed(g):
 p=base(g);C=np.memmap(p,'u1','r').reshape(-1,2352);u={};frames=[];templates={};routes=collections.Counter();total=0;maxused=0;minslack=999999;worst=None
 for gg,r,ls,d,a,l,m,fg,bg,t,old in allframes(g):
  z=fixed_slot(d,a,l,m,bg,G,True);assert z is not None,(g,r['first']);cand,info=z
  aa,ll=dec(cand,len(a));x,y=info['x'],info['y'];h,w=m.shape
  mask_full=np.full((G[3]-G[1],G[2]-G[0]),bg,dtype='u1');mask_full[y-G[1]:y-G[1]+h,x-G[0]:x-G[0]+w]=m
  assert np.array_equal(aa[G[1]:G[3],G[0]:G[2]],mask_full)
  mx=np.zeros(a.shape,bool);mx[G[1]:G[3],G[0]:G[2]]=True;assert np.array_equal(aa[~mx],a[~mx])
  key=r['cue'];templ=dict(text=old['wrapped'].replace('|',''),wrapped=t,size=12,x=x,y=y,fg=fg,bg=bg,shape=list(m.shape),sha=sha(m.tobytes()),rect=list(G))
  if key in templates:assert templ==templates[key]
  else:templates[key]=templ
  for j,k in enumerate(ls):
   q=cand[j*2048:(j+1)*2048];os=C[k].tobytes();assert not os[18]&36 and k not in u
   if q!=os[24:2072]:u[k]=fixed(os[:24]+q+os[2072:])
  slack=len(d)-int(ll[-1])
  if slack<minslack:minslack=slack;worst=r['first']
  routes[info['route']]+=1;total+=info['changed_pixels'];maxused=max(maxused,int(ll[-1]))
  frames.append(dict(id=key,first=int(r['first']),last=int(r['last']),LSNs=r['LSNs'],size=12,rect=str(G),height=len(a),wrapped=t,route=info['route'],used=int(ll[-1]),capacity=len(d),changed_pixels=info['changed_pixels'],target_sha=sha(cand),source_sha=sha(d)))
 dst=D/f'{g}_r9fixed.bin';assert not dst.exists()
 with p.open('rb')as f,dst.open('xb')as o:shutil.copyfileobj(f,o,4<<20)
 with dst.open('r+b')as f:
  for k,raw in sorted(u.items()):f.seek(k*2352);f.write(raw)
 dst.with_suffix('.cue').write_text(f'FILE "{dst.name}" BINARY\n  TRACK 01 CDI/2352\n    INDEX 01 00:00:00\n','ascii')
 A=np.memmap(dst,'u1','r').reshape(-1,2352)
 for r in frames:
  assert sha(b''.join(payload(A,int(k))for k in r['LSNs'].split()))==r['target_sha']
 write_csv('r9fixed/'+g+'_frames.csv',frames);write_json('r9fixed/'+g+'_templates.json',templates)
 stat=dict(game=g,base_sha=fsha(p),target_sha=fsha(dst),geometry=G,frames=len(frames),lines=len(templates),changed_sectors=len(u),all_readback_exact=True,all_outside_fixed_frame_identical=True,all_same_bg_frame=True,encoding_routes=dict(routes),total_changed_pixels=total,max_used=maxused,min_slack=minslack,worst_slot=worst)
 write_json('r9fixed/'+g+'_build.json',stat);print(g,stat,flush=True)
for g in ('link','wand'):build_fixed(g)
