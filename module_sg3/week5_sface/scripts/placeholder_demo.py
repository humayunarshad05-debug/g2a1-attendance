"""One command: model-backed geometric execution demo. No personal data."""
import _bootstrap
import subprocess
import sys
from pathlib import Path


def main():
    module = Path(__file__).resolve().parents[1]
    commands = [
        ['scripts/generate_placeholders.py'],
        ['scripts/enroll.py','--input','data/placeholders/enroll','--aligned','--gallery','galleries/placeholder.json'],
        ['scripts/infer.py','--gallery','galleries/placeholder.json','--input','data/placeholders/sg2.jsonl','--output','results/placeholder_run/predictions.jsonl'],
        ['scripts/experiment.py','--configs','configs/sface_cosine.json','configs/sface_strict.json','configs/sface_l2.json',
         '--galleries','galleries/placeholder.json','galleries/placeholder.json','galleries/placeholder.json',
         '--manifest','data/placeholders/manifest.csv','--evidence','placeholder','--output','results/placeholder_run/experiment'],
        ['scripts/demo.py','--gallery','galleries/placeholder.json','--source','data/placeholders/test/S001',
         '--aligned','--output','results/placeholder_run/demo']]
    print('SFace geometric execution demonstration. These are NOT real faces or recognition benchmarks.',flush=True)
    for command in commands:
        subprocess.run([sys.executable]+command,cwd=module,check=True)


if __name__=='__main__': main()
