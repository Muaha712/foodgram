import string

from django.db.models import Sum
from django.http import HttpResponse
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from recipes.models import (
    Favorite, Ingredient, Recipe, RecipeIngredient, ShoppingCart, Tag
)
from .serializers import (
    IngredientSerializer,
    RecipeCreateSerializer,
    RecipeMinifiedSerializer,
    RecipeSerializer,
    TagSerializer,
)


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    """Вьюсет для тегов."""
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    pagination_class = None


class IngredientViewSet(viewsets.ReadOnlyModelViewSet):
    """Вьюсет только для чтения ингредиентов."""
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    pagination_class = None

    def list(self, request, *args, **kwargs):
        name = request.query_params.get('name')
        if name:
            self.queryset = self.queryset.filter(
                name__startswith=name
            )
        return super().list(request, *args, **kwargs)


class RecipeViewSet(viewsets.ModelViewSet):
    """Основной API для рецептов (с эндпоинтами)."""
    queryset = Recipe.objects.all()
    serializer_class = RecipeSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset = Recipe.objects.select_related('author').prefetch_related(
            'tags', 'recipe_ingredients__ingredient',
        )

        author_id = self.request.query_params.get('author')
        if author_id:
            queryset = queryset.filter(author_id=author_id)

        tags = self.request.query_params.getlist('tags')
        if tags:
            queryset = queryset.filter(tags__slug__in=tags).distinct()

        if self.request.user.is_authenticated:
            if self._get_bool_param('is_favorited'):
                queryset = queryset.filter(
                    favorited_by__user=self.request.user
                )
            if self._get_bool_param('is_in_shopping_cart'):
                queryset = queryset.filter(
                    in_shopping_carts__user=self.request.user
                )

            favorite_ids = Favorite.objects.filter(
                user=self.request.user
            ).values_list('recipe_id', flat=True)
            cart_ids = ShoppingCart.objects.filter(
                user=self.request.user
            ).values_list('recipe_id', flat=True)

            self.request.favorite_ids = set(favorite_ids)
            self.request.cart_ids = set(cart_ids)

        return queryset.distinct()

    def _get_bool_param(self, name):
        """Проверить query param как булево значение."""
        value = self.request.query_params.get(name)
        return value and value.lower() in ('1', 'true')

    def get_serializer_class(self):
        if self.action in {'create', 'update', 'partial_update'}:

            return RecipeCreateSerializer
        return RecipeSerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        instance = serializer.instance
        out_serializer = RecipeSerializer(
            instance, context={'request': request}
        )
        return Response(out_serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        recipe = self.get_object()
        if recipe.author != request.user:
            return Response(
                {'detail': 'Редактировать рецепт может только его автор.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        recipe = self.get_object()
        if recipe.author != request.user:
            return Response(
                {'detail': 'Редактировать рецепт может только его автор.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        data = request.data
        if 'ingredients' not in data or 'tags' not in data:
            return Response(
                {'detail': 'Поля ingredients и tags обязательны.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = self.get_serializer(recipe, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        out_serializer = RecipeSerializer(
            serializer.instance, context={'request': request}
        )
        return Response(out_serializer.data)

    def destroy(self, request, *args, **kwargs):
        recipe = self.get_object()
        if recipe.author != request.user:
            return Response(
                {'detail': 'Удалять рецепт может только его автор.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)

    def _toggle_relation(self, request, model_class, relation_name):
        """Создать или удалить связь между пользователем и рецептом."""
        recipe = self.get_object()

        if request.method == 'POST':
            _, created = model_class.objects.get_or_create(
                user=request.user,
                recipe=recipe,
            )
            if not created:
                return Response(
                    {'detail': f'Рецепт уже есть в {relation_name}.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return Response(
                RecipeMinifiedSerializer(
                    recipe, context={'request': request}).data,
                status=status.HTTP_201_CREATED,
            )

        obj = model_class.objects.filter(
            user=request.user,
            recipe=recipe,
        ).first()
        if obj is None:
            return Response(
                {'detail': f'Рецепта нет в {relation_name}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=['post', 'delete'],
        permission_classes=[permissions.IsAuthenticated]
    )
    def favorite(self, request, *args, **kwargs):
        """Добавить или удалить рецепт из избранного."""
        return self._toggle_relation(request, Favorite, 'избранном')

    @action(
        detail=True,
        methods=['post', 'delete'],
        permission_classes=[permissions.IsAuthenticated]
    )
    def shopping_cart(self, request, *args, **kwargs):
        """Добавить или удалить рецепт из списка покупок."""
        return self._toggle_relation(request, ShoppingCart, 'списке покупок')

    @action(detail=True, methods=['get'], url_path='get-link')
    def get_link(self, request, *args, **kwargs):
        """Вернуть короткую ссылку на рецепт."""
        recipe = self.get_object()

        alphabet = string.ascii_letters + string.digits
        value = recipe.pk
        if value == 0:
            short = alphabet[0]
        else:
            short = ''
            while value > 0:
                value, remainder = divmod(value, len(alphabet))
                short = alphabet[remainder] + short

        return Response({
            'short-link': request.build_absolute_uri(f'/s/{short}'),
        })

    @action(
        detail=False,
        methods=['get'],
        permission_classes=[permissions.IsAuthenticated]
    )
    def download_shopping_cart(self, request):
        """Вернуть список покупок в виде текстового файла."""
        cart_items = (
            RecipeIngredient.objects
            .filter(recipe__in_shopping_carts__user=request.user)
            .values(
                'ingredient__id',
                'ingredient__name',
                'ingredient__measurement_unit',
            )
            .annotate(total_amount=Sum('amount'))
            .order_by('ingredient__name')
        )

        lines = ['Список покупок:']

        if not cart_items:
            lines.append('Пусто')
        else:
            for item in cart_items:
                amount = item['total_amount'] or 0
                lines.append(
                    f"{item['ingredient__name']} "
                    f"({item['ingredient__measurement_unit']}) - "
                    f"{amount}"
                )

        content = '\n'.join(lines) + '\n'
        response = HttpResponse(
            content,
            content_type='text/plain; charset=utf-8',
        )
        response['Content-Disposition'] = (
            'attachment; filename="shopping_list.txt"')
        return response
