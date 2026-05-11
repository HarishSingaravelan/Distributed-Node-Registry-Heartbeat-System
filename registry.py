from fastapi import FastAPI
import redis
import time

app = FastAPI()
# Connect to our Dockerized Redis
r = redis.Redis(host='localhost', port=6379, decode_responses=True)

@app.post("/heartbeat/{node_id}")
def receive_heartbeat(node_id: str):
    # Store node_id with a 10-second expiration (TTL)
    # If no heartbeat arrives for 10s, Redis deletes the key automatically
    r.setex(f"node:{node_id}", 10, "healthy")
    return {"status": "recorded", "node": node_id}

@app.get("/status")
def get_cluster_status():
    nodes = r.keys("node:*")
    active_nodes = [n.replace("node:", "") for n in nodes]
    return {
        "active_count": len(active_nodes),
        "nodes": active_nodes,
        "timestamp": time.time()
    }