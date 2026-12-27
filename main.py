from fastapi import FastAPI
from app.api import router as api_router
from app.storage.db import connect
from app.storage.postgres import init_db


app = FastAPI(title='Запись на консультацию')
app.include_router(api_router)

@app.on_event('startup') 
def startup():
    with connect() as db:
        init_db(db)


if __name__ == '__main__':
    import uvicorn
    uvicorn.run('main:app', host='0.0.0.0', port=8000)
