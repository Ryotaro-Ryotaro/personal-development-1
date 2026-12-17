from django.urls import path

from . import views

urlpatterns = [
    path("topics/<int:pk>/comments/", views.CommentListView.as_view(), name="topic-comments"),
    path("comments/<int:pk>/", views.CommentDetailView.as_view(), name="comment-detail"),
]
