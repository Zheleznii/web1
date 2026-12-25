"""
Данные, доступные во всех шаблонах: роль посетителя и число позиций в корзине.
"""

from datetime import datetime
from .models import CartItem
from . import roles


def site(request):
    user = request.user
    client = roles.is_client(user)
    return {
        'year': datetime.now().year,
        'is_admin': roles.is_admin(user),
        'is_manager': roles.is_manager(user),
        'is_client': client,
        'role_name': roles.role_name(user),
        'cart_count': CartItem.objects.filter(user=user).count() if client else 0,
    }
