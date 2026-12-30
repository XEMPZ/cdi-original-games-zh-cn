from pathlib import Path
import json,hashlib,subprocess as sp,csv,statistics,collections
import numpy as np
ROOT=Path(__file__).resolve().parent;D=ROOT/'final_hotel_r12_uniform12_full_natural_360';out=ROOT/'Hotel-Mario_zh-CN_r12_uniform12_full_发布演示.mp4';meta=json.loads((D/'capture_meta.json').read_text('utf8'));j=json.loads((ROOT/'video_verify.json').read_text('utf8'));edl=json.loads((ROOT/'edl.json').read_text('utf8'))['clips']
src=Path(meta['primary'][0]['path']); assert meta['disc']['bin_sha256']=='95c40854d74b68493201720ed31bb9e873ccba9713fc32f45f0a84cf9bdbaa19'
# Independent source and final visual match at three frame numbers per segment; downsample
# both to a common display geometry. This checks the render was newly captured and edited as specified.
def frame(p,idx):
 q=sp.check_output(['ffmpeg','-v','error','-nostdin','-ss',f'{idx/50:.3f}','-i',str(p),'-frames:v','1','-vf','scale=192:144:flags=area,format=gray','-f','rawvideo','-pix_fmt','gray','pipe:1']);assert len(q)==192*144
 return np.frombuffer(q,dtype='u1').astype(np.float32)
samples=[]
for item in edl:
 a,b=item['source_frames'];u,v=item['output_frames'];assert b-a==v-u
 for n in [min(12,b-a-1),(b-a)//2,max(0,b-a-13)]:
  x=frame(src,a+n);y=frame(out,u+n);mae=float(np.abs(x-y).mean());corr=float(np.corrcoef(x,y)[0,1]) if min(x.std(),y.std())>1 else None
  samples.append(dict(clip=item['name'],source_frame=a+n,output_frame=u+n,mean_gray_abs_error=mae,correlation=corr))
  assert mae<12 and (corr is None or corr>0.985),(item['name'],n,mae,corr)
# Downsample every frame and hash. Dynamic motion evidence per section; title stills
# permitted only if the original naturally displays them, no freeze inserted.
with (ROOT/'framehash.log').open('wb') as f:
 sp.run(['ffmpeg','-hide_banner','-v','error','-nostdin','-i',str(out),'-an','-vf','scale=96:72:flags=area,format=gray','-f','framemd5','pipe:1'],stdout=f,check=True)
hashes=[x.rsplit(',',1)[-1].strip()for x in (ROOT/'framehash.log').read_text().splitlines()if x and not x.startswith('#')];assert len(hashes)==15000
motion=[]
for item in edl:
 a,b=item['output_frames'];hh=hashes[a:b];changes=sum(x!=y for x,y in zip(hh,hh[1:]));longest=max(len(list(g))for k,g in __import__('itertools').groupby(hh))
 motion.append(dict(name=item['name'],frames=len(hh),unique=len(set(hh)),changed_adjacent=changes,longest_identical_run_frames=longest))
 if item['name'] in ['opening','hotel_intro','stage1','stage2','stage3']:assert changes>len(hh)*.08,(item['name'],changes)
# Actual gameplay state trace is independent of rendered footage.
r9=Path(r'PROJECT_DATA\汉化游戏研究\CDI\原版汉化研究_20261227\DOT_CDI_HOTEL_VIDEO_R9_20261230\final_capture_trace.txt')
old=r9.read_text().splitlines();new=(D/'replay_trace.txt').read_text().splitlines()
prefix=0
for a,b in zip(old,new):
 if a!=b:break
 prefix+=1
report=dict(source_bin=meta['disc']['bin_sha256'],sample_visual_matches=samples,all_15000_frames_decoded=True,motion=motion,state_trace_total=len(new),previous_route_prefix_equal=prefix,r9_trace_exact=(old==new))
(ROOT/'visual_motion_qa.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False))


