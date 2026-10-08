"""Webcam/video/image/folder demo with optional preview and JSONL output."""
import _bootstrap
import argparse
import json
import time
from pathlib import Path
from sg3.core import read_json, write_json


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', default='configs/sface_cosine.json')
    p.add_argument('--gallery', required=True)
    p.add_argument('--source', default='0', help='camera index, video, image or image folder')
    p.add_argument('--output', default='results/demo')
    p.add_argument('--show', action='store_true')
    p.add_argument('--aligned', action='store_true', help='Treat each image as one aligned SG2 crop')
    p.add_argument('--max-frames', type=int, default=300)
    a = p.parse_args()
    import cv2
    from sg3.backends import Embedder, DetectorAligner
    from sg3.service import RecognitionService
    config = read_json(a.config)
    service = RecognitionService(Embedder(config),read_json(a.gallery),config)
    adapter = None if a.aligned else DetectorAligner(config)
    source, capture = Path(a.source), None
    extensions = ('.png','.jpg','.jpeg','.bmp')
    if source.is_dir():
        paths = sorted(p for p in source.iterdir() if p.suffix.lower() in extensions)
    elif source.suffix.lower() in extensions:
        paths = [source]
    else:
        capture = cv2.VideoCapture(int(a.source) if a.source.isdecimal() else a.source)
        if not capture.isOpened():
            raise RuntimeError(f'Cannot open source {a.source}')
        paths = None
    out = Path(a.output)
    out.mkdir(parents=True, exist_ok=True)
    count, faces_count = 0, 0
    start = time.perf_counter()
    try:
        with (out/'predictions.jsonl').open('w',encoding='utf-8') as stream:
            while count < a.max_frames:
                if paths is not None:
                    if count >= len(paths):
                        break
                    frame = cv2.imread(str(paths[count]))
                    if frame is None:
                        raise ValueError(f'Unreadable image {paths[count]}')
                else:
                    ok, frame = capture.read()
                    if not ok:
                        break
                crops = [(frame.copy(),[0.,0.,float(frame.shape[1]),float(frame.shape[0])],1.)] if a.aligned else adapter.faces(frame)
                # Source-relative time for file video; monotonic elapsed for webcam/images.
                timestamp = capture.get(cv2.CAP_PROP_POS_MSEC) if capture and not a.source.isdecimal() else (time.perf_counter()-start)*1000
                for j,(crop,box,confidence) in enumerate(crops):
                    packet = {'schema_version':'sg2.sg3.v1','frame_id':str(count),'face_id':f'{count}:{j}',
                              'timestamp_ms':timestamp,'bbox_xywh':box,'quality_accepted':True,'alignment':config['alignment']}
                    result = service.infer(packet,crop)
                    result['detector_confidence'] = confidence
                    stream.write(json.dumps(result,allow_nan=False)+'\n')
                    faces_count += 1
                    x,y,w,h = map(int,box)
                    color = (0,200,0) if result['status']=='KNOWN' else (0,0,255)
                    cv2.rectangle(frame,(x,y),(x+w,y+h),color,2)
                    cv2.putText(frame,result['student_id'] or result['status'],(max(0,x),max(15,y)),cv2.FONT_HERSHEY_SIMPLEX,.5,color,1)
                count += 1
                if paths is not None:
                    cv2.imwrite(str(out/f'frame_{count:05}.jpg'),frame)
                if a.show:
                    cv2.imshow('SG3 - q to quit',frame)
                    if cv2.waitKey(1)&255 == ord('q'):
                        break
    finally:
        if capture:
            capture.release()
        if a.show:
            cv2.destroyAllWindows()
    elapsed = time.perf_counter()-start
    write_json(out/'session.json', {'frames':count,'faces':faces_count,'wall_seconds':elapsed,
                                  'wall_fps':count/elapsed if elapsed else None,
                                  'scope':'capture/decode + detection/alignment + SG3 + output/preview; excludes initialization'})
    if count == 0:
        raise RuntimeError('No frames read; check source')
    print(f'Processed {count} frames and {faces_count} faces; output: {out}')


if __name__ == '__main__':
    main()
