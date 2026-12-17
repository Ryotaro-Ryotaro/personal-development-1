from django.urls import path

from .views import browse, editor, news, stars

urlpatterns = [
    path("units/<int:pk>/", browse.UnitDetailView.as_view(), name="unit-detail"),
    path("topics/<int:pk>/", browse.TopicDetailView.as_view(), name="topic-detail"),
    path("topics/<int:pk>/star/", stars.StarView.as_view(), name="topic-star"),
    path("stars/", stars.StarListView.as_view(), name="star-list"),
    path("search/", stars.SearchView.as_view(), name="search"),
    path("home/news/", news.NewsView.as_view(), name="home-news"),
    path("topic-images/<int:pk>/", browse.TopicImageView.as_view(), name="topic-image"),
    path("editor/topics/", editor.EditorTopicListView.as_view(), name="editor-topic-list"),
    path(
        "editor/topics/<int:pk>/",
        editor.EditorTopicDetailView.as_view(),
        name="editor-topic-detail",
    ),
    path(
        "editor/topics/<int:pk>/images/",
        editor.EditorImageUploadView.as_view(),
        name="editor-image-upload",
    ),
    path("editor/images/<int:pk>/", editor.EditorImageDetailView.as_view(), name="editor-image"),
]
