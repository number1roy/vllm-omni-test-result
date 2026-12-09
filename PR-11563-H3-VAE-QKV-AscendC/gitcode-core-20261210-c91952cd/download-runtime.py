import hashlib
from pathlib import Path
import sys
from urllib.request import Request, urlopen

destination = Path(sys.argv[1] if len(sys.argv) > 1 else 'h3-vae-qkv-337f8756-r3-inputs-and-runtime.zip')
query = Request('https://api.github.com/repos/number1roy/vllm-omni-test-result/releases/assets/856249657',
                headers={'Accept': 'application/octet-stream', 'User-Agent': 'h3-evidence-reader'})
digest = hashlib.sha256()
size = 0
with urlopen(query, timeout=60) as response, destination.open('xb') as output:
    while chunk := response.read(1024 * 1024):
        output.write(chunk)
        digest.update(chunk)
        size += len(chunk)
assert size == 55617274
assert digest.hexdigest() == '64fffe0a0d9cd9152be11a1a1d18b8ebf3fd7e8a53e0de902fc0c36d7f54c989'
print('Verified public runtime archive:', destination, size, digest.hexdigest())
