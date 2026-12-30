from thin_fit import *
import functools
L=json.loads((WORK/'layout_fusion.json').read_text('utf8'))
WOP=json.loads((WORK/'wording_options.json').read_text('utf8'));L['hotel12']=WOP['hotel12'][1];L['hotel13']=WOP['hotel13'][1]
# Integrated lower matte: only the explicitly defined connected subtitle backdrop may change.
# Tight text rectangle, optionally connected to the already black bottom border by a shallow
# full-width strip at active image y=260-r..259. This is not an extra random picture edit.
def shape_fit(fr,m,yy,left,strip):
 r,ids,d,a,l=fr;ht,w=m.shape;cx=(384-w)//2;lo=yy;hi=260 if strip else yy+ht
 block=a[lo:hi].copy()
 # stripe attaches to bottom normal letterbox, but is not allowed to overlap visible text
 if strip: block[260-strip-lo:260-lo,:]=m[0,0]
 block[:ht,left:384-left]=m[0,0];block[:ht,cx:cx+w]=m
 return d[:l[lo]]+enc(block)+d[l[hi]:l[-1]]
def search(k):
 r=L[k];frames=groups[k];fg,bg=int(frames[0][0]['fg']),int(frames[0][0]['bg']);m=glyph_mask(r['text'],fg,bg,'fusion');ht,w=m.shape;mid=(384-w)//2;best=None
 # text can sit just above the strip or be adjacent to it; keep strip in bottommost active rows.
 for left in [mid,max(0,mid-4),max(0,mid-8),max(0,mid-12),max(0,mid-18),max(0,mid-24)]:
  for yy in range(208,245):
   for stripe in range(0,min(26,260-yy-ht)+1,2):
    if stripe and 260-stripe>yy+ht+10:continue # visually close to matte, not a detached random band
    margins=[len(fr[2])-len(shape_fit(fr,m,yy,left,stripe))for fr in frames]
    n=sum(x>=0 for x in margins);width=384-2*left;area=width*ht+384*stripe
    oldarea=r['width']*(r['height']+r['padtop']+r['padbottom'])
    # priority full coverage, then less picture obscured & tight box with thin bottom strip.
    rank=(n,-(area+stripe*45+abs(yy-232)*20),-stripe,-width,min(margins))
    if best is None or rank>best[0]:best=(rank,yy,left,stripe,margins)
 ra,yy,left,stripe,mar=best;v=dict(text=r['text'],font='fusion',size=12,y=yy,left=left,width=384-2*left,compact_width=w,height=ht,padtop=0,padbottom=0,strip=stripe,count=ra[0],expected=len(frames),minmargin=min(mar),fail=[(frames[i][0]['first'],p)for i,p in enumerate(mar)if p<0])
 print(k,v['count'],v['expected'],'textwidth',v['width'],'strip',stripe,'y',yy,'area',v['width']*ht+384*stripe,'oldarea',r['width']*(r['height']+r['padtop']+r['padbottom']),flush=True)
 return k,v
if __name__=='__main__':
 keys=[k for k,v in L.items() if v['width']>=260 or v['height']+v['padtop']+v['padbottom']>=30 or k in ('hotel12','hotel13','hotel34','hotel42','hotel56')]
 with ThreadPoolExecutor(max_workers=4)as ex:r=dict(ex.map(search,keys))
 (WORK/'matte_options.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
