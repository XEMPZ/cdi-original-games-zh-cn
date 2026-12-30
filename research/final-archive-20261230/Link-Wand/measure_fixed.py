from build_fusion import *
import cv2
G=(0,202,384,232)
def lsn(word):
 if not word.isdigit()or word[-2:]!='02':return -1
 return (int(word[:2])*60+int(word[2:4]))*75+int(word[4:6])-150
def qa(g,cs,di,cols):
 source=json.loads((Q/'original_complete_scope.json').read_text('utf8'))[g]['groups'][g+'_'+str(cs)]
 tmpl=json.loads((N/'r9fixed'/(g+'_templates.json')).read_text('utf8'));stats=collections.defaultdict(list)
 for x in rows(N/'r9fixed'/(g+'_frames.csv')):stats[x['id']].append((int(x['first']),int(x['last'])))
 log=(di/'mame.stdout.txt').read_text('utf8',errors='replace')
 trace=[x for x in csv.reader((di/'frame.csv').open())if len(x)>=cols[1]]
 hits=[int(x[0])for x in trace if any(source['start']<=lsn(q)<=source['end']+16 for q in x[cols[0]:cols[1]])];assert hits
 snaps=[]
 for f in sorted((di/'snap').glob('f*.png')):
  n=int(f.stem[1:])
  if hits[0]-30<=n<=hits[-1]+50:
   a=np.asarray(Image.open(f).convert('L'))[87:567:2,::2]
   snaps.append((n,f,a[G[1]:G[3],G[0]:G[2]]))
 out=[]
 for key in source['ledger_ids']:
  if key not in tmpl:continue
  t=tmpl[key];m,_=pixel(t['text'],t['fg'],t['bg']);assert sha(m.tobytes())==t['sha'] and tuple(t['rect'])==G
  full=np.zeros((G[3]-G[1],G[2]-G[0]),bool);y=t['y']-G[1];x=t['x']-G[0];h,w=m.shape;full[y:y+h,x:x+w]=m==t['fg']
  # Compare all 11,520 pixels of fixed band with exact expected glyphs/background; no per-line box tolerated.
  scores=[]
  for n,f,a in snaps:
   sc=float(np.mean((a>100)==full))
   black=bool(np.max(a[~full])<100);white=bool(np.min(a[full])>100)
   scores.append((sc,black and white,n,str(f.relative_to(N))))
  best=max(scores);lo,hi=min(a for a,b in stats[key]),max(b for a,b in stats[key]);cdhit=[int(x[0])for x in trace if any(lo<=lsn(q)<=hi for q in x[cols[0]:cols[1]])]
  exact=sum(s[0]==1.0 and s[1]for s in scores)
  assert exact>0 and cdhit,(g,key,best)
  out.append(dict(id=key,text=t['text'],cs=cs,score=best[0],full_band_exact=best[1],matched_screenshots=exact,frame=best[2],path=best[3],CDIC_hits=len(cdhit),rect=G,font=12))
 speed=(re.findall(r'Average speed: ([\d.]+)%',log)or[None])[-1]
 res=dict(game=g,cs=cs,actual_speed=speed,trace_frames=len(trace),read_hit_frames=len(hits),matched=len(out),rows=out);print(g,cs,len(out),speed,flush=True);return res
if __name__=='__main__':
 a=[qa(g,54 if g=='link'else 51,N/'r9fixed/qa_intro'/g/'runs/intro',(2,4))for g in ('link','wand')]+[qa(g,c,N/'r9fixed/qa_selected'/g/('cs'+str(c))/'runs/clip',(3,5))for g,c in [('link',57),('wand',30)]]
 assert sum(x['matched']for x in a)==51
 write_json('r9fixed/dynamic_full_band_qa.json',a)
 picks=[]
 for r in a:
  z=sorted(r['rows'],key=lambda x:len(x['text']))
  for q in (z[0],z[-1]):picks.append((r['game'],q))
 ss=Image.new('RGB',(1536,((len(picks)+1)//2)*300),(28,28,28));dd=ImageDraw.Draw(ss)
 for i,(g,z)in enumerate(picks):
  p=Image.open(N/z['path']).convert('RGB');x=i%2*768;y=i//2*300;ss.paste(p.crop((0,290,768,567)),(x,y));dd.text((x+5,y+280),g+' '+z['id']+' fixed 384x30 / fusion12',fill='white')
 ss.save(N/'r9fixed/actual_fixed_band_contact.png')
