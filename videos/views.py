import os

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from products.models import Product

from . import storage
from .models import Video

ALLOWED = {".mp4", ".mov", ".webm", ".mkv", ".avi"}
MAX_MB = 500


@login_required
def video_list(request):
    videos = list(Video.objects.filter(user=request.user).select_related("product").order_by("-created_at"))
    for v in videos:
        v.url = storage.preview_url(v.r2_key)
        v.mb = round(v.size_bytes / 1048576, 1)
    return render(request, "videos/list.html", {"videos": videos, "using_r2": storage.r2_enabled()})


@login_required
def video_upload(request):
    products = Product.objects.filter(user=request.user).order_by("title")
    error = None
    if request.method == "POST":
        f = request.FILES.get("video")
        title = request.POST.get("title", "").strip()
        product = products.filter(pk=request.POST.get("product") or 0).first()
        ext = os.path.splitext(f.name)[1].lower() if f else ""
        if not f:
            error = "Choose a video file."
        elif ext not in ALLOWED:
            error = "Allowed types: mp4, mov, webm, mkv, avi."
        elif f.size > MAX_MB * 1048576:
            error = "File is too big (max %s MB)." % MAX_MB
        else:
            if not title:
                title = os.path.splitext(f.name)[0]
            key = storage.make_key(request.user.id, f.name)
            try:
                storage.save_file(f, key)
            except Exception as e:
                error = "Upload to storage failed: %s" % e
            else:
                Video.objects.create(
                    user=request.user, product=product, title=title[:100],
                    r2_key=key, size_bytes=f.size,
                )
                return redirect("videos:list")
    return render(request, "videos/upload.html", {"products": products, "error": error})


@login_required
@require_POST
def video_delete(request, pk):
    v = get_object_or_404(Video, pk=pk, user=request.user)
    try:
        storage.delete_file(v.r2_key)
    except Exception:
        pass
    v.delete()
    return redirect("videos:list")