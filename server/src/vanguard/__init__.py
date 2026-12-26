import uvicorn
from alembic import command
from alembic.config import Config

def migrate() -> None:
    command.upgrade(Config("alembic.ini"), "head")

def start() -> None:
    migrate()
    uvicorn.run("vanguard.main:app", host="0.0.0.0", port=8000)

def dev() -> None:
    migrate()
    uvicorn.run("vanguard.main:app", host="0.0.0.0", port=8000, reload=True)
