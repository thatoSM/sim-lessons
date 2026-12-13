"""Lesson 9: run the detector on ONE picture, without ROS.

Usage: python3 try_image.py photo.jpg [--model models/yolo26n.onnx] [--names coco.names] [--conf 0.25] [--gpu]
Writes photo_detected.jpg next to the photo and prints one line per detection.
"""
import argparse
import os
import time

import cv2
from detector import Detector, default_model_path, draw, load_names

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('image')
    parser.add_argument('--model', default=default_model_path())
    parser.add_argument('--names', default=os.path.join(HERE, 'road_scene.names'))
    parser.add_argument('--conf', type=float, default=0.25)
    parser.add_argument('--gpu', action='store_true')
    args = parser.parse_args()

    img = cv2.imread(args.image)
    if img is None:
        raise SystemExit(f'cannot read {args.image}')
    det = Detector(args.model, load_names(args.names), args.conf, args.gpu)
    print(f'running on {det.providers[0]}')
    det.detect(img)  # WHY once first: the first call is slow (memory setup) and would spoil the timing
    start = time.perf_counter()
    found = det.detect(img)
    print(f'{len(found)} detections in {(time.perf_counter() - start) * 1000:.0f} ms')
    for d in found:
        print(f'  {d.label:12s} {d.score:.2f}  box ({d.x1:.0f}, {d.y1:.0f}) to ({d.x2:.0f}, {d.y2:.0f})')
    out = os.path.splitext(args.image)[0] + '_detected.jpg'
    cv2.imwrite(out, draw(img, found))
    print(f'wrote {out}')


if __name__ == '__main__':
    main()
