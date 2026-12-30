import csv,json,pathlib,os,sys,time
import numpy as np
from scipy.signal import butter,sosfiltfilt
O=pathlib.Path.cwd();P=pathlib.Path((O/'project.txt').read_text(encoding='utf-8-sig').strip())
sys.path.insert(0,str(O/'deps'))
dll=os.add_dll_directory(str(O/'deps/sherpa_onnx/lib'))
import sherpa_onnx as sh
M=O/'model'
def f(glob):return str(next(M.glob(glob)))
cfg=dict(tokens=str(M/'tokens.txt'),num_threads=3,provider='cpu',sample_rate=16000,feature_dim=80,enable_endpoint_detection=False)
recognizers=dict(ctc=sh.OnlineRecognizer.from_zipformer2_ctc(model=f('ctc*.onnx'),decoding_method='greedy_search',**cfg),rnnt=sh.OnlineRecognizer.from_transducer(encoder=f('encoder*.onnx'),decoder=f('decoder*.onnx'),joiner=f('joiner*.onnx'),decoding_method='greedy_search',**cfg),beam=sh.OnlineRecognizer.from_transducer(encoder=f('encoder*.onnx'),decoder=f('decoder*.onnx'),joiner=f('joiner*.onnx'),decoding_method='modified_beam_search',max_active_paths=5,**cfg))
A=P/'Astra_字幕与语音_20261228_2240';Z=P/'DOT_CDI_ZA_20261230';sys.path.insert(0,str(A));os.chdir(A)
from asr import pcm,read
src=read('za',True)
V={int(r['index']):r for r in csv.DictReader((Z/'za_voice_ids.csv').open(encoding='utf-8-sig'))}
rows=list(csv.DictReader((P/'DOT_ZA_SEMANTIC_INDEPENDENT_20261230'/'ZA_SEMANTIC_MERGED_INDEPENDENT.csv').open(encoding='utf-8-sig')))
d={}
for r in rows:d.setdefault(r['dedup_key'],r)
out={}
for r in d.values():
 i=int(r['index']);t=int(r['first_tick']);e=int(r['end_tick']);v=V[i];y=pcm(src,int(v['first_LSN']),int(v['last_LSN']),8)
 orig=y[t*16000//75:min(len(y),e*16000//75)]
 x=y[max(0,(t-5)*16000//75):min(len(y),(e+5)*16000//75)]
 hp=sosfiltfilt(butter(2,80,'highpass',fs=16000,output='sos'),x)
 hp=hp*(.65/max(.02,np.max(abs(hp))))
 variants={'exact':orig,'edge_hp':hp}
 res={}
 for vn,s in variants.items():
  for mn,m in recognizers.items():
   s0=time.monotonic(); st=m.create_stream()
   st.accept_waveform(16000,np.pad(s.astype(np.float32),(1600,8000)))
   st.input_finished()
   while m.is_ready(st):m.decode_stream(st)
   x=m.get_result_all(st)
   res[vn+'_'+mn]={'text':x.text,'tokens':list(x.tokens),'timestamps':list(x.timestamps),'seconds':round(time.monotonic()-s0,3)}
 key=f'{i}-{t}'
 out[key]={'index':i,'start_tick':t,'end_tick':e,'dedup_key':r['dedup_key'],'old_status':r['independent_status'],'variants':res}
 (O/'bookbot_results.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf8')
 print(key,r['independent_status'],{k:x['text'] for k,x in res.items()},flush=True)
print('DONE',len(out))
