from ninja import NinjaAPI
from ninja.errors import HttpError
from ninja.security import HttpBearer
from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token
from functools import wraps

class GlobalAuth(HttpBearer):
    def authenticate(self, request, token):
        try:
            token_obj = Token.objects.get(key=token)
            user = token_obj.user
            request.user = user
            if user.is_superuser:
                request.auth_role = "superuser"
            elif user.is_staff:
                request.auth_role = "staff"
            else:
                request.auth_role = "user"
            return token
        except Token.DoesNotExist:
            return None

def required_admin(func):
    @wraps(func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise HttpError(403, "not admin")
        result = func(request, *args, **kwargs)
        return result
    return wrapper

def required_staff(func):
    @wraps(func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            raise HttpError(403, "not staff")
        result = func(request, *args, **kwargs)
        return result
    return wrapper

api = NinjaAPI(auth=GlobalAuth())

from films.api import router as films_router
from myapp.api import router as books_router

api.add_router("/films/", films_router)
api.add_router("/books/", books_router)