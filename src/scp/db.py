from __future__ import annotations
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from scp.config import Settings


def make_engine(url: str | None = None):
    return create_async_engine(url or Settings().database_url)


def make_sessionmaker(engine) -> async_sessionmaker:
    return async_sessionmaker(engine, expire_on_commit=False)
