import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


sys.path.insert(0, '/opt/tiger/liangbowen/benchmark/pr10256-768p-288-16-k4-7598c53f')
from analyze_t2va_campaign import stream_digest


parser = argparse.ArgumentParser()
parser.add_argument('analysis', type=Path)
args = parser.parse_args()
report = json.loads(args.analysis.read_text())
rows = {}
schedules = {}
for arm, record in report['arms'].items():
    rows[arm] = []
    log = Path(record['formal_samples'][0]['mp4']).parent / 'server.log'
    schedules[arm] = [json.JSONDecoder().raw_decode(match.group(1))[0]
                      for line in log.read_text(errors='replace').splitlines()
                      if (match := re.search(r'H3_VAE_RESHAPE (\{.*)', line))]
    for sample in record['formal_samples']:
        video = Path(sample['mp4'])
        with video.open('rb') as handle:
            assert hashlib.file_digest(handle, 'sha256').hexdigest() == sample['mp4_sha256']
        pcm = sample.get('decoded_pcm') or stream_digest(video, ['-vn', '-acodec', 'pcm_f32le', '-f', 'f32le'])
        rgb = sample.get('delivered_rgb') or stream_digest(video, ['-an', '-pix_fmt', 'rgb24', '-f', 'rawvideo'])
        rows[arm].append({'label': sample['label'], 'video': str(video), 'decoded_pcm': pcm, 'delivered_rgb': rgb,
                          'stream_duration_s': sample['media_stream_duration_s'],
                          'stream_start_s': sample['media_stream_start_s'],
                          'av_duration_difference_s': sample['av_duration_difference_s']})
comparisons = {}
for arm in rows:
    if arm == 'main':
        continue
    comparisons['main-vs-' + arm] = [
        {'pair': index, 'decoded_pcm_identical': left['decoded_pcm'] == right['decoded_pcm'],
         'delivered_rgb_identical': left['delivered_rgb'] == right['delivered_rgb']}
        for index, (left, right) in enumerate(zip(rows['main'], rows[arm]), 1)
    ]
head = report['arms']['pr']['source_head']
details = {'source_head': head, 'analysis_sha256': hashlib.sha256(args.analysis.read_bytes()).hexdigest(),
           'arms': rows, 'comparisons': comparisons,
           'scope': 'Decoded original HTTP payloads; previews excluded. RGB equality is delivered-video equality.'}
output = args.analysis.parent
(output / 'media-extra-validation.json').write_text(json.dumps(details, indent=2) + '\n')
(output / 'decode-schedule-validation.json').write_text(json.dumps({'source_head': head, 'arms': schedules}, indent=2) + '\n')
left, right = rows['main'][0]['video'], rows['pr'][0]['video']
selection = '+'.join(f'eq(n\\,{frame})' for frame in (0, 73, 147, 220, 293))
command = ['ffmpeg', '-nostdin', '-hide_banner', '-v', 'error', '-threads', '2', '-i', left,
           '-threads', '2', '-i', right, '-filter_complex_threads', '1', '-filter_complex',
           f'[0:v]select={selection},scale=432:240,tile=1x5[a];[1:v]select={selection},scale=432:240,tile=1x5[b];[a][b]hstack',
           '-frames:v', '1', '-threads', '1', str(output / 'produced-frame-comparison.png')]
subprocess.run(command, capture_output=True, text=True, check=True)
print(json.dumps({'head': head, 'comparisons': comparisons, 'montage': str(output / 'produced-frame-comparison.png')}, indent=2))
