/*"""
Backend API Service - MQTT to WebSocket Bridge
Relays MQTT messages to web dashboard via WebSocket
Port: 9002
"""
*/

const mqtt = require('mqtt');
const WebSocket = require('ws');

// ==================== CONFIGURATION ====================

const MQTT_BROKER = 'mqtt://localhost:1883';  // Local MQTT broker
const WEBSOCKET_PORT = 9002;
const TEAM_ID = 'y3d_team7';  // ⚠️ CHANGE THIS TO YOUR UNIQUE TEAM ID

// MQTT Topics
const MOVEMENT_TOPIC = `vision/${TEAM_ID}/movement`;
const HEARTBEAT_TOPIC = `vision/${TEAM_ID}/heartbeat`;

// ==================== MQTT CLIENT ====================

let mqttClient = null;
let connectedClients = new Set();

function connectMQTT() {
    console.log('\n' + '='.repeat(50));
    console.log('CONNECTING TO MQTT BROKER');
    console.log('='.repeat(50));
    console.log(`Broker: ${MQTT_BROKER}`);
    console.log(`Team ID: ${TEAM_ID}`);

    mqttClient = mqtt.connect(MQTT_BROKER, {
        clientId: `backend_api_${TEAM_ID}`,
        clean: true,
        reconnectPeriod: 5000
    });

    mqttClient.on('connect', () => {
        console.log('✓ Connected to MQTT broker');

        // Subscribe to topics
        mqttClient.subscribe(MOVEMENT_TOPIC, (err) => {
            if (!err) {
                console.log(`✓ Subscribed to: ${MOVEMENT_TOPIC}`);
            } else {
                console.error(`✗ Subscription error: ${err}`);
            }
        });

        mqttClient.subscribe(HEARTBEAT_TOPIC, (err) => {
            if (!err) {
                console.log(`✓ Subscribed to: ${HEARTBEAT_TOPIC}`);
            }
        });
    });

    mqttClient.on('message', (topic, message) => {
        handleMQTTMessage(topic, message);
    });

    mqttClient.on('error', (err) => {
        console.error('MQTT Error:', err);
    });

    mqttClient.on('reconnect', () => {
        console.log('Reconnecting to MQTT...');
    });
}

function handleMQTTMessage(topic, message) {
    try {
        const data = JSON.parse(message.toString());

        // Add metadata
        const payload = {
            topic: topic,
            data: data,
            received_at: new Date().toISOString()
        };

        // Log received message
        if (topic === MOVEMENT_TOPIC) {
            console.log(`>>> Movement: ${data.status} (clients: ${connectedClients.size})`);
        } else if (topic === HEARTBEAT_TOPIC) {
            console.log(`♥ Heartbeat from ${data.node}`);
        }

        // Broadcast to all WebSocket clients
        broadcastToClients(payload);

    } catch (err) {
        console.error('Error handling MQTT message:', err);
    }
}

// ==================== WEBSOCKET SERVER ====================

function startWebSocketServer() {
    console.log('\n' + '='.repeat(50));
    console.log('STARTING WEBSOCKET SERVER');
    console.log('='.repeat(50));
    console.log(`Port: ${WEBSOCKET_PORT}`);

    const wss = new WebSocket.Server({
        port: WEBSOCKET_PORT,
        perMessageDeflate: false
    });

    wss.on('listening', () => {
        console.log(`✓ WebSocket server listening on port ${WEBSOCKET_PORT}`);
        console.log(`Dashboard URL: ws://YOUR_VPS_IP:${WEBSOCKET_PORT}`);
    });

    wss.on('connection', (ws, req) => {
        const clientIP = req.socket.remoteAddress;
        console.log(`\n+ New client connected from ${clientIP}`);
        console.log(`  Total clients: ${connectedClients.size + 1}`);

        connectedClients.add(ws);

        // Send welcome message
        const welcome = {
            type: 'welcome',
            message: 'Connected to Face-Locking Backend',
            team_id: TEAM_ID,
            timestamp: new Date().toISOString()
        };

        ws.send(JSON.stringify(welcome));

        // Handle client messages
        ws.on('message', (message) => {
            try {
                const data = JSON.parse(message);
                console.log('Client message:', data);

                // Echo back or handle as needed
                ws.send(JSON.stringify({
                    type: 'echo',
                    data: data
                }));

            } catch (err) {
                console.error('Error parsing client message:', err);
            }
        });

        // Handle disconnection
        ws.on('close', () => {
            connectedClients.delete(ws);
            console.log(`\n- Client disconnected from ${clientIP}`);
            console.log(`  Remaining clients: ${connectedClients.size}`);
        });

        // Handle errors
        ws.on('error', (err) => {
            console.error('WebSocket error:', err);
            connectedClients.delete(ws);
        });
    });

    wss.on('error', (err) => {
        console.error('WebSocket Server Error:', err);
    });
}

function broadcastToClients(payload) {
    const message = JSON.stringify(payload);

    let sentCount = 0;

    connectedClients.forEach((client) => {
        if (client.readyState === WebSocket.OPEN) {
            try {
                client.send(message);
                sentCount++;
            } catch (err) {
                console.error('Error sending to client:', err);
            }
        }
    });

    // Optional: log broadcast count
    // console.log(`Broadcasted to ${sentCount} clients`);
}

// ==================== MAIN ====================

function main() {
    console.log('\n' + '='.repeat(50));
    console.log('BACKEND API SERVICE - PHASE 1');
    console.log(`Team ID: ${TEAM_ID}`);
    console.log('='.repeat(50));

    // Start WebSocket server
    startWebSocketServer();

    // Connect to MQTT
    connectMQTT();

    console.log('\n' + '='.repeat(50));
    console.log('BACKEND RUNNING');
    console.log('='.repeat(50));
    console.log('Press Ctrl+C to stop');
}

// Handle shutdown
process.on('SIGINT', () => {
    console.log('\n\nShutting down...');

    if (mqttClient) {
        mqttClient.end();
    }

    connectedClients.forEach((client) => {
        client.close();
    });

    console.log('Goodbye!');
    process.exit(0);
});

// Start the server
main();