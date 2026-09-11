from drf_extra_fields.fields import Base64ImageField
from rest_framework import serializers

from recipes.models import (
    Favorite,
    Ingredient,
    Recipe,
    RecipeIngredient,
    ShoppingCart,
    Tag,
)
from users.serializers import UserSerializer


class TagSerializer(serializers.ModelSerializer):
    """Сериализатор тегов."""

    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug')


class IngredientSerializer(serializers.ModelSerializer):
    """Сериализатор ингредиентов."""

    class Meta:
        model = Ingredient
        fields = ('id', 'name', 'measurement_unit')


class RecipeMinifiedSerializer(serializers.ModelSerializer):
    """Минимальный сериализатор рецепта (для избранных и подписок)."""

    class Meta:
        model = Recipe
        fields = ('id', 'name', 'image', 'cooking_time')


class FavoriteSerializer(serializers.ModelSerializer):
    """Сериализатор для избранного."""

    class Meta:
        model = Favorite
        fields = ('user', 'recipe')

    def validate(self, attrs):
        """Проверяем, нет ли уже такой записи."""
        user = attrs['user']
        recipe = attrs['recipe']
        if Favorite.objects.filter(user=user, recipe=recipe).exists():
            raise serializers.ValidationError('Рецепт уже в избранном.')
        return attrs

    def to_representation(self, instance):
        """Возвращаем рецепт в минимальном формате."""
        return RecipeMinifiedSerializer(
            instance.recipe, context=self.context
        ).data


class ShoppingCartSerializer(serializers.ModelSerializer):
    """Сериализатор для корзины покупок."""

    class Meta:
        model = ShoppingCart
        fields = ('user', 'recipe')

    def validate(self, attrs):
        """Проверяем, нет ли уже такой записи."""
        user = attrs['user']
        recipe = attrs['recipe']
        if ShoppingCart.objects.filter(user=user, recipe=recipe).exists():
            raise serializers.ValidationError(
                'Рецепт уже в списке покупок.'
            )
        return attrs

    def to_representation(self, instance):
        """Возвращаем рецепт в минимальном формате."""
        return RecipeMinifiedSerializer(
            instance.recipe, context=self.context
        ).data


class RecipeIngredientSerializer(serializers.ModelSerializer):
    """Сериализатор ингредиента внутри конкретного рецепта."""

    id = serializers.IntegerField(source='ingredient.id', read_only=True)
    name = serializers.CharField(source='ingredient.name', read_only=True)
    measurement_unit = serializers.CharField(
        source='ingredient.measurement_unit',
        read_only=True,
    )

    class Meta:
        model = RecipeIngredient
        fields = ('id', 'name', 'measurement_unit', 'amount')


class RecipeSerializer(serializers.ModelSerializer):
    """Основной сериализатор рецепта."""
    author = serializers.SerializerMethodField()
    tags = TagSerializer(many=True, read_only=True)
    ingredients = serializers.SerializerMethodField()
    is_favorited = serializers.SerializerMethodField()
    is_in_shopping_cart = serializers.SerializerMethodField()

    class Meta:
        model = Recipe
        fields = (
            'id',
            'author',
            'name',
            'image',
            'text',
            'ingredients',
            'tags',
            'cooking_time',
            'is_favorited',
            'is_in_shopping_cart',
        )

    def get_author(self, obj):
        return UserSerializer(obj.author, context=self.context).data

    def get_ingredients(self, obj):
        ingredients = obj.recipe_ingredients.all()
        return RecipeIngredientSerializer(ingredients, many=True).data

    def _check_user_relation(self, obj, relation):
        request = self.context.get('request')
        return (
            request is not None
            and request.user.is_authenticated
            and relation.filter(user=request.user).exists()
        )

    def get_is_favorited(self, obj):
        return self._check_user_relation(obj, obj.favorited_by)

    def get_is_in_shopping_cart(self, obj):
        return self._check_user_relation(obj, obj.in_shopping_carts)


class RecipeIngredientInputSerializer(serializers.ModelSerializer):
    """Строгая схема для элемента списка ингредиентов."""

    id = serializers.PrimaryKeyRelatedField(
        source='ingredient',
        queryset=Ingredient.objects.all(),
    )

    class Meta:
        model = RecipeIngredient
        fields = ('id', 'amount')


class RecipeCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания и обновления рецепта."""
    image = Base64ImageField()
    ingredients = serializers.ListField(
        child=RecipeIngredientInputSerializer(),
        write_only=True,
    )
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        many=True,
        write_only=True,
    )

    class Meta:
        model = Recipe
        fields = (
            'name',
            'image',
            'text',
            'ingredients',
            'tags',
            'cooking_time',
        )

    def validate_image(self, value):
        if not value:
            raise serializers.ValidationError(
                'Изображение обязательно.'
            )
        return value

    def validate(self, attrs):
        """Проверяет обязательные и переданные составные поля рецепта."""
        ingredients = attrs.get('ingredients')
        tags = attrs.get('tags')
        errors = {}

        if not ingredients:
            errors['ingredients'] = (
                'Нужно указать хотя бы один ингредиент.'
            )
        else:
            ingredient_ids = [
                item['ingredient'].id for item in ingredients
            ]
            if len(ingredient_ids) != len(set(ingredient_ids)):
                errors['ingredients'] = 'Ингредиенты не должны повторяться.'

        if not tags:
            errors['tags'] = 'Нужно указать хотя бы один тег.'
        elif len(tags) != len(set(tags)):
            errors['tags'] = 'Теги не должны повторяться.'

        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def _create_recipe_ingredients(self, recipe, ingredients_data):
        """Создает записи RecipeIngredient через bulk_create."""
        objects = [
            RecipeIngredient(
                recipe=recipe,
                ingredient=item['ingredient'],
                amount=item['amount'],
            )
            for item in ingredients_data
        ]
        RecipeIngredient.objects.bulk_create(objects)

    def create(self, validated_data):
        """Создает новый объект модели рецепта из данных запроса."""
        validated_data['author'] = self.context['request'].user
        ingredients_data = validated_data.pop('ingredients')
        tags = validated_data.pop('tags')
        recipe = Recipe.objects.create(**validated_data)
        recipe.tags.set(tags)
        self._create_recipe_ingredients(recipe, ingredients_data)
        return recipe

    def to_representation(self, instance):
        return RecipeSerializer(instance, context=self.context).data

    def update(self, instance, validated_data):
        """Обновляет данные объекта модели Recipes."""
        ingredients_data = validated_data.pop('ingredients')
        tags = validated_data.pop('tags')

        instance = super().update(instance, validated_data)
        instance.recipe_ingredients.all().delete()
        self._create_recipe_ingredients(instance, ingredients_data)
        instance.tags.set(tags)
        return instance
