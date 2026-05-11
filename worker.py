import requests
import time
import psutil
import socket
import sys

# Unique ID for this node (hostname or command-line arg)
node_id = sys.argv[1] if len(sys.argv) > 1 else socket.gethostname()
REGISTRY_URL = "http://localhost:8000/heartbeat"

print(f"Starting Worker Node: {node_id}")

while True:
    try:
        # Collect local health metrics
        cpu_usage = psutil.cpu_percent(interval=1)
        payload = {"cpu": cpu_usage, "status": "active"}
        
        # Send heartbeat to the Registry
        response = requests.post(f"{REGISTRY_URL}/{node_id}", json=payload)
        
        if response.status_code == 200:
            print(f"[Heartbeat] Node {node_id} reported successfully. CPU: {cpu_usage}%")
        else:
            print(f"[Error] Registry returned {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("[Warning] Registry is down. Retrying in 5 seconds...")
    
    # Wait 5 seconds before next heartbeat
    time.sleep(5)