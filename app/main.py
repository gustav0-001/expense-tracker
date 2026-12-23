from fastapi import FastAPI

from app.routers import auth, categories, expenses, income, stats

app = FastAPI(title="Expense Tracker")
app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(expenses.router)
app.include_router(stats.router)
app.include_router(income.router)


@app.get("/health")
def health():
    return {"status": "ok"}
