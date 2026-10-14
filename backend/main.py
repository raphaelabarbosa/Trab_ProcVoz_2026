from fastapi import FastAPI, APIRouter
from routers import auth, users, books, topics, clubs, draws

app = FastAPI(title="Clubes de Leitura API",
              docs_url="/api/docs", openapi_url="/api/openapi.json")

api = APIRouter(prefix="/api/v1")
for r in (auth, users, books, topics, clubs, draws):
    api.include_router(r.router)
app.include_router(api)