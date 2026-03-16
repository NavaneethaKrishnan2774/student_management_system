from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.http import HttpResponse
import json
import csv
from datetime import datetime, timedelta, date  # This must be here

from .models import *
from .forms import *
from .decorators import *

def index(request):
    return render(request, 'index.html')

def login_view(request):
    if request.method == 'POST':
        mobile_number = request.POST.get('username')
        password = request.POST.get('password')
        role = request.POST.get('role')
        
        user = authenticate(request, username=mobile_number, password=password)
        
        if user is not None and user.role == role:
            login(request, user)
            messages.success(request, f'Welcome back, {user.get_full_name()}!')
            return redirect('dashboard_redirect')
        else:
            messages.error(request, 'Invalid credentials or role mismatch.')
    
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('index')

@login_required
def dashboard_redirect(request):
    """Redirect users to their respective dashboards based on role"""
    if request.user.role == 'student':
        return redirect('student_dashboard')
    elif request.user.role == 'librarian':
        return redirect('librarian_dashboard')  # Redirect to librarian dashboard
    elif request.user.role in ['faculty', 'hod', 'warden']:
        return redirect('faculty_dashboard')
    else:
        # Default fallback
        messages.error(request, 'Invalid user role')
        return redirect('login')

def signup_student(request):
    if request.method == 'POST':
        form_data = request.POST
        
        try:
            # Check if user already exists
            if User.objects.filter(mobile_number=form_data['mobile_number']).exists():
                messages.error(request, 'User with this mobile number already exists.')
                return redirect('signup_student')
            
            # Create user
            user = User.objects.create_user(
                username=form_data['mobile_number'],  # Using mobile as username
                mobile_number=form_data['mobile_number'],
                email=form_data['email'],
                password=form_data['password'],
                first_name=form_data['first_name'],
                last_name=form_data['last_name'],
                role='student'
            )
            
            if 'profile_pic' in request.FILES:
                user.profile_pic = request.FILES['profile_pic']
                user.save()
            
            # Create student profile
            student = Student.objects.create(
                user=user,
                reg_number=form_data['reg_number'],
                student_name=form_data['student_name'],
                dob=form_data['dob'],
                year_of_studying=form_data['year_of_studying'],
                department_id=form_data['department'],
                blood_group=form_data['blood_group'],
                mode_of_student=form_data['mode_of_student']
            )
            
            messages.success(request, 'Registration successful! Please login.')
            return redirect('login')
            
        except KeyError as e:
            messages.error(request, f'Missing field: {str(e)}')
        except Exception as e:
            messages.error(request, f'Registration failed: {str(e)}')
    
    departments = Department.objects.all()
    return render(request, 'signup_student.html', {'departments': departments})
def signup_faculty(request):
    if request.method == 'POST':
        form_data = request.POST
        
        try:
            # Create user
            user = User.objects.create_user(
                username=form_data['mobile_number'],
                mobile_number=form_data['mobile_number'],
                email=form_data['email'],
                password=form_data['password'],
                first_name=form_data['first_name'],
                last_name=form_data['last_name'],
                role=form_data['role']
            )
            
            if 'profile_pic' in request.FILES:
                user.profile_pic = request.FILES['profile_pic']
                user.save()
            
            # Create faculty profile
            faculty = Faculty.objects.create(
                user=user,
                faculty_name=form_data['faculty_name'],
                department_id=form_data['department'],
                date_of_joining=form_data['date_of_joining'],
                dob=form_data['dob'],
                blood_group=form_data['blood_group'],
                subjects_hold=form_data['subjects_hold']
            )
            
            messages.success(request, 'Registration successful! Please login.')
            return redirect('login')
            
        except Exception as e:
            messages.error(request, f'Registration failed: {str(e)}')
    
    departments = Department.objects.all()
    return render(request, 'signup_faculty.html', {'departments': departments})

# Student Views

@login_required
@student_required
def student_dashboard(request):
    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.error(request, 'Student profile not found. Please contact administrator.')
        return redirect('logout')
    
    # Get attendance stats
    total_attendance = Attendance.objects.filter(student=student).count()
    present_count = Attendance.objects.filter(student=student, status=True).count()
    attendance_percentage = (present_count / total_attendance * 100) if total_attendance > 0 else 0
    
    # Get fee stats
    total_fees = Fee.objects.filter(student=student).aggregate(Sum('amount'))['amount__sum'] or 0
    paid_fees = Fee.objects.filter(student=student, paid=True).count()
    pending_fees = Fee.objects.filter(student=student, paid=False).count()
    
    # Get library stats
    books_issued = BookIssue.objects.filter(student=student, return_date__isnull=True).count()
    
    # Get results
    results = ExamResult.objects.filter(student=student, is_published=True).order_by('-semester')
    results_count = results.count()
    
    # Get circulars
    circulars = Circular.objects.filter(
        Q(target_department__isnull=True) | Q(target_department=student.department) |
        Q(target_year__isnull=True) | Q(target_year=student.year_of_studying)
    ).order_by('-posted_date')
    
    # Monthly attendance data for chart
    months = []
    attendance_data = []
    for i in range(5, -1, -1):  # Last 6 months in chronological order
        month = timezone.now() - timedelta(days=30*i)
        month_name = month.strftime('%b')
        months.append(month_name)
        
        month_attendance = Attendance.objects.filter(
            student=student,
            date__month=month.month,
            date__year=month.year
        )
        total = month_attendance.count()
        present = month_attendance.filter(status=True).count()
        attendance_data.append((present/total*100) if total > 0 else 0)
    
    context = {
        'student': student,
        'attendance_percentage': round(attendance_percentage, 1),
        'total_fees': total_fees,
        'paid_fees': paid_fees,
        'pending_fees': pending_fees,
        'books_issued': books_issued,
        'results': results[:5],  # Show only 5 most recent results
        'results_count': results_count,
        'circulars': circulars[:5],  # Show only 5 most recent circulars
        'circulars_count': circulars.count(),
        'current_date': timezone.now(),
        'current_time': timezone.now(),
        'months': json.dumps(months),
        'attendance_data': json.dumps(attendance_data),
    }
    return render(request, 'student/dashboard.html', context)

@login_required
@student_required
def student_attendance(request):
    student = Student.objects.get(user=request.user)
    attendances = Attendance.objects.filter(student=student).order_by('-date')
    
    # Calculate statistics
    total = attendances.count()
    present = attendances.filter(status=True).count()
    absent = total - present
    attendance_percentage = (present/total*100) if total > 0 else 0
    
    # Subject-wise attendance
    subjects = attendances.values_list('subject', flat=True).distinct()
    subject_stats = []
    for subject in subjects:
        sub_att = attendances.filter(subject=subject)
        sub_total = sub_att.count()
        sub_present = sub_att.filter(status=True).count()
        subject_stats.append({
            'subject': subject,
            'total': sub_total,
            'present': sub_present,
            'percentage': (sub_present/sub_total*100) if sub_total > 0 else 0
        })
    
    context = {
        'student': student,
        'attendances': attendances,
        'total': total,
        'present': present,
        'absent': absent,
        'attendance_percentage': attendance_percentage,
        'subject_stats': subject_stats,
    }
    return render(request, 'student/attendance.html', context)

@login_required
@student_required
def student_fees(request):
    student = Student.objects.get(user=request.user)
    fees = Fee.objects.filter(student=student).order_by('due_date')
    
    total_amount = fees.aggregate(Sum('amount'))['amount__sum'] or 0
    paid_amount = fees.filter(paid=True).aggregate(Sum('amount'))['amount__sum'] or 0
    pending_amount = total_amount - paid_amount
    
    context = {
        'student': student,
        'fees': fees,
        'total_amount': total_amount,
        'paid_amount': paid_amount,
        'pending_amount': pending_amount,
    }
    return render(request, 'student/fees.html', context)

@login_required
@student_required
def student_events(request):
    student = Student.objects.get(user=request.user)
    upcoming_events = Event.objects.filter(event_date__gte=timezone.now()).order_by('event_date')
    registered_events = EventRegistration.objects.filter(student=student).select_related('event')
    
    if request.method == 'POST':
        event_id = request.POST.get('event_id')
        event = get_object_or_404(Event, id=event_id)
        
        # Check if already registered
        if EventRegistration.objects.filter(student=student, event=event).exists():
            messages.warning(request, 'You are already registered for this event.')
        else:
            EventRegistration.objects.create(student=student, event=event)
            messages.success(request, f'Successfully registered for {event.event_name}!')
        
        return redirect('student_events')
    
    context = {
        'student': student,
        'upcoming_events': upcoming_events,
        'registered_events': registered_events,
    }
    return render(request, 'student/events.html', context)

@login_required
@student_required
def student_library(request):
    student = Student.objects.get(user=request.user)
    issued_books = BookIssue.objects.filter(student=student, return_date__isnull=True)
    returned_books = BookIssue.objects.filter(student=student, return_date__isnull=False)
    
    # Calculate fines for overdue books
    for issue in issued_books:
        issue.calculate_fine()
    
    available_books = Book.objects.filter(available_copies__gt=0)
    
    if request.method == 'POST' and 'search_book' in request.POST:
        search_query = request.POST.get('search', '')
        available_books = available_books.filter(
            Q(title__icontains=search_query) | 
            Q(author__icontains=search_query) |
            Q(isbn__icontains=search_query)
        )
    
    context = {
        'student': student,
        'issued_books': issued_books,
        'returned_books': returned_books,
        'available_books': available_books,
    }
    return render(request, 'student/library.html', context)

@login_required
@student_required
def student_results(request):
    student = Student.objects.get(user=request.user)
    results = ExamResult.objects.filter(student=student, is_published=True).order_by('-semester')
    
    # Mark as viewed when accessed
    for result in results:
        if not result.viewed_at:
            result.viewed_at = timezone.now()
            result.save()
    
    # Calculate CGPA
    cgpa = results.aggregate(Sum('sgpa'))['sgpa__sum']
    if cgpa and results.count() > 0:
        cgpa = cgpa / results.count()
    
    context = {
        'student': student,
        'results': results,
        'cgpa': cgpa,
    }
    return render(request, 'student/results.html', context)

# Faculty Views
@login_required
@faculty_required
def faculty_dashboard(request):
    faculty = Faculty.objects.get(user=request.user)
    
    # Get students in faculty's department
    students = Student.objects.filter(department=faculty.department)
    total_students = students.count()
    
    # Today's attendance
    today = timezone.now().date()
    today_attendance = Attendance.objects.filter(
        date=today,
        student__in=students,
        status=True
    ).count()
    
    # Fee statistics
    fee_data = []
    total_collected = 0
    total_pending = 0
    
    for student in students:
        fees = Fee.objects.filter(student=student)
        total_fees = fees.aggregate(Sum('amount'))['amount__sum'] or 0
        paid_fees = fees.filter(paid=True).aggregate(Sum('amount'))['amount__sum'] or 0
        pending_fees = total_fees - paid_fees
        
        total_collected += paid_fees
        total_pending += pending_fees
        
        fee_data.append({
            'student': student,
            'total_fees': total_fees,
            'paid_fees': paid_fees,
            'pending_fees': pending_fees,
            'status': 'Paid' if pending_fees == 0 else 'Pending'
        })
    
    # Calculate collection rate
    total_all_fees = total_collected + total_pending
    collection_rate = (total_collected / total_all_fees * 100) if total_all_fees > 0 else 0
    
    # Recent circulars
    recent_circulars = Circular.objects.filter(
        posted_by=faculty
    ).order_by('-posted_date')[:5]
    circulars_count = Circular.objects.filter(posted_by=faculty).count()
    
    # Monthly attendance data for chart
    months = []
    attendance_data = []
    for i in range(5, -1, -1):  # Last 6 months
        month = timezone.now() - timedelta(days=30*i)
        month_name = month.strftime('%b')
        months.append(month_name)
        
        month_attendance = Attendance.objects.filter(
            student__in=students,
            date__year=month.year,
            date__month=month.month
        )
        total = month_attendance.count()
        present = month_attendance.filter(status=True).count()
        attendance_data.append((present/total*100) if total > 0 else 0)
    
    # Pending tasks/notifications
    pending_tasks = []
    
    # Check for pending attendance
    if not Attendance.objects.filter(date=today, marked_by=faculty).exists():
        pending_tasks.append({
            'title': 'Mark Today\'s Attendance',
            'description': 'You haven\'t marked attendance for today',
            'due_date': today,
            'url': 'faculty_attendance'
        })
    
    # Check for overdue books (for librarian)
    if request.user.role == 'librarian':
        overdue_books = BookIssue.objects.filter(
            return_date__isnull=True,
            due_date__lt=today
        ).count()
        if overdue_books > 0:
            pending_tasks.append({
                'title': f'{overdue_books} Overdue Books',
                'description': 'Books need to be returned',
                'due_date': today,
                'url': 'manage_fines'
            })
    
    context = {
        'faculty': faculty,
        'role': request.user.role,
        'total_students': total_students,
        'today_attendance': today_attendance,
        'total_collected': total_collected,
        'total_pending': total_pending,
        'collection_rate': round(collection_rate, 1),
        'fee_data': fee_data[:5],  # Show only first 5 for dashboard
        'recent_circulars': recent_circulars,
        'circulars_count': circulars_count,
        'months': json.dumps(months),
        'attendance_data': json.dumps(attendance_data),
        'pending_tasks': pending_tasks,
        'recent_activities': [],  # Add recent activities if you have them
        'upcoming_tasks': pending_tasks,  # Use pending tasks as upcoming tasks
    }
    
    # Role-specific context
    if request.user.role == 'librarian':
        context.update({
            'total_books': Book.objects.count(),
            'issued_books': BookIssue.objects.filter(return_date__isnull=True).count(),
            'overdue_books': BookIssue.objects.filter(
                return_date__isnull=True, 
                due_date__lt=today
            ).count(),
            'available_books': Book.objects.filter(available_copies__gt=0).count(),
            'overdue_issues': BookIssue.objects.filter(
                return_date__isnull=True, 
                due_date__lt=today
            ).select_related('student', 'book')[:5],
            'recent_transactions': BookIssue.objects.order_by('-issue_date')[:5],
            'pending_requests': [],  # Add if you have BookRequest model
        })
    
    elif request.user.role == 'hod':
        context.update({
            'total_faculty': Faculty.objects.filter(department=faculty.department).count(),
            'pending_approvals': 0,  # Add logic for approvals
        })
    
    elif request.user.role == 'warden':
        context.update({
            'total_rooms': HostelRoom.objects.count(),
            'occupied_rooms': HostelAllocation.objects.count(),
            'pending_complaints': Complaint.objects.filter(status='Pending').count(),
        })
    
    return render(request, 'faculty/dashboard.html', context)

@login_required
def profile_view(request):
    user = request.user
    
    if user.role == 'student':
        profile = Student.objects.get(user=user)
        template = 'student/profile.html'
    else:
        profile = Faculty.objects.get(user=user)
        template = 'faculty/profile.html'
    
    if request.method == 'POST':
        # Handle profile update
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.email = request.POST.get('email')
        
        if 'profile_pic' in request.FILES:
            user.profile_pic = request.FILES['profile_pic']
        
        user.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile')
    
    context = {
        'user': user,
        'profile': profile,
    }
    return render(request, template, context)

# Payment Processing
@login_required
@student_required
def process_payment(request):
    if request.method == 'POST':
        fee_id = request.POST.get('fee_id')
        payment_method = request.POST.get('payment_method')
        
        try:
            fee = Fee.objects.get(id=fee_id, student__user=request.user)
            fee.paid = True
            fee.payment_date = timezone.now()
            fee.transaction_id = f"TXN{timezone.now().strftime('%Y%m%d%H%M%S')}"
            fee.save()
            
            messages.success(request, f'Payment of ₹{fee.amount} completed successfully!')
        except Fee.DoesNotExist:
            messages.error(request, 'Invalid fee record.')
        
        return redirect('student_fees')
    
    return redirect('student_fees')

# Book Request
@login_required
@student_required
def request_book(request):
    if request.method == 'POST':
        book_id = request.POST.get('book_id')
        purpose = request.POST.get('purpose', '')
        
        try:
            student = Student.objects.get(user=request.user)
            book = Book.objects.get(id=book_id)
            
            # Create book request (you need to add BookRequest model)
            # BookRequest.objects.create(student=student, book=book, purpose=purpose)
            
            messages.success(request, f'Request for "{book.title}" submitted successfully!')
        except Exception as e:
            messages.error(request, f'Error submitting request: {str(e)}')
        
        return redirect('student_library')
    
    return redirect('student_library')

# Pay Fine
@login_required
@student_required
def pay_fine(request):
    if request.method == 'POST':
        issue_id = request.POST.get('issue_id')
        payment_method = request.POST.get('payment_method')
        
        try:
            issue = BookIssue.objects.get(id=issue_id, student__user=request.user)
            
            if payment_method == 'online':
                # Process online payment
                messages.success(request, f'Fine of ₹{issue.fine_amount} paid successfully!')
                issue.fine_amount = 0
                issue.save()
            else:
                # Mark for cash payment at library
                messages.info(request, 'Please visit the library to pay the fine in cash.')
            
        except BookIssue.DoesNotExist:
            messages.error(request, 'Invalid book issue record.')
        
        return redirect('student_library')
    
    return redirect('student_library')

# Faculty Attendance Management
@login_required
@faculty_required
def faculty_attendance(request):
    faculty = Faculty.objects.get(user=request.user)
    
    if request.method == 'POST':
        date = request.POST.get('date')
        subject = request.POST.get('subject')
        
        # Get students (filter by department/year as needed)
        students = Student.objects.filter(department=faculty.department)
        
        for student in students:
            status = request.POST.get(f'student_{student.user.id}') == 'on'
            Attendance.objects.update_or_create(
                student=student,
                date=date,
                subject=subject,
                defaults={
                    'status': status,
                    'marked_by': faculty
                }
            )
        
        messages.success(request, 'Attendance marked successfully!')
        return redirect('faculty_attendance')
    
    context = {
        'faculty': faculty,
        'students': Student.objects.filter(department=faculty.department),
        'today': timezone.now().date(),
    }
    return render(request, 'faculty/attendance.html', context)

# Faculty Circulars
@login_required
@faculty_required
def faculty_circulars(request):
    faculty = Faculty.objects.get(user=request.user)
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        file = request.FILES.get('file')
        target_department_id = request.POST.get('target_department')
        target_year = request.POST.get('target_year')
        
        circular = Circular.objects.create(
            title=title,
            description=description,
            file=file,
            posted_by=faculty,
            target_department_id=target_department_id if target_department_id else None,
            target_year=target_year if target_year else None
        )
        
        messages.success(request, 'Circular posted successfully!')
        return redirect('faculty_circulars')
    
    context = {
        'faculty': faculty,
        'circulars': Circular.objects.filter(posted_by=faculty).order_by('-posted_date'),
        'departments': Department.objects.all(),
    }
    return render(request, 'faculty/circulars.html', context)

# Faculty Fee Status
@login_required
@faculty_required
def faculty_fee_status(request):
    faculty = Faculty.objects.get(user=request.user)
    
    # Get students in faculty's department
    students = Student.objects.filter(department=faculty.department)
    
    fee_data = []
    for student in students:
        fees = Fee.objects.filter(student=student)
        total_fees = fees.aggregate(Sum('amount'))['amount__sum'] or 0
        paid_fees = fees.filter(paid=True).aggregate(Sum('amount'))['amount__sum'] or 0
        pending_fees = total_fees - paid_fees
        
        fee_data.append({
            'student': student,
            'total_fees': total_fees,
            'paid_fees': paid_fees,
            'pending_fees': pending_fees,
            'status': 'Paid' if pending_fees == 0 else 'Pending'
        })
    
    context = {
        'faculty': faculty,
        'fee_data': fee_data,
    }
    return render(request, 'faculty/fee_status.html', context)

# Faculty Results Management - UPDATED VERSION
@login_required
@faculty_required
def faculty_results(request):
    faculty = Faculty.objects.get(user=request.user)
    
    # Get filter parameters
    semester = request.GET.get('semester')
    exam_type = request.GET.get('exam_type')
    year = request.GET.get('year')
    
    # Get students in faculty's department
    students = Student.objects.filter(department=faculty.department)
    if year:
        students = students.filter(year_of_studying=year)
    
    # Handle POST request for adding new result
    if request.method == 'POST':
        student_user_id = request.POST.get('student_user_id')  # Changed from 'student' to 'student_user_id'
        semester = request.POST.get('semester')
        exam_type = request.POST.get('exam_type')
        subject_results_json = request.POST.get('subject_results')
        total_marks = request.POST.get('total_marks')
        percentage = request.POST.get('percentage')
        grade = request.POST.get('grade')
        sgpa = request.POST.get('sgpa')
        result_date = request.POST.get('result_date')
        result_pdf = request.FILES.get('result_pdf')
        
        try:
            # Get student using user_id (primary key of Student model)
            student = Student.objects.get(user_id=student_user_id)
            
            # Parse subject results from JSON
            import json
            try:
                subject_results_dict = json.loads(subject_results_json)
            except:
                subject_results_dict = {}
            
            # Create result
            result = ExamResult.objects.create(
                student=student,
                semester=semester,
                exam_type=exam_type,
                subject_results=subject_results_dict,
                total_marks=total_marks,
                percentage=percentage,
                grade=grade,
                sgpa=sgpa if sgpa else None,
                result_date=result_date,
                is_published=True
            )
            
            # Add PDF if uploaded
            if result_pdf:
                result.result_pdf = result_pdf
                result.save()
            
            messages.success(request, f'Results added for {student.student_name}')
            return redirect('faculty_results')
            
        except Student.DoesNotExist:
            messages.error(request, f'Student not found with ID: {student_user_id}')
        except Exception as e:
            messages.error(request, f'Error adding results: {str(e)}')
            # Print the full error for debugging
            import traceback
            print(traceback.format_exc())
        
        return redirect('faculty_results')
    
    # Get results with filters
    results = ExamResult.objects.filter(student__in=students)
    if semester:
        results = results.filter(semester=semester)
    if exam_type:
        results = results.filter(exam_type=exam_type)
    
    results = results.select_related('student').order_by('-result_date')
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(results, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Statistics
    total_results = results.count()
    pending_results = students.count() * 8 - total_results  # Assuming 8 semesters
    toppers_count = results.filter(percentage__gte=80).count()
    
    context = {
        'faculty': faculty,
        'students': students,
        'results': page_obj,
        'total_students': students.count(),
        'total_results': total_results,
        'pending_results': max(pending_results, 0),
        'toppers_count': toppers_count,
        'current_date': timezone.now(),
    }
    
    return render(request, 'faculty/results.html', context)

# Librarian Views
@login_required
@librarian_required
def add_book(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        author = request.POST.get('author')
        isbn = request.POST.get('isbn')
        publisher = request.POST.get('publisher')
        publication_year = request.POST.get('publication_year')
        total_copies = request.POST.get('total_copies', 1)
        
        book = Book.objects.create(
            title=title,
            author=author,
            isbn=isbn,
            publisher=publisher,
            publication_year=publication_year,
            total_copies=total_copies,
            available_copies=total_copies
        )
        
        messages.success(request, f'Book "{title}" added successfully!')
        return redirect('add_book')
    
    return render(request, 'faculty/add_book.html', context)

@login_required
@librarian_required
def issue_book(request):
    """Issue a book to a student"""
    # Import timedelta directly in the function (guaranteed to work)
    from datetime import timedelta, date
    
    faculty = Faculty.objects.get(user=request.user)
    
    if request.method == 'POST':
        student_id = request.POST.get('student_id')
        book_id = request.POST.get('book_id')
        
        try:
            student = Student.objects.get(user_id=student_id)
            book = Book.objects.get(id=book_id)
            
            if book.available_copies > 0:
                # Calculate due date (14 days from now)
                today = date.today()
                due_date = today + timedelta(days=14)
                
                issue = BookIssue.objects.create(
                    student=student,
                    book=book,
                    issue_date=today,
                    due_date=due_date
                )
                
                book.available_copies -= 1
                book.save()
                
                messages.success(request, f'Book issued to {student.student_name}')
                return redirect('issue_book')
            else:
                messages.error(request, 'Book not available')
                
        except Student.DoesNotExist:
            messages.error(request, 'Student not found')
        except Book.DoesNotExist:
            messages.error(request, 'Book not found')
        except Exception as e:
            messages.error(request, f'Error issuing book: {str(e)}')
        
        return redirect('issue_book')
    
    # For GET request - display the form
    from datetime import date, timedelta
    today = date.today()
    due_date = today + timedelta(days=14)
    
    context = {
        'students': Student.objects.all().order_by('student_name'),
        'available_books': Book.objects.filter(available_copies__gt=0).order_by('title'),
        'today': today,
        'due_date': due_date,
    }
    return render(request, 'faculty/issue_book.html', context)
@login_required
@librarian_required
def return_book(request):
    """Process book return"""
    from datetime import date  # Import here
    
    if request.method == 'POST':
        issue_id = request.POST.get('issue_id')
        
        try:
            issue = BookIssue.objects.get(id=issue_id, return_date__isnull=True)
            issue.return_date = date.today()
            
            # Calculate fine if overdue
            if issue.return_date > issue.due_date:
                days_overdue = (issue.return_date - issue.due_date).days
                issue.fine_amount = days_overdue * 10
            
            issue.save()
            
            # Update book availability
            book = issue.book
            book.available_copies += 1
            book.save()
            
            if issue.fine_amount > 0:
                messages.warning(request, f'Book returned with fine of ₹{issue.fine_amount}')
            else:
                messages.success(request, 'Book returned successfully!')
                
        except BookIssue.DoesNotExist:
            messages.error(request, 'Invalid issue record')
        
        return redirect('return_book')
    
    # Get all issued books that haven't been returned
    issued_books = BookIssue.objects.filter(
        return_date__isnull=True
    ).select_related('student', 'book').order_by('due_date')
    
    context = {
        'issued_books': issued_books,
        'today': date.today(),
    }
    return render(request, 'faculty/return_book.html', context)

@login_required
@librarian_required
def manage_fines(request):
    if request.method == 'POST':
        issue_id = request.POST.get('issue_id')
        action = request.POST.get('action')
        
        try:
            issue = BookIssue.objects.get(id=issue_id)
            
            if action == 'waive':
                issue.fine_amount = 0
                issue.save()
                messages.success(request, 'Fine waived off')
            elif action == 'collect':
                # Mark fine as collected
                issue.fine_amount = 0
                issue.save()
                messages.success(request, 'Fine collected')
                
        except BookIssue.DoesNotExist:
            messages.error(request, 'Invalid issue record')
        
        return redirect('manage_fines')
    
    overdue_books = BookIssue.objects.filter(
        return_date__isnull=True, 
        due_date__lt=timezone.now().date()
    ).select_related('student', 'book')
    
    context = {
        'overdue_books': overdue_books,
    }
    return render(request, 'faculty/manage_fines.html', context)

@login_required
@librarian_required
def send_reminder(request, issue_id):
    if request.method == 'POST':
        try:
            issue = BookIssue.objects.get(id=issue_id)
            # Here you would implement actual email/SMS sending
            messages.success(request, f'Reminder sent to {issue.student.student_name}')
        except BookIssue.DoesNotExist:
            messages.error(request, 'Invalid issue record')
    
    return redirect('manage_fines')

@login_required
@librarian_required
def approve_request(request, request_id):
    if request.method == 'POST':
        try:
            # Assuming you have a BookRequest model
            # book_request = BookRequest.objects.get(id=request_id)
            # Process approval
            messages.success(request, 'Request approved')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    
    return redirect('librarian_dashboard')

@login_required
@librarian_required
def reject_request(request, request_id):
    if request.method == 'POST':
        try:
            # Assuming you have a BookRequest model
            # book_request = BookRequest.objects.get(id=request_id)
            # Process rejection
            messages.success(request, 'Request rejected')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    
    return redirect('librarian_dashboard')

@login_required
@faculty_required
def edit_circular(request, circular_id):
    try:
        circular = Circular.objects.get(id=circular_id, posted_by__user=request.user)
        
        if request.method == 'POST':
            circular.title = request.POST.get('title')
            circular.description = request.POST.get('description')
            if 'file' in request.FILES:
                circular.file = request.FILES['file']
            circular.target_department_id = request.POST.get('target_department')
            circular.target_year = request.POST.get('target_year')
            circular.save()
            messages.success(request, 'Circular updated successfully!')
            return redirect('faculty_circulars')
        
        context = {
            'circular': circular,
            'departments': Department.objects.all(),
        }
        return render(request, 'faculty/edit_circular.html', context)
        
    except Circular.DoesNotExist:
        messages.error(request, 'Circular not found')
        return redirect('faculty_circulars')

@login_required
@faculty_required
def delete_circular(request, circular_id):
    if request.method == 'POST':
        try:
            circular = Circular.objects.get(id=circular_id, posted_by__user=request.user)
            circular.delete()
            messages.success(request, 'Circular deleted successfully!')
        except Circular.DoesNotExist:
            messages.error(request, 'Circular not found')
    
    return redirect('faculty_circulars')

@login_required
@faculty_required
def attendance_report(request):
    faculty = Faculty.objects.get(user=request.user)
    
    # Get date range from request
    start_date = request.GET.get('start_date', timezone.now().date() - timedelta(days=30))
    end_date = request.GET.get('end_date', timezone.now().date())
    
    # Get attendance statistics
    attendances = Attendance.objects.filter(
        marked_by=faculty,
        date__range=[start_date, end_date]
    ).select_related('student')
    
    # Group by subject
    subject_stats = {}
    for attendance in attendances:
        if attendance.subject not in subject_stats:
            subject_stats[attendance.subject] = {'total': 0, 'present': 0}
        subject_stats[attendance.subject]['total'] += 1
        if attendance.status:
            subject_stats[attendance.subject]['present'] += 1
    
    context = {
        'faculty': faculty,
        'attendances': attendances,
        'subject_stats': subject_stats,
        'start_date': start_date,
        'end_date': end_date,
    }
    return render(request, 'faculty/attendance_report.html', context)

@login_required
@faculty_required
def export_attendance(request):
    import csv
    from django.http import HttpResponse
    
    faculty = Faculty.objects.get(user=request.user)
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="attendance_{timezone.now().date()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Date', 'Student Name', 'Reg Number', 'Subject', 'Status', 'Marked By'])
    
    attendances = Attendance.objects.filter(marked_by=faculty).select_related('student')
    
    for attendance in attendances:
        writer.writerow([
            attendance.date,
            attendance.student.student_name,
            attendance.student.reg_number,
            attendance.subject,
            'Present' if attendance.status else 'Absent',
            attendance.marked_by.faculty_name
        ])
    
    return response

@login_required
@faculty_required
def export_fees(request):
    import csv
    from django.http import HttpResponse
    
    faculty = Faculty.objects.get(user=request.user)
    students = Student.objects.filter(department=faculty.department)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="fee_status_{timezone.now().date()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Reg Number', 'Student Name', 'Fee Type', 'Amount', 'Status', 'Due Date', 'Payment Date'])
    
    for student in students:
        fees = Fee.objects.filter(student=student)
        for fee in fees:
            writer.writerow([
                student.reg_number,
                student.student_name,
                fee.get_fee_type_display(),
                fee.amount,
                'Paid' if fee.paid else 'Pending',
                fee.due_date,
                fee.payment_date if fee.paid else 'N/A'
            ])
    
    return response

@login_required
@faculty_required
def bulk_upload_results(request):
    """Handle bulk upload of results via Excel/CSV"""
    if request.method == 'POST':
        faculty = Faculty.objects.get(user=request.user)
        semester = request.POST.get('semester')
        exam_type = request.POST.get('exam_type')
        bulk_file = request.FILES.get('bulk_file')
        
        if not bulk_file:
            messages.error(request, 'Please select a file to upload')
            return redirect('faculty_results')
        
        try:
            import pandas as pd
            import io
            
            # Read the file
            if bulk_file.name.endswith('.csv'):
                df = pd.read_csv(io.BytesIO(bulk_file.read()))
            else:
                df = pd.read_excel(bulk_file)
            
            success_count = 0
            error_count = 0
            
            for index, row in df.iterrows():
                try:
                    # Find student by registration number
                    student = Student.objects.get(
                        reg_number=row['Reg Number'],
                        department=faculty.department
                    )
                    
                    # Parse subject results
                    subject_results = {}
                    for col in df.columns:
                        if col.startswith('Subject_'):
                            subject_name = col.replace('Subject_', '')
                            subject_results[subject_name] = {
                                'obtained': float(row[col]),
                                'maximum': float(row.get(f'Max_{col}', 100))
                            }
                    
                    # Create or update result
                    result, created = ExamResult.objects.update_or_create(
                        student=student,
                        semester=semester,
                        exam_type=exam_type,
                        defaults={
                            'subject_results': subject_results,
                            'total_marks': row['Total Marks'],
                            'percentage': row['Percentage'],
                            'grade': row['Grade'],
                            'sgpa': row.get('SGPA', None),
                            'result_date': row['Result Date'] if 'Result Date' in row else timezone.now().date(),
                            'is_published': True
                        }
                    )
                    
                    success_count += 1
                    
                except Student.DoesNotExist:
                    error_count += 1
                    continue
                except Exception as e:
                    error_count += 1
                    continue
            
            messages.success(request, f'Bulk upload completed! {success_count} results added, {error_count} errors.')
            
        except Exception as e:
            messages.error(request, f'Error processing file: {str(e)}')
        
        return redirect('faculty_results')
    
    return redirect('faculty_results')

@login_required
@faculty_required
def view_result(request, result_id):
    """View a single result"""
    try:
        result = ExamResult.objects.select_related('student').get(id=result_id)
        return render(request, 'faculty/view_result.html', {'result': result})
    except ExamResult.DoesNotExist:
        messages.error(request, 'Result not found')
        return redirect('faculty_results')

@login_required
@faculty_required
def edit_result(request, result_id):
    """Edit a result"""
    try:
        result = ExamResult.objects.get(id=result_id)
        if request.method == 'POST':
            # Update result logic here
            messages.success(request, 'Result updated successfully')
            return redirect('faculty_results')
        return render(request, 'faculty/edit_result.html', {'result': result})
    except ExamResult.DoesNotExist:
        messages.error(request, 'Result not found')
        return redirect('faculty_results')

@login_required
@faculty_required
def delete_result(request, result_id):
    """Delete a result"""
    if request.method == 'POST':
        try:
            result = ExamResult.objects.get(id=result_id)
            result.delete()
            messages.success(request, 'Result deleted successfully')
        except ExamResult.DoesNotExist:
            messages.error(request, 'Result not found')
    return redirect('faculty_results')

@login_required
@faculty_required
def download_result(request, result_id):
    """Download result as PDF"""
    try:
        result = ExamResult.objects.get(id=result_id)
        # Implement PDF generation here
        from django.http import HttpResponse
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="result_{result.student.reg_number}_sem{result.semester}.pdf"'
        return response
    except ExamResult.DoesNotExist:
        messages.error(request, 'Result not found')
        return redirect('faculty_results')

@login_required
@faculty_required
def student_attendance_history(request, student_id):
    """View attendance history for a student"""
    try:
        student = Student.objects.get(id=student_id)
        attendances = Attendance.objects.filter(student=student).order_by('-date')
        return render(request, 'faculty/student_attendance_history.html', {'student': student, 'attendances': attendances})
    except Student.DoesNotExist:
        messages.error(request, 'Student not found')
        return redirect('faculty_attendance')

@login_required
@faculty_required
def send_attendance_notification(request, student_id):
    """Send attendance notification to student"""
    if request.method == 'POST':
        try:
            student = Student.objects.get(id=student_id)
            # Implement notification logic here (email/SMS)
            messages.success(request, f'Notification sent to {student.student_name}')
        except Student.DoesNotExist:
            messages.error(request, 'Student not found')
    return redirect('faculty_attendance')
@login_required
@librarian_required
def librarian_dashboard(request):
    """Librarian dashboard with all library statistics and quick actions"""
    faculty = Faculty.objects.get(user=request.user)
    
    # Get current date for calculations
    today = timezone.now().date()
    
    # Statistics
    total_books = Book.objects.count()
    available_books = Book.objects.filter(available_copies__gt=0).count()
    issued_books = BookIssue.objects.filter(return_date__isnull=True).count()
    
    # Overdue books
    overdue_issues = BookIssue.objects.filter(
        return_date__isnull=True,
        due_date__lt=today
    ).select_related('student', 'book')[:10]
    overdue_books = overdue_issues.count()
    
    # Calculate total fines
    total_fines = BookIssue.objects.filter(
        return_date__isnull=True,
        fine_amount__gt=0
    ).aggregate(Sum('fine_amount'))['fine_amount__sum'] or 0
    
    # Recent transactions
    recent_transactions = BookIssue.objects.all().select_related(
        'student', 'book'
    ).order_by('-issue_date')[:10]
    
    # Pending book requests (if you have the model)
    pending_requests = []  # Add if you have BookRequest model
    
    # Popular books (most issued)
    from django.db.models import Count
    popular_books = Book.objects.annotate(
        issue_count=Count('bookissue')
    ).order_by('-issue_count')[:5]
    
    # Low stock books (less than 3 copies)
    low_stock_books = Book.objects.filter(available_copies__lt=3)[:5]
    
    context = {
        'faculty': faculty,
        'total_books': total_books,
        'available_books': available_books,
        'issued_books': issued_books,
        'overdue_books': overdue_books,
        'overdue_issues': overdue_issues,
        'total_fines': total_fines,
        'recent_transactions': recent_transactions,
        'pending_requests': pending_requests,
        'popular_books': popular_books,
        'low_stock_books': low_stock_books,
        'current_time': timezone.now(),
        'search_query': request.GET.get('q', ''),
    }
    
    return render(request, 'faculty/librarian_dashboard.html', context)
@login_required
@librarian_required
def add_book(request):
    """Add a new book to the library"""
    if request.method == 'POST':
        try:
            book = Book.objects.create(
                title=request.POST.get('title'),
                author=request.POST.get('author'),
                isbn=request.POST.get('isbn'),
                publisher=request.POST.get('publisher'),
                publication_year=request.POST.get('publication_year'),
                total_copies=int(request.POST.get('total_copies', 1)),
                available_copies=int(request.POST.get('total_copies', 1))
            )
            messages.success(request, f'Book "{book.title}" added successfully!')
            return redirect('librarian_dashboard')
        except Exception as e:
            messages.error(request, f'Error adding book: {str(e)}')
    
    return render(request, 'faculty/add_book.html')

@login_required
@librarian_required
def issue_book(request):
    """Issue a book to a student - FIXED VERSION"""
    import datetime
    from django.db.models import Sum, Q
    from django.contrib import messages
    
    if request.method == 'POST':
        student_id = request.POST.get('student_id')
        book_id = request.POST.get('book_id')
        
        print(f"POST received - Student: {student_id}, Book: {book_id}")  # Debug print
        
        if not student_id or not book_id:
            messages.error(request, 'Please select both student and book')
            return redirect('issue_book')
        
        try:
            # Get student and book
            student = Student.objects.get(user_id=student_id)
            book = Book.objects.get(id=book_id)
            
            print(f"Found student: {student.student_name}, book: {book.title}")  # Debug print
            
            # Check if student has any pending fines
            has_fines = BookIssue.objects.filter(
                student=student,
                return_date__isnull=True,
                fine_amount__gt=0
            ).exists()
            
            if has_fines:
                messages.error(request, f'{student.student_name} has pending fines. Please clear fines first.')
                return redirect('issue_book')
            
            # Check if book is available
            if book.available_copies <= 0:
                messages.error(request, f'"{book.title}" is not available for issue')
                return redirect('issue_book')
            
            # Check if student already has this book issued
            already_issued = BookIssue.objects.filter(
                student=student,
                book=book,
                return_date__isnull=True
            ).exists()
            
            if already_issued:
                messages.error(request, f'{student.student_name} already has this book issued')
                return redirect('issue_book')
            
            # Check if student has reached maximum books limit (e.g., 5 books)
            books_issued_count = BookIssue.objects.filter(
                student=student,
                return_date__isnull=True
            ).count()
            
            if books_issued_count >= 5:
                messages.error(request, f'{student.student_name} has already reached maximum book limit (5 books)')
                return redirect('issue_book')
            
            # Issue the book
            today = datetime.date.today()
            due_date = today + datetime.timedelta(days=14)
            
            issue = BookIssue.objects.create(
                student=student,
                book=book,
                issue_date=today,
                due_date=due_date,
                fine_amount=0
            )
            
            print(f"Created issue record with ID: {issue.id}")  # Debug print
            
            # Update book availability
            book.available_copies -= 1
            book.save()
            
            messages.success(request, f'✅ Book "{book.title}" successfully issued to {student.student_name}')
            return redirect('issue_book')
                
        except Student.DoesNotExist:
            messages.error(request, f'Student not found with ID: {student_id}')
            print(f"Student not found: {student_id}")  # Debug print
        except Book.DoesNotExist:
            messages.error(request, f'Book not found with ID: {book_id}')
            print(f"Book not found: {book_id}")  # Debug print
        except Exception as e:
            messages.error(request, f'Error issuing book: {str(e)}')
            print(f"Exception: {str(e)}")  # Debug print
            import traceback
            traceback.print_exc()
        
        return redirect('issue_book')
    
    # GET request - display the form
    students = Student.objects.all().order_by('student_name').prefetch_related('department')
    
    # Add issued books count and fine status for each student
    for student in students:
        student.issued_books_count = BookIssue.objects.filter(
            student=student, 
            return_date__isnull=True
        ).count()
        
        # Check for fines
        student.has_fines = BookIssue.objects.filter(
            student=student,
            return_date__isnull=True,
            fine_amount__gt=0
        ).exists()
        
        if student.has_fines:
            student.total_fine = BookIssue.objects.filter(
                student=student,
                return_date__isnull=True
            ).aggregate(Sum('fine_amount'))['fine_amount__sum'] or 0
    
    available_books = Book.objects.filter(available_copies__gt=0).order_by('title')
    
    context = {
        'students': students,
        'available_books': available_books,
        'today': datetime.date.today(),
        'due_date': datetime.date.today() + datetime.timedelta(days=14),
    }
    return render(request, 'faculty/issue_book.html', context)
@login_required
@librarian_required
def return_book(request):
    """Process book return"""
    if request.method == 'POST':
        issue_id = request.POST.get('issue_id')
        
        try:
            issue = BookIssue.objects.get(id=issue_id, return_date__isnull=True)
            issue.return_date = timezone.now().date()
            
            # Calculate fine if overdue
            if issue.return_date > issue.due_date:
                days_overdue = (issue.return_date - issue.due_date).days
                issue.fine_amount = days_overdue * 10
            
            issue.save()
            
            # Update book availability
            book = issue.book
            book.available_copies += 1
            book.save()
            
            if issue.fine_amount > 0:
                messages.warning(request, f'Book returned with fine of ₹{issue.fine_amount}')
            else:
                messages.success(request, 'Book returned successfully!')
                
        except BookIssue.DoesNotExist:
            messages.error(request, 'Invalid issue record')
        
        return redirect('return_book')
    
    context = {
        'issued_books': BookIssue.objects.filter(
            return_date__isnull=True
        ).select_related('student', 'book').order_by('due_date'),
        'today': timezone.now().date(),
    }
    return render(request, 'faculty/return_book.html', context)

@login_required
@librarian_required
def manage_fines(request):
    """Manage overdue fines - REAL IMPLEMENTATION"""
    from datetime import date, timedelta
    from django.db.models import Sum, Q
    
    today = date.today()
    
    # Handle POST requests (collect/waive fines)
    if request.method == 'POST':
        issue_id = request.POST.get('issue_id')
        action = request.POST.get('action')
        
        try:
            issue = BookIssue.objects.select_related('student', 'book').get(id=issue_id)
            
            if action == 'collect':
                # Mark fine as collected
                messages.success(request, f'Fine of ₹{issue.fine_amount} collected from {issue.student.student_name}')
                issue.fine_amount = 0
                issue.save()
                
            elif action == 'waive':
                # Waive off the fine
                messages.success(request, f'Fine of ₹{issue.fine_amount} waived for {issue.student.student_name}')
                issue.fine_amount = 0
                issue.save()
                
            elif action == 'remind':
                # Send reminder (you can add email/SMS later)
                messages.success(request, f'Reminder sent to {issue.student.student_name}')
                
            elif action == 'return_and_collect':
                # Return book and collect fine
                issue.return_date = today
                issue.save()
                
                # Update book availability
                book = issue.book
                book.available_copies += 1
                book.save()
                
                messages.success(request, f'Book returned and fine of ₹{issue.fine_amount} collected')
                issue.fine_amount = 0
                issue.save()
                
        except BookIssue.DoesNotExist:
            messages.error(request, 'Book issue record not found')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
        
        return redirect('manage_fines')
    
    # GET request - display all overdue books with fines
    overdue_books = BookIssue.objects.filter(
        return_date__isnull=True,  # Not returned
        due_date__lt=today,  # Overdue
    ).select_related('student', 'book').order_by('due_date')
    
    # Calculate days overdue for each
    for issue in overdue_books:
        days_overdue = (today - issue.due_date).days
        issue.days_overdue = days_overdue
        # Calculate fine if not already set
        if issue.fine_amount == 0:
            issue.fine_amount = days_overdue * 10
            issue.save()
    
    # Get all issued books (including non-overdue) for reference
    all_issued = BookIssue.objects.filter(
        return_date__isnull=True
    ).select_related('student', 'book').order_by('due_date')
    
    # Calculate statistics
    total_fines = overdue_books.aggregate(Sum('fine_amount'))['fine_amount__sum'] or 0
    overdue_count = overdue_books.count()
    students_with_fines = overdue_books.values('student').distinct().count()
    
    # Get students who have fines
    students_with_fines_list = []
    for issue in overdue_books:
        if issue.student not in students_with_fines_list:
            students_with_fines_list.append(issue.student)
    
    # Get recent fine collections (books that were returned with fines)
    recent_collections = BookIssue.objects.filter(
        return_date__isnull=False,
        fine_amount__gt=0
    ).select_related('student', 'book').order_by('-return_date')[:10]
    
    context = {
        'overdue_books': overdue_books,
        'all_issued': all_issued,
        'total_fines': total_fines,
        'overdue_count': overdue_count,
        'students_with_fines': students_with_fines,
        'students_with_fines_list': students_with_fines_list,
        'recent_collections': recent_collections,
        'today': today,
    }
    return render(request, 'faculty/manage_fines.html', context)
@login_required
@librarian_required
def search_books(request):
    """Search books in library"""
    query = request.GET.get('q', '')
    books = Book.objects.all()
    
    if query:
        books = books.filter(
            Q(title__icontains=query) |
            Q(author__icontains=query) |
            Q(isbn__icontains=query) |
            Q(publisher__icontains=query)
        )
    
    context = {
        'books': books,
        'query': query,
        'total_results': books.count()
    }
    return render(request, 'faculty/search_books.html', context)

@login_required
@librarian_required
def export_fines(request):
    """Export fines report as CSV"""
    import csv
    from django.http import HttpResponse
    
    today = timezone.now().date()
    overdue_books = BookIssue.objects.filter(
        return_date__isnull=True,
        due_date__lt=today
    ).select_related('student', 'book')
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="fines_report_{today}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Student Name', 'Reg Number', 'Book Title', 'Due Date', 'Days Overdue', 'Fine Amount'])
    
    for issue in overdue_books:
        days_overdue = (today - issue.due_date).days
        writer.writerow([
            issue.student.student_name,
            issue.student.reg_number,
            issue.book.title,
            issue.due_date,
            days_overdue,
            issue.fine_amount
        ])
    
    return response

@login_required
@librarian_required
def send_reminder(request, issue_id):
    """Send reminder to student about overdue book"""
    if request.method == 'POST':
        try:
            issue = BookIssue.objects.get(id=issue_id)
            # Here you would implement actual email/SMS sending
            # For now, just show a success message
            messages.success(request, f'Reminder sent to {issue.student.student_name}')
        except BookIssue.DoesNotExist:
            messages.error(request, 'Book issue record not found')
    
    return redirect('manage_fines')

# Also add this missing function for the bulk upload if not exists
@login_required
@faculty_required
def bulk_upload_results(request):
    """Handle bulk upload of results via Excel/CSV"""
    if request.method == 'POST':
        faculty = Faculty.objects.get(user=request.user)
        semester = request.POST.get('semester')
        exam_type = request.POST.get('exam_type')
        bulk_file = request.FILES.get('bulk_file')
        
        if not bulk_file:
            messages.error(request, 'Please select a file to upload')
            return redirect('faculty_results')
        
        try:
            import pandas as pd
            import io
            import json
            
            # Read the file
            if bulk_file.name.endswith('.csv'):
                df = pd.read_csv(io.BytesIO(bulk_file.read()))
            else:
                df = pd.read_excel(bulk_file)
            
            success_count = 0
            error_count = 0
            errors = []
            
            for index, row in df.iterrows():
                try:
                    # Find student by registration number
                    student = Student.objects.get(
                        reg_number=row['Reg Number'],
                        department=faculty.department
                    )
                    
                    # Parse subject results
                    subject_results = {}
                    for col in df.columns:
                        if col.startswith('Subject_'):
                            subject_name = col.replace('Subject_', '')
                            subject_results[subject_name] = {
                                'obtained': float(row[col]),
                                'maximum': float(row.get(f'Max_{col}', 100))
                            }
                    
                    # Create or update result
                    result, created = ExamResult.objects.update_or_create(
                        student=student,
                        semester=semester,
                        exam_type=exam_type,
                        defaults={
                            'subject_results': subject_results,
                            'total_marks': float(row['Total Marks']),
                            'percentage': float(row['Percentage']),
                            'grade': row['Grade'],
                            'sgpa': float(row.get('SGPA', 0)) if row.get('SGPA') else None,
                            'result_date': pd.to_datetime(row['Result Date']).date() if 'Result Date' in row else timezone.now().date(),
                            'is_published': True
                        }
                    )
                    
                    success_count += 1
                    
                except Student.DoesNotExist:
                    error_count += 1
                    errors.append(f"Row {index+2}: Student not found - {row.get('Reg Number', 'Unknown')}")
                except Exception as e:
                    error_count += 1
                    errors.append(f"Row {index+2}: {str(e)}")
            
            if success_count > 0:
                messages.success(request, f'Bulk upload completed! {success_count} results added, {error_count} errors.')
            if errors:
                for error in errors[:5]:  # Show first 5 errors
                    messages.warning(request, error)
            
        except Exception as e:
            messages.error(request, f'Error processing file: {str(e)}')
        
        return redirect('faculty_results')
    
    return redirect('faculty_results')
@login_required
@librarian_required
def librarian_dashboard(request):
    """Librarian dashboard with all library statistics and quick actions"""
    try:
        faculty = Faculty.objects.get(user=request.user)
    except Faculty.DoesNotExist:
        # Create faculty profile if it doesn't exist (for librarian users)
        faculty = Faculty.objects.create(
            user=request.user,
            faculty_name=request.user.get_full_name() or request.user.username,
            department=Department.objects.first(),  # Assign default department
            date_of_joining=timezone.now().date(),
            dob=timezone.now().date(),
            blood_group='O+',
            subjects_hold='Library Management'
        )
    
    # Get current date for calculations
    today = timezone.now().date()
    
    # Statistics
    total_books = Book.objects.count()
    available_books = Book.objects.filter(available_copies__gt=0).count()
    issued_books = BookIssue.objects.filter(return_date__isnull=True).count()
    
    # Overdue books
    overdue_issues = BookIssue.objects.filter(
        return_date__isnull=True,
        due_date__lt=today
    ).select_related('student', 'book')[:10]
    overdue_books = overdue_issues.count()
    
    # Calculate total fines
    from django.db.models import Sum
    total_fines = BookIssue.objects.filter(
        return_date__isnull=True,
        fine_amount__gt=0
    ).aggregate(Sum('fine_amount'))['fine_amount__sum'] or 0
    
    # Recent transactions
    recent_transactions = BookIssue.objects.all().select_related(
        'student', 'book'
    ).order_by('-issue_date')[:10]
    
    # Popular books (most issued)
    from django.db.models import Count
    popular_books = Book.objects.annotate(
        issue_count=Count('bookissue')
    ).order_by('-issue_count')[:5]
    
    # Low stock books (less than 3 copies)
    low_stock_books = Book.objects.filter(available_copies__lt=3)[:5]
    
    # Get today's date for templates
    from datetime import datetime
    current_time = datetime.now()
    
    context = {
        'faculty': faculty,
        'total_books': total_books,
        'available_books': available_books,
        'issued_books': issued_books,
        'overdue_books': overdue_books,
        'overdue_issues': overdue_issues,
        'total_fines': total_fines,
        'recent_transactions': recent_transactions,
        'popular_books': popular_books,
        'low_stock_books': low_stock_books,
        'current_time': current_time,
        'role': 'librarian',
    }
    
    return render(request, 'faculty/librarian_dashboard.html', context)