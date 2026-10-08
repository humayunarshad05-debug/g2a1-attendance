"""Dependency-free synthetic vectors. NOT face-recognition accuracy evidence."""
import _bootstrap
import argparse
import math
import time
from pathlib import Path
from sg3.core import build_gallery, Matcher, write_json
from sg3.evaluation import export_run, csv_file


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', default='results/mock')
    a = p.parse_args()
    gallery = build_gallery([('S001',[1,0,0]),('S002',[0,1,0])], 'MOCK_VECTOR_V1', 'mock')
    samples = [('easy_1','S001',[.95,0,math.sqrt(1-.95**2)]),
               ('easy_2','S002',[0,.95,math.sqrt(1-.95**2)]),
               ('hard_known','S001',[.5,0,math.sqrt(.75)]),
               ('wrong_identity','S001',[0,.9,math.sqrt(.19)]),
               ('easy_unknown','UNKNOWN',[0,0,1]),
               ('near_unknown','UNKNOWN',[.4,0,math.sqrt(.84)])]
    out = Path(a.output)
    write_json(out/'gallery.json', gallery)
    write_json(out/'samples.json', [{'sample':s,'truth':t,'embedding':v} for s,t,v in samples])
    summaries = []
    for name, metric, threshold in [('cosine_0363','cosine',.363),('cosine_060','cosine',.6),('l2_11287','l2',math.sqrt(2-2*.363))]:
        matcher = Matcher(gallery, metric, threshold)
        rows = []
        for sample, truth, vector in samples:
            start = time.perf_counter()
            result = matcher.match(vector)
            rows.append(dict(result, sample=sample, truth=truth, latency_ms=(time.perf_counter()-start)*1000))
        report = export_run(out/name, rows, {'evidence':'SYNTHETIC MATCHER ONLY - not face model or Jetson benchmark',
                                            'metric':metric,'threshold':threshold,'timing_scope':'3D mock gallery matching only'})
        summaries.append(dict(configuration=name, **report['metrics']))
    csv_file(out/'comparison.csv', summaries)
    columns = ['configuration','accuracy','far','frr','unknown_rejection_rate','wrong_identity_count']
    table = '| '+' | '.join(columns)+' |\n| '+' | '.join(['---']*len(columns))+' |\n'
    table += '\n'.join('| '+' | '.join(str(r[k]) for k in columns)+' |' for r in summaries)
    (out/'comparison.md').write_text('# Synthetic matcher demonstration only\n\n'+table+'\n',encoding='utf-8')
    print('SYNTHETIC MATCHER DEMO - no real faces, no model accuracy claims\n'+table)


if __name__ == '__main__':
    main()
