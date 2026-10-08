"""Fetch pinned OpenCV Zoo ONNX models and verify against Git LFS SHA256."""
import _bootstrap
import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

REVISION = '47534e27c9851bb1128ccc0102f1145e27f23f98'
FILES = ['face_detection_yunet/face_detection_yunet_2023mar.onnx',
         'face_recognition_sface/face_recognition_sface_2021dec.onnx']


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent':'CS477-SG3/1.0'})
    with urllib.request.urlopen(request, timeout=180) as r:
        return r.read()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',default='models')
    a = p.parse_args()
    root = Path(a.output)
    root.mkdir(parents=True,exist_ok=True)
    manifest = []
    for relative in FILES:
        raw = f'https://raw.githubusercontent.com/opencv/opencv_zoo/{REVISION}/models/{relative}'
        pointer = fetch(raw).decode('utf-8')
        expected = next(line.split('sha256:')[1] for line in pointer.splitlines() if line.startswith('oid sha256:'))
        size = int(next(line.split()[1] for line in pointer.splitlines() if line.startswith('size ')))
        path = root/Path(relative).name
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==expected:
            data = path.read_bytes()
        else:
            data = fetch(f'https://media.githubusercontent.com/media/opencv/opencv_zoo/{REVISION}/models/{relative}')
        if len(data)!=size or hashlib.sha256(data).hexdigest()!=expected:
            raise RuntimeError(f'Checksum/size mismatch: {relative}')
        path.write_bytes(data)
        license_data = fetch(raw.rsplit('/',1)[0]+'/LICENSE')
        (root/(Path(relative).parent.name+'.LICENSE')).write_bytes(license_data)
        manifest.append({'file':path.name,'sha256':expected,'bytes':size,'revision':REVISION,'source':raw})
        print(f'Verified {path.name}: {size} bytes')
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
