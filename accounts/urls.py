from django.urls import path

from accounts.views import (
    login_view,
    register_step1,
    register_step2,
    register_step3,
    register_step4,
    register_back,
)


urlpatterns = [
    # New multi-step registration
    path("new/", register_step1, name="register_step1"),
    path("new/step2/", register_step2, name="register_step2"),
    path("new/step3/", register_step3, name="register_step3"),
    path("new/step4/", register_step4, name="register_step4"),
    path("new/back/<int:step>/", register_back, name="register_back"),
    
    # Login
    path("login/", login_view, name="login"),
]