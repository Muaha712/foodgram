from djoser.serializers import (
    TokenCreateSerializer as BaseTokenCreateSerializer,
    UserCreateSerializer as BaseUserCreateSerializer,
)
from drf_extra_fields.fields import Base64ImageField
from rest_framework import serializers

from .constants import RECIPE_LIMIT_FOR_SUBS
from recipes.models import Subscription
from .models import User


class UserSerializer(serializers.ModelSerializer):
    """
    Базовый сериализатор пользователей для API.
    Используется как для обычного профиля, так и для текущего пользователя.
    """

    avatar = serializers.ImageField(read_only=True)
    is_subscribed = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id',
            'email',
            'first_name',
            'last_name',
            'username',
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

        request = self.context.get('request')
        limit = int(
            request.query_params.get('recipes_limit', RECIPE_LIMIT_FOR_SUBS)
        )
        recipes = obj.recipes.all()[:limit]
        return RecipeMinifiedSerializer(
            recipes,
            many=True,
            context=self.context,
        ).data

    def get_recipes_count(self, obj):
        return obj.recipes.count()


class UserResponseSerializer(serializers.ModelSerializer):
    """Сериализатор ответа после регистрации."""

    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'username')


class AvatarSerializer(serializers.Serializer):
    """Сериализатор для добавления аватара текущего пользователя."""
    avatar = Base64ImageField(required=True)


class SubscriptionSerializer(serializers.ModelSerializer):
    """Сериализатор подписки пользователя на автора."""

    class Meta:
        model = Subscription
        fields = ('user', 'author')

    def validate(self, attrs):
        user = attrs.get('user')
        author = attrs.get('author')
        if user == author:
            raise serializers.ValidationError(
                'Нельзя подписаться на самого себя.'
            )
        return attrs

    def to_representation(self, instance):
        return UserWithRecipesSerializer(
            instance.author, context=self.context
        ).data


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


class UserCreateSerializer(BaseUserCreateSerializer):
    """Сериализатор для создания пользователя."""
    first_name = serializers.CharField(
        required=True,
        allow_blank=False,
    )
    last_name = serializers.CharField(
        required=True,
        allow_blank=False,
    )
    username = serializers.CharField(
        required=True,
        allow_blank=False,
    )

    class Meta(BaseUserCreateSerializer.Meta):
        model = User
        fields = (
            'id',
            'email',
            'first_name',
            'last_name',
            'username',
            'password',
        )
        read_only_fields = ('id',)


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
        from django.contrib.auth.password_validation import validate_password
        validate_password(value)
        return value

    def save(self, **kwargs):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save(update_fields=['password'])
        return user
