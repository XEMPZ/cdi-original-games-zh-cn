"""Apply a verified CD-i subtitle localization patch to the user's original disc. No old image touched."""
from pathlib import Path as P
import argparse,hashlib,json,subprocess,shutil
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check(ok,msg):
 if not ok:raise SystemExit(msg)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('original',type=P);ap.add_argument('output',type=P);ap.add_argument('--verify',action='store_true');a=ap.parse_args()
 here=P(__file__).resolve().parent;m=json.loads((here/'patch.json').read_text('utf8'))
 src=a.original;patch=here/m['patch_filename'];cue=here/m['cue_filename']
 check(shutil.which('xdelta3'),'xdelta3 must be in PATH')
 check(src.is_file() and src.stat().st_size==m['source_size'] and sha(src)==m['source_sha256'],'原盘尺寸或SHA256不符')
 check(sha(patch)==m['patch_sha256'] and sha(cue)==m['cue_sha256'],'补丁/CUE校验失败')
 check(a.verify or not a.output.exists(),'目标目录已存在，不覆盖')
 if not a.verify:a.output.mkdir(parents=True);out=(a.output/(m['bin_filename']+'.partial')).open('xb')
 else:out=None
 h=hashlib.sha256();size=0
 try:
  with subprocess.Popen(['xdelta3','-d','-c','-s',str(src),str(patch)],stdout=subprocess.PIPE) as p:
   while buf:=p.stdout.read(4<<20):
    size+=len(buf);h.update(buf)
    if out:out.write(buf)
   check(p.wait()==0 and h.hexdigest()==m['target_sha256'] and size==m['target_size'],'目标回解校验失败')
 finally:
  if out:out.close()
 if not a.verify:
  tmp=a.output/(m['bin_filename']+'.partial');check(sha(tmp)==m['target_sha256'],'写盘后校验失败')
  tmp.rename(a.output/m['bin_filename']);shutil.copyfile(cue,a.output/m['cue_filename'])
 print('验证通过',m['target_sha256'])
if __name__=='__main__':main()
