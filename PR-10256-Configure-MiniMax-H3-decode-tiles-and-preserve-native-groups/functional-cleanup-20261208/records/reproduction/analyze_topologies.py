"""Compare complete same-topology RGB outputs and record P1/P2 replacement evidence."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
FRAME_COUNT=294
p=argparse.ArgumentParser();p.add_argument('--receipt',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
receipt=json.loads(args.receipt.read_text());assert receipt['state']=='succeeded' and receipt['result']['drained'];source=Path(receipt['directory'])/'command';args.output.mkdir(exist_ok=False)
expected=864*480*3*FRAME_COUNT;report={'source_job':receipt['id'],'topologies':{}}
for cards in (1,2):
 baseline=source/f'p{cards}'/'main-default'/'frames.rgb';candidate=source/f'p{cards}'/'geometry-json'/'frames.rgb';assert baseline.stat().st_size==candidate.stat().st_size==expected
 row={'cards':cards,'geometry':{'reference':[256,64],'candidate':[288,16]},'quality':{}}
 for metric,pattern in (('psnr',r'average:(inf|[0-9.]+)'),('ssim',r'All:([0-9.]+)')):
  frame_log=args.output/f'p{cards}-{metric}-frames.log';cmd=['ffmpeg','-nostdin','-hide_banner','-f','rawvideo','-pixel_format','rgb24','-video_size','864x480','-framerate','24','-i',str(baseline),'-f','rawvideo','-pixel_format','rgb24','-video_size','864x480','-framerate','24','-i',str(candidate),'-filter_complex_threads','2','-filter_complex',f'[0:v]format=gbrp[a];[1:v]format=gbrp[b];[a][b]{metric}=stats_file={frame_log}','-an','-f','null','-'];result=subprocess.run(cmd,text=True,capture_output=True,check=True);(args.output/f'p{cards}-{metric}.log').write_text(result.stderr);assert len(frame_log.read_text().splitlines())==FRAME_COUNT;number=re.findall(pattern,result.stderr)[-1];row['quality'][metric]='inf' if number=='inf' else float(number)
 for label,path in (('native',baseline),('geometry',candidate)):
  preview=args.output/f'p{cards}-{label}.mp4';subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','864x480','-framerate','24','-i',str(path),'-c:v','libx264','-threads','4','-preset','veryfast','-crf','22','-pix_fmt','yuv420p','-movflags','+faststart',str(preview)],check=True);assert preview.stat().st_size<10_000_000
  with path.open('rb') as handle:row[label+'_rgb_sha256']=hashlib.file_digest(handle,'sha256').hexdigest()
 report['topologies'][f'p{cards}']=row
(args.output/'topology-quality.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
