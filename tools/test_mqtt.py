#!/usr/bin/env python3
"""
MQTT Test Script - Manual Servo Control
Use this to test your ESP8266 servo without running the full vision system
"""

import paho.mqtt.client as mqtt
import json
import time
import sys

# Configuration
MQTT_BROKER = "157.173.101.159"
MQTT_PORT = 1883
TEAM_ID = "y3d_team7"  # ⚠️ Change to your team ID

MOVEMENT_TOPIC = f"vision/{TEAM_ID}/movement"

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"✓ Connected to MQTT broker at {MQTT_BROKER}:{MQTT_PORT}")
        print(f"Publishing to topic: {MOVEMENT_TOPIC}")
    else:
        print(f"✗ Connection failed with code {rc}")

def publish_command(client, command):
    """Publish a movement command"""
    message = {
        "status": command,
        "confidence": 1.0,
        "timestamp": int(time.time())
    }
    
    payload = json.dumps(message)
    result = client.publish(MOVEMENT_TOPIC, payload, qos=1)
    
    if result.rc == mqtt.MQTT_ERR_SUCCESS:
        print(f"✓ Published: {command}")
    else:
        print(f"✗ Publish failed")

def main():
    print("\n" + "="*60)
    print("MQTT SERVO TEST TOOL")
    print("="*60)
    print(f"Team ID: {TEAM_ID}")
    print(f"Broker: {MQTT_BROKER}:{MQTT_PORT}")
    print("="*60)
    
    # Connect to MQTT
    client = mqtt.Client(client_id=f"test_tool_{TEAM_ID}")
    client.on_connect = on_connect
    
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
        client.loop_start()
        time.sleep(2)  # Wait for connection
        
        print("\nCommands:")
        print("  l  - Move LEFT")
        print("  r  - Move RIGHT")
        print("  c  - CENTER (no face)")
        print("  h  - Hold (centered)")
        print("  q  - Quit")
        print("\nPress a key + Enter:\n")
        
        while True:
            cmd = input("> ").strip().lower()
            
            if cmd == 'q':
                print("Quitting...")
                break
            elif cmd == 'l':
                publish_command(client, "MOVE_LEFT")
            elif cmd == 'r':
                publish_command(client, "MOVE_RIGHT")
            elif cmd == 'c':
                publish_command(client, "NO_FACE")
            elif cmd == 'h':
                publish_command(client, "CENTERED")
            else:
                print("Unknown command. Use l/r/c/h/q")
            
            time.sleep(0.1)
    
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        client.loop_stop()
        client.disconnect()
        print("Disconnected")

if __name__ == "__main__":
    main()