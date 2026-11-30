from fastapi import FastAPI

app = FastAPI(title="Lina Responde")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
