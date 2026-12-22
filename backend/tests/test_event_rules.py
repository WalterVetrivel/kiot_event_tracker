"""Every row of the rules table, for every role."""

import pytest

from tests.helpers import (
    ANITHA,
    ARUN,
    CSE,
    CSE_HOD,
    DIVYA,
    EEE_HOD,
    GAYATHRI,
    IT,
    IT_HOD,
    KARTHIK,
    code,
)

# Karthik adds the event, Divya is in-charge, Arun is a member. IT joins the event, and
# Anitha has nothing to do with it.
ROLES = {
    "creator": KARTHIK,
    "in_charge": DIVYA,
    "member": ARUN,
    "host_hod": CSE_HOD,
    "joining_hod": IT_HOD,
    "outsider": ANITHA,
}
HIDDEN = None

RULES = {
    "pending": {
        "creator": {"edit", "delete"},
        "host_hod": {"edit", "delete", "approve", "return"},
        "in_charge": HIDDEN,
        "member": HIDDEN,
        "joining_hod": HIDDEN,
        "outsider": HIDDEN,
    },
    "returned": {
        "creator": {"edit", "delete", "resubmit"},
        "host_hod": {"delete"},
        "in_charge": HIDDEN,
        "member": HIDDEN,
        "joining_hod": HIDDEN,
        "outsider": HIDDEN,
    },
    "approved": {
        "creator": set(),
        "in_charge": {"edit", "set_members", "files"},
        "member": {"files"},
        "host_hod": {"edit", "delete", "set_in_charge", "set_members", "files"},
        "joining_hod": set(),
        "outsider": set(),
    },
    "deleted": {
        "creator": HIDDEN,
        "in_charge": HIDDEN,
        "member": HIDDEN,
        "host_hod": {"restore"},
        "joining_hod": HIDDEN,
        "outsider": HIDDEN,
    },
}


def event_in(people, state: str) -> dict:
    hod = people(CSE_HOD)
    event = people(KARTHIK).add(department_ids=[CSE, IT])
    path = f"/events/{event['id']}"
    if state == "returned":
        body = {"version": event["version"], "reason": "Pick another date"}
        return hod.send("POST", f"{path}/return", body).json()
    if state in ("approved", "deleted"):
        body = {"version": event["version"], "in_charge_id": DIVYA, "member_ids": [ARUN]}
        event = hod.send("POST", f"{path}/approve", body).json()
    if state == "deleted":
        assert hod.send("DELETE", f"{path}?version={event['version']}").status_code == 204
    return event


def try_action(person, event: dict, action: str):
    """Calls the route for an action with otherwise valid values."""
    path, version = f"/events/{event['id']}", event["version"]
    match action:
        case "edit":
            return person.send("PATCH", path, {"version": version, "venue": "Main Auditorium"})
        case "delete":
            return person.send("DELETE", f"{path}?version={version}")
        case "resubmit":
            return person.send("POST", f"{path}/resubmit", {"version": version})
        case "approve":
            return person.send("POST", f"{path}/approve", {"version": version})
        case "return":
            return person.send("POST", f"{path}/return", {"version": version, "reason": "Unclear"})
        case "restore":
            return person.send("POST", f"{path}/restore")
        case "set_in_charge":
            body = {"version": version, "in_charge_id": GAYATHRI, "member_ids": []}
            return person.send("PUT", f"{path}/team", body)
        case "set_members":
            body = {"version": version, "in_charge_id": DIVYA, "member_ids": [KARTHIK]}
            return person.send("PUT", f"{path}/team", body)
        case "files":
            return person.send("PUT", f"{path}/resource-persons", {"people": []})


@pytest.mark.parametrize("state", RULES)
@pytest.mark.parametrize("role", ROLES)
def test_the_can_list_follows_the_table(people, state: str, role: str) -> None:
    event = event_in(people, state)
    response = people(ROLES[role]).get(f"/events/{event['id']}")
    expected = RULES[state][role]
    if expected is HIDDEN:
        assert code(response) == (404, "not_found")
    else:
        assert set(response.json()["can"]) == expected


ACTIONS = [
    "edit",
    "delete",
    "resubmit",
    "approve",
    "return",
    "set_in_charge",
    "set_members",
    "files",
    "restore",
]


@pytest.mark.parametrize("state", RULES)
@pytest.mark.parametrize("role", ROLES)
def test_routes_refuse_what_the_table_does_not_allow(people, state: str, role: str) -> None:
    event = event_in(people, state)
    allowed = RULES[state][role]
    for action in ACTIONS:
        if allowed and action in allowed:
            continue
        response = try_action(people(ROLES[role]), event, action)
        assert response.status_code in ((404,) if allowed is HIDDEN else (403, 409)), action
    if allowed is not HIDDEN:
        assert (
            people(ROLES[role]).event(event["id"])["version"]
            == people(CSE_HOD).event(event["id"])["version"]
        )


@pytest.mark.parametrize(
    ("state", "role", "action"),
    [
        (state, role, action)
        for state, roles in RULES.items()
        for role, allowed in roles.items()
        for action in sorted(allowed or ())
    ],
)
def test_routes_do_what_the_table_allows(people, state: str, role: str, action: str) -> None:
    event = event_in(people, state)
    response = try_action(people(ROLES[role]), event, action)
    assert response.status_code in (200, 204), response.text


def test_an_hod_starts_with_an_approved_event(people) -> None:
    event = people(CSE_HOD).add()
    assert event["state"] == "approved"
    assert event["can"] == ["edit", "delete", "set_in_charge", "set_members", "files"]


def test_other_hods_cannot_approve(people) -> None:
    event = event_in(people, "pending")
    assert try_action(people(EEE_HOD), event, "approve").status_code == 404


def test_sending_back_and_again(people) -> None:
    event = event_in(people, "returned")
    assert event["return_reason"] == "Pick another date"
    karthik, path = people(KARTHIK), f"/events/{event['id']}"
    again = karthik.send(
        "POST", f"{path}/resubmit", {"version": event["version"], "title": "A better title"}
    ).json()
    assert (again["state"], again["return_reason"]) == ("pending", None)
    assert again["title"] == "A better title"
    assert [entry["action"] for entry in again["activity"]] == (
        ["resubmitted", "updated", "returned", "created"]
    )


def test_a_reason_is_needed(people) -> None:
    event = event_in(people, "pending")
    response = people(CSE_HOD).send(
        "POST", f"/events/{event['id']}/return", {"version": 1, "reason": " a "}
    )
    assert response.json()["error"]["fields"] == {"reason": "Enter at least 3 characters."}


def test_events_can_be_restored_for_thirty_days(people, seeded) -> None:
    from sqlalchemy import text

    event = event_in(people, "deleted")
    hod = people(CSE_HOD)
    assert "Test event" in hod.titles(deleted=True)
    assert "Test event" not in people(IT_HOD).titles(deleted=True)
    assert "Test event" not in hod.titles()
    with seeded.begin() as connection:
        connection.execute(
            text("UPDATE events SET deleted_at = '2026-01-01T00:00:00Z' WHERE id = :id"), event
        )
    assert "Test event" not in hod.titles(deleted=True)
    assert try_action(hod, event, "restore").status_code == 404
