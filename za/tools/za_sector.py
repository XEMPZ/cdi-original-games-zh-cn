"""Portable raw-disc sector checks (generic, no game assets)."""
from pathlib import Path
import hashlib,re
import numpy as np
SECTOR=2352
def shab(b):return hashlib.sha256(b).hexdigest()

def shafile(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def resolve_image(p):
    p=Path(p)
    if p.suffix.lower()=='.cue':
        s=p.read_text('utf-8-sig');names=re.findall(r'^\s*FILE\s+"([^"]+)"\s+BINARY\s*$',s,re.I|re.M)
        if len(names)!=1 or not re.search(r'^\s*TRACK\s+01\s+(?:CDI|MODE2)/2352\s*$',s,re.I|re.M):
            raise ValueError('Expected a single BINARY file and CDI/2352 or MODE2/2352 track; provide raw BIN instead if CUE syntax differs.')
        p=p.parent/names[0]
    if p.stat().st_size%SECTOR:raise ValueError('File length is not a multiple of 2352 bytes.')
    return p

def open_image(p,expected=None):
    p=resolve_image(p);h=shafile(p)
    if expected and h!=expected:raise ValueError('SHA256 mismatch; use the exact manifest edition, do not force patch application.')
    return np.memmap(p,dtype='u1',mode='r').reshape(-1,SECTOR),h

def payload(m,k):
    z=m[k];return bytes(z[24:2348] if z[18]&0x20 else z[24:2072])

# CD-ROM mode-2 EDC and GF(2^8) parity. Derived from standard CD sector geometry.
EDC=[];FW=[];RV=[0]*256
for x in range(256):
    v=x
    for _ in range(8):v=(v>>1)^(0xd8018001 if v&1 else 0)
    EDC.append(v);f=(x<<1)^(0x11d if x&0x80 else 0);FW.append(f);RV[x^f]=x

def edc(z):
    v=0
    for x in z:v=(v>>8)^EDC[(v^x)&255]
    return v

def parity(source,major,minor,mult,inc):
    size=major*minor;out=bytearray(major*2)
    for i in range(major):
        k=(i//2)*mult+(i&1);a=b=0
        for _ in range(minor):
            x=source[k];k=(k+inc)%size;a=FW[a^x];b^=x
        u=RV[FW[a]^b];out[i]=u;out[i+major]=u^b
    return bytes(out)

def verify_sector(raw):
    if len(raw)!=SECTOR:return ['sector_length']
    if raw[15]!=2:return ['not_mode2']
    errors=[]
    if raw[16:20]!=raw[20:24]:errors.append('duplicate_subheader')
    f2=bool(raw[18]&32)
    if f2:
        # CD-i Form2 EDC is sometimes deliberately omitted (all zero);
        # original/candidate whole-disc hash separately authenticates the expected state.
        if raw[2348:]!=bytes(4) and edc(raw[16:2348])!=int.from_bytes(raw[2348:],'little'):errors.append('form2_edc')
        return errors
    if edc(raw[16:2072])!=int.from_bytes(raw[2072:2076],'little'):errors.append('form1_edc')
    z=bytes(4)+raw[16:]
    if parity(z[:2064],86,24,2,86)!=raw[2076:2248]:errors.append('form1_ecc_p')
    if parity(z[:2236],52,43,86,88)!=raw[2248:2352]:errors.append('form1_ecc_q')
    return errors


