"""
PC Vision Node - Face Detection and Tracking
Phase 1: Open-Loop Actuation
Detects faces and publishes movement commands via MQTT
"""

import cv2
import paho.mqtt.client as mqtt
import json
import time
import numpy as np
from datetime import datetime

# ==================== CONFIGURATION ====================

# MQTT Configuration
MQTT_BROKER = "157.173.101.159"  # VPS IP
MQTT_PORT = 1883
TEAM_ID = "y3d_team7"  # ⚠️ CHANGE THIS TO YOUR UNIQUE TEAM ID
CLIENT_ID = f"pc_vision_{TEAM_ID}"

# MQTT Topics
MOVEMENT_TOPIC = f"vision/{TEAM_ID}/movement"
HEARTBEAT_TOPIC = f"vision/{TEAM_ID}/heartbeat"

# Vision Configuration
CAMERA_INDEX = 0  # Default camera
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# Face Detection
CASCADE_PATH = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'

# Tracking Configuration
CENTER_TOLERANCE = 50  # Pixels from center to be considered "centered"
MIN_FACE_SIZE = (80, 80)  # Minimum face size to detect
DETECTION_CONFIDENCE = 0.7  # Not used for Haar, but kept for future

# Movement States
MOVE_LEFT = "MOVE_LEFT"
MOVE_RIGHT = "MOVE_RIGHT"
CENTERED = "CENTERED"
NO_FACE = "NO_FACE"

# Publishing Configuration
PUBLISH_DELAY = 0.1  # Minimum seconds between MQTT publishes (prevent flooding)


# ==================== GLOBALS ====================
mqtt_client = None
last_publish_time = 0
last_state = None
frame_center_x = FRAME_WIDTH // 2


# ==================== MQTT FUNCTIONS ====================

def on_connect(client, userdata, flags, rc):
    """MQTT connection callback"""
    if rc == 0:
        print("✓ Connected to MQTT broker")
        send_heartbeat("ONLINE")
    else:
        print(f"✗ Connection failed with code {rc}")


def on_disconnect(client, userdata, rc):
    """MQTT disconnection callback"""
    if rc != 0:
        print("✗ Unexpected disconnection from MQTT")


def connect_mqtt():
    """Initialize and connect to MQTT broker"""
    global mqtt_client
    
    print(f"\n{'='*50}")
    print("CONNECTING TO MQTT BROKER")
    print(f"{'='*50}")
    print(f"Broker: {MQTT_BROKER}:{MQTT_PORT}")
    print(f"Client ID: {CLIENT_ID}")
    print(f"Team ID: {TEAM_ID}")
    
    mqtt_client = mqtt.Client(client_id=CLIENT_ID)
    mqtt_client.on_connect = on_connect
    mqtt_client.on_disconnect = on_disconnect
    
    try:
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
        mqtt_client.loop_start()
        time.sleep(1)  # Wait for connection
        return True
    except Exception as e:
        print(f"✗ MQTT connection error: {e}")
        return False


def publish_movement(state, confidence=1.0, face_x=None):
    """Publish movement command to MQTT"""
    global last_publish_time, last_state
    
    current_time = time.time()
    
    # Rate limiting: only publish if enough time has passed OR state changed
    if current_time - last_publish_time < PUBLISH_DELAY and state == last_state:
        return
    
    try:
        message = {
            "status": state,
            "confidence": round(confidence, 2),
            "timestamp": int(time.time()),
            "face_x": face_x
        }
        
        payload = json.dumps(message)
        result = mqtt_client.publish(MOVEMENT_TOPIC, payload, qos=1)
        
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            last_publish_time = current_time
            last_state = state
            print(f"Published: {state} (x={face_x})")
        else:
            print(f"Publish failed: {result.rc}")
            
    except Exception as e:
        print(f"Publish error: {e}")


def send_heartbeat(status="ONLINE"):
    """Send heartbeat message"""
    try:
        message = {
            "node": "pc",
            "status": status,
            "timestamp": int(time.time())
        }
        
        mqtt_client.publish(HEARTBEAT_TOPIC, json.dumps(message))
        
    except Exception as e:
        print(f"Heartbeat error: {e}")


# ==================== VISION FUNCTIONS ====================

def init_camera():
    """Initialize camera capture"""
    print(f"\n{'='*50}")
    print("INITIALIZING CAMERA")
    print(f"{'='*50}")
    
    cap = cv2.VideoCapture(CAMERA_INDEX)
    
    if not cap.isOpened():
        print("✗ Failed to open camera")
        return None
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    
    print(f"✓ Camera initialized: {FRAME_WIDTH}x{FRAME_HEIGHT}")
    return cap


def detect_face(frame, face_cascade):
    """Detect face in frame and return the largest one"""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Detect faces
    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=MIN_FACE_SIZE
    )
    
    if len(faces) == 0:
        return None
    
    # Return the largest face
    largest_face = max(faces, key=lambda rect: rect[2] * rect[3])
    return largest_face


def determine_movement(face_rect, frame_width):
    """Determine movement state based on face position"""
    if face_rect is None:
        return NO_FACE, 0, None
    
    x, y, w, h = face_rect
    face_center_x = x + w // 2
    
    # Calculate offset from frame center
    offset = face_center_x - frame_width // 2
    
    # Determine movement
    if abs(offset) < CENTER_TOLERANCE:
        return CENTERED, 0.9, face_center_x
    elif offset < 0:
        return MOVE_LEFT, 0.85, face_center_x
    else:
        return MOVE_RIGHT, 0.85, face_center_x


def draw_tracking_overlay(frame, face_rect, state):
    """Draw tracking visualization on frame"""
    frame_height, frame_width = frame.shape[:2]
    center_x = frame_width // 2
    
    # Draw center line
    cv2.line(frame, (center_x, 0), (center_x, frame_height), (0, 255, 0), 2)
    
    # Draw center tolerance zone
    left_bound = center_x - CENTER_TOLERANCE
    right_bound = center_x + CENTER_TOLERANCE
    cv2.line(frame, (left_bound, 0), (left_bound, frame_height), (255, 255, 0), 1)
    cv2.line(frame, (right_bound, 0), (right_bound, frame_height), (255, 255, 0), 1)
    
    # Draw face rectangle and center point
    if face_rect is not None:
        x, y, w, h = face_rect
        face_center_x = x + w // 2
        face_center_y = y + h // 2
        
        # Color based on state
        if state == CENTERED:
            color = (0, 255, 0)  # Green
        elif state == MOVE_LEFT:
            color = (255, 0, 0)  # Blue
        elif state == MOVE_RIGHT:
            color = (0, 0, 255)  # Red
        else:
            color = (128, 128, 128)  # Gray
        
        # Draw face rectangle
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        
        # Draw face center
        cv2.circle(frame, (face_center_x, face_center_y), 5, color, -1)
        
        # Draw line from face to center
        cv2.line(frame, (face_center_x, face_center_y), (center_x, face_center_y), color, 1)
    
    # Draw status text
    status_text = f"Status: {state}"
    cv2.putText(frame, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                0.7, (0, 255, 0), 2)
    
    # Draw team ID
    cv2.putText(frame, f"Team: {TEAM_ID}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (255, 255, 255), 2)
    
    return frame


# ==================== MAIN PROGRAM ====================

def main():
    """Main program loop"""
    print("\n" + "="*50)
    print("PC VISION NODE - PHASE 1")
    print(f"Team ID: {TEAM_ID}")
    print("="*50)
    
    # Connect to MQTT
    if not connect_mqtt():
        print("Cannot proceed without MQTT connection")
        return
    
    # Initialize camera
    cap = init_camera()
    if cap is None:
        print("Cannot proceed without camera")
        mqtt_client.loop_stop()
        return
    
    # Load face cascade
    print("\nLoading face detection model...")
    face_cascade = cv2.CascadeClassifier(CASCADE_PATH)
    
    if face_cascade.empty():
        print("✗ Failed to load face cascade")
        cap.release()
        mqtt_client.loop_stop()
        return
    
    print("✓ Face detection model loaded")
    
    print(f"\n{'='*50}")
    print("STARTING FACE TRACKING")
    print(f"{'='*50}")
    print("Press 'q' to quit")
    print("Press 'c' to recenter (simulate NO_FACE)")
    
    last_heartbeat = time.time()
    heartbeat_interval = 30  # seconds
    
    try:
        while True:
            # Read frame
            ret, frame = cap.read()
            if not ret:
                print("Failed to read frame")
                break
            
            # Detect face
            face_rect = detect_face(frame, face_cascade)
            
            # Determine movement
            state, confidence, face_x = determine_movement(face_rect, FRAME_WIDTH)
            
            # Publish movement command
            publish_movement(state, confidence, face_x)
            
            # Draw overlay
            display_frame = draw_tracking_overlay(frame.copy(), face_rect, state)
            
            # Show frame
            cv2.imshow('Face Tracking - Press Q to quit', display_frame)
            
            # Send periodic heartbeat
            if time.time() - last_heartbeat > heartbeat_interval:
                send_heartbeat()
                last_heartbeat = time.time()
            
            # Handle keyboard
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("\nQuitting...")
                break
            elif key == ord('c'):
                print("\nManual recenter triggered")
                publish_movement(NO_FACE, 1.0, None)
    
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    
    except Exception as e:
        print(f"\nError in main loop: {e}")
    
    finally:
        # Cleanup
        print("\nCleaning up...")
        send_heartbeat("OFFLINE")
        time.sleep(0.5)
        
        cap.release()
        cv2.destroyAllWindows()
        mqtt_client.loop_stop()
        mqtt_client.disconnect()
        
        print("✓ Cleanup complete")
        print("Goodbye!")


if __name__ == "__main__":
    main()