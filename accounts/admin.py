from django.contrib import admin
from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    
    list_display = [
        "username",
        "full_name",
        "student_id",
        "email",
        "is_approved",
        "created_at"
    ]
    
    list_filter = [
        "is_approved",
        "role",
        "created_at"
    ]
    
    search_fields = [
        "username",
        "full_name",
        "email",
        "student_id"
    ]
    
    fieldsets = (
        ("Personal Info", {
            "fields": (
                "username",
                "full_name",
                "email",
                "phone_number",
                "student_id",
                "faculty"
            )
        }),
        ("Documents", {
            "fields": (
                "citizenship_document",
                "id_card_photo"
            )
        }),
        ("Permissions", {
            "fields": (
                "is_approved",
                "is_active",
                "is_staff",
                "is_superuser",
                "groups",
                "user_permissions"
            )
        }),
        ("Account Status", {
            "fields": (
                "email_verified",
                "role"
            )
        }),
        ("Timestamps", {
            "fields": (
                "created_at",
                "updated_at",
                "last_login"
            ),
            "classes": ("collapse",)
        }),
    )
    
    readonly_fields = [
        "created_at",
        "updated_at",
        "last_login"
    ]
    
    actions = [
        "approve_students",
        "disapprove_students"
    ]
    
    def approve_students(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(
            request,
            f"{updated} student(s) have been approved."
        )
    approve_students.short_description = "Approve selected students"
    
    def disapprove_students(self, request, queryset):
        updated = queryset.update(is_approved=False)
        self.message_user(
            request,
            f"{updated} student(s) have been disapproved."
        )
    disapprove_students.short_description = "Disapprove selected students"