"""Download the small YuNet face model (~230-350 KB) into models/.
Used by mock_sg1.py (stand-in for SG1) and by SG2's 'yunet_roi' landmark finder.
Run once:  python download_models.py
"""
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(HERE, "models", "face_detection_yunet_2023mar.onnx")
URLS = [
    # official OpenCV Zoo model (Git-LFS, served through github.com/.../raw/)
    "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
    # backup: original authors' repository
    "https://raw.githubusercontent.com/ShiqiYu/libfacedetection.train/master/onnx/yunet_n_640_640.onnx",
]

os.makedirs(os.path.dirname(DEST), exist_ok=True)
if os.path.exists(DEST) and os.path.getsize(DEST) > 10000:
    print("Model already present:", DEST)
else:
    for url in URLS:
        try:
            print("Downloading", url)
            urllib.request.urlretrieve(url, DEST)
            if os.path.getsize(DEST) > 10000:      # a tiny file = Git-LFS pointer, not the model
                print("OK ->", DEST, os.path.getsize(DEST), "bytes")
                break
            print("  got a pointer file, trying next source")
        except Exception as e:
            print("  failed:", e)
    else:
        print("Could not download YuNet. SG2 still works using the Haar eye method.")
