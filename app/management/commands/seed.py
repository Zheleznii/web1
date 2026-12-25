"""
Заполнение базы данных тестовыми данными: категории и товары каталога, новости,
пользователи всех ролей, примеры заказов и комментариев.

Запуск:  python manage.py seed
Если каталог уже заполнен, команда ничего не делает. Ключ --reset удаляет данные каталога,
новостей и заказов и создаёт их заново.

Тестовые учётные записи (только для демонстрации, пароли заданы ниже):
    admin    / Admin12345!    — Администратор
    manager  / Manager12345!  — Менеджер
    client   / Client12345!   — Клиент
    ivanov   / Client12345!   — Клиент
"""

import io
import os
import shutil
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from app.models import Blog, Comment, Category, Product, CartItem, Order, OrderItem
from app.roles import get_manager_group

STATIC = os.path.join(settings.BASE_DIR, 'app', 'static', 'app', 'content')

USERS = [
    # username, password, first_name, last_name, email, role
    ('admin', 'Admin12345!', 'Администратор', '', 'admin@autoparts247.ru', 'admin'),
    ('manager', 'Manager12345!', 'Ольга', 'Смирнова', 'manager@autoparts247.ru', 'manager'),
    ('client', 'Client12345!', 'Пётр', 'Кузнецов', 'client@example.com', 'client'),
    ('ivanov', 'Client12345!', 'Иван', 'Иванов', 'ivanov@example.com', 'client'),
]

CATEGORIES = [
    {
        'name': 'Двигатель',
        'image': 'ford.jpg',
        'color': (52, 73, 94),
        'description': 'Запчасти и расходные материалы для двигателя: фильтры, свечи зажигания, '
                       'ремни и ролики ГРМ, помпы, а также контрактные двигатели в сборе.',
        'products': [
            ('Двигатель Ford Zetec 1.6 контрактный', 'FZ16-ZETEC', 'Ford', '78500', 'ford.jpg',
             'Контрактный бензиновый двигатель 1.6 л 16V для Ford Focus и Fiesta.',
             'Контрактный двигатель Ford Zetec 1.6 л (100 л.с.) из Европы с пробегом до 90 000 км. '
             'Проходит диагностику компрессии и давления масла перед продажей.\n'
             'Подходит для Ford Focus I/II, Fiesta, Fusion. Гарантия на запуск — 30 дней.'),
            ('Масляный фильтр MANN W 712/75', 'W71275', 'MANN-FILTER', '690', None,
             'Фильтр очистки моторного масла для бензиновых двигателей VAG, Skoda, Seat.',
             'Оригинальное качество MANN-FILTER. Фильтрующий элемент из целлюлозы с синтетическими '
             'волокнами задерживает частицы от 10 мкм. Противодренажный клапан предотвращает '
             'масляное голодание при запуске.\nРекомендуется менять при каждой замене масла.'),
            ('Свечи зажигания NGK BKR6E (4 шт.)', 'BKR6E-4', 'NGK', '1560', None,
             'Комплект из четырёх никелевых свечей зажигания для бензиновых двигателей.',
             'Свечи NGK BKR6E с медным сердечником и никелевым центральным электродом. '
             'Подходят для ВАЗ, Renault, Hyundai, Kia, Nissan.\nРесурс — до 30 000 км.'),
            ('Комплект ГРМ Gates K015603XS', 'K015603XS', 'Gates', '5890', None,
             'Ремень ГРМ, натяжной и обводной ролики для двигателей Renault/Lada 1.6 16V.',
             'Комплект газораспределительного механизма Gates PowerGrip: ремень, натяжной ролик '
             'и обводной ролик. Применяется на Lada Largus, Vesta, Renault Logan, Duster с '
             'двигателями K4M и H4M.\nИнтервал замены — 60 000 км.'),
            ('Помпа водяная HEPU P549', 'P549', 'HEPU', '3240', None,
             'Насос системы охлаждения двигателя для VW, Audi, Skoda 1.4–1.6.',
             'Водяной насос HEPU с металлической крыльчаткой и прокладкой в комплекте. '
             'Рекомендуется менять одновременно с ремнём ГРМ.'),
        ],
    },
    {
        'name': 'Трансмиссия',
        'image': '5st.jpg',
        'color': (39, 96, 128),
        'description': 'Коробки передач, комплекты сцепления, ШРУСы, подшипники и трансмиссионные масла '
                       'для отечественных и иностранных автомобилей.',
        'products': [
            ('КПП 5-ступенчатая ВАЗ 2107', '21074-1700005', 'АвтоВАЗ', '32900', '5st.jpg',
             'Новая механическая коробка передач для классических моделей ВАЗ.',
             'Пятиступенчатая механическая коробка передач для ВАЗ 2101–2107 и Нива (2121). '
             'Поставляется заправленной маслом, с картером сцепления.\nГарантия производителя — 12 месяцев.'),
            ('Комплект сцепления LuK 620 3156 00', '620315600', 'LuK', '9870', None,
             'Корзина, ведомый диск и выжимной подшипник сцепления.',
             'Комплект сцепления LuK RepSet для Lada Priora, Kalina, Granta (8 и 16 клапанов). '
             'Диаметр диска 200 мм.\nОригинальная поставка на конвейер АвтоВАЗ.'),
            ('Масло трансмиссионное Motul Gear 300 75W-90, 1 л', '105777', 'Motul', '2350', None,
             'Синтетическое масло для механических КПП и мостов.',
             'Масло Motul Gear 300 класса GL-4/GL-5 на 100% синтетической основе. '
             'Обеспечивает чёткое переключение передач и защиту синхронизаторов при высоких нагрузках.'),
            ('ШРУС наружный GKN 302014', '302014', 'GKN', '6420', None,
             'Шарнир равных угловых скоростей с пыльником и хомутами.',
             'Наружный ШРУС GKN (Löbro) для Volkswagen Polo sedan, Skoda Rapid. '
             'В комплект входят пыльник, хомуты, стопорное кольцо и смазка.'),
            ('Подшипник выжимной SKF VKC 2216', 'VKC2216', 'SKF', '1980', None,
             'Выжимной подшипник сцепления для автомобилей ВАЗ.',
             'Подшипник выключения сцепления SKF для ВАЗ 2108–2115, Lada Kalina, Priora. '
             'Закрытого типа, заправлен смазкой на весь срок службы.'),
        ],
    },
    {
        'name': 'Подвеска',
        'image': 'podv.png',
        'color': (96, 96, 110),
        'description': 'Амортизаторы, рычаги, шаровые опоры, стойки стабилизатора и комплекты для '
                       'капитального ремонта ходовой части.',
        'products': [
            ('Комплект рычагов Audi A4/A6, VW Passat B5', 'KIT-A4B5-16', 'Lemförder', '24700', 'podv.png',
             'Полный комплект рычагов передней подвески (16 предметов) с крепежом.',
             'Комплект для ремонта многорычажной передней подвески Audi A4 B5/B6, A6 C5, '
             'VW Passat B5. Включает верхние и нижние рычаги, рулевые наконечники, '
             'стойки стабилизатора и весь необходимый крепёж.'),
            ('Амортизатор передний KYB Excel-G 333116', '333116', 'KYB', '4380', None,
             'Газомасляная стойка амортизатора передней подвески.',
             'Амортизатор KYB Excel-G для Hyundai Solaris и Kia Rio (2010–2017), правый. '
             'Двухтрубная газонаполненная конструкция обеспечивает комфорт и устойчивость.'),
            ('Шаровая опора TRW JBJ707', 'JBJ707', 'TRW', '1650', None,
             'Шаровая опора нижнего рычага передней подвески.',
             'Шаровая опора TRW для Renault Logan, Sandero, Lada Largus. Поставляется с '
             'гайкой и пыльником.'),
            ('Стойка стабилизатора Febi 19518', '19518', 'Febi Bilstein', '1240', None,
             'Тяга переднего стабилизатора поперечной устойчивости.',
             'Стойка стабилизатора Febi Bilstein для VW Golf IV, Bora, Skoda Octavia Tour, '
             'Audi A3. Левая/правая (взаимозаменяемые).'),
            ('Пружина подвески Lesjöfors 4095035', '4095035', 'Lesjöfors', '2890', None,
             'Пружина передней подвески стандартной жёсткости.',
             'Пружина Lesjöfors для Volkswagen Polo sedan и Skoda Rapid. '
             'Восстанавливает штатный клиренс автомобиля.'),
        ],
    },
    {
        'name': 'Кузов',
        'image': 'kuzov.jpg',
        'color': (41, 128, 185),
        'description': 'Кузовные детали и оптика: капоты, крылья, бамперы, зеркала и фары. '
                       'Детали поставляются в грунте, готовыми к покраске.',
        'products': [
            ('Капот ВАЗ 2107', '21070-8402010', 'АвтоВАЗ', '8900', 'kuzov.jpg',
             'Оригинальный капот для ВАЗ 2105–2107, в грунте.',
             'Капот производства АвтоВАЗ для моделей 2105, 2107. Поставляется в '
             'катафорезном грунте, готов к покраске.'),
            ('Крыло переднее левое Hyundai Solaris', '663114L000', 'Hyundai', '5600', None,
             'Переднее левое крыло для Hyundai Solaris 2010–2017.',
             'Оригинальное крыло Hyundai Mobis для Solaris I поколения. Оцинкованная сталь, '
             'заводской грунт.'),
            ('Бампер передний Lada Vesta', '8450006957', 'АвтоВАЗ', '7450', None,
             'Облицовка переднего бампера в грунте.',
             'Передний бампер для Lada Vesta (седан, SW, Cross). Пластик, в грунте, '
             'с отверстиями под противотуманные фары.'),
            ('Зеркало боковое правое Renault Logan', '963015154R', 'Renault', '3980', None,
             'Наружное зеркало заднего вида с механической регулировкой.',
             'Правое зеркало для Renault Logan II, Sandero II. Механическая регулировка, '
             'корпус под покраску.'),
            ('Фара головного света Kia Rio III левая', '921014Y000', 'Depo', '6900', None,
             'Блок-фара с электрокорректором, левая.',
             'Фара DEPO (Тайвань) для Kia Rio III 2011–2015. Галогенные лампы H4, '
             'электрокорректор фар, сертификат соответствия E-mark.'),
        ],
    },
]

POSTS = [
    ('Открыт новый склад на Варшавском шоссе', 'ZAPCH.jpg', 40,
     'Мы увеличили складские площади в два раза — теперь более 15 000 позиций доступны для выдачи в день заказа.',
     'В этом месяце «Автозапчасти 24/7» открыли новый складской комплекс площадью 3 200 м² на '
     'Варшавском шоссе.\n\nНа складе хранится более 15 000 позиций: детали двигателя, трансмиссии, '
     'подвески и кузова. Это позволяет выдавать большинство заказов в день оформления, а доставку '
     'по Москве выполнять за 1–3 дня.'),
    ('Как подобрать запчасть по VIN-коду', 'dayn.jpg', 28,
     'Рассказываем, где найти VIN-код автомобиля и почему подбор по нему надёжнее подбора по модели.',
     'VIN-код — уникальный 17-значный идентификатор автомобиля. Он указан в СТС, ПТС, на табличке '
     'в моторном отсеке и под лобовым стеклом.\n\nПо VIN-коду менеджер определяет точную комплектацию '
     'автомобиля: тип двигателя, коробки передач, год выпуска. Это исключает ошибки при подборе. '
     'Укажите VIN в комментарии к заказу — и мы проверим совместимость каждой детали.'),
    ('Сезонная скидка 10% на детали подвески', 'podv.png', 18,
     'До конца месяца на амортизаторы, рычаги и шаровые опоры действует скидка 10%.',
     'После зимы подвеска автомобиля требует особого внимания. До конца месяца на все товары '
     'раздела «Подвеска» действует скидка 10%.\n\nСкидка применяется менеджером при подтверждении '
     'заказа. Не забудьте записаться на диагностику ходовой части у наших партнёров.'),
    ('Новое поступление кузовных деталей', 'kuzov.jpg', 9,
     'В каталоге появились капоты, крылья и бамперы для популярных моделей Lada, Hyundai и Kia.',
     'Мы расширили раздел «Кузов»: теперь в каталоге представлены оригинальные и сертифицированные '
     'неоригинальные кузовные детали.\n\nВсе детали поставляются в заводском грунте и готовы к '
     'покраске.'),
    ('Запуск интернет-магазина с личным кабинетом', 'slide1.jpg', 3,
     'Теперь заказы можно оформлять на сайте круглосуточно и отслеживать их статус в разделе «Мои заказы».',
     'Мы запустили обновлённый сайт. Зарегистрированные клиенты могут добавлять товары в корзину, '
     'оформлять заказы и следить за их статусом: «Новый», «В обработке», «Отправлен», «Выполнен».\n\n'
     'Пока заказ не принят менеджером в работу, его можно изменить или удалить.'),
]


def product_image(name, brand, article, category):
    """Изображение-заглушка для товара без фотографии: логотип магазина, название и артикул.
    Настоящую фотографию администратор загружает через форму редактирования товара."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    w, h = 800, 600
    r, g, b = category['color']
    img = Image.new('RGB', (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    for y in range(h - 210):  # светлый вертикальный градиент
        k = y / h
        draw.line([(0, y), (w, y)], fill=(int(250 - 20 * k), int(251 - 18 * k), int(253 - 12 * k)))

    logo = Image.open(os.path.join(STATIC, 'logo.png')).convert('L')
    logo = ImageOps.contain(logo, (430, 260))
    alpha = logo.point(lambda v: int((255 - v) * 0.22))  # тёмные линии логотипа — полупрозрачный рисунок
    tinted = Image.new('RGBA', logo.size, (r, g, b, 255))
    tinted.putalpha(alpha)
    img.paste(tinted, ((w - logo.width) // 2, 70), tinted)

    nt = os.name == 'nt'
    font_b = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 34) if nt else ImageFont.load_default()
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 26) if nt else ImageFont.load_default()
    font_s = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 22) if nt else ImageFont.load_default()
    label = category['name'].upper()
    draw.text(((w - draw.textlength(label, font=font_s)) / 2, 30), label, font=font_s, fill=(r, g, b))

    draw.rectangle([0, h - 210, w, h], fill=(r, g, b))
    draw.rectangle([0, h - 214, w, h - 210], fill=(230, 126, 34))
    lines, line = [], ''
    for word in name.split():
        test = (line + ' ' + word).strip()
        if draw.textlength(test, font=font_b) > w - 60:
            lines.append(line)
            line = word
        else:
            line = test
    lines.append(line)
    y = h - 190
    for ln in lines[:3]:
        draw.text((30, y), ln, font=font_b, fill='white')
        y += 44
    draw.text((30, h - 50), f'{brand}  ·  арт. {article}', font=font, fill=(255, 220, 180))

    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=88)
    return ContentFile(buf.getvalue())


def static_file(filename):
    with open(os.path.join(STATIC, filename), 'rb') as f:
        return ContentFile(f.read())


class Command(BaseCommand):
    help = 'Заполняет базу данных тестовыми данными (каталог, новости, пользователи, заказы)'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help='удалить существующие данные каталога, новостей и заказов')

    @transaction.atomic
    def handle(self, *args, **options):
        if Category.objects.exists() or Blog.objects.exists():
            if not options['reset']:
                self.stdout.write('База данных уже заполнена. Для пересоздания данных: python manage.py seed --reset')
                return
            for sub in ('products', 'categories', 'blog_images'):
                shutil.rmtree(os.path.join(settings.MEDIA_ROOT, sub), ignore_errors=True)
        OrderItem.objects.all().delete()
        Order.objects.all().delete()
        CartItem.objects.all().delete()
        Comment.objects.all().delete()
        Blog.objects.all().delete()
        Product.objects.all().delete()
        Category.objects.all().delete()

        users = {}
        manager_group = get_manager_group()
        for username, password, first, last, email, role in USERS:
            user, _ = User.objects.get_or_create(username=username)
            user.first_name, user.last_name, user.email = first, last, email
            user.is_superuser = user.is_staff = role == 'admin'
            user.set_password(password)
            user.save()
            user.groups.clear()
            if role == 'manager':
                user.groups.add(manager_group)
            users[username] = user

        products = []
        for cat_data in CATEGORIES:
            cat = Category(name=cat_data['name'], description=cat_data['description'])
            cat.image.save(cat_data['image'], static_file(cat_data['image']), save=False)
            cat.save()
            for i, (name, article, brand, price, photo, short, full) in enumerate(cat_data['products'], 1):
                p = Product(category=cat, name=name, article=article, brand=brand, price=Decimal(price),
                            short_description=short, full_description=full, in_stock=not (cat.name == 'Кузов' and i == 5))
                if photo:
                    p.image.save(f'{article}{os.path.splitext(photo)[1]}', static_file(photo), save=False)
                else:
                    p.image.save(f'{article}.jpg', product_image(name, brand, article, cat_data), save=False)
                p.save()
                products.append(p)

        now = timezone.now()
        posts = []
        for title, image, days, short, full in POSTS:
            post = Blog(title=title, description=short, content=full, author=users['admin'],
                        posted=now - timedelta(days=days))
            post.image.save(image, static_file(image), save=False)
            post.save()
            posts.append(post)

        Comment.objects.create(post=posts[-1], author=users['client'], date=now - timedelta(days=2),
                               text='Удобно! Оформил первый заказ за пару минут.')
        Comment.objects.create(post=posts[1], author=users['ivanov'], date=now - timedelta(days=20),
                               text='Спасибо, менеджер подобрал колодки по VIN без ошибок.')

        def make_order(user, status, days, items, address, phone, comment=''):
            order = Order.objects.create(user=user, status=status, address=address, phone=phone, comment=comment)
            Order.objects.filter(pk=order.pk).update(created=now - timedelta(days=days))
            for product, qty in items:
                OrderItem.objects.create(order=order, product=product, name=product.name,
                                         price=product.price, quantity=qty)

        addr1 = 'г. Москва, ул. Профсоюзная, д. 56, кв. 12'
        addr2 = 'г. Подольск, ул. Ленина, д. 3, кв. 40'
        make_order(users['client'], 'done', 25, [(products[1], 2), (products[2], 1)], addr1, '+7 (916) 123-45-67')
        make_order(users['client'], 'shipped', 6, [(products[11], 1), (products[13], 2)], addr1, '+7 (916) 123-45-67',
                   'VIN: XTA21070012345678')
        make_order(users['client'], 'new', 1, [(products[3], 1), (products[4], 1)], addr1, '+7 (916) 123-45-67',
                   'Позвонить перед доставкой')
        make_order(users['ivanov'], 'processing', 2, [(products[6], 1), (products[9], 1)], addr2, '+7 (903) 765-43-21')
        make_order(users['ivanov'], 'new', 0, [(products[16], 1)], addr2, '+7 (903) 765-43-21')

        CartItem.objects.create(user=users['client'], product=products[8], quantity=2)
        CartItem.objects.create(user=users['client'], product=products[12], quantity=1)

        self.stdout.write(self.style.SUCCESS(
            f'Создано: категорий {Category.objects.count()}, товаров {Product.objects.count()}, '
            f'новостей {Blog.objects.count()}, заказов {Order.objects.count()}, пользователей {len(users)}.'))
