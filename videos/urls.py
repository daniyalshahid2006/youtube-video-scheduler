from django.urls import path

from . import views

app_name = "videos"

urlpatterns = [
    path("", views.video_list, name="list"),
    path("upload/", views.video_upload, name="upload"),
    path("<int:pk>/delete/", views.video_delete, name="delete"),
]