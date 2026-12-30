"""Generic CD-i RL7 indexed bitmap slot operations; accepts caller-owned pixels only."""
import numpy as np

WIDTH=384

def decode_rl7(data,height,width=WIDTH):
    raw=memoryview(data);a=np.empty((height,width),dtype=np.uint8);pos=0;lines=[]
    for y in range(height):
        lines.append(pos);x=0
        while x<width:
            if pos>=len(raw):raise ValueError('truncated data')
            c=raw[pos];pos+=1;n=1
            if c&128:
                if pos>=len(raw):raise ValueError('truncated run')
                n=raw[pos];pos+=1
                if n==0:n=width-x
            if n<1 or x+n>width:raise ValueError('run crosses row')
            a[y,x:x+n]=c&127;x+=n
    return a,lines+[pos]

def encode_rl7(a):
    a=np.asarray(a,dtype=np.uint8)
    if a.ndim!=2 or np.any(a>127):raise ValueError('Expected indexed 2D rows, values 0..127')
    out=bytearray();w=a.shape[1]
    for row in a:
        x=0
        while x<w:
            n=1;c=int(row[x])
            while x+n<w and row[x+n]==c:n+=1
            if x+n==w and n>=2:out.extend((c|128,0))
            elif n==1:out.append(c)
            else:n=min(n,255);out.extend((c|128,n))
            x+=n
    return bytes(out)

def fit_mask_into_slot(data,height,mask,x,y,background=None,width=WIDTH):
    """Exact capacity, no expansion, no silent truncated source repair. Returns None if mask does not fit.

    mask is a user-provided indexed bitmap. Optional background fills the entire affected rows.
    A caller must select correct palette entries and only use a verified source frame geometry.
    """
    a,lines=decode_rl7(data,height,width);mask=np.asarray(mask,dtype=np.uint8);h,w=mask.shape
    if x<0 or y<0 or x+w>width or y+h>height:raise ValueError('mask out of bounds')
    block=a[y:y+h].copy()
    if background is not None:block[:]=background
    block[:,x:x+w]=mask
    tail=data[lines[-1]:].rstrip(b'\0')
    result=data[:lines[y]]+encode_rl7(block)+data[lines[y+h]:lines[-1]]+tail
    if len(result)>len(data):return None
    result=result.ljust(len(data),b'\0');a[y:y+h]=block;decoded,_=decode_rl7(result,height,width)
    if not np.array_equal(decoded,a):raise AssertionError('round-trip mismatch')
    return result

def self_test():
    rng=np.random.default_rng(62);a=rng.integers(0,128,size=(240,384),dtype='u1');a[2,:]=5;a[3,128:]=17
    b=encode_rl7(a);out,lines=decode_rl7(b,240);assert np.array_equal(a,out)and lines[-1]==len(b)
    blank=np.zeros((240,384),'u1');d=encode_rl7(blank).ljust(14336,b'\0');m=np.full((12,48),8,'u1');m[3:9,9:35]=126
    q=fit_mask_into_slot(d,240,m,170,200);assert q and len(q)==len(d)and np.array_equal(decode_rl7(q,240)[0][200:212,170:218],m)
    print('RL7 synthetic round-trip, exact slot and boundaries: PASS')
if __name__=='__main__':self_test()
