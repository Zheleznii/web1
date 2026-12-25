"""
Роли посетителей: Гость (аноним), Клиент, Менеджер (группа «Менеджер»), Администратор (superuser).
"""

from functools import wraps
from django.contrib.auth.models import Group
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

MANAGER_GROUP = 'Менеджер'


def is_admin(user):
    return user.is_authenticated and user.is_superuser


def is_manager(user):
    return (user.is_authenticated and not user.is_superuser
            and user.groups.filter(name=MANAGER_GROUP).exists())


def is_client(user):
    return user.is_authenticated and not user.is_superuser and not is_manager(user)


def role_name(user):
    if is_admin(user):
        return 'Администратор'
    if is_manager(user):
        return 'Менеджер'
    if user.is_authenticated:
        return 'Клиент'
    return 'Гость'


def role_required(check):
    """Аноним перенаправляется на вход, пользователь без нужной роли получает 403"""
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not check(request.user):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


client_required = role_required(is_client)
manager_required = role_required(is_manager)
admin_required = role_required(is_admin)


def get_manager_group():
    return Group.objects.get_or_create(name=MANAGER_GROUP)[0]
