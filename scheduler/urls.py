from django.urls import path

from . import views

app_name = "scheduler"

urlpatterns = [
    path("", views.post_list, name="list"),
    path("new/", views.post_form, name="new"),
    path("<int:pk>/edit/", views.post_form, name="edit"),
    path("<int:pk>/delete/", views.post_delete, name="delete"),
    path("<int:pk>/retry/", views.post_retry, name="retry"),
]