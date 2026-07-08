import time
import threading
from collections import deque
import logging
from database import write_api, BUCKET
from influxdb_client import Point

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleBuffer:
    """
    A simple message buffer - like a mailbox 📬
    """
    
    def __init__(self):
        # The mailbox: stores messages
        self.mailbox = []  # Simple list as buffer
        self.running = True
        
        # Start auto-sender thread
        self.sender_thread = threading.Thread(target=self._auto_send)
        self.sender_thread.daemon = True  # Dies when main program dies
        self.sender_thread.start()
        
        logger.info("📬 Buffer started!")
    
    def add(self, device_id, cpu, ram):
        """
        Put a message in the mailbox
        """
        # Create a simple message
        message = {
            "device_id": device_id,
            "cpu": cpu,
            "ram": ram,
            "time": time.time()
        }
        
        # Add to mailbox
        self.mailbox.append(message)
        logger.info(f"📥 Added to buffer: {device_id} (CPU: {cpu}%, RAM: {ram}%)")
        logger.info(f"📊 Buffer size: {len(self.mailbox)} messages")
        
        # If we have 5 messages, send them immediately
        if len(self.mailbox) >= 5:
            self.send_all()
    
    def send_all(self):
        """
        Send ALL messages in mailbox to InfluxDB
        """
        if not self.mailbox:
            return
        
        # Take all messages from mailbox
        messages = self.mailbox.copy()  # Copy all
        self.mailbox.clear()  # Empty mailbox
        
        logger.info(f"📤 Sending {len(messages)} messages to InfluxDB...")
        
        # Convert to InfluxDB points
        points = []
        for msg in messages:
            point = Point("system_metrics") \
                .tag("device", msg["device_id"]) \
                .field("cpu", msg["cpu"]) \
                .field("ram", msg["ram"])
            points.append(point)
        
        # Write to InfluxDB
        try:
            write_api.write(bucket=BUCKET, record=points)
            logger.info(f"✅ Successfully sent {len(points)} messages!")
        except Exception as e:
            logger.error(f"❌ Failed to send: {e}")
            # Put messages back in mailbox
            self.mailbox.extend(messages)
            logger.warning("⚠️ Messages returned to buffer")
    
    def _auto_send(self):
        """
        Background thread: sends messages every 10 seconds
        """
        while self.running:
            time.sleep(10)  # Wait 10 seconds
            if self.mailbox:
                logger.info("⏰ Auto-sending...")
                self.send_all()
    
    def stop(self):
        """
        Stop the buffer and send remaining messages
        """
        self.running = False
        self.send_all()
        logger.info("🛑 Buffer stopped")

# Create ONE global buffer instance
buffer = SimpleBuffer()
