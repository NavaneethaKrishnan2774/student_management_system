from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard-redirect/', views.dashboard_redirect, name='dashboard_redirect'),
    
    # Signup URLs
    path('signup/student/', views.signup_student, name='signup_student'),
    path('signup/faculty/', views.signup_faculty, name='signup_faculty'),
    
    # Student URLs
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/attendance/', views.student_attendance, name='student_attendance'),
    path('student/fees/', views.student_fees, name='student_fees'),
    path('student/events/', views.student_events, name='student_events'),
    path('student/library/', views.student_library, name='student_library'),
    path('student/results/', views.student_results, name='student_results'),
    path('student/profile/', views.profile_view, name='profile'),
    
    # Payment processing
    path('process-payment/', views.process_payment, name='process_payment'),
    path('request-book/', views.request_book, name='request_book'),
    path('pay-fine/', views.pay_fine, name='pay_fine'),
    
    # Faculty URLs
    path('faculty/dashboard/', views.faculty_dashboard, name='faculty_dashboard'),
    # Faculty URLs
path('faculty/attendance/', views.faculty_attendance, name='faculty_attendance'),
path('faculty/circulars/', views.faculty_circulars, name='faculty_circulars'),
path('faculty/fee-status/', views.faculty_fee_status, name='faculty_fee_status'),
path('faculty/results/', views.faculty_results, name='faculty_results'),

# Librarian URLs
path('library/add-book/', views.add_book, name='add_book'),
path('library/issue-book/', views.issue_book, name='issue_book'),
path('library/return-book/', views.return_book, name='return_book'),
path('library/manage-fines/', views.manage_fines, name='manage_fines'),
path('library/send-reminder/<int:issue_id>/', views.send_reminder, name='send_reminder'),
path('library/approve-request/<int:request_id>/', views.approve_request, name='approve_request'),
path('library/reject-request/<int:request_id>/', views.reject_request, name='reject_request'),
# Add these for circular management
path('faculty/circulars/edit/<int:circular_id>/', views.edit_circular, name='edit_circular'),
path('faculty/circulars/delete/<int:circular_id>/', views.delete_circular, name='delete_circular'),

# Statistics and reports
path('faculty/attendance/report/', views.attendance_report, name='attendance_report'),
path('faculty/export/attendance/', views.export_attendance, name='export_attendance'),
path('faculty/export/fees/', views.export_fees, name='export_fees'),
 path('faculty/results/', views.faculty_results, name='faculty_results'),
    path('faculty/bulk-upload-results/', views.bulk_upload_results, name='bulk_upload_results'),  # ADD THIS LINE
    path('faculty/result/<int:result_id>/', views.view_result, name='view_result'),
    path('faculty/result/edit/<int:result_id>/', views.edit_result, name='edit_result'),
    path('faculty/result/delete/<int:result_id>/', views.delete_result, name='delete_result'),
    path('faculty/result/download/<int:result_id>/', views.download_result, name='download_result'),
    
    # Attendance URLs
    path('faculty/attendance/', views.faculty_attendance, name='faculty_attendance'),
    # Librarian URLs
path('library/dashboard/', views.librarian_dashboard, name='librarian_dashboard'),
path('library/add-book/', views.add_book, name='add_book'),
path('library/issue-book/', views.issue_book, name='issue_book'),
path('library/return-book/', views.return_book, name='return_book'),
path('library/manage-fines/', views.manage_fines, name='manage_fines'),
path('library/search-books/', views.search_books, name='search_books'),
path('library/export-fines/', views.export_fines, name='export_fines'),
path('library/send-reminder/<int:issue_id>/', views.send_reminder, name='send_reminder'),
]