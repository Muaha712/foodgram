import pytest
from rest_framework import status

from recipes.models import Favorite, Recipe, ShoppingCart, Subscription


@pytest.mark.django_db
class TestRecipeAPI:
    """Тесты для рецептов и связанных с ними действий."""

    def test_recipe_list_filters_by_tag_and_author(self, api_client, user_factory, recipe_factory):
        """Список рецептов должен фильтроваться по автору и тегам."""
        author = user_factory(username='author', email='author@example.com')
        another = user_factory(username='other', email='other@example.com')

        recipe_one = recipe_factory(author, name='Суп', tag_name='breakfast', tag_slug='breakfast')
        recipe_factory(another, name='Паста', tag_name='lunch', tag_slug='lunch')

        response = api_client.get('/api/recipes/', {'author': author.id, 'tags': 'breakfast'})

        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 1
        assert response.data['results'][0]['id'] == recipe_one.id

    def test_recipe_favorite_toggle(self, api_client, user_factory, recipe_factory):
        """POST добавляет рецепт в избранное, повторное действие даёт 400, DELETE удаляет."""
        user = user_factory(username='taste', email='taste@example.com')
        recipe = recipe_factory(user, name='Омлет')
        api_client.force_authenticate(user=user)

        response = api_client.post(f'/api/recipes/{recipe.id}/favorite/')
        assert response.status_code == status.HTTP_201_CREATED
        assert Favorite.objects.filter(user=user, recipe=recipe).exists()

        second = api_client.post(f'/api/recipes/{recipe.id}/favorite/')
        assert second.status_code == status.HTTP_400_BAD_REQUEST

        delete_response = api_client.delete(f'/api/recipes/{recipe.id}/favorite/')
        assert delete_response.status_code == status.HTTP_204_NO_CONTENT
        assert not Favorite.objects.filter(user=user, recipe=recipe).exists()

    def test_shopping_cart_and_download(self, api_client, user_factory, recipe_factory):
        """Корзина покупок поддерживает добавление, удаление и скачивание .txt."""
        user = user_factory(username='shopper', email='shopper@example.com')
        recipe = recipe_factory(user, name='Борщ', amount=250)
        api_client.force_authenticate(user=user)

        create_response = api_client.post(f'/api/recipes/{recipe.id}/shopping_cart/')
        assert create_response.status_code == status.HTTP_201_CREATED
        assert ShoppingCart.objects.filter(user=user, recipe=recipe).exists()

        download_response = api_client.get('/api/recipes/download_shopping_cart/')
        assert download_response.status_code == status.HTTP_200_OK
        body = b''.join(download_response.streaming_content).decode('utf-8')
        assert 'Список покупок:' in body
        assert 'Картофель' in body

        delete_response = api_client.delete(f'/api/recipes/{recipe.id}/shopping_cart/')
        assert delete_response.status_code == status.HTTP_204_NO_CONTENT

    def test_author_cannot_edit_or_delete_other_users_recipe(self, api_client, user_factory, recipe_factory):
        """Редактировать и удалять рецепт может только автор."""
        author = user_factory(username='author2', email='author2@example.com')
        other = user_factory(username='other2', email='other2@example.com')
        recipe = recipe_factory(author, name='Мясо')
        api_client.force_authenticate(user=other)

        patch_response = api_client.patch(
            f'/api/recipes/{recipe.id}/',
            {'name': 'Новое имя'},
            format='json',
        )
        assert patch_response.status_code == status.HTTP_403_FORBIDDEN

        delete_response = api_client.delete(f'/api/recipes/{recipe.id}/')
        assert delete_response.status_code == status.HTTP_403_FORBIDDEN

    def test_get_short_link(self, api_client, user_factory, recipe_factory):
        """Эндпоинт короткой ссылки должен возвращать ссылку на рецепт."""
        user = user_factory(username='linker', email='linker@example.com')
        recipe = recipe_factory(user, name='Гречка')

        response = api_client.get(f'/api/recipes/{recipe.id}/get-link/')

        assert response.status_code == status.HTTP_200_OK
        assert 'short-link' in response.data
        assert str(recipe.id) in response.data['short-link']
