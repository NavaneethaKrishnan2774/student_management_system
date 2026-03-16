from django.core.management.base import BaseCommand
from student_app.models import Department, User, Student, Faculty
from django.utils import timezone
from datetime import date

class Command(BaseCommand):
    help = 'Initialize database with sample data'
    
    def handle(self, *args, **kwargs):
        # Create departments
        depts = [
            {'name': 'Computer Science', 'code': 'CS'},
            {'name': 'Electronics', 'code': 'EC'},
            {'name': 'Mechanical', 'code': 'ME'},
            {'name': 'Civil', 'code': 'CE'},
            {'name': 'Electrical', 'code': 'EE'},
        ]
        
        for dept in depts:
            Department.objects.get_or_create(name=dept['name'], code=dept['code'])
        
        self.stdout.write(self.style.SUCCESS('Successfully initialized data'))