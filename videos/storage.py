import os
import shutil
import uuid
from pathlib import Path

from django.conf import settings


def r2_enabled():
    keys = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")
    return all(os.getenv(k) for k in keys)


def _client():
    import boto3
    from botocore.config import Config
    return boto3.client(
        "s3",
        endpoint_url="https://%s.r2.cloudflarestorage.com" % os.getenv("R2_ACCOUNT_ID"),
        aws_access_key_id=os.getenv("R2_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("R2_SECRET_ACCESS_KEY"),
        region_name="auto",
        config=Config(signature_version="s3v4"),
    )


def make_key(user_id, filename):
    safe = "".join(c for c in filename if c.isalnum() or c in "._-") or "video.mp4"
    return "videos/%s/%s_%s" % (user_id, uuid.uuid4().hex[:8], safe)


def save_file(uploaded, key):
    if r2_enabled():
        _client().upload_fileobj(
            uploaded, os.getenv("R2_BUCKET"), key,
            ExtraArgs={"ContentType": uploaded.content_type or "video/mp4"},
        )
    else:
        path = Path(settings.MEDIA_ROOT) / key
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            for chunk in uploaded.chunks():
                f.write(chunk)


def delete_file(key):
    if r2_enabled():
        _client().delete_object(Bucket=os.getenv("R2_BUCKET"), Key=key)
    else:
        path = Path(settings.MEDIA_ROOT) / key
        if path.exists():
            path.unlink()


def preview_url(key):
    if r2_enabled():
        return _client().generate_presigned_url(
            "get_object",
            Params={"Bucket": os.getenv("R2_BUCKET"), "Key": key},
            ExpiresIn=3600,
        )
    return settings.MEDIA_URL + key


def download_to(key, dest_path):
    """Used by the publishing worker."""
    if r2_enabled():
        _client().download_file(os.getenv("R2_BUCKET"), key, str(dest_path))
    else:
        shutil.copyfile(Path(settings.MEDIA_ROOT) / key, dest_path)