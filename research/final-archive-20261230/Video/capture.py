from pathlib import Path as P
import argparse, hashlib, json, os, re, shutil, subprocess as sp, time
ROOT=P(__file__).resolve().parent
MAME=P(r'PROJECT_DATA\MAME')
SCRATCH=P(r'SCRATCH/DOT_CDI_CAPTURE_20261230')
def sha(p):
 with P(p).open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def dump(p,j):P(p).write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf8')
def probe(p):
 return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)],encoding='utf8'))
def disc(cue):
 t=cue.read_text(encoding='utf-8-sig');names=re.findall(r'^\s*FILE\s+"([^"]+)"',t,re.M|re.I)
 assert len(names)==1 and '2352' in t, 'Only known single-bin CD-i 2352 CUEs supported'
 b=(cue.parent/names[0]).resolve();assert b.is_file()
 return {'cue':str(cue),'cue_sha256':sha(cue),'bin':str(b),'bin_sha256':sha(b)}
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--game',choices=['hotel','link','wand','za'],required=True)
 p.add_argument('--tag',required=True);p.add_argument('--cue',type=P,required=True)
 p.add_argument('--expect-bin',required=True);p.add_argument('--lua',type=P,required=True)
 p.add_argument('--mode',choices=['qa','final'],default='qa');p.add_argument('--approval',type=P)
 p.add_argument('--seconds',type=int,default=30);p.add_argument('--scratch',type=P,default=SCRATCH)
 p.add_argument('--env',action='append',default=[]);p.add_argument('--stdin',type=P)
 p.add_argument('--seed-nvram',type=P);p.add_argument('--throttle',action='store_true')
 a=p.parse_args()
 assert re.fullmatch(r'[A-Za-z0-9_-]+',a.tag)
 assert 1<=a.seconds<=600
 cue=a.cue.resolve();lua=a.lua.resolve();before=disc(cue)
 assert before['bin_sha256']==a.expect_bin.lower()
 if a.mode=='qa':assert a.seconds<=30,'Old/QA source capped at 30s capture'
 else:
  assert a.approval and a.approval.is_file(),'Final capture requires approved subtitle-complete candidate'
  j=json.loads(a.approval.read_text(encoding='utf-8-sig'))
  assert j['status']=='FINAL_APPROVED' and j['game']==a.game and j['subtitles_verified'] is True and j['bin_sha256']==before['bin_sha256']
  assert j.get('cue_sha256')==before['cue_sha256']
  assert j.get('natural_only') is True
  assert not any(re.search(r'(?i)DEBUG|GOD=1|RUBIES=|FASTLOAD|LOAD_ONLY|SEED_STATE',v) for v in a.env)
  if a.stdin:
   ss=a.stdin.read_text(encoding='utf-8-sig')
   assert not re.search(r'(?m)(^|\s)[~%]|DEBUG|\bCLEAR\b',ss),'Disallow old save state loads or debug commands'
  if a.seed_nvram:
   assert j.get('seed_nvram_sha256')=={str(f.relative_to(a.seed_nvram)):sha(f) for f in a.seed_nvram.rglob('*') if f.is_file()},'Seed must be explicitly approved and hash-bound'
  # Lua is a trusted reviewed local script. Require its hash in approval.
  assert sha(lua) in j['reviewed_lua_sha256'],'Route must be reviewed, not just called natural'
 a.scratch.mkdir(parents=True,exist_ok=True)
 out=a.scratch/f'{a.mode}_{a.game}_{a.tag}';out.mkdir(exist_ok=False)
 # Raw AVI at 768x560x24bit×50/s (~65MB/s), auxiliary panel + overhead.
 assert shutil.disk_usage(out).free>int(a.seconds*72e6)+int(2e9),'Insufficient scratch space'
 for n in ['cfg','nvram','state','snap','ini','diff','input','hiscore']:(out/n).mkdir()
 if a.seed_nvram:shutil.copytree(a.seed_nvram,out/'nvram',dirs_exist_ok=True)
 shutil.copy2(lua,out/'route.lua')
 # Legacy H/ZA route uses dofile("drive.lua"); explicitly copy helper only.
 if (lua.parent/'drive.lua').is_file():shutil.copy2(lua.parent/'drive.lua',out/'drive.lua')
 env=dict(os.environ,MAME_RUN_DIR=str(out),MAME_SNAP_DIR=str(out/'snap'),MAME_STATE_DIR=str(out/'state'))
 for x in a.env:
  k,v=x.split('=',1);env[k]=v
 cmd=[str(MAME/'mame.exe'),'cdimono1','-rompath',str(MAME/'roms'),'-cdrom',str(cue),'-video','none','-sound','none','-throttle' if a.throttle else '-nothrottle','-noreadconfig','-noplugins','-skip_gameinfo','-seconds_to_run',str(a.seconds),'-cfg_directory','cfg','-nvram_directory','nvram','-state_directory','state','-snapshot_directory','snap','-inipath','ini','-diff_directory','diff','-input_directory','input','-autoboot_script','route.lua','-aviwrite','capture.avi','-wavwrite','capture.wav','-snapview','native','-nosnapbilinear','-frameskip','0','-noautoframeskip','-samplerate','48000']
 meta={'mode':a.mode,'game':a.game,'tag':a.tag,'disc':before,'lua_sha256':sha(lua),'environment':a.env,'stdin':str(a.stdin)if a.stdin else None,'command':cmd,'mame_sha256':sha(MAME/'mame.exe'),'started':time.time()}
 dump(out/'capture_meta.json',meta)
 data=(a.stdin.read_text(encoding='utf-8-sig')+'\n').encode('ascii') if a.stdin else b''
 with (out/'mame.log').open('wb') as log:
  proc=sp.run(cmd,cwd=out,env=env,input=data,stdout=log,stderr=sp.STDOUT,creationflags=sp.CREATE_NO_WINDOW,timeout=max(180,a.seconds*4))
 assert proc.returncode==0,proc.returncode
 assert disc(cue)==before
 avis=[]
 for f in sorted(out.rglob('*.avi')):
  j=probe(f);v=next(x for x in j['streams'] if x['codec_type']=='video');au=next(x for x in j['streams']if x['codec_type']=='audio')
  record={'path':str(f),'width':v['width'],'height':v['height'],'frames':int(v['nb_frames']),'fps':v['r_frame_rate'],'audio_rate':int(au['sample_rate']),'channels':au['channels'],'sha256':sha(f)}
  avis.append(record)
 primary=[x for x in avis if x['width']>=384 and x['height']>=240]
 assert primary and all(x['audio_rate']==48000 and x['channels']==2 for x in primary)
 meta.update(avis=avis,primary=primary,wav_sha256=sha(out/'capture.wav'),finished=time.time(),exit_code=proc.returncode)
 dump(out/'capture_meta.json',meta);print(json.dumps(meta,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
