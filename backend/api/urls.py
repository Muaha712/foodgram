from django.urls import include, path
from rest_framework import routers

from .views import (
    IngredientViewSet,
    RecipeViewSet,
    ShortLinkRedirect,
    TagViewSet,
)
from users.views import UserViewSet

router = routers.DefaultRouter()
router.register('tags', TagViewSet, basename='tags')
router.register('ingredients', IngredientViewSet, basename='ingredients')
router.register('recipes', RecipeViewSet, basename='recipes')
router.register('users', UserViewSet, basename='users')

urlpatterns = [
    path(
        's/<str:short_code>/',
        ShortLinkRedirect.as_view(),
        name='short-link-redirect',
    ),
    path('', include(router.urls)),
]
