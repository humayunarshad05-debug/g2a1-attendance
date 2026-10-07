"""Inference CLI v1.0.0: SG2 JSONL plus local aligned crop paths -> SG4 JSONL."""
import _bootstrap
import argparse
import json
from pathlib import Path
from sg3.core import read_json


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', default='configs/sface_cosine.json')
    p.add_argument('--gallery', required=True)
    p.add_argument('--input', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--include-embedding', action='store_true')
    a = p.parse_args()
    import cv2
    from sg3.backends import Embedder
    from sg3.service import RecognitionService
    config = read_json(a.config)
    service = RecognitionService(Embedder(config), read_json(a.gallery), config)
    output = Path(a.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with Path(a.input).open(encoding='utf-8') as src, output.open('w', encoding='utf-8') as dst:
        for line in src:
            if not line.strip():
                continue
            packet = json.loads(line)
            crop = cv2.imread(str(Path(a.input).resolve().parent/packet['crop_path'])) if packet['quality_accepted'] else None
            dst.write(json.dumps(service.infer(packet, crop, a.include_embedding), allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
