from fastapi import FastAPI
import uvicorn

app = FastAPI(title="Task Management API")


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
def test():
    return {
        "message": "BYE WORLD 1",
        "status_code": 200
    }


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8081)
