"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path, include
from django.shortcuts import redirect
from django.views.generic import RedirectView


urlpatterns = [
    path("admin/", admin.site.urls),
    # Keep previous links working while the application uses cleaner URLs.
    path("register/login/", RedirectView.as_view(pattern_name="login", permanent=False)),
    path("register/dashboard/", RedirectView.as_view(pattern_name="dashboard", permanent=False)),
    path("register/logout/", RedirectView.as_view(pattern_name="logout", permanent=False)),
    path("register/new/", RedirectView.as_view(pattern_name="register_step1", permanent=False)),
    path("register/new/step2/", RedirectView.as_view(pattern_name="register_step2", permanent=False)),
    path("register/new/step3/", RedirectView.as_view(pattern_name="register_step3", permanent=False)),
    path("register/new/step4/", RedirectView.as_view(pattern_name="register_step4", permanent=False)),
    path("", include("accounts.urls")),
    path("", lambda request: redirect("dashboard")),
    path("membership/", include("membership.urls"))
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
