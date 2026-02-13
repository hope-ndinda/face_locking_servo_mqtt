# Face-Locking System - Phase 1: Open-Loop Actuation

## 🎯 Project Overview

A distributed vision-control system that detects and tracks faces using computer vision, then controls a servo motor via MQTT messaging to follow the detected face movement. This implementation follows a publish-subscribe architecture with strict component isolation.


## ✅ Phase 1 Requirements

### What This Phase Validates:
- ✅ MQTT communication with proper topic isolation
- ✅ Servo actuation logic (open-loop)
- ✅ WebSocket real-time updates
- ✅ System stability in shared-broker environment
- ✅ No interference between teams

### Phase 1 Constraints:
- Camera is **fixed** on PC (does NOT move with servo)
- Servo has a pointer/stick attached
- Vision frame does NOT change when servo rotates
- This is simulation/validation before mechanical integration

## 🔧 Hardware Setup

### ESP8266 Wiring (Servo to ESP8266MOD)
```
Servo Wire    →  ESP8266 Pin
─────────────────────────────
Red (Power)   →  5V (Vin)
Brown (GND)   →  GND
Yellow (Data) →  D1 (GPIO5)
```

### Components Required:
- ESP8266 (NodeMCU or equivalent)
- Standard Servo Motor (SG90 or similar)
- USB cable for ESP8266
- Pointer/stick attached to servo (Phase 1)
- Webcam (PC)

## 📁 Project Structure

```
facelocking_phase1/
├── pc_vision/              # Python - Face detection & tracking
│   ├── face_tracker.py     # Main vision script
│   └── requirements.txt    # Python dependencies
├── esp8266/                # MicroPython - Servo controller
│   └── main.py             # ESP8266 firmware
├── backend/                # Node.js - MQTT→WebSocket bridge
│   ├── server.js           # Backend service
│   └── package.json        # Node dependencies
├── dashboard/              # HTML/JS - Web interface
│   └── index.html          # Real-time dashboard
└── README.md               # This file
```

## 🚀 Installation & Setup

### 1. PC Vision Node (Python)

```bash
cd pc_vision

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure TEAM_ID
nano face_tracker.py
# Change TEAM_ID = "y3d_team7" to your unique ID

# Run the vision tracker
python face_tracker.py
```

### 2. ESP8266 Setup (MicroPython)
### 3. Backend Service (Node.js)

```bash
cd backend

# Install Node.js dependencies
npm install

# Configure TEAM_ID
nano server.js
# Change TEAM_ID = "y3d_team7" to your unique ID

# Run the backend service
npm start

# For development with auto-reload:
npm install -g nodemon
npm run dev
```

### 4. Web Dashboard

```bash
cd dashboard


nano index.html
# Serve the dashboard
# Option 1: Python HTTP server
python3 -m http.server 8000

# Option 2: Node.js http-server
npm install -g http-server
http-server -p 8000

# Option 3: Upload to VPS and use nginx
scp index.html user@157.173.101.159:/var/www/html/

# Access dashboard at:
# http://localhost:8000  (local)
# http://157.173.101.159  (VPS)
```

## 🌐 VPS Deployment




### Deploy Backend Service on VPS

```bash
# Upload backend code
scp -r backend/ user@157.173.101.159:~/facelocking/

# SSH into VPS
ssh user@157.173.101.159

# Setup backend
cd ~/facelocking/backend
npm install

# Run with PM2 (process manager)
sudo npm install -g pm2
pm2 start server.js --name facelocking-backend
pm2 save
pm2 startup

# Check logs
pm2 logs facelocking-backend
```

### Configure Firewall

```bash
# Allow MQTT and WebSocket ports
sudo ufw allow 1883/tcp  # MQTT
sudo ufw allow 9002/tcp  # WebSocket
sudo ufw allow 80/tcp    # HTTP (dashboard)
sudo ufw reload
```

## 📡 MQTT Topics

### Topic Structure
```
vision/<TEAM_ID>/movement    # PC → Broker → ESP8266, Dashboard
vision/<TEAM_ID>/heartbeat   # Any node → Broker → Dashboard
```

### Example Topics (for y3d_team7):
```
vision/y3d_team7/movement
vision/y3d_team7/heartbeat
```

### Message Formats

**Movement Message:**
```json
{
  "status": "MOVE_LEFT",      // MOVE_LEFT | MOVE_RIGHT | CENTERED | NO_FACE
  "confidence": 0.87,          // 0.0 - 1.0
  "timestamp": 1730000000,     // Unix timestamp
  "face_x": 320                // Face X position in frame (optional)
}
```

**Heartbeat Message:**
```json
{
  "node": "pc",                // pc | esp8266 | backend
  "status": "ONLINE",          // ONLINE | OFFLINE
  "timestamp": 1730000000
}
```

## 🎮 Operation Guide

### Starting the Complete System

**Order of startup:**
1. **VPS Services** (MQTT broker + Backend)
2. **ESP8266** (Power on, wait for WiFi + MQTT connection)
3. **PC Vision** (Start face tracking)
4. **Dashboard** (Open in browser)

### Testing Sequence

1. **Test MQTT Broker:**
   ```bash
   # Subscribe to your team's topic
   mosquitto_sub -h 157.173.101.159 -t "vision/y3d_team7/#" -v
   
   # Publish test message
   mosquitto_pub -h 157.173.101.159 -t "vision/y3d_team7/movement" \
     -m '{"status":"MOVE_LEFT","confidence":1.0,"timestamp":1234567890}'
   ```

2. **Verify ESP8266:**
   - Check serial monitor for connection messages
   - Servo should move when test message is published
   - LED should blink on message receipt

3. **Test PC Vision:**
   - Run face_tracker.py
   - Move your face left/right
   - Check console for published messages
   - Press 'c' to trigger recenter

4. **Check Dashboard:**
   - Should show "Connected" status
   - Movement display should update in real-time
   - Activity log should show messages

### Expected Behavior (Phase 1)

✅ **Face detected in center:**
- Status: `CENTERED`
- Servo: Holds current position
- Dashboard: Shows 🎯 Centered

✅ **Face moves left:**
- Status: `MOVE_LEFT`
- Servo: Rotates counter-clockwise by SERVO_STEP degrees
- Dashboard: Shows ⬅️ Move Left

✅ **Face moves right:**
- Status: `MOVE_RIGHT`
- Servo: Rotates clockwise by SERVO_STEP degrees
- Dashboard: Shows ➡️ Move Right

✅ **No face detected:**
- Status: `NO_FACE`
- Servo: Returns to center (90°)
- Dashboard: Shows ❌ No Face

