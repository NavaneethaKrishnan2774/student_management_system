from django.shortcuts import redirect
from django.contrib import messages

def role_required(allowed_roles=[]):
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if request.user.is_authenticated:
                if request.user.role in allowed_roles:
                    return view_func(request, *args, **kwargs)
                messages.error(request, "You don't have permission to access this page.")
                return redirect('dashboard_redirect')
            else:
                return redirect('login')
        return wrapper
    return decorator

def student_required(view_func):
    return role_required(['student'])(view_func)

def faculty_required(view_func):
    return role_required(['faculty', 'librarian', 'hod', 'warden'])(view_func)

def librarian_required(view_func):
    return role_required(['librarian'])(view_func)

def hod_required(view_func):
    return role_required(['hod'])(view_func)

def warden_required(view_func):
    return role_required(['warden'])(view_func)