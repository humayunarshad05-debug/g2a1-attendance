"""Open-set identification metrics, not pairwise verification FAR/FRR."""
import csv
import platform
import statistics
import sys
from pathlib import Path
from .core import write_json


def metrics(rows):
    if not rows:
        raise ValueError('No evaluation samples')
    known = [r for r in rows if r['truth'] != 'UNKNOWN']
    unknown = [r for r in rows if r['truth'] == 'UNKNOWN']
    ratio = lambda n, d: n/d if d else None
    correct = sum(r['student_id'] == r['truth'] if r['truth'] != 'UNKNOWN' else r['status'] == 'UNKNOWN' for r in rows)
    fa = sum(r['status'] == 'KNOWN' for r in unknown)
    fr = sum(r['status'] == 'UNKNOWN' for r in known)
    wrong = sum(r['status'] == 'KNOWN' and r['student_id'] != r['truth'] for r in known)
    times = sorted(r['latency_ms'] for r in rows)
    avg = statistics.mean(times)
    return {'n': len(rows), 'n_known': len(known), 'n_unknown': len(unknown),
            'accuracy': correct/len(rows), 'false_accept_count': fa, 'false_reject_count': fr,
            'wrong_identity_count': wrong, 'far': ratio(fa,len(unknown)), 'frr': ratio(fr,len(known)),
            'unknown_rejection_rate': ratio(sum(r['status']=='UNKNOWN' for r in unknown),len(unknown)),
            'known_identification_rate': ratio(sum(r['student_id']==r['truth'] for r in known),len(known)),
            'quality_rejected_count': sum(r['status']=='REJECTED' for r in rows),
            'mean_latency_ms': avg, 'p50_latency_ms': statistics.median(times),
            'p95_latency_ms': times[max(0, __import__('math').ceil(.95*len(times))-1)],
            'serial_faces_per_second': 1000/avg if avg else None}


def rss_mb():
    try:
        import psutil
        return psutil.Process().memory_info().rss/1024**2
    except ImportError:
        return None


def csv_file(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text('', encoding='utf-8')
        return
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def export_run(out, rows, metadata):
    out = Path(out)
    report = {'metrics': metrics(rows), 'metadata': metadata,
              'environment': {'platform': platform.platform(), 'python': sys.version,
                              'rss_mb_at_end': rss_mb()}}
    write_json(out/'metrics.json', report)
    csv_file(out/'predictions.csv', rows)
    errors = [r for r in rows if not (r['student_id']==r['truth'] if r['truth']!='UNKNOWN' else r['status']=='UNKNOWN')]
    write_json(out/'errors.json', errors)
    return report
