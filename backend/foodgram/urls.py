from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from api.views import ShortLinkRedirect

urlpatterns = [
    path('admin/', admin.site.urls),
    path(
        's/<str:short_code>/',
        ShortLinkRedirect.as_view(),
        name='short-link-redirect',
    ),
    path('api/', include('api.urls')),
    path('api/auth/', include('djoser.urls.authtoken')),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
