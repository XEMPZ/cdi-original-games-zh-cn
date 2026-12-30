from pathlib import Path as P
import subprocess as sp,json,hashlib,wave,time,shutil
r=P(__file__).resolve().parent
old=P(r'SCRATCH/DOT_CDI_CAPTURE_20261230\wand_r7a_video')
edl=json.loads((old/'final_edl_refined.json').read_text('utf8'))
while not (r/'game_frame_end.json').exists():time.sleep(1)
end=json.loads((r/'game_frame_end.json').read_text())
edl[3]['source_frame_end_exclusive']=end
edl[8]['source_frame_end_exclusive']+=6500-end
out=r/'fastparts';out.mkdir(exist_ok=True)
offset=0
for row in edl:
 k,a,b,tag=row['index'],row['source_frame_first'],row['source_frame_end_exclusive'],row['source'];n=b-a;p=out/f'{k:02d}.mkv';prior=r/'parts'/p.name;cap=r/f'final_wand_{tag}'
 while True:
  try:
   meta=json.loads((cap/'capture_meta.json').read_text('utf8'))
   if meta['exit_code']==0:break
  except (KeyError,FileNotFoundError,json.JSONDecodeError):pass
  time.sleep(2)
 assert meta['primary'][0]['frames']>=b
 if (r/f'{tag}_edl.json').exists() and prior.exists():shutil.copy2(prior,p)
 else:
  src=P(meta['primary'][0]['path'])
  if not src.exists():src=cap/'full-native-lossless.mkv'
  sp.run(['ffmpeg','-v','error','-filter_threads','2','-i',str(src),'-map','0:v:0','-map','0:a:0','-vf',f'trim=start_frame={a}:end_frame={b},setpts=N/(50*TB),scale=1440:1080:flags=neighbor,setsar=1,format=yuv420p','-af',f'atrim=start_sample={a*960}:end_sample={b*960},asetpts=N/SR/TB','-r','50','-frames:v',str(n),'-c:v','libx264','-preset','veryfast','-crf','16','-threads','3','-g','100','-c:a','pcm_s16le',str(p)],check=True)
 pcm=sp.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:a:0','-f','s16le','-'])
 with wave.open(str(cap/'capture.wav'),'rb') as f:f.setpos(a*960);expected=f.readframes(n*960)
 assert pcm==expected and len(pcm)==n*960*4
 row.update(output_frame_first=offset,output_frame_end_exclusive=offset+n,duration_seconds=n/50,source_audio_wav_sample_exact=True,exact_pcm_sha256=hashlib.sha256(pcm).hexdigest(),capture_bin_sha256=meta['disc']['bin_sha256'],source_native_avi_sha256=meta['primary'][0]['sha256'])
 offset+=n;print('encoded verified',k,tag,a,b,flush=True)
assert offset==15000
(r/'fast_edl.json').write_text(json.dumps(edl,ensure_ascii=False,indent=2),encoding='utf8')
(r/'fastparts.txt').write_text(''.join(f"file 'fastparts/{k:02d}.mkv'\n" for k in range(9)),encoding='ascii')
dest=r/'WOG_r9fixed_release_fast_300s.mp4'
sp.run(['ffmpeg','-v','error','-f','concat','-safe','0','-i',str(r/'fastparts.txt'),'-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',str(dest)],check=True)
print('final',dest.stat().st_size,hashlib.file_digest(dest.open('rb'),'sha256').hexdigest(),flush=True)
