"""
ESP8266 Servo Controller for Face-Locked System
Phase 1: Open-Loop Actuation
Author: Face-Locking Team
Hardware: ESP8266, Servo Motor (D1/GPIO5)
"""

import network
import time
from umqtt.simple import MQTTClient
from machine import Pin, PWM
import ujson

# ==================== CONFIGURATION ====================
# WiFi Configuration
WIFI_SSID = "RCA"
WIFI_PASSWORD = "@RcaNyabihu2023"

# MQTT Configuration
MQTT_BROKER = "157.173.101.159"  # VPS IP from assignment
MQTT_PORT = 1883
TEAM_ID = "y3d_team7"  # ⚠️ CHANGE THIS TO YOUR UNIQUE TEAM ID
CLIENT_ID = f"esp8266_{TEAM_ID}"

# MQTT Topics
MOVEMENT_TOPIC = f"vision/{TEAM_ID}/movement"
HEARTBEAT_TOPIC = f"vision/{TEAM_ID}/heartbeat"

# Servo Configuration
SERVO_PIN = 5  # D1 = GPIO5
SERVO_FREQ = 50  # Standard servo frequency (50Hz)
SERVO_MIN_DUTY = 26  # ~0.5ms pulse (0°)
SERVO_MAX_DUTY = 128  # ~2.5ms pulse (180°)
SERVO_CENTER_DUTY = 77  # ~1.5ms pulse (90°)

# Movement Configuration
SERVO_STEP = 5  # Degrees to move per command
SERVO_MIN_ANGLE = 0
SERVO_MAX_ANGLE = 180
SERVO_CENTER_ANGLE = 90

# ==================== GLOBALS ====================
servo_pwm = None
current_angle = SERVO_CENTER_ANGLE
mqtt_client = None
led = Pin(2, Pin.OUT)  # Built-in LED for status


# ==================== FUNCTIONS ====================

def blink_led(times=1, delay=0.1):
    """Blink LED for status indication"""
    for _ in range(times):
        led.value(0)  # LED on (inverted)
        time.sleep(delay)
        led.value(1)  # LED off
        time.sleep(delay)


def connect_wifi():
    """Connect to WiFi network"""
    print(f"\n{'='*50}")
    print("CONNECTING TO WIFI")
    print(f"{'='*50}")
    
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    
    if wlan.isconnected():
        print("Already connected!")
        print(f"IP Address: {wlan.ifconfig()[0]}")
        return True
    
    print(f"Connecting to: {WIFI_SSID}")
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)
    
    # Wait for connection
    timeout = 20
    while not wlan.isconnected() and timeout > 0:
        print(".", end="")
        blink_led(1, 0.1)
        time.sleep(0.5)
        timeout -= 0.5
    
    if wlan.isconnected():
        print("\n✓ WiFi Connected!")
        print(f"IP Address: {wlan.ifconfig()[0]}")
        blink_led(3, 0.1)
        return True
    else:
        print("\n✗ WiFi Connection Failed!")
        return False


def angle_to_duty(angle):
    """Convert angle (0-180) to PWM duty cycle"""
    # Clamp angle
    angle = max(SERVO_MIN_ANGLE, min(SERVO_MAX_ANGLE, angle))
    
    # Linear interpolation
    duty = int(SERVO_MIN_DUTY + (angle / 180.0) * (SERVO_MAX_DUTY - SERVO_MIN_DUTY))
    return duty


def move_servo(angle):
    """Move servo to specified angle"""
    global current_angle
    
    # Clamp angle
    angle = max(SERVO_MIN_ANGLE, min(SERVO_MAX_ANGLE, angle))
    
    duty = angle_to_duty(angle)
    servo_pwm.duty(duty)
    current_angle = angle
    
    print(f"Servo moved to: {angle}° (duty: {duty})")


def init_servo():
    """Initialize servo motor"""
    global servo_pwm
    
    print(f"\n{'='*50}")
    print("INITIALIZING SERVO")
    print(f"{'='*50}")
    
    servo_pwm = PWM(Pin(SERVO_PIN), freq=SERVO_FREQ)
    
    # Center the servo
    move_servo(SERVO_CENTER_ANGLE)
    time.sleep(0.5)
    
    print("✓ Servo initialized and centered")


def process_movement(message):
    """Process movement command from MQTT"""
    global current_angle
    
    try:
        data = ujson.loads(message)
        status = data.get("status", "UNKNOWN")
        
        print(f"\n>>> Received: {status}")
        
        if status == "MOVE_LEFT":
            new_angle = current_angle - SERVO_STEP
            move_servo(new_angle)
            blink_led(1, 0.05)
            
        elif status == "MOVE_RIGHT":
            new_angle = current_angle + SERVO_STEP
            move_servo(new_angle)
            blink_led(1, 0.05)
            
        elif status == "CENTERED":
            # Face is centered, no movement needed
            print("Face centered - holding position")
            
        elif status == "NO_FACE":
            # No face detected, return to center
            print("No face - returning to center")
            move_servo(SERVO_CENTER_ANGLE)
            
        else:
            print(f"Unknown status: {status}")
            
    except Exception as e:
        print(f"Error processing message: {e}")


def mqtt_callback(topic, msg):
    """MQTT message callback"""
    try:
        topic_str = topic.decode('utf-8')
        msg_str = msg.decode('utf-8')
        
        if topic_str == MOVEMENT_TOPIC:
            process_movement(msg_str)
            
    except Exception as e:
        print(f"Callback error: {e}")


def connect_mqtt():
    """Connect to MQTT broker"""
    global mqtt_client
    
    print(f"\n{'='*50}")
    print("CONNECTING TO MQTT BROKER")
    print(f"{'='*50}")
    print(f"Broker: {MQTT_BROKER}:{MQTT_PORT}")
    print(f"Client ID: {CLIENT_ID}")
    print(f"Team ID: {TEAM_ID}")
    
    try:
        mqtt_client = MQTTClient(
            client_id=CLIENT_ID,
            server=MQTT_BROKER,
            port=MQTT_PORT,
            keepalive=60
        )
        
        mqtt_client.set_callback(mqtt_callback)
        mqtt_client.connect()
        
        # Subscribe to movement topic
        mqtt_client.subscribe(MOVEMENT_TOPIC)
        
        print(f"✓ Connected to MQTT broker")
        print(f"✓ Subscribed to: {MOVEMENT_TOPIC}")
        blink_led(5, 0.1)
        
        # Send heartbeat
        send_heartbeat()
        
        return True
        
    except Exception as e:
        print(f"✗ MQTT Connection Failed: {e}")
        return False


def send_heartbeat():
    """Send heartbeat message"""
    try:
        heartbeat = ujson.dumps({
            "node": "esp8266",
            "status": "ONLINE",
            "angle": current_angle,
            "timestamp": time.time()
        })
        
        mqtt_client.publish(HEARTBEAT_TOPIC, heartbeat)
        print(f"Heartbeat sent: angle={current_angle}°")
        
    except Exception as e:
        print(f"Heartbeat error: {e}")


def main_loop():
    """Main program loop"""
    print(f"\n{'='*50}")
    print("STARTING MAIN LOOP")
    print(f"{'='*50}")
    print("Listening for face movement commands...")
    
    heartbeat_interval = 30  # seconds
    last_heartbeat = time.time()
    
    while True:
        try:
            # Check for MQTT messages
            mqtt_client.check_msg()
            
            # Send periodic heartbeat
            if time.time() - last_heartbeat > heartbeat_interval:
                send_heartbeat()
                last_heartbeat = time.time()
            
            time.sleep(0.01)  # Small delay to prevent busy-waiting
            
        except KeyboardInterrupt:
            print("\n\nShutdown requested...")
            break
            
        except Exception as e:
            print(f"Loop error: {e}")
            time.sleep(1)


def cleanup():
    """Cleanup and disconnect"""
    print("\n\nCleaning up...")
    
    try:
        # Center servo
        move_servo(SERVO_CENTER_ANGLE)
        time.sleep(0.5)
        
        # Disconnect MQTT
        if mqtt_client:
            mqtt_client.disconnect()
            print("✓ MQTT disconnected")
            
    except Exception as e:
        print(f"Cleanup error: {e}")
    
    print("Goodbye!")


# ==================== MAIN PROGRAM ====================

def main():
    """Main program entry point"""
    print("\n" + "="*50)
    print("ESP8266 SERVO CONTROLLER - PHASE 1")
    print(f"Team ID: {TEAM_ID}")
    print("="*50)
    
    # Turn off LED initially
    led.value(1)
    
    # Connect to WiFi
    if not connect_wifi():
        print("Failed to connect to WiFi. Exiting.")
        return
    
    # Initialize servo
    init_servo()
    
    # Connect to MQTT
    if not connect_mqtt():
        print("Failed to connect to MQTT. Exiting.")
        return
    
    # Start main loop
    try:
        main_loop()
    except Exception as e:
        print(f"Fatal error: {e}")
    finally:
        cleanup()


# Run the program
if __name__ == "__main__":
    main()