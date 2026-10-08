"""Run fixed aligned-image manifest across configurations; no threshold tuning on test."""
import _bootstrap
import argparse
import csv
import time
from pathlib import Path
from sg3.core import read_json, digest, Matcher
from sg3.evaluation import export_run, csv_file


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--configs', nargs='+', required=True)
    p.add_argument('--galleries', nargs='+', required=True, help='One gallery per config (paths may repeat)')
    p.add_argument('--manifest', required=True, help='CSV: path,student_id,split,condition; aligned crops only')
    p.add_argument('--split', choices=['validation','test'], default='test')
    p.add_argument('--output', default='results/real')
    p.add_argument('--warmup', type=int, default=5)
    p.add_argument('--evidence', choices=['face-data','placeholder'], default='face-data')
    a = p.parse_args()
    if len(a.configs) != len(a.galleries):
        p.error('Supply one gallery for each configuration')
    if a.warmup < 0:
        p.error('warmup must be nonnegative')
    import cv2
    from sg3.backends import Embedder
    with open(a.manifest, encoding='utf-8', newline='') as f:
        all_rows = list(csv.DictReader(f))
    selected = [r for r in all_rows if r['split']==a.split]
    if not selected or not any(r['student_id']=='UNKNOWN' for r in selected) or not any(r['student_id']!='UNKNOWN' for r in selected):
        raise ValueError('Selected split must contain both enrolled and UNKNOWN samples')
    images = []
    for row in selected:
        path = Path(a.manifest).resolve().parent/row['path']
        images.append((row, cv2.imread(str(path)), digest(path)))
    summaries = []
    for index, (config_path, gallery_path) in enumerate(zip(a.configs, a.galleries)):
        config, gallery = read_json(config_path), read_json(gallery_path)
        model = Embedder(config)
        matcher = Matcher(gallery, config['metric'], config['threshold'], model.fingerprint, model.alignment)
        enrolled = {r['student_id'] for r in gallery['identities']}
        if any(r['student_id']!='UNKNOWN' and r['student_id'] not in enrolled for r in selected):
            raise ValueError('Manifest known identity is missing from gallery')
        source_hashes = {r['sha256'] for r in gallery.get('source_hashes',[])}
        if any(h in source_hashes for _,_,h in images):
            raise ValueError('Enrollment/evaluation image leakage detected')
        for _ in range(a.warmup):
            matcher.match(model.embed(images[0][1]))
        rows = []
        for row, image, image_hash in images:
            start = time.perf_counter()
            prediction = matcher.match(model.embed(image))
            elapsed = (time.perf_counter()-start)*1000
            rows.append(dict(prediction, sample=row['path'], truth=row['student_id'],
                             condition=row.get('condition','unspecified'), latency_ms=elapsed, sha256=image_hash))
        run_name = f'{index:02d}_{Path(config_path).stem}'
        report = export_run(Path(a.output)/run_name, rows,
                            {'evidence':a.evidence, 'config':config, 'model_fingerprint':model.fingerprint,
                             'gallery_sha256':digest(gallery_path), 'manifest_sha256':digest(a.manifest),
                             'split':a.split, 'warmup':a.warmup, 'opencv':cv2.__version__,
                             'timing_scope':'embedding + gallery search; excludes decode/detection/alignment/model load'})
        summaries.append(dict(configuration=run_name, metric=config['metric'], threshold=config['threshold'], **report['metrics']))
    csv_file(Path(a.output)/'comparison.csv', summaries)
    fields = ['configuration','accuracy','far','frr','unknown_rejection_rate','wrong_identity_count','mean_latency_ms']
    table = '# Evidence: '+a.evidence+'\n\n'
    if a.evidence == 'placeholder':
        table += '**Geometric input execution check; not face-recognition accuracy or a hardware benchmark.**\n\n'
    table += '| '+' | '.join(fields)+' |\n| '+' | '.join(['---']*len(fields))+' |\n'
    table += '\n'.join('| '+' | '.join(str(r[k]) for k in fields)+' |' for r in summaries)
    (Path(a.output)/'comparison.md').write_text(table+'\n', encoding='utf-8')
    print(table)


if __name__ == '__main__':
    main()
