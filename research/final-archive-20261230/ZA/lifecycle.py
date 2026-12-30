from pathlib import Path
import csv,json,sys,collections,numpy as np
P=Path(__file__).resolve().parent;Q=P.parent;A=Q/'edge38';tag=sys.argv[1];p=P/tag/'runs'/tag
a=(A/'film_semantic.tbl').read_bytes();rows={int(x['offset']):x for x in csv.DictReader((A/'bulk_semantic_events.csv').open(encoding='utf-8-sig'))}
meta={int(x[0]):list(map(int,x[1:5]))for x in csv.reader((p/'npc_frame.csv').open())}
scr=np.memmap(p/'npc_band.raw',dtype=[('f','<u4'),('rgb','<u4',(34,768))],mode='r')
buf=np.memmap(p/'npc_buffers.raw',dtype=[('f','<u4'),('b','u1',(2,34,384))],mode='r')
assert len(scr)==len(buf) and np.array_equal(scr['f'],buf['f'])
def tmpl(off):
    row=rows[off];k=int(row['break_after']);n=int(row['count']);ids=np.frombuffer(a[off+6:off+6+2*n],dtype='>u2')
    mask=np.zeros((34,384),bool);region=mask.copy()
    for y,arr in [(194 if k<n else 208,ids[:k]),(208,ids[k:])]:
        if not len(arr):continue
        glyphs=[np.unpackbits(np.frombuffer(a[30056+g:30056+g+18],'u1')).reshape(12,12).astype(bool)for g in arr]
        x=192-6*len(arr);mask[y-190:y-190+12,x:x+12*len(arr)]=np.hstack(glyphs);region[y-190:y-190+12,x:x+12*len(arr)]=True
    return mask,region&~mask
templates={i:tmpl(i) for i in set(x[2]for x in meta.values()) if i}
def screenerr(s,off):
    m,b=templates[off];im=(s['rgb'][:,::2]&255)>127
    return int((m&~im).sum()+(b&im).sum())
def retain(b,off):
    m,_=templates[off];return [int((m&(x==9)).sum())for x in b['b']]
results=[];last=0;start=0;oldOff=0;clearStart=None;clear=[];frame=[];oldimg=None
for s,b in zip(scr,buf):
    f=int(s['f']);v,idx,off,tick=meta[f]
    if off!=last:
        if last:
            results.append(dict(idx=rows[last]['idx'],offset=last,start=start,stop=f-1,frames=len(frame),first_exact=next((z[0]for z in frame if z[1]==0),None),transition_frames=frame[:2],stable_frames=len(frame[2:]),stable_errors=[z for z in frame[2:]if z[1]!=0],all_bad_frames=sum(z[1]>0 for z in frame)))
        if not off and last:oldOff=last;clearStart=f;clear=[]
        elif off and clearStart is not None:
            results[-1]['clear_frames']=clear;clearStart=None;oldOff=0
        start=f;frame=[];last=off
    if off:
        frame.append([f,screenerr(s,off),tick])
    elif clearStart is not None and f-clearStart<12:
        m,_=templates[oldOff];im=(s['rgb'][:,::2]&255)>127
        clear.append([f,int((m&im).sum()),int(m.sum()),*retain(b,oldOff)])
if clearStart is not None and results:results[-1]['clear_frames']=clear
print(json.dumps(results,indent=1))
(p/'lifecycle.json').write_text(json.dumps(results,indent=2))
