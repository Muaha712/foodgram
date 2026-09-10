import django_filters
from recipes.models import Ingredient, Recipe


class IngredientFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(
        field_name='name', lookup_expr='istartswith')

    class Meta:
        model = Ingredient
        fields = ('name',)


class RecipeFilter(django_filters.FilterSet):
    tags = django_filters.AllValuesMultipleFilter(
        field_name='tags__slug',
    )
    author = django_filters.NumberFilter(method='filter_author')
    is_favorited = django_filters.NumberFilter(
        method='filter_is_favorited',
    )
    is_in_shopping_cart = django_filters.NumberFilter(
        method='filter_is_in_shopping_cart',
    )

    class Meta:
        model = Recipe
        fields = ('tags', 'author', 'is_favorited', 'is_in_shopping_cart')

    def filter_author(self, queryset, name, value):
        return queryset.filter(author_id=value)

    def filter_is_favorited(self, queryset, name, value):
        return self._filter_by_user_relation(
            queryset, value, 'favorited_by')

    def filter_is_in_shopping_cart(self, queryset, name, value):
        return self._filter_by_user_relation(
            queryset, value, 'in_shopping_carts')

    def _filter_by_user_relation(self, queryset, value, relation):
        if value not in (0, 1):
            return queryset
        if not self.request.user.is_authenticated:
            return queryset.none() if value else queryset
        lookup = {f'{relation}__user_id': self.request.user.id}
        return (
            queryset.filter(**lookup) if value
            else queryset.exclude(**lookup)
        ).distinct()
