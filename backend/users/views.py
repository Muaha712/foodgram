from rest_framework import permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from djoser.views import UserViewSet as BaseUserViewSet

from recipes.models import Subscription
from .models import User
from .serializers import (
    AvatarSerializer,
    SubscriptionSerializer,
    UserSerializer,
    UserWithRecipesSerializer,
)


class UserViewSet(BaseUserViewSet):
    """Вьюсет для работы с пользователями и подписками."""
    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)

    @action(
        detail=False,
        methods=['get'],
        permission_classes=(permissions.IsAuthenticated,)
    )
    def me(self, request, *args, **kwargs):
        """Получить профиль текущего пользователя."""
        return super().me(request, *args, **kwargs)

    @action(
        detail=False,
        methods=['put'],
        url_path='me/avatar',
        permission_classes=(permissions.IsAuthenticated,)
    )
    def me_avatar(self, request, *args, **kwargs):
        """Добавить аватар текущего пользователя."""
        serializer = AvatarSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        request.user.avatar = serializer.validated_data['avatar']
        request.user.save(update_fields=['avatar'])
        response_serializer = UserSerializer(
            request.user,
            context={'request': request},
        )
        return Response({
            'avatar': response_serializer.data['avatar'],
        })

    @me_avatar.mapping.delete
    def remove_avatar(self, request, *args, **kwargs):
        """Удалить аватар текущего пользователя."""
        request.user.avatar.delete()
        request.user.save(update_fields=['avatar'])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=False,
        methods=['get'],
        permission_classes=(permissions.IsAuthenticated,)
    )
    def subscriptions(self, request, *args, **kwargs):
        """
        Получить список пользователей, на которых подписан
        текущий пользователь.
        """

        authors = User.objects.filter(
            subscribers__user=request.user,
        ).distinct()
        page = self.paginate_queryset(authors)
        serializer = UserWithRecipesSerializer(
            page,
            many=True,
            context={'request': request},
        )
        return self.get_paginated_response(serializer.data)

    @action(
        detail=True,
        methods=['post'],
        permission_classes=(permissions.IsAuthenticated,)
    )
    def subscribe(self, request, *args, **kwargs):
        """Подписаться на пользователя."""
        author = self.get_object()
        serializer = SubscriptionSerializer(
            data={
                'user': request.user.pk,
                'author': author.pk,
            },
            context={'request': request, 'user': request.user},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )

    @subscribe.mapping.delete
    def unsubscribe(self, request, *args, **kwargs):
        """Отписаться от пользователя."""
        author = self.get_object()
        deleted, _ = Subscription.objects.filter(
            user=request.user,
            author=author,
        ).delete()
        if not deleted:
            return Response(
                {'detail': 'Вы не были подписаны на этого пользователя.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)
