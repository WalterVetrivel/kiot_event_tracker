"""`python -m app.openapi` prints the API contract, which becomes the front end's types."""

import json

from fastapi import FastAPI

from app.main import add_routes

if __name__ == "__main__":
    app = FastAPI(title="KIOT Event Tracker")
    add_routes(app)
    print(json.dumps(app.openapi(), indent=2))
