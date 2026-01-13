from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def buyer_required(view_func):
    """Декоратор для проверки, что пользователь покупатель"""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Требуется авторизация')
            return redirect('login')

        if not request.user.is_buyer():
            messages.error(request, 'Доступ только для покупателей')
            return redirect('home')

        return view_func(request, *args, **kwargs)

    return wrapper


def supplier_required(view_func):
    """Декоратор для проверки, что пользователь поставщик"""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Требуется авторизация')
            return redirect('login')

        if not request.user.is_shop():
            messages.error(request, 'Доступ только для поставщиков')
            return redirect('home')

        return view_func(request, *args, **kwargs)

    return wrapper


def type_required(user_type):
    """Универсальный декоратор для проверки типа пользователя"""

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')

            if request.user.type != user_type:
                messages.error(request, f'Доступ только для {user_type}')
                return redirect('home')

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator
