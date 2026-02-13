import cv2
import mediapipe as mp
import numpy as np

class FaceTracker:
    def __init__(self):
        self.mp_face = mp.solutions.face_detection
        self.detector = self.mp_face.FaceDetection(model_selection=0)

    def process(self, frame):
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.detector.process(rgb)

        if not results.detections:
            return None

        detection = results.detections[0]
        bbox = detection.location_data.relative_bounding_box

        cx = int((bbox.xmin + bbox.width / 2) * w)

        if cx < w * 0.4:
            return ("MOVE_LEFT", detection.score[0])
        elif cx > w * 0.6:
            return ("MOVE_RIGHT", detection.score[0])
        else:
            return ("CENTERED", detection.score[0])