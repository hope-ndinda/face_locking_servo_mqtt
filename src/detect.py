import cv2
import numpy as np
import mediapipe as mp
from .recognize import recognize_face
from .face_locking_controller import handle_locked_face, tracker

mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

def main():
    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    cap = cv2.VideoCapture(1)
    face_id = 0

    print("Face Locking System — press Q to quit")

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = cascade.detectMultiScale(gray, 1.1, 5, minSize=(80, 80))

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_mesh.process(frame_rgb)

        if len(faces) == 0:
            tracker.mark_missing()

        # Convert landmarks ONCE per frame
        landmarks = None
        if results.multi_face_landmarks:
            lm = results.multi_face_landmarks[0].landmark
            h, w, _ = frame.shape
            landmarks = np.array(
                [(int(p.x * w), int(p.y * h)) for p in lm]
            )

        for (x, y, w_box, h_box) in faces:
            crop = frame[y:y+h_box, x:x+w_box]
            name, sim = recognize_face(crop, face_id)

            locked, actions = handle_locked_face(
                name,
                (x, y, x + w_box, y + h_box),
                landmarks
            )

            # Rectangle color & label
            if locked and name == tracker.target_name:
                color = (255, 0, 0)
                label = f"{name} [LOCKED]"
            elif name != "UNKNOWN":
                color = (0, 255, 0)
                label = name
            else:
                color = (0, 0, 255)
                label = "UNKNOWN"

            # Draw rectangle based on locked center if locked
            if locked and tracker.prev_center is not None:
                cx, cy = tracker.prev_center
                x1_draw = cx - w_box // 2
                y1_draw = cy - h_box // 2
                x2_draw = cx + w_box // 2
                y2_draw = cy + h_box // 2
                cv2.rectangle(frame, (x1_draw, y1_draw), (x2_draw, y2_draw), color, 2)
            else:
                cv2.rectangle(frame, (x, y), (x + w_box, y + h_box), color, 2)

            cv2.putText(frame, label, (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

            # Display actions under face
            for i, act in enumerate(actions):
                cv2.putText(frame, act,
                            (x, y + h_box + 30 + i * 25),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7, (255, 255, 255), 2)

            face_id += 1

        cv2.imshow("Face Locking", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
