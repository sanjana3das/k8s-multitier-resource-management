from fastapi import FastAPI

app = FastAPI(title="Multi-Tier Application Backend")

@app.get("/")
def home():
    return {
        "message": "Multi-Tier Backend is running",
        "service": "backend-api"
    }

@app.get("/api/health")
def health():
    return {
        "status": "healthy"
    }

@app.get("/api/info")
def info():
    return {
        "application": "Multi-Tier App",
        "backend": "FastAPI",
        "database": "MySQL"
    }
