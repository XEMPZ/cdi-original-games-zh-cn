from build_fusion import *
import subprocess,concurrent.futures
OLD=next(N.parent.glob('*/Astra_CDI_cont_0830'))
def intro(g):
 w=N/'r9fixed/qa_intro'/g;w.mkdir(parents=True,exist_ok=True);(w/'scripts').mkdir(exist_ok=True);shutil.copyfile(Q/'scripts/run_mame.py',w/'scripts/run_mame.py')
 run=w/'runs/intro';run.mkdir(parents=True);shutil.copytree(OLD/'seeds'/f'{g}_nv',run/'nvram');lua=w/'intro.lua';shutil.copyfile(Q/'intro_full.lua',lua)
 secs=165 if g=='link'else 175
 args=[sys.executable,'-B','-X','utf8',str(w/'scripts/run_mame.py'),'--run-name','intro','--cue',str(N/'r9fixed'/f'{g}_r9fixed.cue'),'--lua',str(lua),'--seconds',str(secs),'--timeout','240','--tail','1','--throttle','--env','LO=50','--env','HI=160','--env','SKIP=9999']
 p=subprocess.run(args,capture_output=True,text=True);assert p.returncode==0,(g,p.stdout,p.stderr)
 print(g,p.stdout[-500:],flush=True)
with concurrent.futures.ThreadPoolExecutor(2)as ex:list(ex.map(intro,['link','wand']))

