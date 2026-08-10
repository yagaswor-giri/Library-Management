from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect

from .forms import MembershipForm


@login_required(login_url="login")
def apply_membership(request):
    if request.method == "POST":
        form = MembershipForm(request.POST, request.FILES)

        if form.is_valid():
            if hasattr(request.user, "membership"):
                messages.info(request, "You already have a membership request.")
                return redirect("student_home")
            membership = form.save(commit=False)
            membership.user = request.user
            membership.save()

            messages.success(request, "Membership request submitted successfully.")
            return redirect("student_home")

    else:
        form = MembershipForm()

    return render(
        request,
        "accounts/membership.html",
        {"form": form},
    )
