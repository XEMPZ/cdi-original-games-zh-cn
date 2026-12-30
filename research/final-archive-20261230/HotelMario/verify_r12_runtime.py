from pathlib import Path
from PIL import Image
import numpy as np,json,re
W=Path(__file__).resolve().parent
out=[]
for tag in ['h1','h3','h4','h5','h8','h42_fast']:
 a,b=(W/'H42_base',W/'H42_r12_full')if tag=='h42_fast'else (W/('r12_1x_'+tag+'_base'),W/('r12_1x_'+tag+'_new'))
 if not (a/'meta.json').exists() or not (b/'meta.json').exists():continue
 trace=(a/'trace').read_bytes()==(b/'trace').read_bytes();cdic=(a/'frame.csv').read_bytes()==(b/'frame.csv').read_bytes()
 pa={x.name:x for x in (a/'snap').glob('*.png')};pb={x.name:x for x in (b/'snap').glob('*.png')}
 assert set(pa)==set(pb)
 dif=[]
 for p in sorted(pa):
  x=np.array(Image.open(pa[p]));y=np.array(Image.open(pb[p]));d=np.any(x!=y,axis=2)
  if d.any():dif.append(dict(file=p,pixels=int(d.sum()),ymin=int(np.where(d)[0].min()),ymax=int(np.where(d)[0].max())))
 if dif:
  first=dif[0]['file'];last=dif[-1]['file'];mid=dif[len(dif)//2]['file']
  sheet=Image.new('RGB',(768*2,603*3))
  for j,p in enumerate([first,mid,last]):
   sheet.paste(Image.open(pa[p]).convert('RGB'),(0,j*603));sheet.paste(Image.open(pb[p]).convert('RGB'),(768,j*603))
  sheet.thumbnail((1152,1357));sheet.save(W/('r12_runtime_'+tag+'_compare.png'))
 st=dict(test=tag,trace_equal=trace,cdic_equal=cdic,frames=len(pa),changed_fields=len(dif),changed_timeline=dif,log_new=(b/'mame.log').read_text('utf8',errors='replace').splitlines()[-5:],exit_new=json.loads((b/'meta.json').read_text('utf8'))['exit'])
 print(tag,trace,cdic,len(pa),len(dif),dif[:1],dif[-1:],st['log_new'],flush=True);out.append(st)
(W/'uniform12_full_runtime_verify.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
