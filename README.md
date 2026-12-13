# Smart To-do List with NLP on Kubernetes

A smart to-do list that automatically categorizes, prioritizes and tags tasks written in plain English.  It runs as a multi-pod, multi-container pipeline on Kubernetes, and has been deployed both on Docker Desktop and on a three-node k3s cluster on the [FABRIC testbed](https://portal.fabric-testbed.net/).

> **CSC581: Cloud Engineering** · Katherine Sunday · Instructor: Professor Linh B. Ngo

Type *"Finish the Kubernetes project by Friday"* and get back:

```json
{
  "id": "3f9a1c2e",
  "text": "Finish the Kubernetes project by Friday",
  "category": "Work",
  "priority": "High",
  "tags": ["finish", "kubernetes", "project"],
  "created_at": "2026-12-12T00:16:41.512345"
}
```

## Features

- **Automatic categorization:** Work, Shopping, Health or Personal
- **Automatic priority:** High, Medium or Low
- **Tag extraction** from the task text
- **Multi-container pod:** the NLP Processor runs with a Prometheus metrics sidecar
- **Horizontal scaling and self-healing:** 3 NLP replicas behind one ClusterIP Service
- **Persistent storage:** tasks survive pod restarts through a PersistentVolumeClaim
- **Background alerts:** a notification service flags high-priority tasks

## Architecture

```mermaid
flowchart LR
    User(["User<br/>curl / browser"]) -->|"NodePort<br/>todo-api-service"| API

    subgraph K8s["Kubernetes cluster"]
        API["Todo API<br/>Flask :8080"]
        subgraph NLP["NLP Processor pod x3"]
            APP["nlp-app<br/>Flask :5000"]
            SIDE["metrics-sidecar<br/>Prometheus :9090"]
        end
        PVC[("todo-storage-pvc<br/>/data/todos.json")]
        NOTIF["Notification Service"]

        API -->|"POST /process<br/>nlp-service (ClusterIP)"| APP
        API <-->|"read / write"| PVC
        NOTIF -.->|"GET /todos every 15 s"| API
    end
```

**Request flow**

1. The user sends `POST /todos` to the **Todo API**, the only service exposed outside the cluster (NodePort).
2. The Todo API forwards the text to the **NLP Processor** at `http://nlp-service/process` (ClusterIP).
3. The NLP Processor returns the category, priority and tags.
4. The Todo API saves the enriched task to `/data/todos.json` on the persistent volume and returns it.
5. Every 15 seconds, the **Notification Service** calls `GET /todos` and logs an alert for each high-priority task.

| Component | Image | Replicas | Container port | Service |
|---|---|---|---|---|
| Todo API | `ks895683/todo-api:v2` | 1 | 8080 | `todo-api-service` (NodePort, port 80) |
| NLP Processor (`nlp-app`) | `ks895683/nlp-processor:v1` | 3 | 5000 | `nlp-service` (ClusterIP, port 80) |
| Metrics sidecar (`metrics-sidecar`) | `ks895683/nlp-processor:v1` | in each NLP pod | 9090 | none |
| Notification Service | `ks895683/notification:v1` | 1 | none | none |
| Storage | `todo-storage-pvc` (1Gi, ReadWriteOnce) | | | mounted at `/data` in the Todo API |

All images are public on Docker Hub and built for both `linux/amd64` and `linux/arm64`.

## Repository structure

```
.
├── todo-api/          # External REST API (Flask) + Deployment, NodePort Service
├── nlp-processor/     # NLP app, metrics sidecar (metrics.py) + Deployment, ClusterIP Service
├── notification/      # Background worker that polls the API + Deployment
├── storage/
│   ├── pvc.yaml           # todo-storage-pvc (used by the Todo API)
│   ├── deployment.yaml    # Milestone 2 placeholder (nginx), not used by the final pipeline
│   └── service.yaml       # Milestone 2 placeholder, not used by the final pipeline
├── Technical Report.pdf
└── LICENSE
```

## API

| Method | Endpoint | Description | Responses |
|---|---|---|---|
| `POST` | `/todos` | Create a task.  Body: `{"text": "..."}` | `201` the new task · `400` empty text · `503` NLP Processor unavailable |
| `GET` | `/todos` | List all saved tasks | `200` array of tasks |

### How the NLP works

The NLP Processor is intentionally lightweight and rule-based, so the project's focus stays on orchestration.

| Field | Rule |
|---|---|
| Category | **Work** if the text contains work, project, meeting or email · **Shopping**: buy, groceries, store, milk · **Health**: gym, run, doctor, health · otherwise **Personal** |
| Priority | **High** if it contains urgent, asap, friday, deadline or now · **Medium**: tomorrow, next week · otherwise **Low** |
| Tags | The first 3 words longer than 3 letters |

For example, *"Fix the urgent server bug"* returns **Personal / High** with tags `urgent, server`.

## Run locally (Docker Desktop)

Requires Docker Desktop with Kubernetes enabled.

```powershell
# Deploy (PVC first, then the services)
kubectl apply -f storage/pvc.yaml
kubectl apply -f nlp-processor/deployment.yaml -f nlp-processor/service.yaml
kubectl apply -f todo-api/deployment.yaml -f todo-api/service.yaml
kubectl apply -f notification/deployment.yaml

kubectl get pods          # NLP pods should show 2/2

# Open a tunnel to the API (leave this running)
kubectl port-forward svc/todo-api-service 8081:80
```

In a second terminal:

```powershell
Invoke-RestMethod -Uri http://localhost:8081/todos -Method POST -ContentType "application/json" -Body '{"text": "Fix the urgent server bug"}'
Invoke-RestMethod -Uri http://localhost:8081/todos -Method GET
```

On macOS or Linux, use `curl -X POST http://localhost:8081/todos -H "Content-Type: application/json" -d '{"text": "Fix the urgent server bug"}'`.

## Deploy on FABRIC

The notebook `deploy_smart_todo_on_fabric.ipynb` builds the whole environment from FABRIC's JupyterHub:

1. **Create the slice:** 3 Ubuntu 22.04 VMs (2 cores, 4 GB RAM each) connected by a private Layer-2 network (`k8s-net`, 192.168.10.0/24).
2. **Install k3s:** one server node and two agents, with Flannel bound to the FABRIC network interface.
3. **Clone this repository** onto the control node.
4. **Deploy** the same manifests used locally.  k3s's built-in `local-path` storage class binds the PVC automatically.
5. **Test** the pipeline, notifications, metrics, self-healing, persistence and VM-to-VM latency.
6. **Delete the slice** when finished.

Run the cells in order.  The slice name and site are set at the top of Step 2.

## Demonstrations

| Test | Command | Expected result |
|---|---|---|
| Multi-container pods | `kubectl get pods` | NLP pods show `2/2` |
| Self-healing | `kubectl delete pod <nlp-processor-pod>` while running `kubectl get pods -w` | A replacement pod is created and becomes `2/2 Running` within seconds |
| Persistence | `kubectl delete pod -l app=todo-api`, then `GET /todos` | The same tasks are returned by the new pod |
| Notifications | `kubectl logs -l app=notification-service` | `🚨 NOTIFICATION: High priority task added: ...` |
| Metrics sidecar | `kubectl port-forward deployment/nlp-processor 9090:9090`, then `curl http://localhost:9090/metrics` | Prometheus metrics |

## Results on FABRIC

Measured on a three-node k3s cluster at the CERN site:

| Test | Result |
|---|---|
| Cluster | 3 nodes Ready; one NLP replica placed on each VM |
| Pipeline | "Finish the Kubernetes project by Friday" returned Work / High |
| Empty text | HTTP 400 |
| NodePort | HTTP 200 from all three nodes |
| Self-healing | Replacement NLP pod ready in 2.9 s |
| Persistence | Same task count before and after deleting the Todo API pod |
| VM-to-VM ping | 0.11 - 0.16 ms average |
| `POST /todos` (20 requests) | 3.7 ms average (3.1 ms min, 6.4 ms max) |

All three VMs were placed on the same physical server, so these latencies reflect Kubernetes networking overhead rather than real network distance.

## Building the images

The images are built for both x86 (FABRIC, most PCs) and ARM (Apple Silicon, Windows on ARM):

```powershell
docker buildx create --name multi --use   # one-time setup

docker buildx build --platform linux/amd64,linux/arm64 -t ks895683/todo-api:v2 --push ./todo-api
docker buildx build --platform linux/amd64,linux/arm64 -t ks895683/nlp-processor:v1 --push ./nlp-processor
docker buildx build --platform linux/amd64,linux/arm64 -t ks895683/notification:v1 --push ./notification
```

## Known limitations and future work

- **Storage:** tasks are kept in a JSON file on the PVC, which isn't suited to many concurrent writers.  A database such as PostgreSQL in a StatefulSet would be the next step.
- **Metrics:** the sidecar runs in its own container, so its `nlp_requests_total` counter is never incremented by the NLP app.  The endpoint currently shows only the exporter's own process metrics.
- **Health probes:** no liveness or readiness probes are defined yet.
- **API coverage:** `PUT /todos/{id}` and `DELETE /todos/{id}` are not implemented.
- **Repeated alerts:** the Notification Service logs every high-priority task on each 15-second check.
- **Multi-site deployment:** the FABRIC cluster ran at one site on one physical server.  Spreading the nodes across servers or sites would measure real cross-node latency.
- **Authentication:** the Todo API is exposed through a NodePort with no authentication.

## Documentation

See [`Technical Report.pdf`](Technical%20Report.pdf) for the full design, implementation details and results.

## License

[MIT](LICENSE) © 2026 KS895683
