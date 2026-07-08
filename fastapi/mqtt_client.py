import paho.mqtt.client as mqtt
import json
from database import write_api, BUCKET
from influxdb_client import Point
from simple_buffer import buffer

# MQTT settings
MQTT_BROKER = "localhost"
MQTT_PORT = 1883
MQTT_TOPIC = "devices/+/metrics"

def on_connect(client, userdata, flags, rc):
    print(f"Connected to MQTT broker with result code {rc}")
    client.subscribe(MQTT_TOPIC)

def on_messag(client, userdata, msg):
    try:
        # Parse the JSON message
        payload_str = msg.payload.decode()
        print(f"📥 Raw MQTT message: {payload_str}")
        
        payload = json.loads(payload_str)
        print(f"📥 Parsed payload: {payload}")
        
        # Extract values with proper error handling
        device_id = payload.get("device_id")
        cpu = payload.get("cpu")
        ram = payload.get("ram")  # This should be the percentage from Rust
        
        # Check if all required fields exist
        if device_id is None:
            print("❌ Missing device_id in payload")
            return
            
        if cpu is None:
            print("❌ Missing cpu in payload")
            return
            
        if ram is None:
            print("❌ Missing ram in payload")
            return
        
        # Convert to float (handle both int and float)
        try:
            cpu_value = float(cpu)
            ram_value = float(ram)
        except (ValueError, TypeError) as e:
            print(f"❌ Error converting values: {e}")
            return
        
        print(f"📊 Device: {device_id}, CPU: {cpu_value:.1f}%, RAM: {ram_value:.1f}%")
        
        # Create InfluxDB point
        point = (
            Point("system_metrics")
            .tag("device", device_id)
            .field("cpu", cpu_value)
            .field("ram", ram_value)
        )
        
        # Write to InfluxDB
        write_api.write(bucket=BUCKET, record=point)
        print(f"✅ Written to InfluxDB: {device_id}")
        
    except json.JSONDecodeError as e:
        print(f"❌ JSON decode error: {e}")
        print(f"   Raw payload: {msg.payload.decode()}")
    except Exception as e:
        print(f"❌ Error processing MQTT message: {e}")
        import traceback
        traceback.print_exc()

def on_message(client, userdata, msg):
    try:
        # Parse message from Rust agent
        payload = json.loads(msg.payload.decode())
        device_id = payload.get("device_id")
        cpu = payload.get("cpu")
        ram = payload.get("ram")
        
        # ✅ INSTEAD OF WRITING TO INFLUXDB...
        # ...we add to buffer
        buffer.add(device_id, cpu, ram)
        
        print(f"📥 Received: {device_id} - CPU: {cpu}%, RAM: {ram}%")
        
    except Exception as e:
        print(f"❌ Error: {e}")
# Create MQTT client
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

# Connect to broker
try:
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    print("✅ Connected to MQTT broker")
except Exception as e:
    print(f"❌ Failed to connect to MQTT broker: {e}")
