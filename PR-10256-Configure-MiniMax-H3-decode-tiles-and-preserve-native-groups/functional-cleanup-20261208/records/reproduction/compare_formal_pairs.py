"""Compare all three formal produced-video pairs using the same full-frame metrics."""
import json
from pathlib import Path

from analyze_media import metrics

root=Path(__file__).resolve().parent;data=json.loads((root/'t2va-media/t2va-analysis.json').read_text())
output=root/'formal-pair-quality';output.mkdir(exist_ok=False);pairs=[]
for i,(main,pr) in enumerate(zip(data['arms']['main']['formal_samples'],data['arms']['pr']['formal_samples']),start=1):
    assert main['label']==pr['label']==f'formal-{i}'
    row={'pair':i,'main':main['mp4'],'pr':pr['mp4'],**metrics(Path(main['mp4']),Path(pr['mp4']),f'pair-{i}',False,output)}
    pairs.append(row)
(output/'formal-pair-quality.json').write_text(json.dumps({'source_head':data['arms']['pr']['source_head'],'pairs':pairs},indent=2)+'\n');print(json.dumps(pairs,indent=2))
