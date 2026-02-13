import cv2
from mqtt_publisher import publish
from face_locking_controller import compute_movement

cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    height, width, _ = frame.shape

    # FAKE BBOX for testing (replace with real detection)
    bbox = (200, 100, 350, 300)
    name = "Hope"

    status = compute_movement(name, bbox, width)
    publish(status)

    cv2.imshow("Vision Node", frame)

    if cv2.waitKey(1) == 27:
        break

cap.release()
cv2.destroyAllWindows()
