from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from products.models import Product
from scheduler.models import ScheduledPost
from videos.models import Video

from .forms import RegisterForm


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("dashboard")
    else:
        form = RegisterForm()
    return render(request, "accounts/register.html", {"form": form})


@login_required
def dashboard(request):
    posts = ScheduledPost.objects.filter(video__user=request.user)
    context = {
        "product_count": Product.objects.filter(user=request.user).count(),
        "video_count": Video.objects.filter(user=request.user).count(),
        "scheduled_count": posts.filter(status="scheduled").count(),
        "published_count": posts.filter(status="published").count(),
        "failed_count": posts.filter(status="failed").count(),
    }
    return render(request, "accounts/dashboard.html", context)