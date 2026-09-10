import string

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .constants import (
    MAX_TAG_NAME_LENGTH,
    MAX_TAG_SLUG_LENGTH,
    MAX_INGREDIENT_NAME_LENGTH,
    MAX_INGREDIENT_MEASUREMENT_UNIT_LENGTH,
    MAX_RECIPE_NAME_LENGTH,
    MIN_COOKING_TIME,
    MAX_COOKING_TIME,
    MIN_AMOUNT,
    MAX_AMOUNT,
    SHORT_LINK_MAX_LENGTH
)
from .validators import validate_image


class Tag(models.Model):
    """Тег — категория блюда или продукта из списка тегов."""
    name = models.CharField(max_length=MAX_TAG_NAME_LENGTH, unique=True)
    slug = models.SlugField(
        max_length=MAX_TAG_SLUG_LENGTH,
        unique=True,
    )

    class Meta:
        verbose_name = 'тег'
        verbose_name_plural = 'теги'
        ordering = ('name',)

    def __str__(self):
        return self.name


class Ingredient(models.Model):
    """Ингредиент и единица измерения."""
    name = models.CharField(max_length=MAX_INGREDIENT_NAME_LENGTH)
    measurement_unit = models.CharField(
        max_length=MAX_INGREDIENT_MEASUREMENT_UNIT_LENGTH)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('name', 'measurement_unit'),
                name='unique_ingredient_name_unit',
            ),
        ]
        verbose_name = 'ингредиент'
        verbose_name_plural = 'ингредиенты'
        ordering = ('name',)

    def __str__(self):
        return f"{self.name} ({self.measurement_unit})"


class Recipe(models.Model):
    """Рецепт блюда."""
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='recipes'
    )
    name = models.CharField(max_length=MAX_RECIPE_NAME_LENGTH)
    image = models.ImageField(
        upload_to='recipes/',
        validators=(validate_image,),
    )
    text = models.TextField()
    ingredients = models.ManyToManyField(
        Ingredient,
        through='RecipeIngredient',
        related_name='recipes'
    )
    tags = models.ManyToManyField(
        Tag, related_name='recipes'
    )
    cooking_time = models.PositiveSmallIntegerField(
        validators=(
            MinValueValidator(MIN_COOKING_TIME),
            MaxValueValidator(MAX_COOKING_TIME)
        )
    )
    created_at = models.DateTimeField(auto_now_add=True)
    short_link = models.SlugField(
        max_length=SHORT_LINK_MAX_LENGTH,
        unique=True,
        null=True,
    )

    class Meta:
        verbose_name = 'рецепт'
        verbose_name_plural = 'рецепты'
        ordering = ('-created_at',)

    def __str__(self):
        return self.name

    def generate_short_link(self, value=None):
        """Генерирует короткую ссылку на основе ID рецепта."""
        alphabet = string.ascii_letters + string.digits
        value = self.pk if value is None else value
        if value == 0:
            return alphabet[0]
        short = ''
        while value > 0:
            value, remainder = divmod(value, len(alphabet))
            short = alphabet[remainder] + short
        return short

    def save(self, *args, **kwargs):
        if not self.short_link:
            super().save(*args, **kwargs)
            value = self.pk
            self.short_link = self.generate_short_link(value)
            while Recipe.objects.filter(
                short_link=self.short_link,
            ).exclude(pk=self.pk).exists():
                value += 1
                self.short_link = self.generate_short_link(value)
            super().save(update_fields=('short_link',))
            return
        super().save(*args, **kwargs)


class RecipeIngredient(models.Model):
    """Связка рецепта и ингредиента с указанием количества."""
    recipe = models.ForeignKey(
        Recipe, on_delete=models.CASCADE, related_name='recipe_ingredients'
    )
    ingredient = models.ForeignKey(
        Ingredient, on_delete=models.CASCADE, related_name='recipe_ingredients'
    )
    amount = models.PositiveSmallIntegerField(
        validators=(
            MinValueValidator(MIN_AMOUNT),
            MaxValueValidator(MAX_AMOUNT)
        )
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('recipe', 'ingredient'),
                name='unique_recipe_ingredient',
            ),
        ]
        verbose_name = 'ингредиент в рецепте'
        verbose_name_plural = 'ингредиенты в рецептах'
        ordering = ('id',)

    def __str__(self):
        return f'{self.recipe} — {self.ingredient}'


class Favorite(models.Model):
    """Избранный рецепт пользователя."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favorites'
    )
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name='favorited_by'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('user', 'recipe'),
                name='unique_favorite',
            ),
        ]
        verbose_name = 'избранный рецепт'
        verbose_name_plural = 'избранные рецепты'
        ordering = ('id',)

    def __str__(self):
        return f'{self.user} — {self.recipe}'


class ShoppingCart(models.Model):
    """Список покупок пользователя."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='shopping_cart'
    )
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name='in_shopping_carts'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('user', 'recipe'),
                name='unique_shopping_cart',
            ),
        ]
        verbose_name = 'рецепт в списке покупок'
        verbose_name_plural = 'рецепты в списках покупок'
        ordering = ('id',)

    def __str__(self):
        return f"{self.user} — {self.recipe}"


class Subscription(models.Model):
    """Подписка пользователя на автора рецептов."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='subscriptions'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='subscribers'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('user', 'author'),
                name='unique_subscription',
            ),
        ]
        verbose_name = 'подписка'
        verbose_name_plural = 'подписки'
        ordering = ('id',)

    def __str__(self):
        return f'{self.user} — {self.author}'
