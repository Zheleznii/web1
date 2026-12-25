"""
Каталог, корзина, заказы и функции администрирования.
"""

from django.contrib import messages
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count, Prefetch
from django.shortcuts import render, redirect, get_object_or_404, resolve_url
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (BlogForm, CategoryForm, ProductForm, OrderForm, OrderStatusForm,
                    ManagerCreationForm)
from .models import Blog, Category, Product, CartItem, Order, OrderItem
from .roles import (client_required, manager_required, admin_required,
                    get_manager_group, MANAGER_GROUP)


def _next(request, default):
    """Адрес возврата из скрытого поля next (только внутри сайта)"""
    url = request.POST.get('next', '')
    if url and url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}):
        return url
    return default


def _edit_form(request, title, form, cancel_url, submit='Сохранить'):
    return render(request, 'app/edit_form.html', {
        'title': title, 'form': form, 'cancel_url': resolve_url(cancel_url), 'submit': submit,
    })


def _confirm_delete(request, title, text, cancel_url, warning=''):
    return render(request, 'app/confirm_delete.html', {
        'title': title, 'text': text, 'warning': warning, 'cancel_url': resolve_url(cancel_url),
    })


# ---------------------------------------------------------------- Каталог

def catalog(request):
    """Список категорий каталога"""
    categories = Category.objects.annotate(num_products=Count('products'))
    return render(request, 'app/catalog.html', {'title': 'Каталог', 'categories': categories})


def category(request, pk):
    """Товары выбранной категории"""
    cat = get_object_or_404(Category, pk=pk)
    return render(request, 'app/category.html', {
        'title': cat.name,
        'category': cat,
        'categories': Category.objects.all(),
        'products': cat.products.all(),
    })


def product_detail(request, pk):
    """Карточка товара"""
    product = get_object_or_404(Product.objects.select_related('category'), pk=pk)
    return render(request, 'app/product_detail.html', {'title': product.name, 'product': product})


# ---------------------------------------------------- Управление каталогом

@admin_required
def add_category(request):
    form = CategoryForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        cat = form.save()
        messages.success(request, f'Категория «{cat.name}» добавлена.')
        return redirect('catalog')
    return _edit_form(request, 'Добавление категории', form, 'catalog', 'Добавить')


@admin_required
def edit_category(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, request.FILES or None, instance=cat)
    if form.is_valid():
        form.save()
        messages.success(request, f'Категория «{cat.name}» изменена.')
        return redirect('category', pk=cat.pk)
    return _edit_form(request, f'Редактирование категории «{cat.name}»', form, cat.get_absolute_url())


@admin_required
def delete_category(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        cat.delete()
        messages.success(request, f'Категория «{cat.name}» удалена.')
        return redirect('catalog')
    return _confirm_delete(request, 'Удаление категории', f'Удалить категорию «{cat.name}»?',
                           cat.get_absolute_url(),
                           f'Вместе с категорией будут удалены все её товары ({cat.products.count()} шт.).')


@admin_required
def add_product(request):
    initial = {}
    if request.GET.get('category'):
        initial['category'] = request.GET['category']
    form = ProductForm(request.POST or None, request.FILES or None, initial=initial)
    if form.is_valid():
        product = form.save()
        messages.success(request, f'Товар «{product.name}» добавлен.')
        return redirect('category', pk=product.category_id)
    return _edit_form(request, 'Добавление товара', form, 'catalog', 'Добавить')


@admin_required
def edit_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if form.is_valid():
        form.save()
        messages.success(request, f'Товар «{product.name}» изменён.')
        return redirect('product', pk=product.pk)
    return _edit_form(request, f'Редактирование товара «{product.name}»', form, product.get_absolute_url())


@admin_required
def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        category_id = product.category_id
        product.delete()
        messages.success(request, f'Товар «{product.name}» удалён.')
        return redirect('category', pk=category_id)
    return _confirm_delete(request, 'Удаление товара', f'Удалить товар «{product.name}»?',
                           product.get_absolute_url())


# --------------------------------------------------- Управление новостями

@admin_required
def edit_post(request, pk):
    post = get_object_or_404(Blog, pk=pk)
    form = BlogForm(request.POST or None, request.FILES or None, instance=post)
    if form.is_valid():
        form.save()
        messages.success(request, f'Новость «{post.title}» изменена.')
        return redirect('blogpost', parameter=post.pk)
    return _edit_form(request, 'Редактирование новости', form, 'blog')


@admin_required
def delete_post(request, pk):
    post = get_object_or_404(Blog, pk=pk)
    if request.method == 'POST':
        post.delete()
        messages.success(request, f'Новость «{post.title}» удалена.')
        return redirect('blog')
    return _confirm_delete(request, 'Удаление новости', f'Удалить новость «{post.title}»?', 'blog',
                           'Вместе с новостью будут удалены все комментарии к ней.')


# ---------------------------------------------------------------- Корзина

@client_required
def cart(request):
    """Корзина клиента; POST пересчитывает количества (0 — удалить позицию)"""
    items = CartItem.objects.filter(user=request.user).select_related('product', 'product__category')
    if request.method == 'POST':
        for item in items:
            value = request.POST.get(f'qty_{item.id}', '')
            if value.isdigit():
                qty = int(value)
                if qty == 0:
                    item.delete()
                elif qty != item.quantity:
                    item.quantity = min(qty, 99)
                    item.save()
        messages.success(request, 'Корзина пересчитана.')
        return redirect('cart')
    items = list(items)
    return render(request, 'app/cart.html', {
        'title': 'Корзина',
        'items': items,
        'total': sum(i.total() for i in items),
    })


@client_required
@require_POST
def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if not product.in_stock:
        messages.error(request, f'Товара «{product.name}» нет в наличии.')
        return redirect(product.get_absolute_url())
    item, created = CartItem.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.quantity += 1
        item.save()
    messages.success(request, f'«{product.name}» добавлен в корзину.')
    return redirect(_next(request, 'cart'))


@client_required
@require_POST
def cart_remove(request, pk):
    CartItem.objects.filter(user=request.user, pk=pk).delete()
    messages.success(request, 'Позиция удалена из корзины.')
    return redirect('cart')


@client_required
def checkout(request):
    """Оформление заказа из содержимого корзины"""
    items = list(CartItem.objects.filter(user=request.user).select_related('product'))
    if not items:
        messages.error(request, 'Корзина пуста.')
        return redirect('cart')
    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                order = form.save(commit=False)
                order.user = request.user
                order.save()
                for i in items:
                    OrderItem.objects.create(order=order, product=i.product, name=i.product.name,
                                             price=i.product.price, quantity=i.quantity)
                CartItem.objects.filter(user=request.user).delete()
            messages.success(request, f'Заказ №{order.id} оформлен. Менеджер свяжется с вами.')
            return redirect('my_orders')
    else:
        last = Order.objects.filter(user=request.user).first()
        form = OrderForm(initial={'address': last.address, 'phone': last.phone} if last else None)
    return render(request, 'app/checkout.html', {
        'title': 'Оформление заказа',
        'form': form,
        'items': items,
        'total': sum(i.total() for i in items),
    })


# ---------------------------------------------------------- Заказы клиента

@client_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items')
    return render(request, 'app/my_orders.html', {'title': 'Мои заказы', 'orders': orders})


@client_required
def order_edit(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    if not order.is_editable():
        messages.error(request, f'Заказ №{order.id} уже принят в работу и не может быть изменён.')
        return redirect('my_orders')
    items = list(order.items.all())
    form = OrderForm(request.POST or None, instance=order)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            form.save()
            for item in items:
                value = request.POST.get(f'qty_{item.id}', '')
                if value.isdigit():
                    qty = int(value)
                    if qty == 0:
                        item.delete()
                    elif qty != item.quantity:
                        item.quantity = min(qty, 99)
                        item.save()
            if not order.items.exists():
                order.delete()
                messages.success(request, f'В заказе №{pk} не осталось товаров, заказ удалён.')
                return redirect('my_orders')
        messages.success(request, f'Заказ №{order.id} изменён.')
        return redirect('my_orders')
    return render(request, 'app/order_edit.html', {
        'title': f'Редактирование заказа №{order.id}', 'order': order, 'items': items, 'form': form,
    })


@client_required
def order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    if not order.is_editable():
        messages.error(request, f'Заказ №{order.id} уже принят в работу и не может быть удалён.')
        return redirect('my_orders')
    if request.method == 'POST':
        order.delete()
        messages.success(request, f'Заказ №{pk} удалён.')
        return redirect('my_orders')
    return _confirm_delete(request, 'Удаление заказа', f'Удалить заказ №{order.id} на сумму {order.total()} ₽?',
                           'my_orders')


# -------------------------------------------------------- Заказы менеджера

@manager_required
def manage_orders(request):
    status = request.GET.get('status', '')
    orders = Order.objects.select_related('user').prefetch_related('items')
    if status in dict(Order.STATUS_CHOICES):
        orders = orders.filter(status=status)
    counts = dict(Order.objects.values_list('status').annotate(n=Count('id')))
    return render(request, 'app/manage_orders.html', {
        'title': 'Заказы',
        'orders': orders,
        'status': status,
        'statuses': [(code, name, counts.get(code, 0)) for code, name in Order.STATUS_CHOICES],
        'total_count': sum(counts.values()),
    })


@manager_required
@require_POST
def manage_order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    form = OrderStatusForm(request.POST, instance=order)
    if form.is_valid():
        form.save()
        messages.success(request, f'Статус заказа №{order.id}: «{order.get_status_display()}».')
    else:
        messages.error(request, 'Недопустимый статус заказа.')
    return redirect(_next(request, 'manage_orders'))


@manager_required
def manage_order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        order.delete()
        messages.success(request, f'Заказ №{pk} удалён.')
        return redirect('manage_orders')
    return _confirm_delete(request, 'Удаление заказа',
                           f'Удалить заказ №{order.id} клиента {order.user.username}?', 'manage_orders')


# ---------------------------------------------------- Панель администратора

@admin_required
def panel(request):
    return render(request, 'app/panel.html', {
        'title': 'Панель администратора',
        'stats': {
            'categories': Category.objects.count(),
            'products': Product.objects.count(),
            'posts': Blog.objects.count(),
            'clients': User.objects.filter(is_superuser=False).exclude(groups__name=MANAGER_GROUP).count(),
            'managers': User.objects.filter(is_superuser=False, groups__name=MANAGER_GROUP).count(),
            'orders': Order.objects.count(),
        },
        'categories': Category.objects.annotate(num_products=Count('products')),
        'latest_posts': Blog.objects.order_by('-posted')[:5],
    })


@admin_required
def manage_users(request):
    users = (User.objects.filter(is_superuser=False)
             .prefetch_related(Prefetch('groups'))
             .annotate(num_orders=Count('orders'))
             .order_by('-date_joined'))
    for u in users:
        u.is_manager = any(g.name == MANAGER_GROUP for g in u.groups.all())
    return render(request, 'app/manage_users.html', {'title': 'Пользователи', 'users': users})


@admin_required
def add_manager(request):
    form = ManagerCreationForm(request.POST or None)
    if form.is_valid():
        with transaction.atomic():
            user = form.save()
            user.groups.add(get_manager_group())
        messages.success(request, f'Менеджер {user.username} зарегистрирован.')
        return redirect('manage_users')
    return _edit_form(request, 'Регистрация менеджера', form, 'manage_users', 'Зарегистрировать')


@admin_required
def delete_user(request, pk):
    user = get_object_or_404(User, pk=pk, is_superuser=False)
    if request.method == 'POST':
        user.delete()
        messages.success(request, f'Пользователь {user.username} удалён.')
        return redirect('manage_users')
    role = 'менеджера' if user.groups.filter(name=MANAGER_GROUP).exists() else 'клиента'
    return _confirm_delete(request, 'Удаление пользователя', f'Удалить учётную запись {role} {user.username}?',
                           'manage_users', 'Будут удалены также корзина, заказы и комментарии пользователя.')
