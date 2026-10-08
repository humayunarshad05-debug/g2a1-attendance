"""User-controlled webcam enrollment; saves embeddings, never raw camera frames."""
import _bootstrap
import argparse
import re
import time
from pathlib import Path
from sg3.core import read_json, write_json, build_gallery, Matcher


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--student-id', required=True)
    p.add_argument('--camera', type=int, default=0)
    p.add_argument('--config', default='configs/sface_cosine.json')
    p.add_argument('--gallery', default='galleries/sface.json')
    p.add_argument('--samples', type=int, default=5)
    a = p.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', a.student_id) or a.student_id == 'UNKNOWN':
        p.error('Student ID must be 1-40 letters/digits/underscore/hyphen; UNKNOWN is reserved')
    if a.samples < 3:
        p.error('Use at least 3 samples')
    import cv2
    from sg3.backends import Embedder, DetectorAligner
    config = read_json(a.config)
    model, detector = Embedder(config), DetectorAligner(config)
    gallery_path = Path(a.gallery)
    previous = read_json(gallery_path) if gallery_path.exists() else None
    if previous:
        Matcher(previous, config['metric'], config['threshold'], model.fingerprint, model.alignment)
    capture = cv2.VideoCapture(a.camera)
    if not capture.isOpened():
        raise RuntimeError('Cannot open webcam. Close other camera applications and check Windows camera access.')
    samples, last_sample = [], -1.
    print('Click the camera window. Press S for each sample; vary pose slightly. Q cancels without saving.')
    print('Enrollment saves embeddings only. Existing samples for this student ID will be replaced after completion.')
    try:
        while len(samples) < a.samples:
            ok, frame = capture.read()
            if not ok:
                raise RuntimeError('Camera stopped returning frames')
            faces = detector.faces(frame)
            for _, box, _ in faces:
                x,y,w,h = map(int,box)
                cv2.rectangle(frame,(x,y),(x+w,y+h),(0,200,0),2)
            message = f'{a.student_id}: {len(samples)}/{a.samples} saved in memory | S capture | Q cancel'
            cv2.putText(frame,message,(10,25),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,255,255),1)
            if len(faces)!=1:
                cv2.putText(frame,'Exactly ONE face must be visible',(10,50),cv2.FONT_HERSHEY_SIMPLEX,.6,(0,0,255),2)
            cv2.imshow('SG3 - enroll student',frame)
            key = cv2.waitKey(30)&255
            if key==ord('q'):
                print('Cancelled; gallery unchanged.')
                return
            if key==ord('s') and len(faces)==1 and time.monotonic()-last_sample > .75:
                samples.append((a.student_id,model.embed(faces[0][0])))
                last_sample=time.monotonic()
                print(f'Captured sample {len(samples)}/{a.samples}')
    finally:
        capture.release()
        cv2.destroyAllWindows()
    gallery=build_gallery(samples,model.fingerprint,model.alignment)
    if previous:
        gallery['identities'] = sorted([r for r in previous['identities'] if r['student_id']!=a.student_id]+gallery['identities'],key=lambda r:r['student_id'])
        gallery['source_hashes'] = [r for r in previous.get('source_hashes',[]) if r['student_id']!=a.student_id]
    gallery['latest_enrollment_source']='interactive webcam; raw frames not saved'
    # Write a sibling temporary file, then atomically replace the gallery.
    pending=gallery_path.with_suffix('.pending.json')
    write_json(pending,gallery)
    pending.replace(gallery_path)
    print(f'Enrolled {a.student_id}; gallery now contains {len(gallery["identities"])} students.')


if __name__=='__main__':
    main()
