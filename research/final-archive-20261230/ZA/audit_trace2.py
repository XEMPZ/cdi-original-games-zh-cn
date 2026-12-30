from pathlib import Path
import csv,json,sys,collections,numpy as np
P=Path(__file__).resolve().parent;Q=P.parent;A=Q/'edge38';tag=sys.argv[1];p=P/tag/'runs'/tag
a=(A/'film_semantic.tbl').read_bytes()
rows={int(x['offset']):x for x in csv.DictReader((A/'bulk_semantic_events.csv').open(encoding='utf-8-sig'))}
meta={int(x[0]):list(map(int,x[1:5]))for x in csv.reader((p/'npc_frame.csv').open())}
scr=np.memmap(p/'npc_band.raw',dtype=[('f','<u4'),('rgb','<u4',(34,768))],mode='r')
buf=np.memmap(p/'npc_buffers.raw',dtype=[('f','<u4'),('b','u1',(2,34,384))],mode='r')
assert len(scr)==len(buf) and np.array_equal(scr['f'],buf['f'])
stats=collections.defaultdict(list)
for s,b in zip(scr,buf):
    f=int(s['f']);v,idx,off,tick=meta[f]
    if off==0:continue
    row=rows[off];k=int(row['break_after']);n=int(row['count']);ids=np.frombuffer(a[off+6:off+6+2*n],dtype='>u2')
    mask=np.zeros((34,384),bool);region=mask.copy()
    for y,arr in [(194 if k<n else 208,ids[:k]),(208,ids[k:])]:
        if len(arr)==0:continue
        glyphs=[np.unpackbits(np.frombuffer(a[30056+g:30056+g+18],'u1')).reshape(12,12).astype(bool)for g in arr]
        x=192-6*len(arr);mask[y-190:y-190+12,x:x+12*len(arr)]=np.hstack(glyphs);region[y-190:y-190+12,x:x+12*len(arr)]=True
    im=(s['rgb'][:,::2]&255)>127
    im=np.roll(im,1,axis=0)
    bg=region&~mask
    # screen missing expected foreground; framebuffer exact CLUT index compare
    miss=int((mask&~im).sum());extra=int((bg&im).sum())
    bf=[int((mask&(x!=9)).sum())+int((bg&(x!=22)).sum())for x in b['b']]
    stats[(idx,off)].append([f,tick,miss,extra,*bf,int(mask.sum()),int(region.sum())])
out=[]
for (idx,off),arr in stats.items():
    x=np.array(arr);j=dict(idx=idx,off=off,frames=len(x),screen_bad=int(np.count_nonzero(x[:,2]+x[:,3])),max_screen_missing=int(x[:,2].max()),max_screen_extra=int(x[:,3].max()),buffer_bad=[int(np.count_nonzero(x[:,i]))for i in [4,5]],max_buffer_bad=[int(x[:,i].max())for i in [4,5]],first=x[0].tolist(),last=x[-1].tolist(),worst=x[np.argmax(x[:,2]+x[:,3])].tolist())
    print(j);out.append(j)
(p/'npc_frame_audit.json').write_text(json.dumps(out,indent=2))
with (p/'npc_frame_audit.csv').open('w',newline='')as f:
    w=csv.writer(f);w.writerow(['idx','off','frame','tick','screen_missing','screen_extra','bufA_bad','bufB_bad','fg','region'])
    for (idx,off),arr in stats.items():
        for x in arr:w.writerow([idx,off,*x])

