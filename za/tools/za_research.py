"""Read-only ZA disc/table verifier; optional isolated, same-length semantic event patch.

Requires NumPy. Does not extract media, original text or glyph atlases.
The optional recipe identifies existing events and replacement glyph offsets, not published dialogue.
"""
import argparse,csv,hashlib,json,struct,sys
from pathlib import Path
import numpy as np
from za_sector import open_image,payload,verify_sector,edc,parity,shab,shafile,resolve_image
ROOT=Path(__file__).resolve().parents[1]; R=ROOT/'research/Zeldas-Adventure'
ORIG='e085c631705160e36cff9ed0a0913c951c393341666879c587bd1d2cb0c8d238'
AUDIO='dbc4311fa901c2ff4079e151bd2d4cb15adf34bee7584705a5888e73f05ddc56'
HEADER='a08b1a08f722cf38181db5845b47b5ad318ecf3d583d6c2ffb953c64e26cf6b2'
N=219900; GBASE=30056; TABLE=57576; GLYPHS=1230
def readcsv(name):
 with (R/name).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def voice_index(img):
 a,h=open_image(img,ORIG);data=b''.join(payload(a,k)for k in range(2352,2355))
 assert struct.unpack_from('>III',data,108)==(430,12,20)
 known=readcsv('voice_payload_reconciliation.csv');errs=[];unique=set()
 for i,row in enumerate(known):
  flag,lo,_,_=struct.unpack_from('>HIHI',data,120+12*i);ch=flag-128
  x=119174+lo;end=x;hh=hashlib.sha256()
  while end<153689:
   z=a[end];assert z[17]==ch and z[18]&4
   hh.update(z[24:2328].tobytes())
   if z[18]&1:break
   end+=8
  digest=hh.hexdigest();unique.add(digest)
  if (i,ch,x,end,digest)!=(int(row['index']),int(row['channel']),int(row['first_LSN']),int(row['last_LSN']),row['adpcm_payload_sha256']):errs.append(i)
 return dict(entries=len(known),unique_payloads=len(unique),mismatches=errs,valid=not errs and len(unique)==421)
def verify(original,candidate):
 a,ah=open_image(original,ORIG);b,bh=open_image(candidate);assert len(a)==len(b)==N
 hashes=[hashlib.sha256()for _ in range(4)];bad=[];bad_audio=[];changed=0;count=0;heads=0
 for k in range(0,N,1024):
  x=a[k:k+1024];y=b[k:k+1024];audio=(x[:,18]&4)!=0;audio2=(y[:,18]&4)!=0;diff=np.any(x!=y,axis=1)
  count+=int(audio.sum());heads+=int(np.any(x[:,:24]!=y[:,:24],axis=1).sum())
  for hh,v in zip(hashes,(x[:,:24],y[:,:24],x[audio],y[audio2])):hh.update(v.tobytes())
  bad_audio.extend((k+np.flatnonzero((audio!=audio2)|(audio&diff))).tolist())
  for i in np.flatnonzero(diff):
   changed+=1;z=y[i].tobytes()
   if not z[18]&4:
    err=verify_sector(z)
    if err:bad.append((k+int(i),err))
 h=[x.hexdigest()for x in hashes];return dict(original_sha256=ah,candidate_sha256=bh,sectors=N,audio_sectors=count,changed_sectors=changed,changed_headers=heads,header_hashes=h[:2],audio_hashes=h[2:],bad_audio=bad_audio,bad_integrity=bad,valid=not bad and not bad_audio and count==84128 and h==[HEADER,HEADER,AUDIO,AUDIO])
def module(img):
 a,h=open_image(img);assert len(a)==N
 m=b''.join(payload(a,k)for k in range(2273,2338));sz=int.from_bytes(m[4:8],'big')
 assert sz==0x1f07e and m[:2]==b'\x4a\xfc'
 return a,h,m,sz
def crc24(data):
 crc=0xffffff
 for x in data:
  crc^=x<<16
  for _ in range(8):crc=(crc<<1)^(0x800063 if crc&0x800000 else 0)
  crc&=0xffffff
 return crc
def parse_table(tbl):
 assert len(tbl)==TABLE
 offs=struct.unpack_from('>431H',tbl);assert offs[0]==862 and 862<=offs[-1]<=GBASE
 rows=[]
 for i in range(430):
  pos=offs[i];end=offs[i+1];prev=0
  assert pos<=end
  while pos<end:
   lo,hi,n,k=struct.unpack_from('>HHBB',tbl,pos)
   assert prev<=lo<hi and 0<k<=min(n,28) and n-k<=28;prev=hi
   ids=struct.unpack_from('>'+str(n)+'H',tbl,pos+6);assert all(g%18==0 and g//18<GLYPHS for g in ids)
   rows.append((i,lo,hi,k,ids,pos));pos+=6+2*n
  assert pos==end
 assert len(rows) in (872,885)
 return rows
def edit_table(tbl,recipe):
 rows=parse_table(tbl);updates={}
 for p in recipe:
  key=tuple(p['key']);assert len(key)==3 and key not in updates
  old=next((r for r in rows if r[:3]==key),None);assert old is not None and list(old[4])==p['before_glyph_offsets']
  ids=tuple(p['after_glyph_offsets']);k=int(p['break_after'])
  assert old[4]!=ids and 0<k<=min(len(ids),28) and len(ids)-k<=28 and all(g%18==0 and 0<=g<GLYPHS*18 for g in ids)
  updates[key]=(k,ids)
 head=bytearray();offs=[];changes=0
 for i in range(430):
  offs.append(862+len(head))
  for row in rows:
   if row[0]!=i:continue
   ix,lo,hi,k,ids,pos=row
   if row[:3] in updates:k,ids=updates[row[:3]];changes+=1
   head+=struct.pack('>HHBB',lo,hi,len(ids),k)+struct.pack('>'+str(len(ids))+'H',*ids)
 offs.append(862+len(head));assert offs[-1]<=GBASE and changes==len(recipe)
 new=(struct.pack('>431H',*offs)+head).ljust(GBASE,b'\0')+tbl[GBASE:]
 after=parse_table(new)
 assert len(after)==len(rows)
 assert [r[:3]for r in after]==[r[:3]for r in rows] and new[GBASE:]==tbl[GBASE:]
 return new,changes
def fix_form1(raw,newpayload):
 assert not raw[18]&36 and len(newpayload)==2048 and not verify_sector(raw)
 s=bytearray(raw);s[24:2072]=newpayload;s[2072:2076]=edc(s[16:2072]).to_bytes(4,'little')
 z=bytes(4)+s[16:];s[2076:2248]=parity(z[:2064],86,24,2,86)
 z=bytes(4)+s[16:];s[2248:]=parity(z[:2236],52,43,86,88)
 assert not verify_sector(bytes(s));return bytes(s)
def patch(src,offset,srcsha,tablehash,recipe,out=None):
 a,h,m,sz=module(src);assert h==srcsha and h!=ORIG and offset>=448 and offset+TABLE<0x1d6b0
 assert (~crc24(m[:sz-3])&0xffffff)==int.from_bytes(m[sz-3:sz],'big')
 table=m[offset:offset+TABLE];assert shab(table)==tablehash and m.find(table)==offset and m.find(table,offset+1)==-1
 assert len(recipe)>0
 # Validate each semantic edit against the original voice payload in the candidate.
 voice={int(x['index']):x for x in readcsv('voice_payload_reconciliation.csv')}
 for p in recipe:
  row=voice[int(p['key'][0])];assert p['payload_sha256']==row['adpcm_payload_sha256']
  lo,hi,ch=map(int,(row['first_LSN'],row['last_LSN'],row['channel']));hh=hashlib.sha256()
  for lsn in range(lo,hi+1,8):
   z=a[lsn];assert z[17]==ch and z[18]&4;hh.update(z[24:2328].tobytes())
  assert hh.hexdigest()==p['payload_sha256']
 new,n=edit_table(table,recipe);mod=bytearray(m);mod[offset:offset+TABLE]=new
 mod[sz-3:sz]=(~crc24(mod[:sz-3])&0xffffff).to_bytes(3,'big');changed={}
 for i in range(65):
  k=2273+i;b=bytes(mod[i*2048:(i+1)*2048]);raw=a[k].tobytes()
  if b!=raw[24:2072]:changed[k]=fix_form1(raw,b)
 if out:
  p=Path(out);assert p.suffix.lower()=='.bin'
  with p.open('xb')as f:
   for k in range(N):f.write(changed[k]if k in changed else a[k].tobytes())
 return dict(valid=True,edits=n,changed_sectors=sorted(changed),new_table_sha256=shab(new),events=len(parse_table(new)),unchanged_atlas_movie_timing=True,wrote=bool(out))
def main():
 ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='cmd',required=True)
 x=sub.add_parser('inventory');x.add_argument('--original',required=True)
 x=sub.add_parser('verify');x.add_argument('--original',required=True);x.add_argument('--candidate',required=True)
 x=sub.add_parser('table-audit');x.add_argument('--candidate',required=True);x.add_argument('--offset',type=int,required=True)
 x=sub.add_parser('semantic-patch');x.add_argument('--candidate',required=True);x.add_argument('--offset',type=int,required=True);x.add_argument('--source-sha',required=True);x.add_argument('--table-sha',required=True);x.add_argument('--recipe',type=Path,required=True);x.add_argument('--output')
 args=ap.parse_args()
 if args.cmd=='inventory':r=voice_index(args.original)
 elif args.cmd=='verify':r=verify(args.original,args.candidate)
 elif args.cmd=='table-audit':
  a,h,m,sz=module(args.candidate);tbl=m[args.offset:args.offset+TABLE];rows=parse_table(tbl);ok=(~crc24(m[:sz-3])&0xffffff)==int.from_bytes(m[sz-3:sz],'big');r=dict(valid=ok,events=len(rows),entries=len(set(x[0]for x in rows)),candidate_sha256=h,table_sha256=shab(tbl),module_crc_valid=ok)
 else:r=patch(args.candidate,args.offset,args.source_sha,args.table_sha,json.loads(args.recipe.read_text('utf-8-sig')),args.output)
 print(json.dumps(r,ensure_ascii=False,indent=2));sys.exit(0 if r['valid'] else 1)
if __name__=='__main__':main()
