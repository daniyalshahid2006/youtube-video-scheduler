from django.conf import settings
from django.db import models


class Video(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="videos"
    )
    product = models.ForeignKey(
        "products.Product", on_delete=models.SET_NULL, null=True, blank=True, related_name="videos"
    )
    title = models.CharField(max_length=200)
    r2_key = models.CharField(max_length=500, blank=True)  # filled on Day 3
    size_bytes = models.BigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title