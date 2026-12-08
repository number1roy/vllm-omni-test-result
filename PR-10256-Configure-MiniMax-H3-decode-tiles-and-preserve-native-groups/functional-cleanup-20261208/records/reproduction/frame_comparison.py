"""Show three aligned full-resolution frames from the two produced videos."""
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parent;out=root/'t2va-media';indices=(24,147,276)
frames=out/'comparison-frames';frames.mkdir(exist_ok=False)
for arm in ('main','pr'):
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-i',str(out/f'{arm}-formal-1.mp4'),
        '-vf','select='+ '+'.join(f'eq(n\\,{i})' for i in indices),'-vsync','0',str(frames/f'{arm}-%d.png')],check=True)
panel=Image.new('RGB',(1728,3*520),(245,245,245));draw=ImageDraw.Draw(panel)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',24)
for row,index in enumerate(indices):
    for column,arm in enumerate(('main','pr')):
        image=Image.open(frames/f'{arm}-{row+1}.png').convert('RGB');assert image.size==(864,480)
        panel.paste(image,(column*864,row*520+40))
        draw.text((column*864+12,row*520+6),f'{arm.upper()} | frame {index} | {index/24:.3f} s',font=font,fill=(20,20,20))
path=out/'produced-frame-comparison.png';panel.save(path)
freeze=json.loads((root/'freeze.json').read_text())
(out/'frame-comparison.json').write_text(json.dumps({'path':str(path),'frame_indices':indices,'source_base':freeze['source_base'],
    'source_head':freeze['source_head'],'viewing_only':True,'resized_or_cropped':False},indent=2)+'\n')
print(path)
