from pathlib import Path
import sys,struct,json,hashlib
P=Path(__file__).resolve().parent;Q=P.parent;W=Q.parent.parent
sys.path.insert(0,str(W))
from za_loader import compress,loader,Code,u16,u32
from rl import fix
from patch import CC
source=W.parent.parent/'CDI发布/CDI原版汉化/Zelda\'s Adventure/edge38_实验候选/za_edge38.bin'
def sh(b):return hashlib.sha256(b).hexdigest()
src=source.read_bytes();assert sh(src)=='4a2f42f9099e25405f138b0413ae656f43d2cc42b658e67bcf658bf94c363862'
raw=b''.join(src[s*2352+24:s*2352+2072]for s in range(2273,2338));size=int.from_bytes(raw[4:8],'big')
assert size==0x1f07e and CC.fix_module_bytes(raw[:size])==raw[:size]
d=bytearray((Q/'edge38/sweep0/runs/sweep0/loaded.dat').read_bytes()+raw[size-4:size])
meta=json.loads((Q/'edge38/film_semantic.json').read_text('utf8'))
assert sh(d[:-4])==meta['memory']
a=raw[61774:61774+57576];assert sh(a)==meta['table']
# Before frame-swap, after all old sprite restore and new animation paint.
hook_at=0x171cc;pc=0x1eef4;show=0x1ec96
assert d[hook_at:hook_at+4].hex()=='426a0034'
assert not any(d[pc:size-4]) and pc-hook_at-2<32768
d[hook_at:hook_at+4]=bytes.fromhex('6100')+u16(pc-hook_at-2)

c=Code();e=c.emit;r=c.rel;m=c.mark
# Preserve all scratch regs; execute original CLR.W afterwards, preserving its exact CCR effects.
e('48e7fffc 206e8028 b9e800a2');r('6700','scene')
e('b9e800a6');r('6600','ret')
m('scene');e('2e0c e18f 49ee9c00 0c54035e');r('6600','ret')
m('again');e('7000 302e6b50');r('6700','ret')
e('2f00 6100');c.d.extend(u16(show-(pc+len(c.d))))
e('201f b06e6b50');r('6700','ret')
e('00070001 6100');c.d.extend(u16(show-(pc+len(c.d))))
e('02070000');r('6000','again')
m('ret');e('4cdf3fff 426a0034 4e75')
cap=c.finish();assert len(cap)<size-4-pc
d[pc:pc+len(cap)]=cap
# D7 high 24 bits contain target address<<8, low byte zero: existing draw branch unchanged.
helperpc=(pc+len(cap)+1)&~1
row=0x1eccc
assert d[row:row+12].hex()=='206e8028226800a2246800a6'
d[row:row+12]=bytes.fromhex('6100')+u16(helperpc-row-2)+bytes.fromhex('4e71'*4)
h=Code();e=h.emit;r=h.rel;m=h.mark
e('0c87000000ff');r('6300','both')
e('2407 e08a 2242 2442 4e75')
m('both');e('206e8028 226800a2 246800a6 4e75')
helper=h.finish()
assert not any(d[helperpc:helperpc+len(helper)]) and helperpc+len(helper)<size-4
d[helperpc:helperpc+len(helper)]=helper
# On original masked sprite restore 0x17640, protect subtitle rectangle bytes
# BEFORE any scanout-visible erasure. Ordinary spans use original 96-long dispatch.
guardpc=(helperpc+len(helper)+1)&~1
at=0x1766a
assert d[at:at+6].hex()=='263c00000060'
assert guardpc-at-2<32768
d[at:at+6]=bytes.fromhex('6000')+u16(guardpc-at-2)+bytes.fromhex('4e71')
g=Code();e=g.emit;r=g.rel;m=g.mark
def imm(n):g.d.extend(u32(n))
def branchto(addr):
    e('6000');g.d.extend(u16(addr-(guardpc+len(g.d))))
e('48e7830c 41ee9c00 0c50035e');r('6600','normal')
e('7000 302e6b50');r('6700','normal')
e('206e8028 286800a2 280a 988c 0c84');imm(92160);r('6500','range')
e('286800a6 280a 988c 0c84');imm(92160);r('6400','normal')
m('range');e('0c84');imm(220*384);r('6400','normal')
e('2a02 e58d da84 0c85');imm(194*384);r('6300','normal')
# D6 = second-half width, D7 = first-half width, A4 buffer base.
e('41ee9c00 d1c0 7c00 1c280004 7e00 1e280005 9c47 ccfc0006 cefc0006')
e('e58a d3c2') # byte count and original mask pointer advance
m('byte');e('280a 988c 0c84');imm(194*384);r('6500','copy')
e('0c84');imm(206*384);r('6500','upper')
e('0c84');imm(208*384);r('6500','copy')
e('0c84');imm(220*384);r('6400','copy')
e('3a06');r('6600','check');e('3a07');r('6000','check')
m('upper');e('4a46');r('6700','copy');e('3a07')
m('check');e('88fc0180 4844 044400c0 b845');r('6c00','copy')
e('4445 b845');r('6d00','copy')
e('528a 528b');r('6000','next')
m('copy');e('14db')
m('next');e('5382');r('6600','byte')
e('4cdf30c1');branchto(0x1765a)
m('normal');e('4cdf30c1 263c00000060');branchto(0x17670)
guard=g.finish()
assert not any(d[guardpc:guardpc+len(guard)]) and guardpc+len(guard)<size-4,(hex(guardpc),len(guard))
d[guardpc:guardpc+len(guard)]=guard
(P/'guard4b_code.txt').write_text(guard.hex())
start,end=512,0x1d6b0
packed=compress(d[start:end]);pos=448+len(packed)+(len(packed)%2)
assert pos+len(a)<=end
init=loader(start,end,packed,pos,len(a),0)+d[448:512];assert len(init)<=256
d[0x1ea7a:0x1eb7a]=init.ljust(256,b'\0')
dec=CC.fix_module_bytes(d);newmem=sh(dec[:-4])
d[448:end]=(packed.ljust(pos-448,b'\0')+a).ljust(end-448,b'\0')
newraw=CC.fix_module_bytes(d)+raw[size:]
assert len(newraw)==len(raw)
dst=bytearray(src);changes=[]
for j in range(65):
    k=2273+j;off=k*2352;old=src[off:off+2352];payload=newraw[j*2048:(j+1)*2048]
    if old[24:2072]==payload:continue
    assert old==fix(old) and not old[18]&36
    new=fix(old[:24]+payload+old[2072:]);assert old[:24]==new[:24] and CC.recompute_edc_ecc(new)==new
    dst[off:off+2352]=new;changes.append(k)
out=P/'za_repaint4b.bin';assert not out.exists();out.write_bytes(dst)
out.with_suffix('.cue').write_text('CATALOG 0000000000000\nFILE "za_repaint4b.bin" BINARY\n  TRACK 01 CDI/2352\n    INDEX 01 00:00:00\n',encoding='ascii')
j=dict(sha=sh(dst),source=sh(src),memory=newmem,table=sh(a),table_pos=pos,old_table_pos=61774,hook=hook_at,hook_code=pc,cap=cap.hex(),changed=changes)
(P/'build_repaint4b.json').write_text(json.dumps(j,indent=2));print(j)


