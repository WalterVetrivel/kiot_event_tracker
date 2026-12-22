"""Demo sign-in: choose a sample person, with no password.

This is the only part of the app that knows people are chosen from a list. Real accounts
would replace this file.
"""

from typing import Annotated

from fastapi import APIRouter, Cookie, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import SESSION_COOKIE, Database, SignedIn
from app.config import get_settings
from app.errors import ApiError
from app.models import Department, User
from app.services import sign_in

router = APIRouter(prefix="/auth", tags=["sign-in"])


class PersonOption(BaseModel):
    id: int
    name: str
    is_hod: bool


class DepartmentPeople(BaseModel):
    id: int
    code: str
    name: str
    people: list[PersonOption]


class DepartmentRef(BaseModel):
    id: int
    code: str
    name: str


class Me(BaseModel):
    id: int
    name: str
    department: DepartmentRef
    is_hod: bool
    ai_mode: str
    local_model: str | None


class LoginRequest(BaseModel):
    user_id: int


def describe(person: User) -> Me:
    department = person.department
    return Me(
        id=person.id,
        name=person.name,
        department=DepartmentRef(id=department.id, code=department.code, name=department.name),
        is_hod=department.hod_user_id == person.id,
        ai_mode=person.ai_mode,
        local_model=person.local_model,
    )


def require_demo() -> None:
    if not get_settings().demo_login:
        raise ApiError(404, "not_found", "Demo sign-in is turned off.")


@router.get("/people")
def people(db: Database) -> list[DepartmentPeople]:
    require_demo()
    departments = db.scalars(
        select(Department).options(selectinload(Department.people)).order_by(Department.id)
    )
    return [
        DepartmentPeople(
            id=department.id,
            code=department.code,
            name=department.name,
            people=sorted(
                (
                    PersonOption(
                        id=person.id,
                        name=person.name,
                        is_hod=person.id == department.hod_user_id,
                    )
                    for person in department.people
                    if person.active
                ),
                key=lambda person: (not person.is_hod, person.name),
            ),
        )
        for department in departments
        if any(person.active for person in department.people)
    ]


@router.post("/login")
def login(
    body: LoginRequest,
    db: Database,
    response: Response,
    old_token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> Me:
    require_demo()
    person = db.get(User, body.user_id)
    if person is None or not person.active:
        raise ApiError(404, "not_found", "This person is not in the list any more.")
    if old_token:
        sign_in.end_session(db, old_token)
    token = sign_in.start_session(db, person)
    me = describe(person)
    db.commit()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(sign_in.SESSION_LENGTH.total_seconds()),
        httponly=True,
        samesite="strict",
    )
    return me


@router.post("/logout", status_code=204)
def logout(
    db: Database,
    response: Response,
    token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> None:
    if token:
        sign_in.end_session(db, token)
        db.commit()
    response.delete_cookie(SESSION_COOKIE, httponly=True, samesite="strict")


@router.get("/me")
def me(person: SignedIn) -> Me:
    return describe(person)
