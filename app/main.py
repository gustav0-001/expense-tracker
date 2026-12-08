from fastapi import FastAPI

from app.routers import auth, categories


app = FastAPI(title="Expense Tracker")
app.include_router(auth.router)
app.include_router(categories.router)

@app.get("/health")
def health():
    return {"status": "ok"}
