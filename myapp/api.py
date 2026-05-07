from datetime import date
from typing import List
from ninja import NinjaAPI, Schema
from django.shortcuts import get_object_or_404
from .models import Author, Book
from ninja import FilterSchema, FilterLookup
from typing import Annotated, Optional
from ninja import Query
from ninja import File, UploadedFile
from ninja.pagination import paginate, LimitOffsetPagination, PageNumberPagination
from ninja.pagination import CursorPagination
from ninja import Form, Router
from pydantic import ConfigDict
from library.api import GlobalAuth, required_admin, required_staff
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from rest_framework.authtoken.models import Token
from ninja.errors import HttpError

from functools import wraps


# class SuperUserAuth(GlobalAuth):
#     def authenticate(self, request, token):
#         result = super().authenticate(request, token)
#         if result and request.auth_role == "superuser":
#             return result
#         return None

# class StaffAuth(GlobalAuth):
#     def authenticate(self, request, token):
#         result = super().authenticate(request, token)
#         if result and request.auth_role in ["staff", "superuser"]:
#             return result
#         return None

router = Router(tags=["Books"])

class LoginSchema(Schema):
    username: str
    password: str

class BookIn(Schema):
    title: str
    description: str = None
    year_of_publishing: int
    number_of_pages: int
    author_id: int
    genre: str = None
    
class AuthorOut(Schema):
    id: int
    first_name: str
    last_name: str
    patronymic: str
    birthdate: date = None
    
class AuthorIn(Schema):
    first_name: str
    last_name: str
    patronymic: str
    birthdate: date
    
class BookOut(Schema):
    id: int
    title: str
    description: str = None
    year_of_publishing: int
    number_of_pages: int
    image: str | None = None
    author: AuthorOut
    genre: str = None
    
class BookFilterSchema(FilterSchema):
    title: Annotated[Optional[str], FilterLookup("title__iregex")] = None
    author: Annotated[Optional[str], FilterLookup(["author__first_name__icontains", "author__last_name__icontains", "author__patronymic__icontains"])] = None
    min_year: Annotated[Optional[int], FilterLookup("year_of_publishing__gte")] = None
    max_year: Annotated[Optional[int], FilterLookup("year_of_publishing__lte")] = None
    genre: Annotated[Optional[str], FilterLookup("genre__icontains")] = None 
    min_pages: Annotated[Optional[int], FilterLookup("number_of_pages__gte")] = None
    max_pages: Annotated[Optional[int], FilterLookup("number_of_pages__lte")] = None


class UserSchema(Schema):
    username: str
    password: str


@router.post("/login", auth=None)
def login_user(request, payload: UserSchema):
    user = authenticate(username=payload.username, password=payload.password)
    if not user:
        return {"error": "Неверный логин или пароль"}
    token, created = Token.objects.get_or_create(user=user)
    return {"token": token.key}

@router.post("/register", auth=None)
def register_user(request, payload: UserSchema):
    if User.objects.filter(username=payload.username).exists():
        return {"error": "Пользователь с таким именем уже существует"}
    user = User.objects.create_user(username=payload.username, password=payload.password)
    return {"id": user.id, "username": user.username, "success": True}

@router.post("/authors")
@required_staff
def create_author(request, payload: AuthorIn):
    author = Author.objects.create(**payload.dict())
    return {"id": author.id}

@router.get("/authors/{author_id}", response=AuthorOut, auth=None)
def get_author(request, author_id: int):
    author = get_object_or_404(Author, id=author_id)
    return author

@router.get("/authors", response=List[AuthorOut], auth=None)
def list_authors(request):
    qs = Author.objects.all()
    return qs

@router.put("/authors/{author_id}")
@required_staff
def update_author(request, author_id: int, payload: AuthorIn):
    author = get_object_or_404(Author, id=author_id)
    for attr, value in payload.dict().items():
        setattr(author, attr, value)
    author.save()
    return {"success": True}

@router.delete("/authors/{author_id}")
@required_admin
def delete_author(request, author_id: int):
    author = get_object_or_404(Author, id=author_id)
    author.delete()
    return {"success": True}

@router.post("/books")
@required_staff
def create_book(request, payload: BookIn = Form(...), image: File[UploadedFile] = None):
    data = payload.dict()
    author_id = data.pop("author_id")
    book = Book.objects.create(author_id=author_id, **data)
    if image:
        book.image.save(image.name, image)

    return {"id": book.id}

@router.get("/books/{book_id}", response=BookOut, auth=None)
def get_book(request, book_id: int):
    book = get_object_or_404(Book, id=book_id)
    return book

@router.get("/booksOP", response=List[BookOut], auth=None)
@paginate(LimitOffsetPagination)
def list_books(request, filters: BookFilterSchema = Query(...)):
    books = Book.objects.all()
    books = filters.filter(books)
    return books

@router.get("/booksPNP", response=List[BookOut], auth=None)
@paginate(PageNumberPagination)
def list_books1(request, filters: BookFilterSchema = Query(...)):  
    books = Book.objects.all()
    books = filters.filter(books)    
    return books

@router.get("/booksCurs", response=List[BookOut], auth=None)
@paginate(CursorPagination)
def list_books2(request, filters: BookFilterSchema = Query(...)):   
    books = Book.objects.all()
    books = filters.filter(books)
    return books

@router.put("/books/{book_id}")
@required_staff
def update_book(request, book_id: int, payload: BookIn):
    book = get_object_or_404(Book, id=book_id)
    for attr, value in payload.dict().items():
        setattr(book, attr, value)
    book.save()
    return {"success": True}

@router.delete("/books/{book_id}")
@required_admin
def delete_book(request, book_id: int):
    book = get_object_or_404(Book, id=book_id)
    book.delete()
    return {"success": True}
