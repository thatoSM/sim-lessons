"""Lesson 9: run a YOLO ONNX model on one picture. No ROS in this file, so it is easy to test.

Pipeline: letterbox (resize + grey padding) -> onnxruntime -> decode the output -> boxes in the
ORIGINAL picture's pixels.

Two ONNX output layouts exist, and this file understands both by looking at the shape:
  * end-to-end (YOLO26 default, no NMS needed):  (1, N, 6)        rows = x1 y1 x2 y2 score class
  * classic (YOLOv8 / YOLO11):                   (1, 4 + classes, anchors)  rows = cx cy w h, then scores
"""
import os
from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class Detection:
    x1: float
    y1: float
    x2: float
    y2: float
    score: float
    class_id: int
    label: str


def load_names(path):
    """One class name per line; the line number is the class id. Same idea as roadscene/classes.py."""
    with open(path) as f:
        return [line.strip() for line in f if line.strip()]


def letterbox(img_bgr, size=640):
    """Resize keeping the aspect ratio, pad with grey. Returns (NCHW float32 RGB 0-1, scale, pad_x, pad_y)."""
    h, w = img_bgr.shape[:2]
    scale = size / max(h, w)
    nh, nw = round(h * scale), round(w * scale)
    resized = cv2.resize(img_bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
    canvas = np.full((size, size, 3), 114, np.uint8)  # 114 = the grey YOLO was trained with
    top, left = (size - nh) // 2, (size - nw) // 2
    canvas[top:top + nh, left:left + nw] = resized
    rgb = canvas[:, :, ::-1]  # OpenCV is BGR, the model wants RGB
    blob = np.ascontiguousarray(rgb.transpose(2, 0, 1)[None], dtype=np.float32) / 255.0
    return blob, scale, left, top


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def nms(boxes, scores, class_ids, iou_threshold=0.45):
    """Non-maximum suppression: when boxes overlap a lot, keep only the best one of the same class."""
    order = sorted(range(len(boxes)), key=lambda i: -scores[i])
    keep = []
    for i in order:
        if all(class_ids[i] != class_ids[j] or iou(boxes[i], boxes[j]) < iou_threshold for j in keep):
            keep.append(i)
    return keep


def decode(output, conf):
    """Turn raw model output into [(x1, y1, x2, y2, score, class_id)] in LETTERBOXED pixels."""
    out = np.asarray(output)
    if out.ndim == 3:
        out = out[0]
    if out.shape[1] == 6:  # end-to-end: already one box per object
        rows = [r for r in out if r[4] >= conf]
        return [(r[0], r[1], r[2], r[3], float(r[4]), int(r[5])) for r in rows]
    # Classic layout: (4 + classes, anchors). Flip so each row is one candidate box.
    cand = out.T
    scores_all = cand[:, 4:]
    class_ids = scores_all.argmax(axis=1)
    scores = scores_all.max(axis=1)
    mask = scores >= conf
    cand, class_ids, scores = cand[mask], class_ids[mask], scores[mask]
    boxes = [(c[0] - c[2] / 2, c[1] - c[3] / 2, c[0] + c[2] / 2, c[1] + c[3] / 2) for c in cand]
    keep = nms(boxes, scores, class_ids)
    return [(*boxes[i], float(scores[i]), int(class_ids[i])) for i in keep]


def to_original(rows, scale, pad_x, pad_y, width, height, names):
    """Undo the letterbox: subtract the padding, divide by the scale, clip to the picture."""
    result = []
    for x1, y1, x2, y2, score, cid in rows:
        box = [(x1 - pad_x) / scale, (y1 - pad_y) / scale, (x2 - pad_x) / scale, (y2 - pad_y) / scale]
        box = [min(max(box[0], 0.0), width), min(max(box[1], 0.0), height),
               min(max(box[2], 0.0), width), min(max(box[3], 0.0), height)]
        label = names[cid] if 0 <= cid < len(names) else f'class_{cid}'
        result.append(Detection(*box, score, cid, label))
    return result


def draw(img_bgr, detections):
    """Return a copy of the picture with a box and label on every detection."""
    out = img_bgr.copy()
    for d in detections:
        p1, p2 = (int(d.x1), int(d.y1)), (int(d.x2), int(d.y2))
        cv2.rectangle(out, p1, p2, (0, 255, 0), 2)
        cv2.putText(out, f'{d.label} {d.score:.2f}', (p1[0], max(p1[1] - 4, 12)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    return out


def make_session(model_path, use_gpu=False):
    import onnxruntime as ort
    # WHY the fallback list: if CUDA is not installed, onnxruntime quietly uses the CPU instead of crashing
    providers = ['CUDAExecutionProvider', 'CPUExecutionProvider'] if use_gpu else ['CPUExecutionProvider']
    return ort.InferenceSession(model_path, providers=providers)


class Detector:
    def __init__(self, model_path, names, conf=0.25, use_gpu=False):
        self.session = make_session(model_path, use_gpu)
        inp = self.session.get_inputs()[0]
        self.input_name = inp.name
        # Shape is [1, 3, H, W]; H is a number for a fixed-size export. 640 if the model says "dynamic".
        self.size = inp.shape[2] if isinstance(inp.shape[2], int) else 640
        self.names = names
        self.conf = conf

    @property
    def providers(self):
        return self.session.get_providers()

    def detect(self, img_bgr):
        blob, scale, pad_x, pad_y = letterbox(img_bgr, self.size)
        output = self.session.run(None, {self.input_name: blob})[0]
        rows = decode(output, self.conf)
        h, w = img_bgr.shape[:2]
        return to_original(rows, scale, pad_x, pad_y, w, h, self.names)


def default_model_path():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, 'models', 'dummy.onnx')
