from django.utils.translation import gettext_lazy as _
from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import models

USER_TYPE_CHOICE = (
    ('shop', 'Магазин'),
    ('buyer', 'Покупатель')
)


class UserManager(BaseUserManager):
    """Менеджер для модели User с email в качестве username"""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        """Метод для создания пользователя"""

        if not email:
            raise ValueError('Необходимо указать email!')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        """Метод создает обычного пользователя """

        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password, **extra_fields):
        """Метод создает суперпользователя"""

        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Суперпользователь должен иметь is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Суперпользователь должен иметь is_superuser=True')

        return self._create_user(email, password, **extra_fields)

    def get_by_natural_key(self, email):
        """Метод получения пользователя по email"""
        return self.get(email=email)


class User(AbstractUser):
    """Модель пользователя, заменяет стандартную User Django"""
    username_validator = UnicodeUsernameValidator()
    username = models.CharField(
        _('user name'),
        max_length=150,
        help_text=_('Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.'),
        validators=[username_validator],
        error_messages={
            'unique': _('A user with that username already exists!')
        },
        blank=True,
        null=True,
    )
    email = models.EmailField(
        _('email address'),
        unique=True,
        help_text=_('Required. Must be a valid email address'),
        error_messages={
            'unique': _('A user with that email already exists'),
        }
    )
    company = models.CharField(
        verbose_name='Компания',
        max_length=40,
        blank=True,
        help_text=_('Название компании')
    )
    position = models.CharField(
        verbose_name='Должность',
        max_length=40,
        blank=True,
        help_text=_('Должность в компании')
    )
    type = models.CharField(
        verbose_name='Тип Пользователя',
        choices=USER_TYPE_CHOICE,
        max_length=5,
        default='buyer',
        help_text=_('Тип учетной записи')
    )
    is_active = models.BooleanField(
        _('active'),
        default=False,
        help_text=_(
            'Designates whether this user should be treated as active. '
            'Unselect this instead of deleting accounts.'
        ),
    )
    phone = models.CharField(
        verbose_name='Телефон',
        max_length=20,
        blank=True,
        null=True,
        help_text=_('Контактный телефон')
    )
    date_of_birth = models.CharField(
        verbose_name='Дата рождения',
        blank=True,
        null=True,
        help_text=_('Дата рождения пользователя')
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        verbose_name = _('Пользователь')
        verbose_name_plural = _('Список пользователей')
        ordering = ('-date_joined', 'email')
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['type']),
            models.Index(fields=['is_active']),
            models.Index(fields=['date_joined'])
        ]
        constraints = [models.CheckConstraint(
            condition=models.Q(email__contains='@'),
            name='valid_email_format')
        ]

    def __str__(self):
        """Строковое представление пользователя"""

        if self.first_name or self.last_name:
            return f'{self.first_name} {self.last_name}'.strip()
        return self.email

    def get_full_name(self):
        full_name = f'{self.first_name} {self.last_name}'.strip()
        return full_name if full_name else self.email

    def get_short_name(self):
        return self.first_name if self.first_name else str(self.email).split('@')[0]

    def is_shop(self):
        return self.type == 'shop'

    def is_buyer(self):
        return self.type == 'buyer'


class Contact(models.Model):
    """Модель контактов пользователя(адреса доставки)"""

    CONTACT_TYPE_CHOICES = (
        ('shipping', 'Адрес доставки'),
        ('billing', 'Платежный адрес'),
    )

    user = models.ForeignKey(
        User,
        verbose_name=_('Пользователь'),
        related_name='contacts',
        on_delete=models.CASCADE,
        help_text=_('Пользователь, которому принадлежит контакт')
    )
    contact_type = models.CharField(
        verbose_name=_('Тип контакта'),
        max_length=10,
        choices=CONTACT_TYPE_CHOICES,
        default='shipping',
        help_text=_('Тип контактной информации')
    )
    city = models.CharField(
        verbose_name=_('Город'),
        max_length=50,
        help_text=_('Название города')
    )
    street = models.CharField(
        verbose_name=_('Улица'),
        max_length=100,
        help_text=_('Название улицы')
    )
    house = models.CharField(
        verbose_name=_('Дом'),
        max_length=15,
        help_text=_('Номер дома')
    )
    structure = models.CharField(
        verbose_name=_('Корпус'),
        max_length=15,
        help_text=_('Номер корпуса'),
        blank=True
    )
    building = models.CharField(
        verbose_name=_('Строение'),
        max_length=15,
        help_text=_('Номер строения'),
        blank=True
    )
    apartment = models.CharField(
        verbose_name=_('Квартира'),
        max_length=15,
        help_text=_('Номер квартиры'),
        blank=True
    )
    description = models.TextField(
        verbose_name=_('Описание'),
        blank=True,
        help_text=_('Дополнительная информация об адресе')
    )
    phone = models.CharField(
        verbose_name=_('Телефон'),
        max_length=20,
        help_text=_('Контактный телефон')
    )

    class Meta:
        verbose_name = _('Контакт пользователя')
        verbose_name_plural = _('Контакты пользователей')
        ordering = ('user', 'contact_type', 'city')
        unique_together = ['user', 'contact_type', 'city', 'street', 'house', 'apartment']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'contact_type', 'city', 'street', 'house', 'apartment'],
                name='unique_user_address'
            )
        ]

    def __str__(self):
        address_parts = [self.city, self.street]
        if self.house:
            address_parts.append(f'д.{self.house}')
        if self.apartment:
            address_parts.append(f'кв.{self.apartment}')
        return ', '.join(address_parts)

    def get_full_address(self):
        parts = []
        if self.city:
            parts.append(f"г.{self.city}")
        if self.street:
            parts.append(f"ул.{self.street}")
        if self.house:
            parts.append(f"д.{self.house}")
        if self.structure:
            parts.append(f"корп.{self.structure}")
        if self.building:
            parts.append(f"стр.{self.building}")
        if self.apartment:
            parts.append(f"кв.{self.apartment}")

        return ', '.join(filter(None, parts))

    def get_short_address(self):
        parts = []
        if self.city:
            parts.append(f"г.{self.city}")
        if self.street:
            parts.append(f"ул.{self.street}")
        if self.house:
            parts.append(f"д.{self.house}")


class ConfirmEmailToken(models.Model):
    """Модель для хранения токенов подтверждения email. Используется при регистрации и сбросе пароля """

    user = models.ForeignKey(
        User,
        related_name='confirm_email_tokens',
        on_delete=models.CASCADE,
        verbose_name=_('Пользователь'),
        help_text=_('Пользователь для которого создан токен')
    )
    key = models.CharField(
        _('Ключ'),
        max_length=64,
        db_index=True,
        unique=True,
        help_text=_('Уникальный ключ токена')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания'),
        help_text=_('Дата и время создания токена')
    )

    class Meta:
        verbose_name = _('Токен подтверждения Email')
        verbose_name_plural = _('Токены подтверждения Email')
        ordering = ('-created_at',)

    def __str__(self):
        if hasattr(self.user, 'email'):
            return f"Токен для {self.user.email}"
        return f'Токен №{self.pk}'

    def save(self, *args, **kwargs):
        if not self.key:
            from django_rest_passwordreset.tokens import get_token_generator
            self.key = get_token_generator().generate_token()
        super().save(*args, **kwargs)
