from rest_framework import permissions


class IsAuthorRecipe(permissions.BasePermission):
    """Разрешение только для автора рецепта."""

    def has_object_permission(self, request, view, obj):
        return (
            request.method in permissions.SAFE_METHODS
            or obj.author == request.user
        )
