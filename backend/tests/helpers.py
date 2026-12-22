from datetime import timedelta

from fastapi.testclient import TestClient

from app.dates import today

# Sample people, by their ids. CSE is department 1 and IT is department 6.
CSE_HOD, KARTHIK, DIVYA, ARUN = 1, 2, 3, 4
EEE_HOD, ANITHA = 5, 6
IT_HOD, SURESH, GAYATHRI = 17, 18, 19
CSE, IT = 1, 6


class Person:
    """One browser signed in as one person."""

    def __init__(self, app, user_id: int) -> None:
        self.http = TestClient(app, base_url="http://localhost")
        assert self.http.post("/api/auth/login", json={"user_id": user_id}).status_code == 200
        self.id = user_id

    def get(self, path: str, **query):
        return self.http.get(f"/api{path}", params=query)

    def send(self, method: str, path: str, body: dict | None = None):
        return self.http.request(method, f"/api{path}", json=body)

    def event(self, event_id: int) -> dict:
        response = self.get(f"/events/{event_id}")
        assert response.status_code == 200, response.text
        return response.json()

    def add(self, title: str = "Test event", days_from_now: int = 30, days: int = 1, **more):
        start = today() + timedelta(days=days_from_now)
        body = {
            "title": title,
            "start_date": start.isoformat(),
            "end_date": (start + timedelta(days=days - 1)).isoformat(),
            "department_ids": [CSE],
            **more,
        }
        response = self.send("POST", "/events", body)
        assert response.status_code == 201, response.text
        return response.json()

    def titles(self, **query) -> list[str]:
        response = self.get("/events", page_size=100, **query)
        assert response.status_code == 200, response.text
        return [item["title"] for item in response.json()["items"]]


def code(response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]
