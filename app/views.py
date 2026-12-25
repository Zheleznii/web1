"""
Definition of views for Autoparts: информационные страницы, новости, регистрация.
"""

from django.contrib import messages
from django.contrib.auth import login
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from .models import Blog, Comment, Category, Product
from .forms import CommentForm, BlogForm, FeedbackForm, RegistrationForm
from .roles import admin_required


def home(request):
    """Главная страница: организация, категории каталога, 3 последние новости"""
    return render(request, 'app/home.html', {
        'title': 'Главная',
        'categories': Category.objects.all(),
        'latest_posts': Blog.objects.order_by('-posted')[:3],
        'products': (Product.objects.filter(in_stock=True)
                     .annotate(sold=Coalesce(Sum('orderitem__quantity'), 0))
                     .order_by('-sold', 'name')[:4]),
    })


def about(request):
    """Страница 'О магазине'"""
    return render(request, 'app/about.html', {'title': 'О магазине'})


def contacts(request):
    """Контакты организации и сведения о разработчике"""
    return render(request, 'app/contacts.html', {'title': 'Контакты'})


def links(request):
    """Страница с полезными ссылками"""
    return render(request, 'app/links.html', {'title': 'Полезные ссылки'})


def pool(request):
    """Страница обратной связи с формой"""
    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        if form.is_valid():
            form.save()
            return render(request, 'app/pool.html', {
                'form': None,
                'submitted': True,
                'data': form.cleaned_data,
            })
    else:
        form = FeedbackForm()

    return render(request, 'app/pool.html', {
        'form': form,
        'submitted': False,
    })


def blog(request):
    """Страница «Новости»: все новости по убыванию даты"""
    posts = Blog.objects.all().order_by('-posted')
    return render(request, 'app/blog.html', {
        'title': 'Новости',
        'posts': posts,
    })


def blogpost(request, parameter):
    """Страница отдельной новости с комментариями"""
    post_1 = get_object_or_404(Blog, id=parameter)
    comments = Comment.objects.filter(post=post_1).select_related('author').order_by('-date')

    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect('login')
        form = CommentForm(request.POST)
        if form.is_valid():
            comment_f = form.save(commit=False)
            comment_f.author = request.user
            comment_f.date = timezone.now()
            comment_f.post = post_1
            comment_f.save()
            return redirect('blogpost', parameter=post_1.id)
    else:
        form = CommentForm()

    return render(request, 'app/blogpost.html', {
        'post_1': post_1,
        'comments': comments,
        'form': form,
    })


@admin_required
def newpost(request):
    """Добавление новости (только для администратора)"""
    if request.method == "POST":
        form = BlogForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.posted = timezone.now()
            post.author = request.user
            post.save()
            messages.success(request, f'Новость «{post.title}» опубликована.')
            return redirect('blog')
    else:
        form = BlogForm()

    return render(request, 'app/newpost.html', {
        'title': 'Добавление новости',
        'form': form,
    })


def videopost(request):
    """Страница с видео"""
    return render(request, 'app/videopost.html', {'title': 'Видео'})


def registration(request):
    """Регистрация гостя: создаётся пользователь с ролью «Клиент»"""
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == "POST":
        regform = RegistrationForm(request.POST)
        if regform.is_valid():
            user = regform.save()
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.username}! Теперь вы можете оформлять заказы.')
            return redirect('catalog')
    else:
        regform = RegistrationForm()

    return render(request, 'app/registration.html', {
        'title': 'Регистрация',
        'regform': regform,
    })
