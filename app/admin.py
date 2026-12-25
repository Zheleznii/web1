"""
Definition of admin for Autoparts.
"""

from django.contrib import admin
from .models import Blog, Comment, Feedback, Category, Product, CartItem, Order, OrderItem


@admin.register(Blog)
class BlogAdmin(admin.ModelAdmin):
    list_display = ('title', 'posted', 'author', 'id')
    list_display_links = ('title',)
    search_fields = ('title', 'description', 'content')
    list_filter = ('posted',)
    date_hierarchy = 'posted'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('author', 'post', 'date')
    list_filter = ('date', 'post')
    search_fields = ('text',)


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('name', 'email', 'suggestions')
    readonly_fields = ('created_at',)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'id')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'article', 'brand', 'category', 'price', 'in_stock')
    list_filter = ('category', 'in_stock')
    search_fields = ('name', 'article', 'brand')


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'quantity')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'created', 'status', 'phone')
    list_filter = ('status', 'created')
    inlines = [OrderItemInline]
