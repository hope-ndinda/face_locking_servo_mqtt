import numpy as np
from .face_tracker import FaceTracker
from .history_logger import start_history, log_action
from .actions import detect_smile, detect_blink, eye_aspect_ratio

tracker = FaceTracker(target_name="Hope")
history_path = None

# MediaPipe landmark indices
LEFT_EYE = [33, 160, 158, 133, 153, 144]
MOUTH_LEFT = 61
MOUTH_RIGHT = 291

def handle_locked_face(name, bbox, landmarks=None):
    global history_path
    actions = []

    locked = tracker.update_lock(name)

    if locked and history_path is None:
        history_path = start_history(tracker.target_name)
        log_action(history_path, "LOCKED")

    if not locked or name != tracker.target_name:
        return locked, actions

    # --------------------
    # Movement detection (LIVE)
    # --------------------
    x1, y1, x2, y2 = bbox
    center = ((x1 + x2) // 2, (y1 + y2) // 2)

    if tracker.prev_center is not None:
        dx = center[0] - tracker.prev_center[0]
        dy = center[1] - tracker.prev_center[1]

        # Detect horizontal/vertical moves
        if dx < -2:
            actions.append("MOVE LEFT")
        elif dx > 2:
            actions.append("MOVE RIGHT")

        if dy < -2:
            actions.append("MOVE UP")
        elif dy > 2:
            actions.append("MOVE DOWN")

        if dx != 0 or dy != 0:
            log_action(history_path, f"MOVE dx:{dx} dy:{dy}")

    tracker.prev_center = center

    # --------------------
    # Smile & Blink detection (LIVE)
    # --------------------
    if landmarks is not None:
        # Smile
        mouth_left = landmarks[MOUTH_LEFT]
        mouth_right = landmarks[MOUTH_RIGHT]
        face_width = x2 - x1
        mouth_width = np.linalg.norm(mouth_right - mouth_left)

        if detect_smile(mouth_width, face_width):
            actions.append("SMILE")
            log_action(history_path, "SMILE")

        # Blink
        eye = landmarks[LEFT_EYE]
        ear = eye_aspect_ratio(eye)

        if detect_blink(ear):
            actions.append("BLINK")
            log_action(history_path, "BLINK")

    return locked, actions
