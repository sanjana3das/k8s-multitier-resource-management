# Kubernetes Multi-Tier Resource Management Project

## 1. Project Overview

This project demonstrates how to deploy and manage a multi-tier application on Kubernetes with namespace-level resource management.

The application consists of three tiers:

1. **Frontend:** NGINX web server.
2. **Backend:** FastAPI application.
3. **Database:** MySQL 8.0.
![Kubernetes Multi-Tier Management](images/arhitecture.png)
The application runs inside a dedicated Kubernetes namespace named `multitier-app`.

Kubernetes ResourceQuota and LimitRange are used to control resource consumption and prevent workloads from consuming unlimited cluster resources.

### Project Objectives

- Deploy a multi-tier application using Kubernetes Deployments and Services.
- Isolate application resources using a Namespace.
- Configure ResourceQuota to control total namespace resource consumption.
- Configure LimitRange to apply default CPU and memory requests and limits.
- Store database credentials using Kubernetes Secrets.
- Verify application Pods and Services.
- Test ResourceQuota enforcement by scaling beyond the allowed Pod count.
- Verify Kubernetes events when resource limits are exceeded.

---

## 2. Architecture

```text
                  Kubernetes Cluster
                          |
                          |
                 Namespace: multitier-app
                          |
          +---------------+---------------+
          |               |               |
          |               |               |
      Frontend         Backend          Database
      NGINX             FastAPI           MySQL 8.0
          |               |               |
      2 Replicas       2 Replicas       1 Replica
          |               |               |
    frontend-svc     backend-svc       mysql-svc
     NodePort         ClusterIP         ClusterIP
          |               |               |
          +---------------+---------------+
                          |
                   Resource Management
                          |
                +---------+---------+
                |                   |
           ResourceQuota        LimitRange
                |                   |
         Namespace-wide       Per-container
         Resource limits      Default resources
```
![Kubernetes Multi-Tier Resource Management](images/flow.png)
**Important:** ResourceQuota and LimitRange are namespace-level policies. They do not replace application-level configuration or database persistence.

---

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Kubernetes | Container orchestration |
| NGINX | Frontend web server |
| FastAPI | Backend REST API |
| MySQL 8.0 | Database |
| Podman | Container image build |
| Docker Hub | Container image registry |
| YAML | Kubernetes configuration |
| kubectl | Kubernetes cluster management |

---

## 4. Project Directory Structure

```text
k8s-multitier-resource-management/
│
├── backend/
│   ├── Containerfile
│   └── app/
│       └── main.py
│
├── backend.yaml
├── frontend.yaml
├── mysql.yaml
├── db-secret.yaml
├── namespace-quota.yaml
│
├── requirements.txt
└── README.md
```

### File Responsibilities

| File | Responsibility |
|---|---|
| `namespace-quota.yaml` | Namespace, ResourceQuota and LimitRange |
| `db-secret.yaml` | Stores MySQL root password |
| `mysql.yaml` | MySQL Deployment and Service |
| `backend.yaml` | Backend Deployment and Service |
| `frontend.yaml` | Frontend Deployment and NodePort Service |
| `backend/Containerfile` | Builds FastAPI container image |
| `backend/app/main.py` | Defines backend API endpoints |

---

## 5. Namespace Configuration

Namespace:

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: multitier-app
```

A Namespace provides logical isolation for Kubernetes resources.

All application Deployments, Pods, Services, Secrets, ResourceQuota and LimitRange are created inside `multitier-app`.

Check:

```bash
kubectl get namespaces
kubectl get all -n multitier-app
```

---

## 6. ResourceQuota Configuration

ResourceQuota controls the maximum aggregate resource consumption permitted inside a namespace.

### Configured ResourceQuota

| Resource | Maximum Allowed |
|---|---:|
| Pods | 6 |
| CPU Requests | 1500m |
| Memory Requests | 1.5Gi |
| CPU Limits | 3 |
| Memory Limits | 3Gi |
| PersistentVolumeClaims | 3 |

YAML configuration:

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: multitier-quota
  namespace: multitier-app
spec:
  hard:
    pods: "6"
    requests.cpu: "1500m"
    requests.memory: 1.5Gi
    limits.cpu: "3"
    limits.memory: 3Gi
    persistentvolumeclaims: "3"
```

### Understanding CPU Units

- `1000m` = 1 CPU core.
- `500m` = 0.5 CPU core.
- `200m` = 0.2 CPU core.
- `100m` = 0.1 CPU core.

The letter `m` represents millicores.

### Understanding Memory Units

- `1Gi` = 1024Mi.
- `512Mi` = 0.5Gi.
- `256Mi` = 0.25Gi.
- `128Mi` = 0.125Gi.

### Requests vs Limits

**Requests:** The minimum resource amount Kubernetes uses when scheduling a container onto a node.

**Limits:** The maximum CPU and memory usage permitted for a container.

For example:

```yaml
resources:
  requests:
    cpu: "100m"
    memory: "64Mi"
  limits:
    cpu: "200m"
    memory: "128Mi"
```

This means the container requests 100 millicores and 64Mi memory, with maximum limits of 200 millicores and 128Mi memory.

---

## 7. Resource Calculation

The application resource configuration is designed as follows:

### Frontend

- Replicas: 2
- CPU Request: 100m per Pod
- Memory Request: 64Mi per Pod
- CPU Limit: 200m per Pod
- Memory Limit: 128Mi per Pod

### Backend

- Replicas: 2
- CPU Request: 150m per Pod
- Memory Request: 128Mi per Pod
- CPU Limit: 300m per Pod
- Memory Limit: 256Mi per Pod

### Database

- Replicas: 1
- CPU Request: 200m
- Memory Request: 256Mi
- CPU Limit: 500m
- Memory Limit: 512Mi

### Total Resource Consumption

| Component | Pods | CPU Requests | Memory Requests | CPU Limits | Memory Limits |
|---|---:|---:|---:|---:|---:|
| Frontend | 2 | 200m | 128Mi | 400m | 256Mi |
| Backend | 2 | 300m | 256Mi | 600m | 512Mi |
| MySQL | 1 | 200m | 256Mi | 500m | 512Mi |
| **Total** | **5** | **700m** | **640Mi** | **1500m** | **1280Mi** |

### Remaining Quota

| Resource | Maximum | Expected Usage | Remaining |
|---|---:|---:|---:|
| Pods | 6 | 5 | 1 |
| CPU Requests | 1500m | 700m | 800m |
| Memory Requests | 1536Mi | 640Mi | 896Mi |
| CPU Limits | 3000m | 1500m | 1500m |
| Memory Limits | 3072Mi | 1280Mi | 1792Mi |

These are planned values based on the configured replica counts and resources. Actual usage should be verified from the cluster.


![Kubernetes Multi-Tier Resource Management](images/calculation.png)
Check actual usage:

```bash
kubectl describe resourcequota multitier-quota -n multitier-app
```

---

## 8. LimitRange Configuration

ResourceQuota controls total namespace consumption.

LimitRange controls resource allocation at the individual container level.

Configured defaults:

| Resource | Default Request | Default Limit |
|---|---:|---:|
| CPU | 150m | 300m |
| Memory | 128Mi | 256Mi |

YAML configuration:

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: multitier-limitrange
  namespace: multitier-app
spec:
  limits:
  - default:
      cpu: 300m
      memory: 256Mi
    defaultRequest:
      cpu: 150m
      memory: 128Mi
    type: Container
```

### How LimitRange Works

If a container does not specify CPU and memory resources, Kubernetes applies the configured default requests and limits.

For example, a container without a resources section can receive:

```yaml
resources:
  requests:
    cpu: 150m
    memory: 128Mi
  limits:
    cpu: 300m
    memory: 256Mi
```

Verify:

```bash
kubectl describe limitrange multitier-limitrange -n multitier-app
```

---

## 9. Kubernetes Secret

The MySQL root password is stored in a Kubernetes Secret.

Secret name:

`db-secret`

Key:

`root-password`

The MySQL Deployment consumes the password using `secretKeyRef`.

Example:

```yaml
env:
- name: MYSQL_ROOT_PASSWORD
  valueFrom:
    secretKeyRef:
      name: db-secret
      key: root-password
```

Verify Secret metadata:

```bash
kubectl get secrets -n multitier-app
```

Do not expose Secret values in logs, screenshots or public Git repositories. The current practice password should be replaced before using this configuration outside a lab.

---

## 10. Backend Container Image

The backend is developed using FastAPI and packaged into a container image.

Containerfile:

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

EXPOSE 8080

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
```

Build image:

```bash
cd backend

podman build -t sanjanadas/multitier-backend:v1 .

cd ..
```

Push image:

```bash
podman login docker.io

podman push docker.io/sanjanadas/multitier-backend:v1
```

The backend Deployment must reference the published image:

`sanjanadas/multitier-backend:v1`

---

## 11. Deployment Procedure

### Step 1: Create Namespace and Policies

```bash
kubectl apply -f namespace-quota.yaml

kubectl get namespace multitier-app
```

Wait until the namespace status is `Active`.

### Step 2: Apply Application Resources

```bash
kubectl apply -f db-secret.yaml
kubectl apply -f mysql.yaml
kubectl apply -f backend.yaml
kubectl apply -f frontend.yaml
```

Alternatively, after the namespace exists:

```bash
kubectl apply -f .
```

### Step 3: Verify Deployments

```bash
kubectl get deployments -n multitier-app
```

### Step 4: Verify Pods

```bash
kubectl get pods -n multitier-app -o wide
```

Expected target:

- 2 Frontend Pods
- 2 Backend Pods
- 1 MySQL Pod

Total: 5 Pods.

### Step 5: Verify Services

```bash
kubectl get services -n multitier-app
```

Expected services:

- `frontend-svc`
- `backend-svc`
- `mysql-svc`

### Step 6: Verify ResourceQuota and LimitRange

```bash
kubectl describe resourcequota multitier-quota -n multitier-app

kubectl describe limitrange multitier-limitrange -n multitier-app
```

---

## 12. ResourceQuota Enforcement Practical

This practical demonstrates that Kubernetes prevents the namespace from exceeding its configured Pod quota.

### Step 1: Check Current Pods

```bash
kubectl get pods -n multitier-app
```

### Step 2: Check Current Quota

```bash
kubectl describe resourcequota multitier-quota -n multitier-app
```

### Step 3: Scale Frontend Beyond the Limit

```bash
kubectl scale deployment fontend-web --replicas=10 -n multitier-app
```

The Deployment requests 10 replicas, but Kubernetes cannot create Pods beyond the namespace quota.

### Step 4: Verify the Rejection

```bash
kubectl get events -n multitier-app --sort-by=.metadata.creationTimestamp
```

Filter quota-related events:

```bash
kubectl get events -n multitier-app | grep -i quota
```

Expected error:

```text
exceeded quota: multitier-quota
requested: pods=1, used: pods=6, limited: pods=6
```

### Step 5: Check Deployment Conditions

```bash
kubectl describe deployment fontend-web -n multitier-app
```

Look for:

```text
ReplicaFailure: True
Reason: FailedCreate
```

### Step 6: Restore Frontend Replicas

```bash
kubectl scale deployment fontend-web --replicas=2 -n multitier-app
```

Verify:

```bash
kubectl get pods -n multitier-app
```

**Important:** Changing the desired replica count to 10 does not mean 10 Pods were successfully created. The Deployment controller keeps retrying while ResourceQuota prevents additional Pods.

---

## 13. LimitRange Verification Practical

To verify default resource allocation, first ensure there is an available Pod slot in the namespace.

Create a test Pod without specifying resources:

```bash
kubectl run limitrange-test \
  --image=nginx:alpine \
  --restart=Never \
  -n multitier-app
```

Inspect its resource configuration:

```bash
kubectl get pod limitrange-test \
  -n multitier-app \
  -o jsonpath='{.spec.containers[0].resources}'
```

Expected values:

```json
{
  "requests": {
    "cpu": "150m",
    "memory": "128Mi"
  },
  "limits": {
    "cpu": "300m",
    "memory": "256Mi"
  }
}
```

Delete the test Pod:

```bash
kubectl delete pod limitrange-test -n multitier-app
```

If the namespace has already reached its Pod quota, the test Pod will be rejected. Reduce the number of replicas first.

---

## 14. Application Verification

### Frontend Service

Find the NodePort:

```bash
kubectl get svc frontend-svc -n multitier-app
```

Example:

```text
80:31362/TCP
```

Test:

```bash
curl -I http://localhost:31362
```

Use the actual NodePort shown by your cluster.

### Backend API

Port-forward:

```bash
kubectl port-forward svc/backend-svc 8080:8080 -n multitier-app
```

In another terminal:

```bash
curl http://localhost:8080/

curl http://localhost:8080/api/health

curl http://localhost:8080/api/info
```

These endpoints verify the FastAPI application.

### MySQL Service

Check the Service:

```bash
kubectl get svc mysql-svc -n multitier-app
```

Check MySQL Pod:

```bash
kubectl get pods -n multitier-app -l app=mysql
```

Check database initialization:

```bash
kubectl logs deployment/mysql-db -n multitier-app
```

**Note:** A running MySQL Pod and Service do not by themselves prove that the backend is connected to MySQL. Database connectivity must be tested separately. This project configuration also does not currently define a PersistentVolumeClaim for MySQL data.

---

## 15. Useful Kubernetes Commands

```bash
# List resources in the application namespace
kubectl get all -n multitier-app

# List Pods
kubectl get pods -n multitier-app -o wide

# List Deployments
kubectl get deployments -n multitier-app

# List Services
kubectl get svc -n multitier-app

# List Secrets
kubectl get secrets -n multitier-app

# Check ResourceQuota
kubectl describe resourcequota multitier-quota -n multitier-app

# Check LimitRange
kubectl describe limitrange multitier-limitrange -n multitier-app

# View recent events
kubectl get events -n multitier-app --sort-by=.metadata.creationTimestamp

# View frontend logs
kubectl logs deployment/fontend-web -n multitier-app

# View MySQL logs
kubectl logs deployment/mysql-db -n multitier-app

# View backend logs
kubectl logs deployment/backend -n multitier-app
```

Use the actual Deployment names from `kubectl get deployments` if they differ.


---

## 16. Troubleshooting

| Problem | Possible Cause | Verification |
|---|---|---|
| Pod not created | ResourceQuota exceeded | `kubectl get events -n multitier-app` |
| ImagePullBackOff | Incorrect image name or registry access | `kubectl describe pod -n multitier-app` |
| CrashLoopBackOff | Application startup failure | `kubectl logs -n multitier-app` |
| Service has no endpoints | Selector does not match Pod labels | `kubectl get endpoints -n multitier-app` |
| Namespace NotFound | Namespace not created yet | `kubectl get namespaces` |
| Backend Service missing | Backend manifest not applied | `kubectl get svc -n multitier-app` |
| LimitRange defaults not visible | Test Pod was not created or resources were explicitly specified | Inspect Pod resources |

---

## 17. Key Kubernetes Concepts Demonstrated

| Concept | What It Demonstrates |
|---|---|
| Namespace | Logical isolation of application resources |
| Deployment | Declarative workload and replica management |
| Pod | Smallest deployable Kubernetes unit |
| Service | Stable network access to Pods |
| NodePort | External access to the frontend |
| ClusterIP | Internal cluster communication |
| Secret | Sensitive configuration management |
| ResourceQuota | Aggregate namespace resource control |
| LimitRange | Per-container default resource allocation |
| Requests | Scheduling resource requirements |
| Limits | Maximum permitted resource consumption |
| Events | Troubleshooting and policy enforcement |

---
** What is the purpose of this project?**

This project demonstrates how to deploy a multi-tier application on Kubernetes and manage resource consumption using Namespace, ResourceQuota and LimitRange.

I deployed frontend, backend and MySQL workloads in a dedicated namespace. I configured ResourceQuota to restrict the total number of Pods and CPU and memory consumption. I also configured LimitRange to automatically assign default resource requests and limits to containers that do not define them.

To validate ResourceQuota, I scaled the frontend Deployment beyond the allowed Pod count. Kubernetes rejected additional Pod creation and generated `FailedCreate` events with an `exceeded quota` error.

This helped me understand how Kubernetes enforces resource governance at the namespace level.


## 18. Future Improvements

The project can be extended with:

- PersistentVolume and PersistentVolumeClaim for MySQL.
- ConfigMaps for application configuration.
- Backend-to-MySQL connectivity and CRUD operations.
- Liveness and Readiness Probes.
- Horizontal Pod Autoscaler.
- NetworkPolicies for tier-level traffic control.
- RBAC for namespace access management.
- Monitoring using Prometheus and Grafana.
- CI/CD pipeline for automated image builds and deployments.
- Ingress for application access through a common endpoint.

---

## 20. Project Learning Outcome

By completing this project, I practiced:

- Deploying multi-tier workloads on Kubernetes.
- Managing namespaces and application resources.
- Building and publishing container images.
- Configuring Kubernetes Services.
- Managing database credentials using Secrets.
- Understanding CPU and memory resource units.
- Enforcing namespace-level resource limits.
- Applying default container resources using LimitRange.
- Testing quota enforcement through Deployment scaling.
- Troubleshooting Kubernetes events and workload failures.

**Project Focus:** Kubernetes workload management, namespace isolation and resource governance.
