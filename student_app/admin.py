from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *

class CustomUserAdmin(UserAdmin):
    list_display = ('mobile_number', 'email', 'first_name', 'last_name', 'role', 'is_staff')
    search_fields = ('mobile_number', 'email', 'first_name', 'last_name')
    ordering = ('mobile_number',)
    
    fieldsets = (
        (None, {'fields': ('mobile_number', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email', 'profile_pic')}),
        ('Permissions', {'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('mobile_number', 'email', 'first_name', 'last_name', 'password1', 'password2', 'role'),
        }),
    )

admin.site.register(User, CustomUserAdmin)
admin.site.register(Department)
admin.site.register(Student)
admin.site.register(Faculty)
admin.site.register(Attendance)
admin.site.register(Fee)
admin.site.register(Event)
admin.site.register(EventRegistration)
admin.site.register(Book)
admin.site.register(BookIssue)
admin.site.register(Circular)
admin.site.register(ExamResult)
admin.site.register(FacultyAttendance)
admin.site.register(HostelRoom)
admin.site.register(HostelAllocation)
admin.site.register(Complaint)