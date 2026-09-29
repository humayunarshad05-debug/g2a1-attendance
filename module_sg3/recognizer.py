"""
SG-3  Student Face Recognition
INPUT : one aligned face from SG-2 (112x112x3 uint8 BGR) + its face_id
OUTPUT: {"face_id", "student_id" (or "UNKNOWN"), "confidence" (0..1)}

HOW FACE RECOGNITION WORKS (simple version):
  1. EMBEDDING: turn a face image into a list of numbers (a "fingerprint" vector).
     Same person -> similar vectors. Different people -> different vectors.
  2. ENROLLMENT: store one (or a few) fingerprints for every registered student.
     This stored list is called the "gallery".
  3. MATCHING: for a new face, compare its fingerprint with every student in the
     gallery using COSINE SIMILARITY (1.0 = identical direction, 0 = unrelated).
  4. OPEN-SET REJECTION: if even the BEST match is below a THRESHOLD, answer
     "UNKNOWN". This is how strangers are NOT forced into being a student.

BASELINE HERE: the "fingerprint" is just the tiny resized image itself (raw pixels).
It works on our cartoon mock faces but is WEAK on real faces (lighting, pose).
Labs 4-6: replace embed() with a real deep model, e.g. ArcFace / MobileFaceNet
(InsightFace, ONNX) - everything else in this file stays the same.
"""
import cv2
import numpy as np

UNKNOWN = "UNKNOWN"


class FaceRecognizer:
    def __init__(self, threshold=0.92):
        self.threshold = threshold   # 0.92 chosen on MOCK data only (genuine ~0.99, closest impostor 0.86). Re-tune on real faces in Lab 5-6!
        self.gallery = {}            # student_id -> list of embeddings

    # ----- 1. embedding (swap this function for a deep model later) -----
    @staticmethod
    def embed(face):
        small = cv2.resize(face, (24, 24), interpolation=cv2.INTER_AREA).astype(np.float32) - 128.0
        v = small.flatten()
        return v / (np.linalg.norm(v) + 1e-8)

    # ----- 2. enrollment -----
    def enroll(self, student_id, aligned_face):
        self.gallery.setdefault(student_id, []).append(self.embed(aligned_face))

    def save(self, path):
        np.savez(path, **{sid: np.stack(e) for sid, e in self.gallery.items()})

    def load(self, path):
        data = np.load(path)
        self.gallery = {sid: list(data[sid]) for sid in data.files}

    # ----- 3 + 4. matching with open-set rejection -----
    def process(self, face_id, aligned_face):
        if not self.gallery:
            return {"face_id": face_id, "student_id": UNKNOWN, "confidence": 0.0}
        q = self.embed(aligned_face)
        best_id, best_sim = UNKNOWN, -1.0
        for sid, embs in self.gallery.items():
            sim = max(float(np.dot(q, e)) for e in embs)
            if sim > best_sim:
                best_id, best_sim = sid, sim
        conf = float(np.clip(best_sim, 0.0, 1.0))
        if best_sim < self.threshold:
            best_id = UNKNOWN
        # confidence = similarity to the closest enrolled student (0..1)
        return {"face_id": face_id, "student_id": best_id, "confidence": round(conf, 3)}
