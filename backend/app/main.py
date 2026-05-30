from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import functions, tasks

app = FastAPI(title="AI Text Processing API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(functions.router)
app.include_router(tasks.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
