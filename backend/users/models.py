from django.contrib.auth.models import AbstractUser
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import models

from .constants import MAX_LENGTH_EMAIL, MAX_LENGTH_ROLE, MAX_LENGTH_USERNAME
from .validators import ReservedUsernameValidator


class User(AbstractUser):
    """
    Кастомная модель пользователя проекта.
    Мы расширяем стандартный AbstractUser, чтобы добавить поля avatar, role,
    а также кастомные свойства и валидацию уникального username.
    """

    class UserRoles(models.TextChoices):
        """Стандартные роли пользователей проекта."""

        USER = 'user', 'Пользователь'
        ADMIN = 'admin', 'Администратор'

    username = models.CharField(
        'Пользователь',
        max_length=MAX_LENGTH_USERNAME,
        unique=True,
        validators=(ReservedUsernameValidator(), UnicodeUsernameValidator()),
    )
    email = models.EmailField(
        'Почта',
        max_length=MAX_LENGTH_EMAIL,
        unique=True,
    )
    avatar = models.ImageField(upload_to='avatars', blank=True, null=True)
    role = models.CharField(
        'Роль',
        max_length=MAX_LENGTH_ROLE,
        choices=UserRoles.choices,
        default=UserRoles.USER,
        help_text='Роль пользователя.'
    )

    class Meta:
        ordering = ('username',)
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return self.username

    @property
    def is_admin(self):
        """Проверяет является ли пользователь админом или суперюзером."""
        return (
            self.is_superuser
            or self.role == self.UserRoles.ADMIN
        )

    @property
    def full_name(self):
        """Возвращает полное имя (имя + фамилия) если они есть у юзера."""
        if self.first_name or self.last_name:
            return f"{self.first_name} {self.last_name}".strip()
        return self.username
