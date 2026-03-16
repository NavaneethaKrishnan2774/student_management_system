from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
import datetime

class User(AbstractUser):
    ROLE_CHOICES = (
        ('student', 'Student'),
        ('faculty', 'Faculty'),
        ('librarian', 'Librarian'),
        ('hod', 'Head of Department'),
        ('warden', 'Hostel Warden'),
    )
    
    mobile_number = models.CharField(max_length=15, unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    profile_pic = models.ImageField(upload_to='profile_pics/', null=True, blank=True)
    email = models.EmailField(unique=True)
    
    # Make mobile_number as the username field for authentication
    USERNAME_FIELD = 'mobile_number'
    REQUIRED_FIELDS = ['username', 'email']  # username is still required for AbstractUser
    
    def __str__(self):
        return f"{self.get_full_name()} - {self.mobile_number}"

class Department(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, unique=True)
    
    def __str__(self):
        return self.name

class Student(models.Model):
    MODE_CHOICES = (
        ('hostel', 'Hostel'),
        ('dayscholar', 'Day Scholar'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    reg_number = models.CharField(max_length=20, unique=True)
    student_name = models.CharField(max_length=100)
    dob = models.DateField()
    year_of_studying = models.IntegerField()
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True)
    blood_group = models.CharField(max_length=5)
    mode_of_student = models.CharField(max_length=20, choices=MODE_CHOICES)
    
    def __str__(self):
        return f"{self.student_name} - {self.reg_number}"

class Faculty(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    faculty_name = models.CharField(max_length=100)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True)
    date_of_joining = models.DateField()
    dob = models.DateField()
    blood_group = models.CharField(max_length=5)
    subjects_hold = models.TextField()  # Comma-separated subjects
    
    def __str__(self):
        return f"{self.faculty_name} - {self.department}"

class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    date = models.DateField(default=timezone.now)
    subject = models.CharField(max_length=100)
    status = models.BooleanField(default=False)  # True = Present, False = Absent
    marked_by = models.ForeignKey(Faculty, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        unique_together = ['student', 'date', 'subject']
    
    def __str__(self):
        return f"{self.student.student_name} - {self.subject} - {self.date}"

class Fee(models.Model):
    FEE_TYPE_CHOICES = (
        ('college', 'College Fee'),
        ('bus', 'Bus Fee'),
        ('hostel', 'Hostel Fee'),
        ('exam', 'Exam Fee'),
    )
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    fee_type = models.CharField(max_length=20, choices=FEE_TYPE_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    paid = models.BooleanField(default=False)
    payment_date = models.DateField(null=True, blank=True)
    transaction_id = models.CharField(max_length=100, null=True, blank=True)
    
    def __str__(self):
        return f"{self.student.student_name} - {self.get_fee_type_display()} - ₹{self.amount}"

class Event(models.Model):
    event_name = models.CharField(max_length=200)
    description = models.TextField()
    event_date = models.DateField()
    registration_deadline = models.DateField()
    venue = models.CharField(max_length=200)
    max_participants = models.IntegerField(null=True, blank=True)
    
    def __str__(self):
        return self.event_name

class EventRegistration(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    registration_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['student', 'event']
    
    def __str__(self):
        return f"{self.student.student_name} - {self.event.event_name}"

class Book(models.Model):
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=100)
    isbn = models.CharField(max_length=20, unique=True)
    publisher = models.CharField(max_length=100)
    publication_year = models.IntegerField()
    total_copies = models.IntegerField(default=1)
    available_copies = models.IntegerField(default=1)
    
    def __str__(self):
        return self.title

class BookIssue(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='book_issues')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='issues')
    issue_date = models.DateField(auto_now_add=True)
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    fine_amount = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    
    def __str__(self):
        return f"{self.student.student_name} - {self.book.title}"
    
    def calculate_fine(self):
        if not self.return_date and self.due_date < date.today():
            days_overdue = (date.today() - self.due_date).days
            self.fine_amount = days_overdue * 10
            self.save()
    
    def calculate_fine(self):
        if not self.return_date and timezone.now().date() > self.due_date:
            days_overdue = (timezone.now().date() - self.due_date).days
            self.fine_amount = days_overdue * 10  # ₹10 per day fine
            self.save()
    
    def __str__(self):
        return f"{self.student.student_name} - {self.book.title}"

class Circular(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    file = models.FileField(upload_to='circulars/', null=True, blank=True)
    posted_by = models.ForeignKey(Faculty, on_delete=models.SET_NULL, null=True)
    posted_date = models.DateTimeField(auto_now_add=True)
    target_department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    target_year = models.IntegerField(null=True, blank=True)
    
    def __str__(self):
        return self.title

class ExamResult(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    semester = models.IntegerField()
    exam_type = models.CharField(max_length=50)  # Mid-term, Final, Supplementary
    subject_results = models.JSONField()  # Store subject-wise marks as JSON
    total_marks = models.DecimalField(max_digits=6, decimal_places=2)
    percentage = models.DecimalField(max_digits=5, decimal_places=2)
    grade = models.CharField(max_length=2)
    sgpa = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    cgpa = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    result_date = models.DateField()
    viewed_at = models.DateTimeField(null=True, blank=True)
    is_published = models.BooleanField(default=False)
    result_pdf = models.FileField(upload_to='results/', null=True, blank=True)
    
    class Meta:
        unique_together = ['student', 'semester', 'exam_type']
    
    def save(self, *args, **kwargs):
        if not self.viewed_at:
            self.viewed_at = timezone.now()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.student.student_name} - Sem {self.semester} - {self.percentage}%"

class FacultyAttendance(models.Model):
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE)
    date = models.DateField(default=timezone.now)
    status = models.BooleanField(default=False)  # True = Present, False = Absent
    marked_by = models.ForeignKey(Faculty, on_delete=models.SET_NULL, null=True, related_name='marked_attendance')
    
    class Meta:
        unique_together = ['faculty', 'date']
    
    def __str__(self):
        return f"{self.faculty.faculty_name} - {self.date} - {'Present' if self.status else 'Absent'}"

class HostelRoom(models.Model):
    room_number = models.CharField(max_length=10, unique=True)
    capacity = models.IntegerField(default=2)
    current_occupancy = models.IntegerField(default=0)
    
    def __str__(self):
        return f"Room {self.room_number}"

class HostelAllocation(models.Model):
    student = models.OneToOneField(Student, on_delete=models.CASCADE)
    room = models.ForeignKey(HostelRoom, on_delete=models.SET_NULL, null=True)
    allocated_date = models.DateField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.student.student_name} - Room {self.room.room_number}"

class Complaint(models.Model):
    COMPLAINT_TYPES = (
        ('hostel', 'Hostel'),
        ('academic', 'Academic'),
        ('library', 'Library'),
        ('other', 'Other'),
    )
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    complaint_type = models.CharField(max_length=20, choices=COMPLAINT_TYPES)
    description = models.TextField()
    filed_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='Pending')  # Pending, In Progress, Resolved
    resolution = models.TextField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.student.student_name} - {self.complaint_type} - {self.status}"
    
class BookRequest(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    purpose = models.TextField(blank=True)
    request_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='pending')  # pending, approved, rejected
    
    def __str__(self):
        return f"{self.student.student_name} - {self.book.title}"