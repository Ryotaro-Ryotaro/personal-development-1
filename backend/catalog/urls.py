from django.urls import path

from . import views

urlpatterns = [
    path("fields/", views.FieldListView.as_view(), name="field-list"),
    path("subjects/", views.SubjectListView.as_view(), name="subject-list"),
    path("subjects/<int:pk>/", views.SubjectDetailView.as_view(), name="subject-detail"),
]
