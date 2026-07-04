from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from influxdb_client import Point
from database import write_api, query_api, BUCKET, ORG
import mqtt_client
from typing import List, Optional
from datetime import datetime, timedelta
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# Enable CORS for React frontend - FIXED CONFIGURATION
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    try:
        mqtt_client.client.loop_start()
        logger.info("MQTT client started")
    except Exception as e:
        logger.error(f"Failed to start MQTT client: {e}")

@app.on_event("shutdown")
def shutdown():
    try:
        mqtt_client.client.loop_stop()
        logger.info("MQTT client stopped")
    except Exception as e:
        logger.error(f"Failed to stop MQTT client: {e}")

class Metrics(BaseModel):
    device_id: str
    cpu: float
    ram: float

@app.get("/")
def home():
    return {"status": "FastAPI running 🚀"}

@app.post("/metrics")
def save_metrics(data: Metrics):
    try:
        point = (
            Point("system_metrics")
            .tag("device", data.device_id)
            .field("cpu", data.cpu)
            .field("ram", data.ram)
        )
        write_api.write(bucket=BUCKET, record=point)
        logger.info(f"✅ Saved metrics for {data.device_id}")
        return {"status": "saved"}
    except Exception as e:
        logger.error(f"❌ Error saving metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/metrics/latest")
def get_latest_metrics():
    try:
        query = f'''
        from(bucket: "{BUCKET}")
          |> range(start: -10m)
          |> filter(fn: (r) => r._measurement == "system_metrics")
          |> last()
        '''
        
        tables = query_api.query(org=ORG, query=query)
        
        result = {
            "device": None,
            "cpu": None,
            "ram": None,
            "time": None
        }
        
        for table in tables:
            for record in table.records:
                result["device"] = record.values.get("device")
                result["time"] = record.get_time()
                
                if record.get_field() == "cpu":
                    result["cpu"] = record.get_value()
                if record.get_field() == "ram":
                    result["ram"] = record.get_value()
        
        logger.info(f"✅ Retrieved latest metrics: {result}")
        return result
    except Exception as e:
        logger.error(f"❌ Error getting latest metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/metrics/history")
def get_metrics_history(device: Optional[str] = None, hours: int = 1):
    """Get historical metrics for a device"""
    try:
        # If no device specified, get the latest device
        if not device:
            latest = get_latest_metrics()
            device = latest.get("device")
            if not device:
                return {"device": None, "data": []}
        
        query = f'''
        from(bucket: "chedly")
          |> range(start: -{hours}h)
          |> filter(fn: (r) => r._measurement == "system_metrics")
          |> filter(fn: (r) => r.device == "{device}")
          |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
          |> sort(columns: ["_time"], desc: false)
        '''
        
        tables = query_api.query(org=ORG, query=query)
        
        results = []
        for table in tables:
            for record in table.records:
                time_val = record.get_time()
                results.append({
                    "time": time_val.isoformat() if time_val else None,
                    "cpu": record.values.get("cpu"),
                    "ram": record.values.get("ram"),
                    "device": record.values.get("device")
                })
        
        logger.info(f"✅ Retrieved {len(results)} history records for {device}")
        return {
            "device": device,
            "data": results
        }
    except Exception as e:
        logger.error(f"❌ Error getting history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/metrics/devices")
def get_devices():
    """Get list of all devices"""
    try:
        # First, try to get devices from the latest metrics
        latest = get_latest_metrics()
        if latest and latest.get("device"):
            return {"devices": [latest.get("device")]}
        
        # Query to get all unique devices
        query = f'''
        from(bucket: "chedly")
          |> range(start: -24h)
          |> filter(fn: (r) => r._measurement == "system_metrics")
          |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
          |> keep(columns: ["device"])
          |> group()
          |> distinct(column: "device")
        '''
        
        logger.info(f"Executing devices query")
        tables = query_api.query(org=ORG, query=query)
        
        devices = []
        for table in tables:
            for record in table.records:
                # Get the device value from the record
                device = record.values.get("device")
                if device and device not in devices:
                    devices.append(str(device))
        
        # If still no devices, try a simpler approach
        if not devices:
            logger.info("Trying simpler query for devices...")
            simple_query = f'''
            import "influxdata/influxdb/v1"
            
            from(bucket: "chedly")
              |> range(start: -24h)
              |> filter(fn: (r) => r._measurement == "system_metrics")
              |> v1.fieldsAsCols()
              |> keep(columns: ["device"])
              |> group()
              |> distinct(column: "device")
            '''
            
            tables = query_api.query(org=ORG, query=simple_query)
            for table in tables:
                for record in table.records:
                    device = record.values.get("device")
                    if device and device not in devices:
                        devices.append(str(device))
        
        logger.info(f"✅ Found devices: {devices}")
        return {"devices": devices}
        
    except Exception as e:
        logger.error(f"❌ Error getting devices: {e}")
        # Return empty list instead of error
        return {"devices": []}
