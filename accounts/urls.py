from django.urls import path

from accounts.views import (
    login_view,
    register_step1,
    register_step2,
    register_step3,
    register_step4,
    register_back,
    dashboard,
    student_home,
    logout_view,
    student_approvals,
    membership_approvals,
    membership_detail,
    update_student_approval,
    update_membership_approval,
    student_detail,
    download_student_document,
    preview_student_document,
)


urlpatterns = [
    # New multi-step registration
    path("register/", register_step1, name="register_step1"),
    path("register/step2/", register_step2, name="register_step2"),
    path("register/step3/", register_step3, name="register_step3"),
    path("register/step4/", register_step4, name="register_step4"),
    path("register/back/<int:step>/", register_back, name="register_back"),
    
    # Login
    path("login/", login_view, name="login"),
    path("dashboard/", dashboard, name="dashboard"),
    path("home/", student_home, name="student_home"),
    path("logout/", logout_view, name="logout"),
    path("dashboard/students/", student_approvals, name="student_approvals"),
    path("dashboard/students/<int:user_id>/", student_detail, name="student_detail"),
    path("dashboard/students/<int:user_id>/documents/<str:document>/", download_student_document, name="download_student_document"),
    path("dashboard/students/<int:user_id>/documents/<str:document>/preview/", preview_student_document, name="preview_student_document"),
    path("dashboard/memberships/", membership_approvals, name="membership_approvals"),
    path("dashboard/memberships/<int:membership_id>/", membership_detail, name="membership_detail"),
    path("dashboard/students/<int:user_id>/update/", update_student_approval, name="update_student_approval"),
    path("dashboard/memberships/<int:membership_id>/update/", update_membership_approval, name="update_membership_approval"),
]
