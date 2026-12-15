from django.shortcuts import render
from django.contrib.auth.mixins import LoginRequiredMixin

from django.views.generic import TemplateView
from django.views import View

from apps.accounts.display_names import public_display_name

from .models import WorkspaceNotification


class HomeView(View):
    def get(self, request):
        return render(request, "core/home.html")


class WorkspaceView(LoginRequiredMixin, TemplateView):
    template_name = "core/workspace.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["player_name"] = public_display_name(self.request.user)
        context["has_unread_notifications"] = WorkspaceNotification.objects.filter(
            recipient=self.request.user, read_at__isnull=True,
        ).exists()
        return context

class GreetingView(View):
    def get(self, request):
        name = request.GET.get("name", "訪客")
        age = request.GET.get("age", 0)
        context = {"name": name, "age": age}
        return render(request, "core/greeting.html", context)




from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render



class TextResponseView(View):
    def get(self, request):
        return HttpResponse("這是一段由 HttpResponse 回傳的文字。")

class JsonResponseView(View):
    def get(self, request):
        return JsonResponse(
            {
                "message": "這是一份由 JsonResponse 回傳的資料。",
                "course": "Python 全端開發",
            },
            status=200,
        )


from django.shortcuts import redirect

class GoHomeView(View):
    def get(self, request):
        return redirect("core:home")

