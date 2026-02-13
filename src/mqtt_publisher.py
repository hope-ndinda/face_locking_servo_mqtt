import paho.mqtt.client as mqtt
import json
import time

TEAM_ID = "hope_y3"   # CHANGE if needed
BROKER_IP = "YOUR_VPS_IP"
BROKER_PORT = 1883

TOPIC = f"vision/{TEAM_ID}/movement"

client = mqtt.Client()
client.connect(BROKER_IP, BROKER_PORT, 60)

last_status = None

def publish(status):
    global last_status

    if status == last_status:
        return

    payload = {
        "status": status,
        "confidence": 1.0,
        "timestamp": int(time.time())
    }

    client.publish(TOPIC, json.dumps(payload))
    last_status = status
