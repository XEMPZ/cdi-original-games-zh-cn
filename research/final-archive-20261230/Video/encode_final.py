from pathlib import Path as P
import subprocess as sp,json,wave,hashlib,csv,os
import numpy as np
from PIL import Image,ImageDraw
ROOT=P(__file__).resolve().parent
D=P(r'SCRATCH/DOT_CDI_CAPTURE_20261230\hotel_r12_video\final_hotel_r12_uniform12_full_natural_360')
OUT=ROOT/'Hotel-Mario_zh-CN_r12_uniform12_full_发布演示.mp4'
FPS=50;SR=48000;NS=SR//FPS
EDL=[
 ('title',4775,4975,'汉化标题实录（实际出现在开场之后，前置短展示）'),
 ('opening',2200,5200,'完整原声中文字幕开场，再进入中文标题与单人模式'),
 ('hotel_intro',5425,6275,'选择新游戏，完整首关入场动画及卡片'),
 ('stage1',6525,9100,'首关真实走跳关门、实际清关及阶段转换'),
 ('stage2',9425,12050,'第二关启动、走跳敌人及真实清关'),
 ('stage3',12250,18000,'第三关真实操作、跳跃、楼层转换和关门；未通关'),
]
assert sum(b-a for _,a,b,_ in EDL)==15000
def sha(p):
 with P(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def probe(p):return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)],encoding='utf8'))
def vd(i):return f'{i//3000:02d}:{(i//50)%60:02d}:{i%50:02d}'
def output(cmd):
 print('run',cmd,flush=True);sp.run(cmd,check=True)
meta=json.loads((D/'capture_meta.json').read_text(encoding='utf8'))
assert meta['mode']=='final' and meta['exit_code']==0 and meta['disc']['bin_sha256']=='95c40854d74b68493201720ed31bb9e873ccba9713fc32f45f0a84cf9bdbaa19'
assert len(meta['primary'])==1,meta['primary']
src=P(meta['primary'][0]['path']);wav=D/'capture.wav'
assert meta['primary'][0]['width']==768 and meta['primary'][0]['height']==560
assert meta['primary'][0]['frames']>=18000
trace=(D/'replay_trace.txt').read_text(encoding='utf8')
assert 'H1.1' in trace and 'H1.2' in trace and 'H1.3' in trace and 'H1.1 V5 M0 X126,42 F0 A0 D0/10 S1' in trace and 'H1.2 V5 M0 X304,114 F2 A0 D0/10 S1' in trace,trace[-140:]
# Exact original stereo sample cuts. Compare independently recorded main-screen
# AVI PCM against MAME WAV; all retained audio is source material.
with wave.open(str(wav),'rb')as q:
 assert q.getnchannels()==2 and q.getframerate()==SR and q.getsampwidth()==2
 orig=q.readframes(q.getnframes())
assert len(orig)//4>=18000*NS
pcm=sp.check_output(['ffmpeg','-v','error','-i',str(src),'-map','0:a:0','-c:a','pcm_s16le','-f','s16le','pipe:1'])
la=min(len(pcm),len(orig))
same=pcm[:la]==orig[:la]
print('AVI PCM matches separate WAV',same,'sample counts',len(pcm)//4,len(orig)//4)
if not same:
 a=np.frombuffer(pcm[:la-la%4],'<i2').astype(np.float64);b=np.frombuffer(orig[:la-la%4],'<i2').astype(np.float64)
 corr=float(np.corrcoef(a[::8],b[::8])[0,1])
 assert corr>.99,('AVI independent WAV alignment',corr)
else:corr=1.0
master=D/'master_300s.wav'
with wave.open(str(master),'wb')as w:
 w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR)
 for _,a,b,_ in EDL:w.writeframes(orig[a*NS*4:b*NS*4])
assert wave.open(str(master),'rb').getnframes()==300*SR
# Select chronological native frames; separate title source clip reorders only
# the title (original game plays intro first). No artificial stills.
a0,b0=EDL[0][1:3]
select='+'.join(f'between(n\\,{a}\\,{b-1})'for _,a,b,_ in EDL[1:])
graph=f'[0:v]trim=start_frame={a0}:end_frame={b0},setpts=N/(50*TB)[title];[1:v]select={select},setpts=N/(50*TB)[body];[title][body]concat=n=2:v=1:a=0,scale=1440:1080:flags=neighbor:out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p[v]'
cmd=['ffmpeg','-hide_banner','-n','-filter_complex_threads','4','-i',str(src),'-i',str(src),'-i',str(master),'-filter_complex',graph,'-map','[v]','-map','2:a:0','-r','50','-frames:v','15000','-c:v','libx264','-preset','veryfast','-crf','18','-threads:v','6','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','224k','-movflags','+faststart','-metadata','title=马里奥酒店 CD-i 原版简体中文 r12_uniform12_full 游戏实录','-progress',str(ROOT/'encode.progress'),str(OUT)]
(ROOT/'encoder.json').write_text(json.dumps(cmd,ensure_ascii=False,indent=2),encoding='utf8')
with (ROOT/'encode.log').open('wb')as log:sp.run(cmd,check=True,stdout=log,stderr=sp.STDOUT)
j=probe(OUT)
v=next(x for x in j['streams']if x['codec_type']=='video')
au=next(x for x in j['streams']if x['codec_type']=='audio')
assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1440,1080,'50/1',15000)
assert float(j['format']['duration'])==300 and au['channels']==2 and au['sample_rate']=='48000'
# AAC mix verification against source PCM, per clip.
dec=sp.check_output(['ffmpeg','-v','error','-i',str(OUT),'-vn','-ac','2','-ar','48000','-f','s16le','pipe:1'])
data=np.frombuffer(dec,dtype='<i2').reshape(-1,2)
assert abs(len(data)-300*SR)<2048
clips=[];cur=0
for name,a,b,desc in EDL:
 count=b-a;af=np.frombuffer(orig[a*NS*4:b*NS*4],dtype='<i2').reshape(-1,2);df=data[cur*NS:min(len(data),(cur+count)*NS)]
 n=min(len(af),len(df));x=af[:n:8].astype(np.float64);y=df[:n:8].astype(np.float64)
 c=float(np.corrcoef(x.ravel(),y.ravel())[0,1])
 assert c>.97,(name,c)
 clips.append(dict(name=name,source_frames=[a,b],source_seconds=[a/FPS,b/FPS],source_pcm=[a*NS,b*NS],output_frames=[cur,cur+count],output_tc=[vd(cur),vd(cur+count)],description=desc,audio_correlation=c))
 cur+=count
j.update(sha256=sha(OUT),source=meta['disc'],raw_video_sha256=meta['primary'][0]['sha256'],raw_wav_sha256=meta['wav_sha256'],avi_wav_pcm_exact=same,avi_wav_corr=corr,clips=clips)
(ROOT/'video_verify.json').write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf8')
with (ROOT/'decode.log').open('wb')as f:
 sp.run(['ffmpeg','-v','info','-nostdin','-i',str(OUT),'-vf','blackdetect=d=1:pix_th=.1,freezedetect=n=-50dB:d=3','-af','volumedetect','-f','null','-'],stdout=f,stderr=sp.STDOUT,check=True)
# contact sheet uses actual decoded final video, every 10s.
import cv2
c=cv2.VideoCapture(str(OUT));times=list(range(0,300,10))+[298]
out=Image.new('RGB',(4*320,260*((len(times)+3)//4)),(15,15,15));dr=ImageDraw.Draw(out)
for i,t in enumerate(times):
 c.set(cv2.CAP_PROP_POS_MSEC,1000*t);ok,f=c.read();assert ok
 x=i%4*320;y=i//4*260
 out.paste(Image.fromarray(cv2.cvtColor(cv2.resize(f,(320,240),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB)),(x,y));dr.text((x+3,y+242),f'{t//60:02d}:{t%60:02d}',fill='white')
c.release();out.save(ROOT/'contact.jpg',quality=92)
(ROOT/'edl.json').write_text(json.dumps({'fps':FPS,'sample_rate':SR,'frames':15000,'clips':clips},ensure_ascii=False,indent=2),encoding='utf8')
print(OUT,OUT.stat().st_size,j['sha256'],j['format']['duration'],[(x['name'],x['audio_correlation'])for x in clips],flush=True)

