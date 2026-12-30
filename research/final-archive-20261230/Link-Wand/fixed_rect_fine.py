from fixed_feasibility import *
oldtrial=json.loads((N/'fixed_rect_feasibility.json').read_text('utf8'))
cnt=collections.Counter(tuple(z)for t in oldtrial['trial']for z in t['fail_examples'])
hard=[]
for g in ('link','wand'):
 for r in allframes(g):
  if r[-1]['minimal']=='False' or len(r[4])<240:hard.append(r)
hard.sort(key=lambda r:-cnt[(r[0],r[1]['first'])])
tested={tuple(t['rect'])for t in oldtrial['trial']}
win=tuple(oldtrial['winner']);log=[]
# finer candidate positions; priority thinner height, smaller width, natural baseline near lower edge.
for h in range(18,31):
 for w in range(344,385,2):
  if h==30 and w==384:break
  for hi in range(237,222,-1):
   lo=hi-h;x=(384-w)//2;c=(x,lo,x+w,hi)
   if c in tested:continue
   bad=None
   for g,r,ls,d,a,l,m,fg,bg,t,old in hard:
    if fixed_slot(d,a,l,m,bg,c)is None:bad=(g,r['first']);break
   log.append(dict(rect=c,first_fail=bad))
   if bad:continue
   fail=[]
   for g in ('link','wand'):
    for gg,r,ls,d,a,l,m,fg,bg,t,old in allframes(g):
     if fixed_slot(d,a,l,m,bg,c)is None:fail.append((g,r['first']))
   log[-1]['full_fail']=len(fail)
   if not fail:
    win=c;print('finer win',c,'tested',len(log),flush=True);write_json('fixed_rect_fine.json',dict(winner=win,trial=log));raise SystemExit
write_json('fixed_rect_fine.json',dict(winner=win,trial=log));print('original fixed winner remains',win,'fine tested',len(log))
