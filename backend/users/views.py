from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from recipes.models import Subscription
from .models import User
from .serializers import (
    SetPasswordSerializer,
    UserCreateSerializer,
    UserSerializer,
    UserWithRecipesSerializer,
)


class UserViewSet(viewsets.ModelViewSet):
    """Вьюсет для работы с пользователями и подписками."""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        if self.action == 'set_password':
            return SetPasswordSerializer
        if self.action in {'subscriptions', 'subscribe'}:
            return UserWithRecipesSerializer
        return super().get_serializer_class()

    @action(detail=False, methods=['get'])
    def me(self, request, *args, **kwargs):
        """Получить профиль текущего пользователя."""
        serializer = self.get_serializer(
            request.user,
            context={'request': request},
        )
        return Response(serializer.data)

    @action(detail=False, methods=['put', 'delete'], url_path='me/avatar')
    def me_avatar(self, request, *args, **kwargs):
        """Добавить или удалить аватар текущего пользователя."""
        if request.method == 'PUT':
            avatar = request.FILES.get('avatar')
            if not avatar:
                return Response(
                    {'detail': 'Не передан файл аватара.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            request.user.avatar = avatar
            request.user.save(update_fields=['avatar'])
            serializer = UserSerializer(
                request.user,
                context={'request': request},
            )
            return Response({
                'avatar': serializer.data['avatar'],
            })

        request.user.avatar = None
        request.user.save(update_fields=['avatar'])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['get'])
    def subscriptions(self, request, *args, **kwargs):
        """
        Получить список пользователей, на которых подписан
        текущий пользователь.
        """

        authors = User.objects.filter(
            subscribers__user=request.user,
        ).distinct()
        recipes_limit = request.query_params.get('recipes_limit', 3)
        try:
            recipes_limit = int(recipes_limit)
        except (TypeError, ValueError):
            recipes_limit = 3
        serializer = UserWithRecipesSerializer(
            authors,
            many=True,
            context={
                'request': request,
                'recipes_limit': recipes_limit,
            },
        )
        return Response(serializer.data)

    @action(detail=True, methods=['post', 'delete'])
    def subscribe(self, request, *args, **kwargs):
        """Подписаться или отписаться от пользователя."""
        author = self.get_object()
        if request.user == author:
            return Response(
                {'detail': 'Нельзя подписаться на самого себя.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        if request.method == 'POST':
            _, created = Subscription.objects.get_or_create(
                user=request.user,
                author=author,
            )
            if not created:
                return Response(
                    {'detail': 'Вы уже подписаны на этого пользователя.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            recipes_limit = request.query_params.get('recipes_limit', 3)
            try:
                recipes_limit = int(recipes_limit)
            except (TypeError, ValueError):
                recipes_limit = 3
            serializer = UserWithRecipesSerializer(
                author,
                context={
                    'request': request,
                    'recipes_limit': recipes_limit,
                },
            )
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED,
            )

        deleted = Subscription.objects.filter(
            user=request.user,
            author=author,
        ).delete()[0]
        if not deleted:
            return Response(
                {'detail': 'Вы не были подписаны на этого пользователя.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['post'])
    def set_password(self, request, *args, **kwargs):
        """Сменить пароль текущего пользователя."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
