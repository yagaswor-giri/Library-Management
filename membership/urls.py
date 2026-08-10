from django.urls import path

from . import views

urlpatterns = [
    path(
        "apply/",
        views.apply_membership,
        name="membership_apply",
    ),
]