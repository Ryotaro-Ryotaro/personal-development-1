from django.urls import path

from .views import browse

urlpatterns = [
    path("units/<int:pk>/", browse.UnitDetailView.as_view(), name="unit-detail"),
    path("topics/<int:pk>/", browse.TopicDetailView.as_view(), name="topic-detail"),
    path("topic-images/<int:pk>/", browse.TopicImageView.as_view(), name="topic-image"),
]
