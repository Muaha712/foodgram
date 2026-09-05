import io

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
import pytest

from recipes.models import Subscription


@pytest.mark.django_db
class TestUserAPI:
    """Тесты для пользовательских маршрутов и подписок."""

    def test_me_endpoint_returns_current_user(self, api_client, user_factory):
        """Эндпоинт /api/users/me/ должен возвращать текущего пользователя."""
        user = user_factory(username='meuser', email='me@example.com')
        api_client.force_authenticate(user=user)

        response = api_client.get('/api/users/me/')

        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == user.username
        assert 'is_subscribed' in response.data

    def test_subscribe_and_unsubscribe_flow(self, api_client, user_factory):
        """Должна работать подписка на автора и отписка от него."""
        follower = user_factory(username='follower', email='follower@example.com')
        author = user_factory(username='author', email='author@example.com')
        api_client.force_authenticate(user=follower)

        response = api_client.post(f'/api/users/{author.id}/subscribe/')
        assert response.status_code == status.HTTP_201_CREATED
        assert Subscription.objects.filter(user=follower, author=author).exists()

        repeat = api_client.post(f'/api/users/{author.id}/subscribe/')
        assert repeat.status_code == status.HTTP_400_BAD_REQUEST

        unsubscribe = api_client.delete(f'/api/users/{author.id}/subscribe/')
        assert unsubscribe.status_code == status.HTTP_204_NO_CONTENT
        assert not Subscription.objects.filter(user=follower, author=author).exists()

    def test_self_subscription_is_forbidden(self, api_client, user_factory):
        """Пользователь не должен иметь возможность подписаться сам на себя."""
        user = user_factory(username='solo', email='solo@example.com')
        api_client.force_authenticate(user=user)

        response = api_client.post(f'/api/users/{user.id}/subscribe/')
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_avatar_upload_and_delete(self, api_client, user_factory):
        """Аватар можно загрузить и удалить через эндпоинт текущего пользователя."""
        user = user_factory(username='avataruser', email='avatar@example.com')
        api_client.force_authenticate(user=user)

        image = Image.new('RGB', (10, 10), color='white')
        buffer = io.BytesIO()
        image.save(buffer, format='JPEG')
        buffer.seek(0)

        upload = api_client.put(
            '/api/users/me/avatar/',
            {'avatar': SimpleUploadedFile('avatar.jpg', buffer.read(), content_type='image/jpeg')},
            format='multipart',
        )
        assert upload.status_code == status.HTTP_200_OK
        assert 'avatar' in upload.data

        delete_response = api_client.delete('/api/users/me/avatar/')
        assert delete_response.status_code == status.HTTP_204_NO_CONTENT
