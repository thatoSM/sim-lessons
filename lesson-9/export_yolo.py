"""Lesson 9: download a small pretrained YOLO and export it to ONNX. Run once on your PC.

    pip install ultralytics
    python3 export_yolo.py                      # yolo26n.pt -> models/yolo26n.onnx (80 COCO classes)

LICENCE NOTE: Ultralytics YOLO is AGPL-3.0. Fine for learning and a personal portfolio project. If you
distribute a product built on it (or run it as a network service), the AGPL requires you to publish your
source too, or buy Ultralytics' enterprise licence. That is why this repo does not ship the weights.
"""
import argparse
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--weights', default='yolo26n.pt', help='name to download, or your own best.pt')
    parser.add_argument('--imgsz', type=int, default=640)
    args = parser.parse_args()

    from ultralytics import YOLO
    model = YOLO(args.weights)
    # Same export call as the road-scene-detector notebook, so the output layout is identical
    exported = model.export(format='onnx', imgsz=args.imgsz, simplify=True, dynamic=False)
    target = os.path.join(HERE, 'models', os.path.splitext(os.path.basename(args.weights))[0] + '.onnx')
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.move(exported, target)
    print(f'wrote {target}')
    print('Try it:  python3 try_image.py photo.jpg --model', target, '--names coco.names')


if __name__ == '__main__':
    main()
