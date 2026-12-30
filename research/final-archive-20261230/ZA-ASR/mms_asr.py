import csv,json,pathlib,os,sys,time,hashlib
import numpy as np
from scipy.signal import butter,sosfiltfilt
O=pathlib.Path.cwd();P=pathlib.Path((O/'project.txt').read_text(encoding='utf-8-sig').strip())
sys.path.insert(0,str(O/'mmsdeps'))
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1';os.environ['HF_HUB_DISABLE_TELEMETRY']='1';os.environ['HF_HOME']=str(O/'hf_cache');os.environ['TOKENIZERS_PARALLELISM']='false'
import torch
from transformers import Wav2Vec2ForCTC,AutoProcessor
torch.set_num_threads(6);torch.set_num_interop_threads(2)
M=str(O/'mms');print('LOADING MODEL',torch.__version__,flush=True)
processor=AutoProcessor.from_pretrained(M,local_files_only=True,trust_remote_code=False)
processor.tokenizer.set_target_lang('swh')
model=Wav2Vec2ForCTC.from_pretrained(M,local_files_only=True,trust_remote_code=False,use_safetensors=True)
model.load_adapter('swh',local_files_only=True,use_safetensors=True)
model.eval()
v=json.loads((O/'mms/vocab.json').read_text(encoding='utf8'))['swh']
assert model.lm_head.out_features==len(v), (model.lm_head.out_features,len(v))
assert model.config.vocab_size==len(v)
print('MODEL_READY',model.lm_head.out_features,'Swahili vocab=',len(v),flush=True)
A=P/'Astra_字幕与语音_20261228_2240';Z=P/'DOT_CDI_ZA_20261230';sys.path.insert(0,str(A));os.chdir(A)
from asr import pcm,read
src=read('za',True)
V={int(r['index']):r for r in csv.DictReader((Z/'za_voice_ids.csv').open(encoding='utf-8-sig'))}
rows=list(csv.DictReader((P/'DOT_ZA_SEMANTIC_INDEPENDENT_20261230'/'ZA_SEMANTIC_MERGED_INDEPENDENT.csv').open(encoding='utf-8-sig')))
dedup={}
for r in rows:dedup.setdefault(r['dedup_key'],r)
def ctcprefix(lp,width=12):
 # CTC prefix beam, no lexical LM and no prompts. Blank ID0 from official swh vocabulary.
 beam={(): (0.,-np.inf)}
 for probs in lp:
  ids=np.argpartition(probs,-12)[-12:]
  if 0 not in ids:ids=np.r_[ids,0]
  nxt={}
  for pre,(pb,pn) in beam.items():
   total=np.logaddexp(pb,pn)
   for c in ids:
    c=int(c)
    if c==0:
     a,b=nxt.get(pre,(-np.inf,-np.inf));nxt[pre]=(np.logaddexp(a,total+probs[c]),b);continue
    same=len(pre) and pre[-1]==c
    if same:
     a,b=nxt.get(pre,(-np.inf,-np.inf));nxt[pre]=(a,np.logaddexp(b,pn+probs[c]))
    ext=pre+(c,);a,b=nxt.get(ext,(-np.inf,-np.inf))
    nxt[ext]=(a,np.logaddexp(b,(pb if same else total)+probs[c]))
  beam=dict(sorted(nxt.items(),key=lambda a:np.logaddexp(*a[1]),reverse=True)[:width])
 return [(pre,float(np.logaddexp(*vals))) for pre,vals in list(beam.items())[:5]]
out={}
for r in dedup.values():
 i=int(r['index']);t=int(r['first_tick']);e=int(r['end_tick']);rr=V[i];y=pcm(src,int(rr['first_LSN']),int(rr['last_LSN']),8)
 orig=y[t*16000//75:min(len(y),e*16000//75)]
 x=y[max(0,(t-5)*16000//75):min(len(y),(e+5)*16000//75)]
 hp=sosfiltfilt(butter(2,80,'highpass',fs=16000,output='sos'),x)
 hp=hp*(.65/max(.02,np.max(abs(hp))))
 variants={'exact':orig,'edge_hp':hp}
 res={}
 for vn,s in variants.items():
  st=time.monotonic(); s=np.pad(s.astype(np.float32),(1600,3200))
  inp=processor(s,sampling_rate=16000,return_tensors='pt')
  with torch.inference_mode():lp=model(**inp).logits[0].log_softmax(-1).cpu().numpy()
  pred=np.argmax(lp,axis=1)
  txt=processor.decode(pred.tolist())
  nbest=[{'text':processor.decode(list(pre),group_tokens=False),'logprob':score} for pre,score in ctcprefix(lp)]
  res[vn]={'greedy':txt,'nbest':nbest,'frame_count':len(pred),'nonblank_mean_peak':float(np.exp(lp[np.arange(len(pred)),pred])[pred!=0].mean()) if (pred!=0).any() else None,'seconds':round(time.monotonic()-st,3)}
 key=f'{i}-{t}';out[key]={'index':i,'start_tick':t,'end_tick':e,'dedup_key':r['dedup_key'],'old_status':r['independent_status'],'variants':res}
 (O/'mms_results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
 print(key,r['independent_status'],{v:(a['greedy'],[x['text'] for x in a['nbest'][:3]]) for v,a in res.items()},flush=True)
print('DONE',len(out),flush=True)
