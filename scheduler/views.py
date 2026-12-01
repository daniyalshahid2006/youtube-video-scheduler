from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from videos.models import Video

from .models import ScheduledPost

VISIBILITY = ["private", "unlisted", "public"]


@login_required
def post_list(request):
    posts = ScheduledPost.objects.filter(video__user=request.user).select_related("video").order_by("-scheduled_at")
    return render(request, "scheduler/list.html", {"posts": posts})


@login_required
def post_form(request, pk=None):
    post = None
    if pk:
        post = get_object_or_404(ScheduledPost, pk=pk, video__user=request.user)
        if post.status != "scheduled":
            return redirect("scheduler:list")
    videos = Video.objects.filter(user=request.user).order_by("-created_at")
    error = None

    if request.method == "POST":
        selected = request.POST.get("video", "")
        when_val = request.POST.get("when", "")
        vis = request.POST.get("visibility", "private")
    elif post:
        selected = str(post.video_id)
        when_val = timezone.localtime(post.scheduled_at).strftime("%Y-%m-%dT%H:%M")
        vis = post.visibility
    else:
        selected = request.GET.get("video", "")
        when_val = ""
        vis = "private"

    if request.method == "POST":
        video = videos.filter(pk=selected or 0).first()
        try:
            when = timezone.make_aware(datetime.strptime(when_val, "%Y-%m-%dT%H:%M"))
        except ValueError:
            when = None
        if not video:
            error = "Choose a video."
        elif when is None:
            error = "Pick a date and time."
        elif when <= timezone.now():
            error = "Pick a time in the future."
        elif vis not in VISIBILITY:
            error = "Choose a visibility."
        else:
            if post is None:
                ScheduledPost.objects.create(video=video, scheduled_at=when, visibility=vis, status="scheduled")
            else:
                post.video = video
                post.scheduled_at = when
                post.visibility = vis
                post.save()
            return redirect("scheduler:list")

    return render(request, "scheduler/form.html", {
        "post": post, "videos": videos, "selected": str(selected),
        "when_val": when_val, "vis": vis, "error": error, "visibility_choices": VISIBILITY,
    })


@login_required
@require_POST
def post_delete(request, pk):
    post = get_object_or_404(ScheduledPost, pk=pk, video__user=request.user)
    if post.status == "scheduled":
        post.delete()
    return redirect("scheduler:list")


@login_required
@require_POST
def post_retry(request, pk):
    post = get_object_or_404(ScheduledPost, pk=pk, video__user=request.user)
    if post.status == "failed":
        post.status = "scheduled"
        post.scheduled_at = timezone.now()
        post.error_message = ""
        post.save()
    return redirect("scheduler:list")