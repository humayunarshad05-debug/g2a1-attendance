"""Geometric 112x112 images, not people or realistic face test data."""
import _bootstrap
import argparse
import csv
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',default='data/placeholders')
    a = p.parse_args()
    import cv2
    import numpy as np
    root = Path(a.output)
    records, packets = [], []
    for identity, color in [('S001',(40,160,230)),('S002',(180,80,100)),('UNKNOWN',(80,190,80))]:
        for split in ['enroll','validation','test']:
            if identity=='UNKNOWN' and split=='enroll':
                continue
            image = np.full((112,112,3),25,dtype=np.uint8)
            shift = {'enroll':0,'validation':2,'test':-2}[split]
            cv2.circle(image,(56+shift,56),42,color,-1)
            cv2.circle(image,(41+shift,45),5,(0,0,0),-1)
            cv2.circle(image,(71+shift,45),5,(0,0,0),-1)
            cv2.line(image,(40,76+shift),(72,76+shift),(0,0,0),3)
            path = root/split/identity/'placeholder.png'
            path.parent.mkdir(parents=True,exist_ok=True)
            cv2.imwrite(str(path),image)
            if split!='enroll':
                records.append({'path':path.relative_to(root).as_posix(),'student_id':identity,'split':split,'condition':'GEOMETRIC_PLACEHOLDER'})
            if split=='test':
                packets.append({'schema_version':'sg2.sg3.v1','frame_id':str(len(packets)),'face_id':str(len(packets)),
                                'timestamp_ms':len(packets)*100,'bbox_xywh':[0,0,112,112],'quality_accepted':True,
                                'alignment':'arcface5_112_v1','crop_path':path.relative_to(root).as_posix()})
    with (root/'manifest.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['path','student_id','split','condition']); w.writeheader(); w.writerows(records)
    (root/'sg2.jsonl').write_text('\n'.join(json.dumps(p) for p in packets)+'\n',encoding='utf-8')
    (root/'README.md').write_text('Generated geometric placeholders. Not human faces. Use only for execution/interface checks.\n',encoding='utf-8')
    print(root)


if __name__=='__main__':
    main()
