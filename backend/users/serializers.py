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
        recipes_limit = request.query_params.get('recipes_limit')
        limit = (
            int(recipes_limit)
            if recipes_limit and recipes_limit.isdigit()
            and int(recipes_limit) > 0
            else RECIPE_LIMIT_FOR_SUBS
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
        fields = ('id', 'email', 'username', 'first_name', 'last_name')


class AvatarSerializer(serializers.Serializer):
    """Сериализатор для добавления аватара текущего пользователя."""
    avatar = Base64ImageField(required=True)


class SubscriptionSerializer(serializers.ModelSerializer):
    """Сериализатор подписки пользователя на автора."""

    class Meta:
        model = Subscription
        fields = ('user', 'author')

    def validate(self, attrs):
        user = attrs.get('user') or self.context.get('user')
        author = attrs.get('author')
        if user == author:
            raise serializers.ValidationError(
                'Нельзя подписаться на самого себя.'
            )
        if user and Subscription.objects.filter(
            user=user,
            author=author,
        ).exists():
            raise serializers.ValidationError(
                'Вы уже подписаны на этого пользователя.'
            )
        return attrs

    def to_representation(self, instance):
        return UserWithRecipesSerializer(
            instance.author, context=self.context
        ).data
