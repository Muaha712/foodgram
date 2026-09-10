from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Кастомная модель пользователя проекта.
    Мы расширяем стандартный AbstractUser, чтобы использовать email как
    основной идентификатор и добавить поле avatar.
    """

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    first_name = models.CharField(
        'Имя',
        max_length=150,
        blank=False,
    )
    last_name = models.CharField(
        'Фамилия',
        max_length=150,
        blank=False,
    )
    email = models.EmailField(
        'Почта',
        unique=True,
    )
    avatar = models.ImageField(upload_to='avatars', blank=True, null=True)
