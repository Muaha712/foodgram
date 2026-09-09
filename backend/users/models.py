from django.contrib.auth.models import AbstractUser
from django.db import models

from .constants import MAX_LENGTH_EMAIL, MAX_LENGTH_NICK


class User(AbstractUser):
    """
    Кастомная модель пользователя проекта.
    Мы расширяем стандартный AbstractUser, чтобы добавить поля avatar, username,
    а также использовать email как основной идентификатор.
    """

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    email = models.EmailField(
        'Почта',
        unique=True,
        max_length=MAX_LENGTH_EMAIL,
    )
    first_name = models.CharField('Имя', max_length=MAX_LENGTH_NICK)
    last_name = models.CharField('Фамилия', max_length=MAX_LENGTH_NICK)
    username = models.CharField('Ник', max_length=MAX_LENGTH_NICK)
    avatar = models.ImageField(upload_to='avatars', blank=True, null=True)
