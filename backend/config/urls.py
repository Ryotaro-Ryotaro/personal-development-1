from django.contrib import admin
from django.urls import include, path, re_path
from drf_spectacular.views import SpectacularAPIView

from core.api import SiteInfoView
from core.views import spa_index

api_v1 = [
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("site/", SiteInfoView.as_view(), name="site-info"),
    path("", include("accounts.urls")),
    path("", include("catalog.urls")),
    path("", include("topics.urls")),
    path("", include("comments.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(api_v1)),
    # それ以外の URL（/、/topics/12、/login など）は React の画面を返す。
    # 画面のファイル（/assets/...、/sw.js など）は、その前に whitenoise が返す
    re_path(r"^(?!api(?:/|$)|admin(?:/|$)|static/|media/).*$", spa_index, name="spa"),
]

handler404 = "core.views.not_found"
