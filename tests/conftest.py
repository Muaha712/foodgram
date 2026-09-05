import io

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from recipes.models import Ingredient, Recipe, RecipeIngredient, Tag


User = get_user_model()


@pytest.fixture
def api_client():
    """Фикстура для обычного API-клиента DRF."""
    return APIClient()


@pytest.fixture
def user_factory(db):
    """Фабрика пользователей для тестов."""

    def _make_user(**kwargs):
        defaults = {
            'username': 'user',
            'email': 'user@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password': 'StrongPass123',
        }
        defaults.update(kwargs)
        return User.objects.create_user(**defaults)

    return _make_user


@pytest.fixture
def tag_factory(db):
    """Фабрика тегов."""

    def _make_tag(name='breakfast', slug='breakfast'):
        return Tag.objects.create(name=name, slug=slug)

    return _make_tag


@pytest.fixture
def ingredient_factory(db):
    """Фабрика ингредиентов."""

    def _make_ingredient(name='Картофель', unit='г'):
        obj, _ = Ingredient.objects.get_or_create(
            name=name,
            measurement_unit=unit,
        )
        return obj

    return _make_ingredient


@pytest.fixture
def recipe_factory(db, tag_factory, ingredient_factory):
    """Фабрика рецептов с связанными ингредиентами и тегами."""

    def _make_recipe(author, **kwargs):
        tag = tag_factory(
            name=kwargs.pop('tag_name', 'breakfast'),
            slug=kwargs.pop('tag_slug', 'breakfast'),
        )
        ingredient = ingredient_factory(
            name=kwargs.pop('ingredient_name', 'Картофель'),
            unit=kwargs.pop('ingredient_unit', 'г'),
        )

        image_bytes = io.BytesIO()
        Image.new('RGB', (10, 10), color='white').save(image_bytes, format='JPEG')
        image_bytes.seek(0)

        amount = kwargs.pop('amount', 200)
        recipe = Recipe.objects.create(
            author=author,
            name=kwargs.pop('name', 'Омлет'),
            text=kwargs.pop('text', 'Простой рецепт.'),
            image=SimpleUploadedFile(
                'recipe.jpg',
                image_bytes.read(),
                content_type='image/jpeg',
            ),
            cooking_time=kwargs.pop('cooking_time', 20),
            **kwargs,
        )
        recipe.tags.add(tag)
        RecipeIngredient.objects.create(
            recipe=recipe,
            ingredient=ingredient,
            amount=amount,
        )
        return recipe

    return _make_recipe
