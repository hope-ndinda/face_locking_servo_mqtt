import cv2
import time
import json
import paho.mqtt.client as mqtt
from config import *
from face_tracker import FaceTracker

client = mqtt.Client()
client.connect(MQTT_BROKER, MQTT_PORT, 60)

tracker = FaceTracker()

cap = cv2.VideoCapture(0)

def publish_status(status, confidence=1.0):
    payload = {
        "status": status,
        "confidence": confidence,
        "timestamp": int(time.time())
    }
    client.publish(MOVEMENT_TOPIC, json.dumps(payload))
    print("Published:", payload)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    result = tracker.process(frame)

    if result:
        status, confidence = result
        publish_status(status, confidence)
    else:
        publish_status("NO_FACE", 0.0)

    cv2.imshow("Vision Node", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()