from pathlib import Path
import json,hashlib,re,subprocess,zipfile,shutil
P=Path(__file__).resolve().parent;W=P.parent.parent.parent
out=P/'PATCH_PREP_EDGE39_REPAINT';out.mkdir(exist_ok=False)
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
base=json.loads((W/'baseline.json').read_text('utf8'))['za'][0]
origcue=Path(base['cue']);name=re.findall(r'FILE "([^"]+)"',origcue.read_text('utf-8-sig'))[0];src=origcue.parent/name
target=P/'za_repaint4b.bin';expected=json.loads((P/'build_repaint4b.json').read_text('utf8'))['sha']
assert sha(src)==base['bin'] and sha(target)==expected and src.stat().st_size==target.stat().st_size
stem='Zeldas-Adventure-zh-CN-edge39-repaint';f=out/stem;f.mkdir()
patch=f/(stem+'.xdelta');cue=f/(stem+'.cue')
cue.write_text((P/'za_repaint4b.cue').read_text('ascii').replace('za_repaint4b.bin',stem+'.bin'),encoding='ascii')
subprocess.run(['xdelta3','-e','-9','-A','-s',str(src),str(target),str(patch)],check=True)
h=hashlib.sha256();size=0
with subprocess.Popen(['xdelta3','-d','-c','-s',str(src),str(patch)],stdout=subprocess.PIPE)as proc:
 while b:=proc.stdout.read(4<<20):h.update(b);size+=len(b)
 assert proc.wait()==0 and size==target.stat().st_size and h.hexdigest()==expected
md=dict(game='za',version='edge39-repaint',source_size=src.stat().st_size,source_sha256=sha(src),target_size=size,target_sha256=h.hexdigest(),patch_filename=patch.name,patch_sha256=sha(patch),cue_filename=cue.name,cue_sha256=sha(cue),bin_filename=stem+'.bin')
(f/'patch.json').write_text(json.dumps(md,indent=2),encoding='utf8')
shutil.copy2(W/'DOT_CDI_RELEASE_PREP_20261230/apply_patch.py',f/'apply_patch.py')
(f/'README.md').write_text('# Zelda\'s Adventure edge39-repaint 原盘直打补丁\n\n使用对应合法自备原盘2352B扇区BIN；Python及PATH上的xdelta3。运行 python apply_patch.py "原盘.bin" "新输出目录"，只校验可加 --verify。原音频及语义表不变。本版修复场内原生字幕被动画覆盖及清字时的回闪。仍为实验汉化，已知15难辨外语限制不变；以随发行的最新验证报告为准。\n',encoding='utf8')
zipf=out/(stem+'-patch.zip')
with zipfile.ZipFile(zipf,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
 for p in f.iterdir():z.write(p,p.name)
with zipfile.ZipFile(zipf)as z:assert z.testzip() is None
(out/'SHA256SUMS.txt').write_text(sha(zipf)+'  '+zipf.name+'\n',encoding='ascii')
print(md);print(zipf.name,sha(zipf),zipf.stat().st_size)

