# References and claim boundaries

Checked 2026-10-08 for this build:

- [OpenCV Zoo SFace](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface): source/model and paper *SFace: Sigmoid-Constrained Hypersphere Loss for Robust Face Recognition*. Primary implementation uses the OpenCV API; this repository's original orchestration code is separate.
- [OpenCV DNN face tutorial](https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html): detector/alignment/recognition API and starting-point threshold. Published verification examples are not classroom identification measurements.
- [SFace original source](https://github.com/zhongyy/SFace) and [paper](https://ieeexplore.ieee.org/document/9318547).
- [InsightFace Python source](https://github.com/deepinsight/insightface/tree/master/python-package), [ArcFace ONNX preprocessing](https://github.com/deepinsight/insightface/blob/master/python-package/insightface/model_zoo/arcface_onnx.py), [official model releases](https://github.com/deepinsight/insightface/releases/tag/v0.7). Alternative uses the buffalo_s recognition model. Paper: *ArcFace: Additive Angular Margin Loss for Deep Face Recognition* ([CVPR paper](https://openaccess.thecvf.com/content_CVPR_2019/html/Deng_ArcFace_Additive_Angular_Margin_Loss_for_Deep_Face_Recognition_CVPR_2019_paper.html)). Code and pretrained-model terms differ; official pretrained models are non-commercial research only.
- [NVIDIA JetPack](https://developer.nvidia.com/embedded/jetpack): check supported platform/runtime before deployment.

The earlier conversation's 99/100 ranking and Jetson scores are not adopted as verified evidence. This package does not re-establish a full 5–10-candidate literature screening. SFace is primary because the requested OpenCV implementation has direct alignment/embedding APIs and a small integration surface; buffalo_s is the optional model experiment. Ranking bonus requires the team to verify at least three candidates and score all ten criteria from the PDF.

Not Verified: target-board performance, classroom accuracy, real-time feasibility under full-system load, current meaningful repository activity for all prior candidates, buffalo_s execution (unless added to verification log), and class-specific operating point. No upstream benchmark is relabeled as a local result.

Models are third-party assets with their own LICENSE files under `models/`. No model training is performed. Original project code can be licensed by the student team after confirming its submission policy; no ownership of upstream assets is claimed.
