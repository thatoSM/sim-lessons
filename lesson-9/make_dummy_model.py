"""Lesson 9: build a tiny fake "detector" in ONNX, for tests and for trying the node without downloads.

It ignores the picture and always reports ONE box in the middle of the 640 x 640 input, class 0,
score 0.9. Real models are just bigger graphs with the same input and output shapes.
Run: python3 make_dummy_model.py            (writes models/dummy.onnx, about 1 KB)
"""
import os

import numpy as np
import onnx
from onnx import TensorProto, helper

HERE = os.path.dirname(os.path.abspath(__file__))
N = 300  # rows in the end-to-end layout; unused rows are all zero (score 0)


def build():
    rows = np.zeros((1, N, 6), dtype=np.float32)
    rows[0, 0] = [220, 220, 420, 420, 0.9, 0]  # x1 y1 x2 y2 score class
    images = helper.make_tensor_value_info('images', TensorProto.FLOAT, [1, 3, 640, 640])
    output = helper.make_tensor_value_info('output0', TensorProto.FLOAT, [1, N, 6])
    const = helper.make_node('Constant', [], ['output0'],
                             value=helper.make_tensor('v', TensorProto.FLOAT, rows.shape, rows.flatten()))
    graph = helper.make_graph([const], 'dummy_detector', [images], [output])
    # WHY opset 13 and ir_version 8: old enough for every onnxruntime version we might meet
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid('', 13)], ir_version=8)
    onnx.checker.check_model(model)
    return model


if __name__ == '__main__':
    path = os.path.join(HERE, 'models', 'dummy.onnx')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    onnx.save(build(), path)
    print(f'wrote {path}')
