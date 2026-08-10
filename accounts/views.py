import os
import tempfile
import uuid
import mimetypes
from datetime import timedelta

from django.core.files import File
from django.http import HttpResponseNotAllowed
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect
from django.shortcuts import get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth import logout
from django.db.models import Count
from django.db.models import Q
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from accounts.forms import (
    UserLoginForm,
    PersonalInfoForm,
    ContactDetailsForm,
    DocumentsForm,
    PasswordForm,
)
from accounts.models import User
from membership.models import Membership, Penalty
from membership.enums import MembershipStatus, PenaltyStatus


def is_library_admin(user):
    return user.is_authenticated and (user.is_staff or user.role == "admin")


@login_required(login_url="login")
def student_home(request):
    """Landing page for signed-in students."""
    if is_library_admin(request.user):
        return redirect("dashboard")
    membership = Membership.objects.filter(user=request.user).first()
    penalties = Penalty.objects.filter(user=request.user)
    return render(request, "accounts/student_home.html", {
        "membership": membership,
        "unpaid_penalties": penalties.filter(status=PenaltyStatus.UNPAID).count(),
        "penalty_total": penalties.count(),
    })


@login_required(login_url="login")
@user_passes_test(is_library_admin)
def dashboard(request):
    """Admin dashboard populated from the library's current records."""
    now = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    memberships = Membership.objects.select_related("user")
    penalties = Penalty.objects.select_related("user")
    # Admin/staff accounts operate the panel and should not inflate student
    # figures displayed in the library dashboard.
    students = User.objects.filter(role="student", is_staff=False)
    total_users = students.count()
    active_memberships = memberships.filter(status=MembershipStatus.ACTIVE).count()
    unpaid_penalties = penalties.filter(status=PenaltyStatus.UNPAID)

    membership_counts = {
        row["status"]: row["total"]
        for row in memberships.values("status").annotate(total=Count("id"))
    }
    membership_summary = [
        ("Active", membership_counts.get(MembershipStatus.ACTIVE, 0), "active"),
        ("Pending", membership_counts.get(MembershipStatus.PENDING, 0), "pending"),
        ("Rejected", membership_counts.get(MembershipStatus.REJECTED, 0), "rejected"),
    ]
    membership_total = sum(item[1] for item in membership_summary)

    # A seven-day series is ready for a real penalty history while still giving
    # the empty state a clear, correctly scaled chart.
    days = []
    for offset in range(6, -1, -1):
        date = (now - timedelta(days=offset)).date()
        amount = penalties.filter(created_at__date=date).count()
        days.append({"label": date.strftime("%a"), "value": amount})
    chart_max = max(5, max((day["value"] for day in days), default=0))
    for day in days:
        day["height"] = max(4, round(day["value"] / chart_max * 100)) if day["value"] else 4

    context = {
        "total_users": total_users,
        "active_memberships": active_memberships,
        "unpaid_penalties": unpaid_penalties.count(),
        "total_books": 0,
        "new_users": students.filter(date_joined__gte=month_start).count(),
        "new_memberships": memberships.filter(created_at__gte=month_start).count(),
        "new_penalties": penalties.filter(created_at__gte=month_start).count(),
        "membership_summary": membership_summary,
        "membership_total": membership_total,
        "membership_total_for_chart": max(1, membership_total),
        "days": days,
        "recent_memberships": memberships.order_by("-created_at")[:5],
        "recent_penalties": penalties.order_by("-created_at")[:5],
    }
    return render(request, "accounts/dashboard.html", context)


def logout_view(request):
    logout(request)
    return redirect("login")


@login_required(login_url="login")
@user_passes_test(is_library_admin)
def student_approvals(request):
    students = User.objects.filter(role="student").order_by("is_approved", "-date_joined")
    return render(request, "accounts/approvals.html", {
        "page_title": "Student Approvals",
        "description": "Approve registered students so they can access the library system.",
        "items": students,
        "kind": "student",
    })


@login_required(login_url="login")
@user_passes_test(is_library_admin)
def student_detail(request, user_id):
    student = get_object_or_404(User.objects.filter(role="student"), pk=user_id)
    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
    return render(request, "accounts/student_detail.html", {
        "student": student,
        "citizenship_is_image": os.path.splitext(student.citizenship_document.name)[1].lower() in image_extensions if student.citizenship_document else False,
        "id_card_is_image": os.path.splitext(student.id_card_photo.name)[1].lower() in image_extensions if student.id_card_photo else False,
        "memberships": Membership.objects.filter(user=student).select_related("verified_by").order_by("-created_at"),
        "penalties": Penalty.objects.filter(user=student).order_by("-created_at"),
        "penalty_total": Penalty.objects.filter(user=student).count(),
        "unpaid_penalty_total": Penalty.objects.filter(user=student, status=PenaltyStatus.UNPAID).count(),
    })


@login_required(login_url="login")
@user_passes_test(is_library_admin)
def download_student_document(request, user_id, document):
    """Provide student documents only to authorised library administrators."""
    student = get_object_or_404(User.objects.filter(role="student"), pk=user_id)
    fields = {
        "citizenship": student.citizenship_document,
        "id-card": student.id_card_photo,
    }
    file_field = fields.get(document)
    if not file_field or not file_field.name:
        raise Http404("Document not found.")
    return _student_document_response(file_field, as_attachment=True)


@login_required(login_url="login")
@user_passes_test(is_library_admin)
def preview_student_document(request, user_id, document):
    student = get_object_or_404(User.objects.filter(role="student"), pk=user_id)
    fields = {"citizenship": student.citizenship_document, "id-card": student.id_card_photo}
    file_field = fields.get(document)
    if not file_field or not file_field.name:
        raise Http404("Document not found.")
    response = _student_document_response(file_field, as_attachment=False)
    # The preview is displayed only within this same Django site on the
    # protected student-detail page; permit that embedded view, not other sites.
    response["X-Frame-Options"] = "SAMEORIGIN"
    return response


def _student_document_response(file_field, as_attachment):
    try:
        content_type, _ = mimetypes.guess_type(file_field.name)
        return FileResponse(
            file_field.open("rb"),
            as_attachment=as_attachment,
            filename=os.path.basename(file_field.name),
            content_type=content_type or "application/octet-stream",
        )
    except FileNotFoundError as error:
        raise Http404("Document file not found.") from error


@login_required(login_url="login")
@user_passes_test(is_library_admin)
def membership_approvals(request):
    memberships = Membership.objects.select_related("user").order_by("status", "-created_at")
    return render(request, "accounts/approvals.html", {
        "page_title": "Membership Requests",
        "description": "Review payment details and approve or reject each membership request.",
        "items": memberships,
        "kind": "membership",
    })


@login_required(login_url="login")
@user_passes_test(is_library_admin)
def membership_detail(request, membership_id):
    membership = get_object_or_404(
        Membership.objects.select_related("user", "verified_by"), pk=membership_id
    )
    return render(request, "accounts/membership_detail.html", {"membership": membership})


@require_POST
@login_required(login_url="login")
@user_passes_test(is_library_admin)
def update_student_approval(request, user_id):
    action = request.POST.get("action")
    students = User.objects.filter(role="student")
    if action in {"approve_all", "reject_all"}:
        students.filter(is_approved=False).update(
            is_approved=action == "approve_all", is_active=action == "approve_all"
        )
        messages.success(request, "All pending students have been updated.")
    else:
        student = get_object_or_404(students, pk=user_id)
        approved = action == "approve"
        student.is_approved = approved
        student.is_active = approved
        student.save(update_fields=["is_approved", "is_active", "updated_at"])
        messages.success(request, f"{student.full_name} has been {'approved' if approved else 'rejected'}.")
    return redirect("student_approvals")


@require_POST
@login_required(login_url="login")
@user_passes_test(is_library_admin)
def update_membership_approval(request, membership_id):
    action = request.POST.get("action")
    pending = Membership.objects.filter(status=MembershipStatus.PENDING)
    if action in {"approve_all", "reject_all"}:
        pending.update(
            status=MembershipStatus.ACTIVE if action == "approve_all" else MembershipStatus.REJECTED,
            verified_by=request.user,
            verified_at=timezone.now(),
        )
        messages.success(request, "All pending membership requests have been updated.")
    else:
        membership = get_object_or_404(Membership.objects.all(), pk=membership_id)
        if membership.status == MembershipStatus.PENDING and action in {"approve", "reject"}:
            membership.status = MembershipStatus.ACTIVE if action == "approve" else MembershipStatus.REJECTED
            membership.verified_by = request.user
            membership.verified_at = timezone.now()
            membership.save(update_fields=["status", "verified_by", "verified_at", "updated_at"])
            messages.success(request, "Membership request has been updated.")
    return redirect("membership_approvals")


@ensure_csrf_cookie
def login_view(request):
    if request.method not in ["GET", "POST"]:
        return HttpResponseNotAllowed(["GET", "POST"])

    if request.method == "POST":
        form = UserLoginForm(request.POST)
        
        if form.is_valid():
            login_field = form.cleaned_data.get("login_field")
            password = form.cleaned_data.get("password")
            
            # Administrators commonly use their username; students can use
            # their email address or student ID.
            user = User.objects.filter(
                Q(email__iexact=login_field)
                | Q(student_id__iexact=login_field)
                | Q(username__iexact=login_field)
            ).first()
            
            # Authenticate with the found user
            if user is not None:
                authenticated_user = authenticate(
                    request,
                    username=user.username,
                    password=password
                )
                
                if authenticated_user is not None:
                    # Check if user is approved
                    if not authenticated_user.is_approved and not authenticated_user.is_staff:
                        messages.error(
                            request,
                            "Your account is pending admin approval. Please wait for approval to login."
                        )
                        return redirect("login")
                    
                    login(request, authenticated_user)
                    messages.success(
                        request,
                        f"Welcome {authenticated_user.full_name}!"
                    )
                    return redirect("dashboard" if is_library_admin(authenticated_user) else "student_home")
                else:
                    messages.error(
                        request,
                        "Invalid password"
                    )
            else:
                messages.error(
                    request,
                    "User not found. Please check your email or student ID."
                )
    else:
        form = UserLoginForm()
    
    context = {
        "form": form
    }
    
    return render(
        request,
        "accounts/login.html",
        context
    )


# Multi-step Registration Views
def register_step1(request):
    """Step 1: Personal Information"""
    
    if request.method == "POST":
        form = PersonalInfoForm(request.POST)
        
        if form.is_valid():
            # Store data in session
            request.session["step1_data"] = {
                "full_name": form.cleaned_data["full_name"],
                "student_id": form.cleaned_data["student_id"],
                "faculty": form.cleaned_data["faculty"],
            }
            return redirect("register_step2")
    else:
        # Load from session if going back
        if "step1_data" in request.session:
            form = PersonalInfoForm(request.session["step1_data"])
        else:
            form = PersonalInfoForm()
    
    context = {
        "form": form,
        "current_step": 1,
        "total_steps": 3,
    }
    
    return render(request, "accounts/register_step1.html", context)


def register_step2(request):
    """Step 2: Contact Details"""
    
    # Redirect to step 1 if step 1 data doesn't exist
    if "step1_data" not in request.session:
        return redirect("register_step1")
    
    if request.method == "POST":
        form = ContactDetailsForm(request.POST)
        
        if form.is_valid():
            # Store data in session
            request.session["step2_data"] = {
                "email": form.cleaned_data["email"],
                "phone_number": form.cleaned_data["phone_number"],
            }
            return redirect("register_step3")
    else:
        # Load from session if going back
        if "step2_data" in request.session:
            form = ContactDetailsForm(request.session["step2_data"])
        else:
            form = ContactDetailsForm()
    
    context = {
        "form": form,
        "current_step": 2,
        "total_steps": 3,
    }
    
    return render(request, "accounts/register_step2.html", context)


def register_step3(request):
    """Step 3: Documents"""
    
    # Redirect to step 1 if previous steps data don't exist
    if "step1_data" not in request.session or "step2_data" not in request.session:
        return redirect("register_step1")
    
    if request.method == "POST":
        form = DocumentsForm(request.POST, request.FILES)
        
        if form.is_valid():
            citizenship_file = request.FILES.get("citizenship_document")
            id_card_file = request.FILES.get("id_card_photo")
            
            temp_dir = os.path.join(tempfile.gettempdir(), "library_registration")
            os.makedirs(temp_dir, exist_ok=True)
            
            citizenship_path = None
            id_card_path = None
            
            if citizenship_file:
                citizenship_path = os.path.join(
                    temp_dir,
                    f"{uuid.uuid4().hex}_{citizenship_file.name}"
                )
                with open(citizenship_path, "wb+") as dest:
                    for chunk in citizenship_file.chunks():
                        dest.write(chunk)
            
            if id_card_file:
                id_card_path = os.path.join(
                    temp_dir,
                    f"{uuid.uuid4().hex}_{id_card_file.name}"
                )
                with open(id_card_path, "wb+") as dest:
                    for chunk in id_card_file.chunks():
                        dest.write(chunk)
            
            request.session["step3_data"] = {
                "citizenship_path": citizenship_path,
                "citizenship_name": citizenship_file.name if citizenship_file else None,
                "id_card_path": id_card_path,
                "id_card_name": id_card_file.name if id_card_file else None,
            }
            
            return redirect("register_step4")
    else:
        form = DocumentsForm()
    
    context = {
        "form": form,
        "current_step": 3,
        "total_steps": 4,
    }
    
    return render(request, "accounts/register_step3.html", context)


def register_step4(request):
    """Step 4: Password"""
    
    # Redirect to step 1 if previous steps data don't exist
    if "step1_data" not in request.session or "step2_data" not in request.session or "step3_data" not in request.session:
        return redirect("register_step1")
    
    if request.method == "POST":
        form = PasswordForm(request.POST)
        
        if form.is_valid():
            # Create user with all collected data
            user_data = {
                **request.session["step1_data"],
                **request.session["step2_data"],
            }
            
            # Create username from email (before @)
            username = user_data["email"].split("@")[0]
            user_data["username"] = username
            
            # Load document file paths from session
            step3_data = request.session.get("step3_data", {})
            citizenship_path = step3_data.get("citizenship_path")
            citizenship_name = step3_data.get("citizenship_name")
            id_card_path = step3_data.get("id_card_path")
            id_card_name = step3_data.get("id_card_name")
            
            user = User(
                username=user_data["username"],
                email=user_data["email"],
                full_name=user_data["full_name"],
                phone_number=user_data["phone_number"],
                student_id=user_data["student_id"],
                faculty=user_data["faculty"],
            )
            user.set_password(form.cleaned_data["password"])
            
            if citizenship_path and citizenship_name:
                with open(citizenship_path, "rb") as f:
                    user.citizenship_document.save(citizenship_name, File(f), save=False)
            
            if id_card_path and id_card_name:
                with open(id_card_path, "rb") as f:
                    user.id_card_photo.save(id_card_name, File(f), save=False)
            
            user.save()
            
            # Clean up temp files if they exist
            for temp_path in [citizenship_path, id_card_path]:
                if temp_path and os.path.exists(temp_path):
                    try:
                        os.remove(temp_path)
                    except OSError:
                        pass
            
            # Clear session data
            request.session.pop("step1_data", None)
            request.session.pop("step2_data", None)
            request.session.pop("step3_data", None)
            
            messages.success(
                request,
                "Registration successful! Your account will be reviewed within 24 hours."
            )
            
            return redirect("login")
    else:
        form = PasswordForm()
    
    context = {
        "form": form,
        "current_step": 4,
        "total_steps": 4,
    }
    
    return render(request, "accounts/register_step4.html", context)


def register_back(request, step):
    """Handle back button navigation"""
    
    if step == 2:
        return redirect("register_step1")
    elif step == 3:
        return redirect("register_step2")
    elif step == 4:
        return redirect("register_step3")
    
    return redirect("register_step1")
