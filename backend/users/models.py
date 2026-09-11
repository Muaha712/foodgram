from django.contrib.auth.models import AbstractUser
from django.db import models

from .constants import MAX_LENGTH_EMAIL, MAX_LENGTH_NICK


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
        max_length=MAX_LENGTH_NICK,
    )
    last_name = models.CharField(
        'Фамилия',
        max_length=MAX_LENGTH_NICK,
    )
    email = models.EmailField(
        'Почта',
        max_length=MAX_LENGTH_EMAIL,
        unique=True,
    )
    avatar = models.ImageField(upload_to='avatars', blank=True, null=True)

    class Meta:
        verbose_name = 'пользователь'
        verbose_name_plural = 'пользователи'
        ordering = ('username',)

    def __str__(self):
        return self.username
