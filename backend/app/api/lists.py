"""Departments, clubs, categories and faculty, for choosing from."""

from typing import Annotated

from fastapi import APIRouter, Response
from pydantic import BaseModel, StringConstraints
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import Database, SignedIn
from app.api.shapes import Ref
from app.models import Category, Club, Department
from app.services import events as rules

router = APIRouter(tags=["lists"])


class DepartmentEntry(Ref):
    full_name: str


class CategoryEntry(Ref):
    needs_resource_person: bool


class FacultyEntry(Ref):
    department: Ref
    is_hod: bool
    event_count: int


class NewEntry(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]


def department_entry(department: Department) -> DepartmentEntry:
    return DepartmentEntry(id=department.id, name=department.code, full_name=department.name)


@router.get("/departments")
def departments(db: Database, person: SignedIn) -> list[DepartmentEntry]:
    return [department_entry(d) for d in db.scalars(select(Department).order_by(Department.id))]


@router.post("/departments", status_code=201, responses={200: {"model": DepartmentEntry}})
def add_department(
    db: Database, person: SignedIn, body: NewEntry, response: Response
) -> DepartmentEntry:
    """A department added here can join events. It has no HOD, so it cannot host one."""
    name = tidy(body.name)
    same = select(Department).where(
        or_(Department.code == name, func.lower(Department.name) == name.lower())
    )
    return department_entry(
        find_or_add(db, same, Department(code=name, name=name), response),
    )


@router.get("/clubs")
def clubs(db: Database, person: SignedIn) -> list[Ref]:
    return [Ref(id=c.id, name=c.name) for c in db.scalars(select(Club).order_by(Club.id))]


@router.post("/clubs", status_code=201, responses={200: {"model": Ref}})
def add_club(db: Database, person: SignedIn, body: NewEntry, response: Response) -> Ref:
    name = tidy(body.name)
    club = find_or_add(db, select(Club).where(Club.name == name), Club(name=name), response)
    return Ref(id=club.id, name=club.name)


def tidy(name: str) -> str:
    return " ".join(name.split())


def find_or_add(db: Database, same, new, response: Response):
    """The name columns ignore capitals, so "scintel" finds SCINTEL."""
    existing = db.scalar(same)
    if existing is None:
        db.add(new)
        try:
            db.commit()
            return new
        except IntegrityError:  # Someone added it at the same moment.
            db.rollback()
            existing = db.scalars(same).one()
    response.status_code = 200
    return existing


@router.get("/categories")
def categories(db: Database, person: SignedIn) -> list[CategoryEntry]:
    return [
        CategoryEntry(id=c.id, name=c.name, needs_resource_person=c.needs_resource_person)
        for c in db.scalars(select(Category).order_by(Category.id))
    ]


@router.get("/academic-years")
def academic_years(db: Database, person: SignedIn) -> list[int]:
    return rules.academic_years(db, person)


@router.get("/faculty")
def faculty(db: Database, person: SignedIn, academic_year: int | None = None) -> list[FacultyEntry]:
    return [
        FacultyEntry(
            id=user.id,
            name=user.name,
            department=Ref(id=user.department.id, name=user.department.code),
            is_hod=user.department.hod_user_id == user.id,
            event_count=count,
        )
        for user, count in rules.faculty_counts(db, academic_year)
    ]
