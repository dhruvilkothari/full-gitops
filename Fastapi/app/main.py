from fastapi import FastAPI
import uvicorn
from prometheus_client import make_asgi_app

from app.metrics import HTTPMetricsMiddleware

app = FastAPI(title="Task Management API")

app.add_middleware(HTTPMetricsMiddleware)
app.mount("/metrics", make_asgi_app())

@app.get("/")
def get_hello():
    return {"message": "Hello world",
    "new_api": True}

@app.get("/test")
def test():
    return {
        "message": "OK",
        "status_code": 200
    }

@app.get("/bye")
def get_bye():
    return {
        "message": "BYE WORLD 1",
        "status_code": 200
    }


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8081)
