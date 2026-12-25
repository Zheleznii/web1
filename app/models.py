"""
Definition of models for Autoparts.
"""

from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User
from django.urls import reverse

class Blog(models.Model):
    """Модель статей блога"""
    title = models.CharField(max_length=200, verbose_name="Заголовок")
    description = models.TextField(verbose_name="Краткое содержание")
    content = models.TextField(verbose_name="Полное содержание")
    image = models.ImageField(upload_to='blog_images/', blank=True, null=True, verbose_name="Изображение")
    posted = models.DateTimeField(default=timezone.now, db_index=True, verbose_name="Опубликована")
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Автор")
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('blogpost', args=[str(self.id)])
    
    class Meta:
        verbose_name = "Новость"
        verbose_name_plural = "Новости"
        ordering = ['-posted']

class Comment(models.Model):
    """Модель комментариев к статьям"""
    text = models.TextField(verbose_name="Текст комментария")
    date = models.DateTimeField(default=timezone.now, verbose_name="Дата добавления")
    author = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Автор")
    post = models.ForeignKey(Blog, on_delete=models.CASCADE, verbose_name="Статья", related_name='comments')
    
    def __str__(self):
        return f"Комментарий от {self.author} к {self.post}"
    
    class Meta:
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"
        ordering = ['-date']

class Feedback(models.Model):
    """Модель отзывов пользователей"""
    RATING_CHOICES = [
        (5, 'Отлично'),
        (4, 'Хорошо'),
        (3, 'Удовлетворительно'),
        (2, 'Плохо'),
        (1, 'Ужасно'),
    ]
    
    FREQUENCY_CHOICES = [
        ('first', 'Первый раз'),
        ('weekly', 'Несколько раз в неделю'),
        ('monthly', 'Примерно раз в месяц'),
        ('rarely', 'Редко, по необходимости'),
    ]
    
    IMPROVEMENTS_CHOICES = [
        ('speed', 'Увеличить скорость работы'),
        ('design', 'Улучшить дизайн'),
        ('catalog', 'Расширить каталог запчастей'),
        ('search', 'Улучшить поиск по VIN'),
        ('delivery', 'Ускорить доставку'),
    ]
    
    name = models.CharField(max_length=100, verbose_name="Имя")
    email = models.EmailField(verbose_name="Email")
    rating = models.IntegerField(choices=RATING_CHOICES, verbose_name="Оценка")
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, verbose_name="Частота посещений")
    improvements = models.CharField(max_length=200, blank=True, verbose_name="Что улучшить")
    suggestions = models.TextField(blank=True, verbose_name="Пожелания")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата отправки")
    
    def __str__(self):
        return f"Отзыв от {self.name} - {self.get_rating_display()}"
    
    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        ordering = ['-created_at']

class Category(models.Model):
    """Категория каталога запчастей"""
    name = models.CharField(max_length=100,unique=True, verbose_name="Название")
    description = models.TextField(verbose_name="Описание")
    image = models.ImageField(upload_to='categories/', blank=True, null=True, verbose_name="Изображение")

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('category', args=[self.id])

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ['id']


class Product(models.Model):
    """Товар (автозапчасть)"""
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products', verbose_name="Категория")
    name = models.CharField(max_length=200, verbose_name="Название")
    article = models.CharField(max_length=50, verbose_name="Артикул")
    brand = models.CharField(max_length=100, verbose_name="Производитель")
    short_description = models.TextField(verbose_name="Краткое описание")
    full_description = models.TextField(verbose_name="Полное описание")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена, руб.")
    image = models.ImageField(upload_to='products/', blank=True, null=True, verbose_name="Изображение")
    in_stock = models.BooleanField(default=True, verbose_name="В наличии")

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('product', args=[self.id])

    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Товары"
        ordering = ['category', 'name']


class CartItem(models.Model):
    """Позиция корзины клиента"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cart_items', verbose_name="Клиент")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Товар")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Количество")

    def total(self):
        return self.product.price * self.quantity

    class Meta:
        verbose_name = "Позиция корзины"
        verbose_name_plural = "Корзина"
        unique_together = ('user', 'product')


class Order(models.Model):
    """Заказ клиента"""
    STATUS_NEW = 'new'
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('processing', 'В обработке'),
        ('shipped', 'Отправлен'),
        ('done', 'Выполнен'),
        ('cancelled', 'Отменён'),
    ]
    

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders', verbose_name="Клиент")
    created = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_NEW, verbose_name="Статус")
    address = models.CharField(max_length=300, verbose_name="Адрес доставки")
    phone = models.CharField(max_length=30, verbose_name="Телефон")
    DELIVERY_TIME_CHOICES = [
            ('08:00-11:00', '08:00–11:00'),
            ('13:00-16:00', '13:00–16:00'),
            ('18:00-21:00', '18:00–21:00'),
        ]

    delivery_time = models.CharField(
            max_length=20,
            choices=DELIVERY_TIME_CHOICES,
            default='08:00-11:00',
            verbose_name='Время доставки'
    )
    comment = models.TextField(blank=True, verbose_name="Комментарий")

    def __str__(self):
        return f"Заказ №{self.id}"

    def total(self):
        return sum(i.total() for i in self.items.all())

    def is_editable(self):
        """Клиент может менять и удалять заказ, пока менеджер не взял его в работу"""
        return self.status == self.STATUS_NEW

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"
        ordering = ['-created']


class OrderItem(models.Model):
    """Позиция заказа (название и цена копируются на момент оформления)"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name="Заказ")
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Товар")
    name = models.CharField(max_length=200, verbose_name="Название")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Количество")

    def total(self):
        return self.price * self.quantity

    class Meta:
        verbose_name = "Позиция заказа"
        verbose_name_plural = "Позиции заказа"
