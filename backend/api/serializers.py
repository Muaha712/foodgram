from rest_framework import serializers

from recipes.models import (
    Ingredient,
    Recipe,
    RecipeIngredient,
    Tag,
)
from users.serializers import UserSerializer
from .fields import Base64ImageField


class TagSerializer(serializers.ModelSerializer):
    """Сериализатор тегов."""

    class Meta:
        model = Tag
        fields = ['id', 'name', 'slug']


class IngredientSerializer(serializers.ModelSerializer):
    """Сериализатор ингредиентов."""

    class Meta:
        model = Ingredient
        fields = ['id', 'name', 'measurement_unit']


class RecipeMinifiedSerializer(serializers.ModelSerializer):
    """Минимальный сериализатор рецепта (для избранных и подписок)."""

    class Meta:
        model = Recipe
        fields = ['id', 'name', 'image', 'cooking_time']
        read_only = True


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
        fields = ['id', 'name', 'measurement_unit', 'amount']


class RecipeSerializer(serializers.ModelSerializer):
    """Основной сериализатор рецепта."""
    author = serializers.SerializerMethodField()
    tags = TagSerializer(many=True, read_only=True)
    ingredients = serializers.SerializerMethodField()
    is_favorited = serializers.SerializerMethodField()
    is_in_shopping_cart = serializers.SerializerMethodField()

    class Meta:
        model = Recipe
        fields = [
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
        ]

    def get_author(self, obj):
        return UserSerializer(obj.author, context=self.context).data

    def get_ingredients(self, obj):
        ingredients = obj.recipe_ingredients.all()
        return RecipeIngredientSerializer(ingredients, many=True).data

    def get_is_favorited(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.id in getattr(request, 'favorite_ids', set())
        return False

    def get_is_in_shopping_cart(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.id in getattr(request, 'cart_ids', set())
        return False


class RecipeIngredientInputSerializer(serializers.Serializer):
    """Строгая схема для элемента списка ингредиентов."""
    id = serializers.IntegerField()
    amount = serializers.IntegerField(min_value=1)


class RecipeCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания и обновления рецепта."""
    image = Base64ImageField()
    ingredients = serializers.ListField(
        child=RecipeIngredientInputSerializer(),
        write_only=True,
    )
    tags = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
    )

    class Meta:
        model = Recipe
        fields = [
            'name',
            'image',
            'text',
            'ingredients',
            'tags',
            'cooking_time',
        ]

    def validate_cooking_time(self, value):
        if value < 1:
            raise serializers.ValidationError(
                'Время приготовления должно быть не меньше 1.'
            )
        return value

    def validate_ingredients(self, value):
        """Проверка наличия каждого переданного идентификатора блюда."""
        if not value:
            raise serializers.ValidationError(
                'Нужно указать хотя бы один ингредиент.')
        ingredient_ids = [item.get('id') for item in value]
        if len(ingredient_ids) != len(set(ingredient_ids)):
            raise serializers.ValidationError(
                'Ингредиенты не должны повторяться.'
            )
        for item in value:
            if 'id' not in item or 'amount' not in item:
                raise serializers.ValidationError(
                    'У каждой записи должен быть id и amount.'
                )
            if not Ingredient.objects.filter(id=item['id']).exists():
                raise serializers.ValidationError(
                    f'Ингредиент с id={item["id"]} не найден.'
                )
        return value

    def validate_tags(self, value):
        """Проверить существование всех указанных тэгов по их ID."""
        if not value:
            raise serializers.ValidationError(
                'Нужно указать хотя бы один тег.')
        if len(value) != len(set(value)):
            raise serializers.ValidationError(
                'Теги не должны повторяться.'
            )
        tags_ids = [int(tag_id) for tag_id in value]
        valid_ids = set(
            Tag.objects.filter(id__in=tags_ids).values_list('id', flat=True))
        missing = set(tags_ids) - valid_ids
        if missing:
            raise serializers.ValidationError(
                f'Теги с id={sorted(missing)} не найдены.'
            )
        return tags_ids

    def create(self, validated_data):
        """Создает новый объект модели рецепта из данных запроса."""
        ingredients_data = validated_data.pop('ingredients')
        tags_ids = validated_data.pop('tags')
        recipe = Recipe.objects.create(**validated_data)
        recipe.tags.set(tags_ids)
        for item in ingredients_data:
            RecipeIngredient.objects.create(
                recipe=recipe,
                ingredient_id=item['id'],
                amount=item['amount'],
            )
        return recipe

    def update(self, instance, validated_data):
        """Обновляет данные объекта модели Recipes."""
        ingredients_data = validated_data.pop('ingredients', None)
        tags_ids = validated_data.pop('tags', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if ingredients_data is not None:
            if not ingredients_data:
                raise serializers.ValidationError(
                    'Нужно указать хотя бы один ингредиент.')
            instance.recipe_ingredients.all().delete()
            for item in ingredients_data:
                RecipeIngredient.objects.create(
                    recipe=instance,
                    ingredient_id=item['id'],
                    amount=item['amount'],
                )
        if tags_ids is not None:
            instance.tags.set(tags_ids)
        return instance
