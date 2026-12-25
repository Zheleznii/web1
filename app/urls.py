"""
URL-адреса приложения.
"""

from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from app import forms, views, views_shop

urlpatterns = [
    # Информационные страницы
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contacts/', views.contacts, name='contacts'),
    path('links/', views.links, name='links'),
    path('pool/', views.pool, name='pool'),
    path('video/', views.videopost, name='video'),

    # Новости
    path('blog/', views.blog, name='blog'),
    path('blogpost/<int:parameter>/', views.blogpost, name='blogpost'),
    path('newpost/', views.newpost, name='newpost'),
    path('blogpost/<int:pk>/edit/', views_shop.edit_post, name='edit_post'),
    path('blogpost/<int:pk>/delete/', views_shop.delete_post, name='delete_post'),

    # Каталог
    path('catalog/', views_shop.catalog, name='catalog'),
    path('catalog/<int:pk>/', views_shop.category, name='category'),
    path('product/<int:pk>/', views_shop.product_detail, name='product'),
    path('catalog/add/', views_shop.add_category, name='add_category'),
    path('catalog/<int:pk>/edit/', views_shop.edit_category, name='edit_category'),
    path('catalog/<int:pk>/delete/', views_shop.delete_category, name='delete_category'),
    path('product/add/', views_shop.add_product, name='add_product'),
    path('product/<int:pk>/edit/', views_shop.edit_product, name='edit_product'),
    path('product/<int:pk>/delete/', views_shop.delete_product, name='delete_product'),

    # Клиент: корзина и заказы
    path('cart/', views_shop.cart, name='cart'),
    path('cart/add/<int:pk>/', views_shop.cart_add, name='cart_add'),
    path('cart/remove/<int:pk>/', views_shop.cart_remove, name='cart_remove'),
    path('checkout/', views_shop.checkout, name='checkout'),
    path('my-orders/', views_shop.my_orders, name='my_orders'),
    path('my-orders/<int:pk>/edit/', views_shop.order_edit, name='order_edit'),
    path('my-orders/<int:pk>/delete/', views_shop.order_delete, name='order_delete'),

    # Менеджер: заказы клиентов
    path('orders/', views_shop.manage_orders, name='manage_orders'),
    path('orders/<int:pk>/status/', views_shop.manage_order_status, name='manage_order_status'),
    path('orders/<int:pk>/delete/', views_shop.manage_order_delete, name='manage_order_delete'),

    # Администратор
    path('panel/', views_shop.panel, name='panel'),
    path('panel/users/', views_shop.manage_users, name='manage_users'),
    path('panel/users/add-manager/', views_shop.add_manager, name='add_manager'),
    path('panel/users/<int:pk>/delete/', views_shop.delete_user, name='delete_user'),

    # Регистрация и вход
    path('registration/', views.registration, name='registration'),
    path('login/',
         LoginView.as_view(
             template_name='app/login.html',
             authentication_form=forms.BootstrapAuthenticationForm,
             redirect_authenticated_user=True,
             extra_context={'title': 'Вход'},
         ),
         name='login'),
    path('logout/', LogoutView.as_view(next_page='/'), name='logout'),
]
