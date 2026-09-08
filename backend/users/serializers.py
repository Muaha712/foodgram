from django.contrib.auth.password_validation import validate_password
from djoser.serializers import UserCreateSerializer as BaseUserCreateSerializer
from djoser.serializers import (
    TokenCreateSerializer as BaseTokenCreateSerializer)
from djoser.serializers import UserSerializer as BaseUserSerializer
from drf_extra_fields.fields import Base64ImageField
from rest_framework import serializers

from .constants import RECIPE_LIMIT_FOR_SUBS
from recipes.models import Subscription
from users.constants import MAX_LENGTH_USERNAME
from .models import User


class UserSerializer(BaseUserSerializer):
    """
    Базовый сериализатор пользователей для API.
    Используется как для обычного профиля, так и для текущего пользователя.
    """

    avatar = serializers.ImageField(read_only=True)
    is_subscribed = serializers.SerializerMethodField()

    class Meta(BaseUserSerializer.Meta):
        model = User
        fields = (
            'id',
            'email',
            'username',
            'first_name',
            'last_name',
            'avatar',
            'is_subscribed',
        )

    def get_is_subscribed(self, obj):
        request = self.context.get('request')
        return (
            request is not None
            and request.user.is_authenticated
            and Subscription.objects.filter(
                user=request.user,
                author=obj,
            ).exists()
        )


class UserWithRecipesSerializer(UserSerializer):
    """
    Сериализатор пользователя для подписок.
    Помимо обычной информации о пользователе возвращает до 3х рецептов
    автора и их общее количество ("Мои подписки").
    """

    recipes = serializers.SerializerMethodField()
    recipes_count = serializers.SerializerMethodField()

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ('recipes', 'recipes_count')

    def get_recipes(self, obj):
        from api.serializers import RecipeMinifiedSerializer

        limit = self.context.get('recipes_limit', RECIPE_LIMIT_FOR_SUBS)
        try:
            limit = int(limit)
        except (TypeError, ValueError):
            limit = 3
        recipes = obj.recipes.all()[:limit]
        return RecipeMinifiedSerializer(
            recipes,
            many=True,
            context=self.context,
        ).data

    def get_recipes_count(self, obj):
        return obj.recipes.count()


class UserCreateSerializer(BaseUserCreateSerializer):
    """Сериализатор для создания пользователя."""
    first_name = serializers.CharField(
        required=True,
        allow_blank=False,
        max_length=MAX_LENGTH_USERNAME
    )
    last_name = serializers.CharField(
        required=True,
        allow_blank=False,
        max_length=MAX_LENGTH_USERNAME
    )

    class Meta(BaseUserCreateSerializer.Meta):
        model = User
        fields = (
            'id',
            'email',
            'username',
            'first_name',
            'last_name',
            'password',
        )
        read_only_fields = ('id',)

    def validate_password(self, value):
        validate_password(value)
        return value


class UserResponseSerializer(serializers.ModelSerializer):
    """Сериализатор ответа после регистрации."""

    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'first_name', 'last_name')


class SetPasswordSerializer(serializers.Serializer):
    """Сериализатор для смены пароля текущего пользователя."""
    new_password = serializers.CharField(required=True, write_only=True)
    current_password = serializers.CharField(required=True, write_only=True)

    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Неверный текущий пароль.')
        return value

    def validate_new_password(self, value):
        validate_password(value)
        return value

    def save(self, **kwargs):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save(update_fields=['password'])
        return user


class AvatarSerializer(serializers.Serializer):
    """Сериализатор для добавления аватара текущего пользователя."""
    avatar = Base64ImageField(required=True)


class TokenCreateSerializer(BaseTokenCreateSerializer):
    """Аутентификация пользователя по email и паролю, возвращает токен."""

    password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'},
    )
    email = serializers.EmailField(required=True)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist as error:
            raise serializers.ValidationError(
                self.error_messages['invalid_credentials']
            ) from error
        if not user.check_password(password):
            raise serializers.ValidationError(
                self.error_messages['invalid_credentials']
            )
        self.user = user
        return attrs
