"""Enrollment CLI v1.0.0; never silently skips ambiguous/no-face images."""
import _bootstrap
import argparse
from pathlib import Path
from sg3.core import read_json, write_json, build_gallery, digest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', default='configs/sface_cosine.json')
    p.add_argument('--input', required=True, help='root/student_id/*.jpg or *.png')
    p.add_argument('--gallery', required=True)
    p.add_argument('--aligned', action='store_true', help='Input already follows SG2 112x112 contract')
    a = p.parse_args()
    import cv2
    from sg3.backends import Embedder, DetectorAligner
    config = read_json(a.config)
    embedder = Embedder(config)
    adapter = None if a.aligned else DetectorAligner(config)
    samples, sources = [], []
    for identity in sorted(Path(a.input).iterdir()):
        if not identity.is_dir():
            continue
        for path in sorted(identity.iterdir()):
            if path.suffix.lower() not in ('.png','.jpg','.jpeg','.bmp'):
                continue
            image = cv2.imread(str(path))
            if image is None:
                raise ValueError(f'Unreadable image: {path}')
            if adapter:
                faces = adapter.faces(image)
                if len(faces) != 1:
                    raise ValueError(f'{path}: expected exactly one face, found {len(faces)}')
                image = faces[0][0]
            samples.append((identity.name, embedder.embed(image)))
            sources.append({'student_id': identity.name, 'sha256': digest(path)})
    gallery = build_gallery(samples, embedder.fingerprint, embedder.alignment)
    gallery['source_hashes'] = sources
    write_json(a.gallery, gallery)
    print(f'Enrolled {len(gallery["identities"])} identities from {len(samples)} samples into {a.gallery}')


if __name__ == '__main__':
    main()
