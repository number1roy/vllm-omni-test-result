"""Verify current JSON-only decode modes and complete same-geometry output identities."""
import argparse,json
from pathlib import Path
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--results',type=Path,required=True);args=p.parse_args();configs=json.loads((root/'configurations.json').read_text());arms={}
for arm,cfg in configs.items():
 freeze=json.loads((root/('freeze-main.json' if arm=='main-default' else 'freeze.json')).read_text());rows=[json.loads((args.results/arm/f'rank-{rank}.json').read_text()) for rank in range(8)]
 for rank,row in enumerate(rows):
  assert (row['rank'],row['world'],row['status'])==(rank,8,'complete');assert row['source_head']==freeze['source_head'];assert row['installed'] is cfg['installed'];assert row['input_sha256']==freeze['latent_tensor_signatures']['video']['sha256']
 row=rows[0];assert row['schedule'].get('active',False) is cfg['active'];
 if 'status' in cfg:assert row['schedule']['status']==cfg['status']
 arms[arm]={'source_head':row['source_head'],'ranks':len(rows),'full':row['full'][0],'stream':row['stream'][0],'schedule':row['schedule']}
for group in (('main-default','native-default','default-k4'),('native-overlap','json-k2','json-k4','native-k1'),('unstacked-native','unstacked-k1','unstacked-k4')):
 reference=arms[group[0]]
 for arm in group[1:]:assert arms[arm]['full']==reference['full'] and arms[arm]['stream']==reference['stream'],arm
result={'source_head':json.loads((root/'freeze.json').read_text())['source_head'],'rank_records':80,'arms':arms,'verdict':'pass'}
(args.results/'analysis.json').write_text(json.dumps(result,indent=2)+'\n');print('JSON-only native/default/K1/K2/K4 precision passed:80 rank records')
