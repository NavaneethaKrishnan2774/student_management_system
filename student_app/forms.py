from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import *
from django.utils import timezone

class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('mobile_number', 'email', 'first_name', 'last_name', 'role')

class LoginForm(AuthenticationForm):
    username = forms.CharField(label='Mobile Number', widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Mobile Number'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter Password'}))
    
    class Meta:
        fields = ['username', 'password']

class StudentSignUpForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    
    class Meta:
        model = Student
        fields = ['reg_number', 'student_name', 'dob', 'year_of_studying', 'department', 'blood_group', 'mode_of_student']
        widgets = {
            'dob': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'reg_number': forms.TextInput(attrs={'class': 'form-control'}),
            'student_name': forms.TextInput(attrs={'class': 'form-control'}),
            'year_of_studying': forms.NumberInput(attrs={'class': 'form-control'}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'blood_group': forms.TextInput(attrs={'class': 'form-control'}),
            'mode_of_student': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords don't match")
        
        return cleaned_data

class FacultySignUpForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    
    class Meta:
        model = Faculty
        fields = ['faculty_name', 'department', 'date_of_joining', 'dob', 'blood_group', 'subjects_hold']
        widgets = {
            'dob': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'date_of_joining': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'faculty_name': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'blood_group': forms.TextInput(attrs={'class': 'form-control'}),
            'subjects_hold': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords don't match")
        
        return cleaned_data

class AttendanceForm(forms.Form):
    date = forms.DateField(initial=timezone.now, widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}))
    subject = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control'}))

class FeePaymentForm(forms.Form):
    fee_id = forms.IntegerField(widget=forms.HiddenInput())
    payment_method = forms.ChoiceField(choices=[('online', 'Online'), ('cash', 'Cash')], widget=forms.Select(attrs={'class': 'form-control'}))

class BookIssueForm(forms.ModelForm):
    class Meta:
        model = BookIssue
        fields = ['student', 'book']
        widgets = {
            'student': forms.Select(attrs={'class': 'form-control'}),
            'book': forms.Select(attrs={'class': 'form-control'}),
        }

class CircularForm(forms.ModelForm):
    class Meta:
        model = Circular
        fields = ['title', 'description', 'file', 'target_department', 'target_year']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'target_department': forms.Select(attrs={'class': 'form-control'}),
            'target_year': forms.NumberInput(attrs={'class': 'form-control'}),
        }

class ExamResultForm(forms.ModelForm):
    class Meta:
        model = ExamResult
        fields = ['student', 'semester', 'exam_type', 'subject_results', 'total_marks', 'percentage', 'grade', 'sgpa', 'cgpa', 'result_date', 'result_pdf']
        widgets = {
            'student': forms.Select(attrs={'class': 'form-control'}),
            'semester': forms.NumberInput(attrs={'class': 'form-control'}),
            'exam_type': forms.TextInput(attrs={'class': 'form-control'}),
            'subject_results': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'total_marks': forms.NumberInput(attrs={'class': 'form-control'}),
            'percentage': forms.NumberInput(attrs={'class': 'form-control'}),
            'grade': forms.TextInput(attrs={'class': 'form-control'}),
            'sgpa': forms.NumberInput(attrs={'class': 'form-control'}),
            'cgpa': forms.NumberInput(attrs={'class': 'form-control'}),
            'result_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'result_pdf': forms.FileInput(attrs={'class': 'form-control'}),
        }