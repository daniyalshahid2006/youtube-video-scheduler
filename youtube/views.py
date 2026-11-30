from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from googleapiclient.discovery import build

from .crypto import encrypt
from .models import YoutubeAccount
from .services import build_flow


@login_required
def status(request):
    account = YoutubeAccount.objects.filter(user=request.user).first()
    return render(request, "youtube/status.html", {"account": account})


@login_required
def connect(request):
    flow = build_flow()
    url, state = flow.authorization_url(access_type="offline", prompt="consent")
    request.session["yt_state"] = state
    request.session["yt_code_verifier"] = flow.code_verifier
    return redirect(url)


@login_required
def callback(request):
    state = request.session.get("yt_state")
    if request.GET.get("error") or not state:
        return render(request, "youtube/status.html",
                      {"error": "Connection was cancelled or expired. Try again."})
    try:
        flow = build_flow(state=state)
        flow.code_verifier = request.session.get("yt_code_verifier")
        flow.fetch_token(authorization_response=request.build_absolute_uri())
        creds = flow.credentials
        if not creds.refresh_token:
            raise ValueError("Google did not return a refresh token. Remove the app from your "
                             "Google account permissions and try again.")
        youtube = build("youtube", "v3", credentials=creds)
        items = youtube.channels().list(part="snippet", mine=True).execute().get("items", [])
        if not items:
            raise ValueError("No YouTube channel found on this Google account.")
        YoutubeAccount.objects.update_or_create(
            user=request.user,
            defaults={
                "channel_id": items[0]["id"],
                "channel_title": items[0]["snippet"]["title"],
                "refresh_token_enc": encrypt(creds.refresh_token),
            },
        )
    except Exception as exc:
        return render(request, "youtube/status.html", {"error": str(exc)})
    return redirect("youtube_status")


@login_required
@require_POST
def disconnect(request):
    YoutubeAccount.objects.filter(user=request.user).delete()
    return redirect("youtube_status")