from pathlib import Path
import numpy as np,json,sys
from PIL import Image
P=Path(__file__).resolve().parent
def frames(tag):
 d=P/tag/'runs'/tag/'snap'
 return {int(p.stem[-6:]):np.asarray(Image.open(p).convert('RGB')) for p in d.glob('npc_f*.png') if 8475<=int(p.stem[-6:])<=8800}
a=frames('trace2');b=frames(sys.argv[1])
# Outside full two-row caption band; compare 5 stationary animation frames per nearby 25-frame snapshot.
mask=np.ones((603,768),bool);mask[83+2*190:83+2*224]=False
out=[]
for f,im in b.items():
 candidates=[]
 for t,x in a.items():
  if abs(t-f)>75:continue
  bad=int(np.any(im!=x,2)[mask].sum());candidates.append((bad,t))
 if candidates:
  diff,t=min(candidates);out.append(dict(frame=f,baseline_frame=t,outside_pixel_diff=diff))
print(out);(P/sys.argv[1]/'outside_compare.json').write_text(json.dumps(out,indent=2))
