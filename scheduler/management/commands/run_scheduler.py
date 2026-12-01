import os
import shutil
import tempfile
import time

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import close_old_connections
from django.utils import timezone

from scheduler.models import ScheduledPost
from videos import storage
from youtube.models import YoutubeAccount

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def decrypt_token(enc):
    try:
        from youtube import crypto as yc
        for name in ("decrypt_token", "decrypt"):
            if hasattr(yc, name):
                return getattr(yc, name)(enc)
    except ImportError:
        pass
    from cryptography.fernet import Fernet
    key = settings.TOKEN_ENCRYPTION_KEY
    if isinstance(key, str):
        key = key.encode()
    if isinstance(enc, str):
        enc = enc.encode()
    return Fernet(key).decrypt(bytes(enc)).decode()


def claim_next():
    """Atomically move one due post from scheduled to processing."""
    due = ScheduledPost.objects.filter(status="scheduled", scheduled_at__lte=timezone.now()).order_by("scheduled_at")
    for post in due[:5]:
        claimed = ScheduledPost.objects.filter(pk=post.pk, status="scheduled").update(status="processing")
        if claimed == 1:
            post.refresh_from_db()
            return post
    return None


def build_body(post):
    video = post.video
    product = video.product
    description = (product.description if product else "") or ""
    tags, total = [], 0
    if product and product.tags:
        for t in product.tags.split(","):
            t = t.strip()
            if t and total + len(t) <= 450:
                tags.append(t)
                total += len(t)
    title = video.title.replace("<", "").replace(">", "")[:100] or "Untitled"
    return {
        "snippet": {"title": title, "description": description[:5000], "tags": tags, "categoryId": "22"},
        "status": {"privacyStatus": post.visibility, "selfDeclaredMadeForKids": False},
    }


def upload_to_youtube(post):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    video = post.video
    account = YoutubeAccount.objects.get(user=video.user)
    creds = Credentials(
        token=None,
        refresh_token=decrypt_token(account.refresh_token_enc),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        scopes=SCOPES,
    )
    youtube = build("youtube", "v3", credentials=creds)

    tmp = tempfile.mkdtemp(prefix="yt_")
    try:
        ext = os.path.splitext(video.r2_key)[1] or ".mp4"
        path = os.path.join(tmp, "video" + ext)
        storage.download_to(video.r2_key, path)
        media = MediaFileUpload(path, chunksize=8 * 1024 * 1024, resumable=True)
        request = youtube.videos().insert(part="snippet,status", body=build_body(post), media_body=media)
        response = None
        while response is None:
            _, response = request.next_chunk()
        del media
        return response["id"]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class Command(BaseCommand):
    help = "Publishes due scheduled posts to YouTube."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Check once and exit")
        parser.add_argument("--dry-run", action="store_true", help="Do everything except the real YouTube upload")
        parser.add_argument("--interval", type=int, default=60, help="Seconds between checks")

    def log(self, msg):
        self.stdout.write("[%s] %s" % (timezone.localtime().strftime("%H:%M:%S"), msg))

    def handle(self, *args, **opts):
        self.log("Worker started (dry-run=%s, every %ss). Ctrl+C to stop." % (opts["dry_run"], opts["interval"]))
        try:
            while True:
                close_old_connections()
                self.process_due(opts["dry_run"])
                if opts["once"]:
                    break
                time.sleep(opts["interval"])
        except KeyboardInterrupt:
            self.log("Worker stopped.")

    def process_due(self, dry_run):
        while True:
            post = claim_next()
            if post is None:
                return
            self.log("Publishing: %s (%s)" % (post.video.title, post.visibility))
            try:
                if dry_run:
                    time.sleep(2)
                    post.youtube_video_id = "DRY-RUN"
                    post.youtube_url = ""
                else:
                    vid = upload_to_youtube(post)
                    post.youtube_video_id = vid
                    post.youtube_url = "https://www.youtube.com/watch?v=" + vid
                post.status = "published"
                post.error_message = ""
                post.save()
                self.log("Published: %s" % (post.youtube_url or "dry run, nothing uploaded"))
            except Exception as e:
                post.status = "failed"
                post.error_message = ("%s: %s" % (type(e).__name__, e))[:500]
                post.save()
                self.log("FAILED: %s" % post.error_message)