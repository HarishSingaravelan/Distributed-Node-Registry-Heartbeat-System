# Distributed Node Registry & Heartbeat System
### A Python-based Service Discovery Implementation using FastAPI, Redis, and psutil

> A lightweight distributed systems demo where worker nodes self-register, continuously report health metrics to a central registry, and get automatically marked offline when they go silent — mirroring the Control Plane / Managed Resource pattern used in production telecoms and cloud infrastructure.

---

## Architecture Diagram

![Distributed Heartbeat System](heartbeat_architecture.png)

---

## Table of Contents

- [What This Project Does](#what-this-project-does)
- [Why This Matters](#why-this-matters)
- [System Architecture](#system-architecture)
- [Technical Stack](#technical-stack)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Running the System](#running-the-system)
- [Watching It Live](#watching-it-live)
- [Sample Output](#sample-output)
- [How It Works](#how-it-works)
  - [The Worker Node](#the-worker-node)
  - [The Registry](#the-registry)
  - [Redis as State Store](#redis-as-state-store)
- [Resume Value](#resume-value)
- [Extending This Project](#extending-this-project)

---

## What This Project Does

This system implements **Service Discovery** — the mechanism by which nodes in a distributed network announce themselves, prove they're alive, and get detected when they fail.

Each **worker node** (`worker.py`):
- Identifies itself with a unique node ID (hostname or CLI argument)
- Collects real local CPU metrics using `psutil`
- Sends a `POST /heartbeat/{node_id}` request every 5 seconds to the registry
- Gracefully handles registry downtime and retries automatically

The **registry** (`registry.py`):
- Accepts heartbeats and stores node state in Redis with a TTL (time-to-live)
- Exposes a `GET /status` endpoint listing all currently active nodes
- Automatically marks nodes as `offline` when their heartbeat TTL expires — no manual intervention needed

---

## Why This Matters

This is not a toy pattern. The same architecture powers:

| Real-World System | What maps to what |
|---|---|
| **Kubernetes** | kubelet (worker) → API Server (registry) → etcd (state store) |
| **Nokia SR Linux** | Managed hardware → NMS Control Plane → Redis/DB |
| **AWS EC2 Auto Scaling** | Instance health checks → Auto Scaling Group → DynamoDB |
| **Consul / Zookeeper** | Service agents → Consul server → Raft log |

Your `worker.py` is doing exactly what a Nokia router does when it registers with a network management system.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Client / Monitor                      │
│                                                             │
│         watch -n 1 curl http://localhost:8000/status        │
└──────────────────────────────┬──────────────────────────────┘
                               │ GET /status
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                  Registry (Control Plane)                    │
│                  FastAPI — port 8000                        │
│                                                             │
│   POST /heartbeat/{node_id}  →  Store state + reset TTL    │
│   GET  /status               →  Read all active nodes      │
└───────────────┬──────────────────────────────┬──────────────┘
                │ Read/Write                   │
                ▼                              ▼
┌───────────────────────┐         ┌────────────────────────────┐
│   Redis (State Store) │         │   Redis TTL Expiry         │
│                       │         │                            │
│  node:Alpha → {cpu,   │         │  If no heartbeat in Ns     │
│               status} │         │  → key auto-deleted        │
│  node:Bravo → {cpu,   │         │  → node appears offline    │
│               status} │         │    on next /status call    │
└───────────────────────┘         └────────────────────────────┘
         ▲                    ▲
         │ POST /heartbeat    │ POST /heartbeat
         │ every 5 seconds    │ every 5 seconds
┌────────┴────────┐  ┌────────┴────────┐
│  Worker: Alpha  │  │  Worker: Bravo  │
│  worker.py      │  │  worker.py      │
│                 │  │                 │
│  psutil →       │  │  psutil →       │
│  real CPU %     │  │  real CPU %     │
└─────────────────┘  └─────────────────┘
```

---

## Technical Stack

| Component | Technology |
|---|---|
| **Worker node** | Python 3.x, `requests`, `psutil`, `socket` |
| **Registry API** | FastAPI + Uvicorn |
| **State store** | Redis (TTL-based auto-expiry) |
| **Health metrics** | `psutil` — real CPU utilization from the OS |
| **Transport** | HTTP/1.1 REST (JSON payloads) |
| **Service discovery pattern** | Heartbeat + TTL (same as Consul, Kubernetes) |

---

## Getting Started

### Prerequisites

- **Python 3.9+**
- **Docker** installed and running (for Redis)
- **Ubuntu 22.04** or WSL2 recommended

```bash
# Install Docker if needed
sudo apt update && sudo apt install -y docker.io docker-compose-plugin

# Verify
docker --version
```

---

### Installation

**1. Clone the repository:**

```bash
git clone https://github.com/HarishSingaravelan/Distributed-Node-Registry-Heartbeat-System.git
cd Distributed-Node-Registry-Heartbeat-System
```

**2. Start Redis via Docker Compose:**

```bash
docker compose up -d
```

This spins up Redis on port `6379` in the background. Verify it is running:

```bash
docker compose ps
```

**3. Create and activate a virtual environment:**

```bash
python3 -m venv venv
source venv/bin/activate
```

**4. Install Python headers (if on a fresh system):**

```bash
sudo apt-get install python3-dev
```

**5. Install dependencies:**

```bash
pip install psutil fastapi uvicorn requests redis
```

---

### Running the System

You need **three terminal tabs** running simultaneously.

**Terminal 1 — Start the Registry (Control Plane):**

```bash
source venv/bin/activate
uvicorn registry:app --reload --port 8000
```

Wait until you see `Application startup complete` before starting workers.

**Terminal 2 — Start Worker Alpha:**

```bash
source venv/bin/activate
python worker.py Alpha-Node
```

**Terminal 3 — Start Worker Bravo:**

```bash
source venv/bin/activate
python worker.py Bravo-Node
```

---

## Watching It Live

Open a fourth terminal and run this live monitor — it refreshes every second so you can watch nodes "breathe":

```bash
watch -n 1 curl -s http://localhost:8000/status
```

**To simulate a node failure:** Kill Terminal 2 with `Ctrl+C`. Within one TTL cycle you'll see `Alpha-Node` disappear from the `/status` response — automatic failure detection with zero manual intervention.

---

## Sample Output

**Worker terminal:**
```
Starting Worker Node: Alpha-Node
[Heartbeat] Node Alpha-Node reported successfully. CPU: 12.4%
[Heartbeat] Node Alpha-Node reported successfully. CPU: 8.1%
[Warning] Registry is down. Retrying in 5 seconds...
[Heartbeat] Node Alpha-Node reported successfully. CPU: 15.7%
```

**Registry `/status` endpoint:**
```json
{
  "active_nodes": {
    "Alpha-Node": {
      "cpu": 12.4,
      "status": "active",
      "last_seen": "2026-05-11T14:32:01Z"
    },
    "Bravo-Node": {
      "cpu": 6.2,
      "status": "active",
      "last_seen": "2026-05-11T14:32:03Z"
    }
  },
  "total": 2
}
```

---

## How It Works

### The Worker Node

```python
cpu_usage = psutil.cpu_percent(interval=1)
payload = {"cpu": cpu_usage, "status": "active"}
response = requests.post(f"{REGISTRY_URL}/{node_id}", json=payload)
```

`psutil.cpu_percent(interval=1)` samples real CPU utilization over a 1-second window — this is actual system data, not a mock value. The node ID comes from `sys.argv[1]` if provided, falling back to `socket.gethostname()` so each machine auto-identifies itself without configuration.

The `try/except ConnectionError` block means workers survive registry restarts gracefully — they keep retrying every 5 seconds instead of crashing.

### The Registry

Built with FastAPI, the registry exposes two endpoints:

| Endpoint | Method | Purpose |
|---|---|---|
| `/heartbeat/{node_id}` | `POST` | Accept a heartbeat, write to Redis with TTL reset |
| `/status` | `GET` | Return all keys in Redis that haven't expired |

Every time a heartbeat arrives, the registry writes the node's payload to Redis and **resets its TTL**. If no heartbeat arrives before the TTL expires, Redis silently deletes the key — and the node vanishes from `/status` automatically.

### Redis as State Store

Redis is not just a cache here — it's the **source of truth** for cluster state. The TTL mechanism is key:

```
SET node:Alpha-Node '{"cpu": 12.4, "status": "active"}' EX 15
```

Setting `EX 15` means: "delete this key if it hasn't been refreshed in 15 seconds." This is how the system detects failures without any polling or explicit "deregister" call. A node that crashes, loses network, or is shut down simply stops refreshing its TTL and disappears automatically.

---

## Extending This Project

| Feature | What to add |
|---|---|
| **Load balancer** | Add a `GET /next-worker` endpoint that returns the least-loaded active node |
| **Memory & disk metrics** | Add `psutil.virtual_memory()` and `psutil.disk_usage('/')` to the payload |
| **Prometheus metrics** | Expose `/metrics` endpoint with `prometheus-fastapi-instrumentator` |
| **Grafana dashboard** | Scrape Prometheus and visualize CPU per node over time |
| **TLS/Auth** | Add API key header to heartbeat POST to prevent rogue node registration |
| **Multi-machine** | Replace `localhost` with actual IPs — the system works across real machines unchanged |
| **Docker Compose** | Containerize registry + Redis, run workers as scaled services |

