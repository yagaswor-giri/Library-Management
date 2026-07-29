import os
import tempfile
import uuid

from django.core.files import File
from django.http import HttpResponseNotAllowed
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login

from accounts.forms import (
    UserLoginForm,
    PersonalInfoForm,
    ContactDetailsForm,
    DocumentsForm,
    PasswordForm,
)
from accounts.models import User


def login_view(request):
    if request.method not in ["GET", "POST"]:
        return HttpResponseNotAllowed(["GET", "POST"])

    if request.method == "POST":
        form = UserLoginForm(request.POST)
        
        if form.is_valid():
            login_field = form.cleaned_data.get("login_field")
            password = form.cleaned_data.get("password")
            
            # Try to find user by email or student_id
            user = None
            try:
                # Try email first
                user = User.objects.get(email=login_field)
            except User.DoesNotExist:
                try:
                    # Try student_id
                    user = User.objects.get(student_id=login_field)
                except User.DoesNotExist:
                    pass
            
            # Authenticate with the found user
            if user is not None:
                authenticated_user = authenticate(
                    request,
                    username=user.username,
                    password=password
                )
                
                if authenticated_user is not None:
                    # Check if user is approved
                    if not authenticated_user.is_approved:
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
                    return redirect("dashboard")  # Change to your dashboard URL name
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
                "Registration successful! Awaiting admin approval to login."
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