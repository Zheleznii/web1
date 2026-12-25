"""
Тесты разграничения доступа по ролям и основных сценариев работы с заказами.
Запуск: python manage.py test app
"""

from decimal import Decimal
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Blog, Category, Product, CartItem, Order
from .roles import get_manager_group

PASSWORD = 'TestPass12345!'


class RolesTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser('adm', 'a@a.ru', PASSWORD)
        cls.manager = User.objects.create_user('man', password=PASSWORD)
        cls.manager.groups.add(get_manager_group())
        cls.client_user = User.objects.create_user('cli', password=PASSWORD)
        cls.other_client = User.objects.create_user('cli2', password=PASSWORD)
        cls.category = Category.objects.create(name='Двигатель', description='Описание')
        cls.product = Product.objects.create(category=cls.category, name='Фильтр', article='F1', brand='MANN',
                                             short_description='к', full_description='п', price=Decimal('500'))
        for i in range(4):
            Blog.objects.create(title=f'Новость {i}', description='к', content='п')

    def login(self, user):
        self.client.force_login(user)

    def make_order(self, user, status='new'):
        order = Order.objects.create(user=user, address='Москва', phone='+79161234567', status=status)
        order.items.create(product=self.product, name=self.product.name, price=self.product.price, quantity=2)
        return order


class PublicPagesTests(RolesTestCase):
    def test_guest_pages(self):
        for name, args in [('home', []), ('blog', []), ('contacts', []), ('catalog', []), ('about', []),
                           ('category', [self.category.id]), ('product', [self.product.id]),
                           ('registration', []), ('login', [])]:
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200, name)

    def test_home_has_three_latest_news(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(len(response.context['latest_posts']), 3)
        self.assertNotContains(response, 'Новость 0')

    def test_registration_creates_client(self):
        response = self.client.post(reverse('registration'), {
            'username': 'newbie', 'password1': 'Strong-pass-987', 'password2': 'Strong-pass-987'})
        self.assertRedirects(response, reverse('catalog'))
        self.assertEqual(self.client.get(reverse('cart')).status_code, 200)


class AccessTests(RolesTestCase):
    client_urls = ['cart', 'checkout', 'my_orders']
    manager_urls = ['manage_orders']
    admin_urls = ['panel', 'manage_users', 'add_manager', 'add_category', 'add_product', 'newpost']

    def test_guest_redirected_to_login(self):
        for name in self.client_urls + self.manager_urls + self.admin_urls:
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn(reverse('login'), response.url)

    def check(self, user, allowed, denied):
        self.login(user)
        for name in allowed:
            self.assertIn(self.client.get(reverse(name)).status_code, (200, 302), name)
        for name in denied:
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)

    def test_client(self):
        self.check(self.client_user, self.client_urls, self.manager_urls + self.admin_urls)

    def test_manager(self):
        self.check(self.manager, self.manager_urls, self.client_urls + self.admin_urls)

    def test_admin(self):
        self.check(self.admin, self.admin_urls, self.client_urls + self.manager_urls)


class OrderFlowTests(RolesTestCase):
    def test_cart_and_checkout(self):
        self.login(self.client_user)
        self.client.post(reverse('cart_add', args=[self.product.id]))
        self.client.post(reverse('cart_add', args=[self.product.id]))
        self.assertEqual(CartItem.objects.get(user=self.client_user).quantity, 2)

        response = self.client.post(reverse('checkout'), {'address': 'Москва, Тверская 1',
                                                          'phone': '+7 916 123-45-67', 'comment': ''})
        self.assertRedirects(response, reverse('my_orders'))
        order = Order.objects.get(user=self.client_user)
        self.assertEqual(order.status, 'new')
        self.assertEqual(order.total(), Decimal('1000'))
        self.assertFalse(CartItem.objects.filter(user=self.client_user).exists())

    def test_checkout_validates_phone(self):
        self.login(self.client_user)
        CartItem.objects.create(user=self.client_user, product=self.product)
        response = self.client.post(reverse('checkout'), {'address': 'Москва', 'phone': '123'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Order.objects.exists())

    def test_client_edits_only_new_own_orders(self):
        own = self.make_order(self.client_user)
        foreign = self.make_order(self.other_client)
        taken = self.make_order(self.client_user, status='processing')
        self.login(self.client_user)

        item = own.items.first()
        self.client.post(reverse('order_edit', args=[own.id]),
                         {'address': 'Новый адрес', 'phone': '+79160000000', f'qty_{item.id}': '5'})
        own.refresh_from_db()
        self.assertEqual(own.address, 'Новый адрес')
        self.assertEqual(own.items.first().quantity, 5)

        self.assertEqual(self.client.get(reverse('order_edit', args=[foreign.id])).status_code, 404)
        self.client.post(reverse('order_delete', args=[taken.id]))
        self.assertTrue(Order.objects.filter(id=taken.id).exists())

        self.client.post(reverse('order_delete', args=[own.id]))
        self.assertFalse(Order.objects.filter(id=own.id).exists())

    def test_manager_changes_status_and_deletes(self):
        order = self.make_order(self.client_user)
        self.login(self.manager)
        self.client.post(reverse('manage_order_status', args=[order.id]), {'status': 'shipped'})
        order.refresh_from_db()
        self.assertEqual(order.status, 'shipped')

        self.client.post(reverse('manage_order_status', args=[order.id]), {'status': 'hacked'})
        order.refresh_from_db()
        self.assertEqual(order.status, 'shipped')

        self.client.post(reverse('manage_order_delete', args=[order.id]))
        self.assertFalse(Order.objects.exists())


class AdminTests(RolesTestCase):
    def test_add_manager_and_delete_users(self):
        self.login(self.admin)
        self.client.post(reverse('add_manager'), {'username': 'newman', 'password1': 'Strong-pass-987',
                                                  'password2': 'Strong-pass-987'})
        new_manager = User.objects.get(username='newman')
        self.assertTrue(new_manager.groups.filter(name='Менеджер').exists())

        self.client.post(reverse('delete_user', args=[new_manager.id]))
        self.client.post(reverse('delete_user', args=[self.client_user.id]))
        self.assertFalse(User.objects.filter(username__in=['newman', 'cli']).exists())
        self.assertEqual(self.client.post(reverse('delete_user', args=[self.admin.id])).status_code, 404)

    def test_catalog_and_news_crud(self):
        self.login(self.admin)
        self.client.post(reverse('add_category'), {'name': 'Кузов', 'description': 'Детали кузова'})
        cat = Category.objects.get(name='Кузов')
        self.client.post(reverse('add_product'), {
            'category': cat.id, 'name': 'Капот', 'article': 'K1', 'brand': 'ВАЗ', 'price': '9000',
            'in_stock': 'on', 'short_description': 'к', 'full_description': 'п'})
        product = Product.objects.get(name='Капот')
        self.client.post(reverse('edit_product', args=[product.id]), {
            'category': cat.id, 'name': 'Капот ВАЗ', 'article': 'K1', 'brand': 'ВАЗ', 'price': '9500',
            'short_description': 'к', 'full_description': 'п'})
        product.refresh_from_db()
        self.assertEqual(product.price, Decimal('9500'))
        self.client.post(reverse('delete_category', args=[cat.id]))
        self.assertFalse(Product.objects.filter(id=product.id).exists())

        self.client.post(reverse('newpost'), {'title': 'Акция', 'description': 'к', 'content': 'п'})
        post = Blog.objects.get(title='Акция')
        self.assertEqual(post.author, self.admin)
        self.client.post(reverse('delete_post', args=[post.id]))
        self.assertFalse(Blog.objects.filter(id=post.id).exists())
