from django.conf import settings
from django.db import models


class YoutubeAccount(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="youtube_account"
    )
    channel_id = models.CharField(max_length=50)
    channel_title = models.CharField(max_length=200)
    refresh_token_enc = models.TextField()  # encrypted, never stored in plain text
    connected_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} -> {self.channel_title}"