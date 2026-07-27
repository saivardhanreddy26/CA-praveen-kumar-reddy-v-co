"""Shared helper so Postgres ENUM columns store the Python Enum's `.value`
(e.g. "staff") rather than SQLAlchemy's default of the member `.name`
(e.g. "STAFF"). Keeps DB rows human-readable and stable if members are
reordered later."""

from sqlalchemy import Enum as SAEnum


def pg_enum(enum_cls, name: str):
    return SAEnum(
        enum_cls,
        name=name,
        values_callable=lambda obj: [e.value for e in obj],
    )
