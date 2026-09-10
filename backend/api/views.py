from django.db.models import Sum
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from recipes.models import (
    Favorite, Ingredient, Recipe, RecipeIngredient, ShoppingCart, Tag
)
from .filtersets import IngredientFilter, RecipeFilter
from .serializers import (
    FavoriteSerializer,
    IngredientSerializer,
    RecipeCreateSerializer,
    RecipeSerializer,
    ShoppingCartSerializer,
    TagSerializer,
)


class ShortLinkRedirect(APIView):
    """Перенаправление по короткой ссылке на рецепт."""

    def get(self, request, short_code):
        recipe = get_object_or_404(Recipe, short_link=short_code)
        url = request.build_absolute_uri(f'/recipes/{recipe.pk}/')
        return HttpResponseRedirect(url)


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
    filterset_class = IngredientFilter


class IsAuthorRecipe(permissions.BasePermission):
    """Разрешение только для автора рецепта."""

    def has_object_permission(self, request, view, obj):
        if view.action in ('update', 'partial_update', 'destroy'):
            return obj.author == request.user
        return True


class RecipeViewSet(viewsets.ModelViewSet):
    """Основной API для рецептов (с эндпоинтами)."""
    queryset = Recipe.objects.all()
    serializer_class = RecipeSerializer
    permission_classes = (
        permissions.IsAuthenticatedOrReadOnly, IsAuthorRecipe)
    filterset_class = RecipeFilter

    def get_queryset(self):
        queryset = Recipe.objects.select_related('author').prefetch_related(
            'tags', 'recipe_ingredients__ingredient',
        )

        if self.request.user.is_authenticated:
            favorite_ids = Favorite.objects.filter(
                user=self.request.user
            ).values_list('recipe_id', flat=True)
            cart_ids = ShoppingCart.objects.filter(
                user=self.request.user
            ).values_list('recipe_id', flat=True)

            self.request.favorite_ids = set(favorite_ids)
            self.request.cart_ids = set(cart_ids)

        return queryset.distinct()

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return RecipeCreateSerializer
        return RecipeSerializer

    @action(
        detail=True,
        methods=['post'],
        permission_classes=(permissions.IsAuthenticated,)
    )
    def favorite(self, request, *args, **kwargs):
        """Добавить рецепт в избранное."""
        recipe = self.get_object()

        serializer = FavoriteSerializer(
            data={'user': request.user.pk, 'recipe': recipe.pk},
            context={'request': request, 'user': request.user}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @favorite.mapping.delete
    def remove(self, request, *args, **kwargs):
        """Удалить рецепт из избранного."""
        recipe = self.get_object()

        deleted, _ = Favorite.objects.filter(
            user=request.user,
            recipe=recipe,
        ).delete()
        if not deleted:
            return Response(
                {'detail': 'Рецепта нет в избранном.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=['post'],
        permission_classes=(permissions.IsAuthenticated,)
    )
    def shopping_cart(self, request, *args, **kwargs):
        """Добавить рецепт в список покупок."""
        recipe = self.get_object()

        serializer = ShoppingCartSerializer(
            data={'user': request.user.pk, 'recipe': recipe.pk},
            context={'request': request, 'user': request.user}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @shopping_cart.mapping.delete
    def remove_from_shopping_cart(self, request, *args, **kwargs):
        """Удалить рецепт из списка покупок."""
        recipe = self.get_object()

        deleted, _ = ShoppingCart.objects.filter(
            user=request.user,
            recipe=recipe,
        ).delete()
        if not deleted:
            return Response(
                {'detail': 'Рецепта нет в списке покупок.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'], url_path='get-link')
    def get_link(self, request, *args, **kwargs):
        """Вернуть короткую ссылку на рецепт."""
        recipe = self.get_object()
        return Response({
            'short-link': request.build_absolute_uri(
                f'/s/{recipe.short_link}'),
        })

    @action(
        detail=False,
        methods=['get'],
        permission_classes=(permissions.IsAuthenticated,)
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
