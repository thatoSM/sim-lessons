"""Offline tests: no ROS, no Gazebo. Run from the lesson-9 folder: python3 -m unittest discover tests"""
import os
import sys
import tempfile
import unittest

import numpy as np

LESSON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, LESSON)

import detector as dt  # noqa: E402
import make_dummy_model  # noqa: E402
import onnx  # noqa: E402


class TestPreprocess(unittest.TestCase):
    def test_letterbox_shape_and_padding(self):
        img = np.zeros((480, 640, 3), np.uint8)  # 4:3 picture -> padded top and bottom
        blob, scale, pad_x, pad_y = dt.letterbox(img, 640)
        self.assertEqual(blob.shape, (1, 3, 640, 640))
        self.assertAlmostEqual(scale, 1.0)
        self.assertEqual((pad_x, pad_y), (0, 80))
        self.assertAlmostEqual(float(blob[0, 0, 0, 0]), 114 / 255, places=5)  # grey padding

    def test_box_goes_back_to_picture_pixels(self):
        # a 320 x 240 picture is scaled by 2 and padded 80 px at top and bottom
        rows = [(100.0, 180.0, 300.0, 380.0, 0.9, 1)]
        out = dt.to_original(rows, 2.0, 0, 80, 320, 240, ['a', 'b'])
        self.assertEqual((out[0].x1, out[0].y1, out[0].x2, out[0].y2), (50.0, 50.0, 150.0, 150.0))
        self.assertEqual(out[0].label, 'b')

    def test_box_is_clipped_to_the_picture(self):
        out = dt.to_original([(-50.0, 0.0, 9999.0, 640.0, 0.9, 0)], 1.0, 0, 0, 640, 480, ['a'])
        self.assertEqual((out[0].x1, out[0].x2, out[0].y2), (0.0, 640.0, 480.0))


class TestDecode(unittest.TestCase):
    def test_end_to_end_layout_filters_by_confidence(self):
        out = np.zeros((1, 300, 6), np.float32)
        out[0, 0] = [10, 20, 30, 40, 0.9, 2]
        out[0, 1] = [10, 20, 30, 40, 0.1, 3]  # too unsure
        rows = dt.decode(out, conf=0.25)
        self.assertEqual(rows, [(10, 20, 30, 40, np.float32(0.9).item(), 2)])

    def test_classic_layout_merges_overlapping_boxes(self):
        # 2 classes, 3 candidate boxes: two nearly identical of class 0, one far away of class 1
        out = np.zeros((1, 6, 3), np.float32)
        out[0, :, 0] = [100, 100, 50, 50, 0.9, 0.0]
        out[0, :, 1] = [102, 101, 50, 50, 0.8, 0.0]
        out[0, :, 2] = [400, 300, 60, 60, 0.0, 0.7]
        rows = dt.decode(out, conf=0.25)
        self.assertEqual(sorted(r[5] for r in rows), [0, 1])  # one box per object
        first = [r for r in rows if r[5] == 0][0]
        self.assertAlmostEqual(first[0], 75.0)  # cx - w/2

    def test_iou(self):
        self.assertAlmostEqual(dt.iou((0, 0, 10, 10), (0, 0, 10, 10)), 1.0)
        self.assertAlmostEqual(dt.iou((0, 0, 10, 10), (20, 20, 30, 30)), 0.0)


class TestDummyModel(unittest.TestCase):
    def test_whole_pipeline_with_onnxruntime(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'dummy.onnx')
            onnx.save(make_dummy_model.build(), path)
            det = dt.Detector(path, ['taxi', 'bakkie'])
            self.assertEqual(det.providers[0], 'CPUExecutionProvider')
            found = det.detect(np.zeros((480, 640, 3), np.uint8))
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].label, 'taxi')
        # 640 x 480 is padded 80 px top and bottom, so y moves up by 80 px
        self.assertEqual((found[0].x1, found[0].y1), (220.0, 140.0))

    def test_draw_keeps_picture_size(self):
        img = np.zeros((480, 640, 3), np.uint8)
        out = dt.draw(img, [dt.Detection(10, 10, 100, 100, 0.9, 0, 'taxi')])
        self.assertEqual(out.shape, img.shape)
        self.assertGreater(int(out.sum()), 0)  # something was drawn
        self.assertEqual(int(img.sum()), 0)    # the original is untouched

    def test_names_files(self):
        self.assertEqual(len(dt.load_names(os.path.join(LESSON, 'coco.names'))), 80)
        self.assertEqual(dt.load_names(os.path.join(LESSON, 'road_scene.names'))[0], 'taxi')


if __name__ == '__main__':
    unittest.main()
