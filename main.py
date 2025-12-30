from typing import Annotated
from fastapi import FastAPI, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


app = FastAPI()

engine = create_async_engine('sqlite+aiosqlite:///mydb.db', echo=True) # База данных прямо здесь (движок)

new_async_session = async_sessionmaker(engine, expire_on_commit=False)

async def get_session():
    async with new_async_session() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


# test.py (например из другой баззы)
# async def test_get_session():
#     async with new_async_session() as session:
#         yield session

# app.dependency_overrides[get_session] = test_get_session
# ===========================================================

class Base(DeclarativeBase):
    pass
    

class BookModel(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title:Mapped[str]
    author:Mapped[str]


class BookSchema(BaseModel):
    title:str
    author:str


class BookGetSchema(BaseModel):
    id: int
    title:str
    author:str


@app.post("/setup")
async def setup_datebase():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    


@app.post("/books")
async def add_book(book: BookSchema, session: SessionDep) -> BookSchema:
    new_book = BookModel(
        title = book.title,
        author = book.author,
    )
    session.add(new_book)
    await session.commit()
    return book


@app.get("/books")
async def get_books(session: SessionDep) -> list[BookGetSchema]:
    query = select(BookModel)
    result = await session.execute(query)
    books = result.scalars().all()
    # print(f"{books=}")
    return books


class PaginationParams(BaseModel):
    limit:int = Field(5, ge=0, le=100, description="Количество элементов на странице")
    offset:int = Field(0, ge=0, description="Смещение для пагинации")


PaginationDep = Annotated[PaginationParams, Depends(PaginationParams)]


@app.get("/books")
async def get_books(
    session: SessionDep,
    pagination: PaginationDep,
    # limit:int,
    # offset:int,
) -> list[BookGetSchema]:
    query = (
        select(BaseModel)
        .limit(pagination.limit)
        .offset(pagination.offset)
        )
    result = await session.execute(query)
    return result.scalars().all()
