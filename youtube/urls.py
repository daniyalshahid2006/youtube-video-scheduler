from django.urls import path

from . import views

urlpatterns = [
    path("", views.status, name="youtube_status"),
    path("connect/", views.connect, name="youtube_connect"),
    path("callback/", views.callback, name="youtube_callback"),
    path("disconnect/", views.disconnect, name="youtube_disconnect"),
]