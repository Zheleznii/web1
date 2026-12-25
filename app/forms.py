"""
Definition of forms for Autoparts.
"""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import Comment, Blog, Feedback, Category, Product, Order

class BootstrapAuthenticationForm(AuthenticationForm):
    """Форма авторизации с Bootstrap styling"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

class CommentForm(forms.ModelForm):
    """Форма добавления комментария"""
    
    class Meta:
        model = Comment
        fields = ('text',)
        labels = {'text': 'Комментарий'}
        widgets = {
            'text': forms.Textarea(attrs={'rows': 4, 'class': 'form-control', 'placeholder': 'Ваш комментарий...'})
        }

class BlogForm(forms.ModelForm):
    """Форма добавления и редактирования новости"""
    
    class Meta:
        model = Blog
        fields = ('title', 'description', 'content', 'image')
        labels = {
            'title': 'Заголовок новости',
            'description': 'Краткое содержание',
            'content': 'Полное содержание',
            'image': 'Изображение',
        }
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'style': 'width: 100%;'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'content': forms.Textarea(attrs={'rows': 10, 'class': 'form-control'}),
        }

class FeedbackForm(forms.ModelForm):
    """Форма обратной связи"""
    
    rating = forms.ChoiceField(
        choices=Feedback.RATING_CHOICES,
        widget=forms.RadioSelect,
        label="Оценка работы сайта"
    )
    frequency = forms.ChoiceField(
        choices=Feedback.FREQUENCY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label="Как часто вы посещаете наш сайт?"
    )
    improvements = forms.MultipleChoiceField(
        choices=Feedback.IMPROVEMENTS_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Что нужно улучшить?"
    )
    
    class Meta:
        model = Feedback
        fields = ('name', 'email', 'rating', 'frequency', 'improvements', 'suggestions')
        labels = {
            'name': 'Ваше имя',
            'email': 'Email для связи',
            'suggestions': 'Ваши пожелания и предложения',
        }
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Иван Иванов'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'ivan@example.com'}),
            'suggestions': forms.Textarea(attrs={'rows': 4, 'class': 'form-control', 'placeholder': 'Расскажите, что нам стоит улучшить...'}),
        }
    
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if len(name) < 2:
            raise forms.ValidationError('Имя должно содержать минимум 2 символа')
        return name


class StyledFormMixin:
    """Добавляет класс form-control полям ввода"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if not isinstance(field.widget, (forms.CheckboxInput, forms.RadioSelect, forms.CheckboxSelectMultiple)):
                field.widget.attrs.setdefault('class', 'form-control')


class RegistrationForm(StyledFormMixin, UserCreationForm):
    """Регистрация гостя; созданный пользователь получает роль «Клиент»"""

    class Meta(UserCreationForm.Meta):
        fields = ('username', 'first_name', 'email')
        labels = {'first_name': 'Имя', 'email': 'Email'}


class ManagerCreationForm(StyledFormMixin, UserCreationForm):
    """Регистрация менеджера администратором"""

    class Meta(UserCreationForm.Meta):
        fields = ('username', 'first_name', 'last_name', 'email')
        labels = {'first_name': 'Имя', 'last_name': 'Фамилия', 'email': 'Email'}


class CategoryForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ('name', 'description', 'image')
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}


class ProductForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Product
        fields = ('category', 'name', 'article', 'brand', 'price', 'in_stock',
                  'short_description', 'full_description', 'image')
        widgets = {
            'short_description': forms.Textarea(attrs={'rows': 2}),
            'full_description': forms.Textarea(attrs={'rows': 6}),
        }

    def clean_price(self):
        price = self.cleaned_data['price']
        if price <= 0:
            raise forms.ValidationError('Цена должна быть больше нуля')
        return price


class OrderForm(StyledFormMixin, forms.ModelForm):
    """Данные доставки при оформлении и редактировании заказа"""

    class Meta:
        model = Order
        fields = ('address', 'phone', 'comment')
        widgets = {
            'address': forms.TextInput(attrs={'placeholder': 'Город, улица, дом, квартира'}),
            'phone': forms.TextInput(attrs={'placeholder': '+7 (900) 000-00-00'}),
            'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Например, VIN автомобиля или удобное время доставки'}),
        }

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        digits = [c for c in phone if c.isdigit()]
        if len(digits) < 10:
            raise forms.ValidationError('Введите телефон полностью (не менее 10 цифр)')
        return phone


class OrderStatusForm(forms.ModelForm):
    """Смена статуса заказа менеджером"""

    class Meta:
        model = Order
        fields = ('status',)
