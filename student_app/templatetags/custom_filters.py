from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Get an item from a dictionary using the key"""
    try:
        if dictionary and key:
            return dictionary.get(key)
        return None
    except (AttributeError, TypeError):
        return None

@register.filter
def get_attendance_percentage(attendance_dict, student_id):
    """Get attendance percentage for a student"""
    try:
        if attendance_dict and student_id:
            student_data = attendance_dict.get(student_id)
            if student_data and 'percentage' in student_data:
                return student_data['percentage']
        return 0
    except (AttributeError, TypeError):
        return 0

@register.filter
def multiply(value, arg):
    """Multiply two values"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def divide(value, arg):
    """Divide two values"""
    try:
        if float(arg) != 0:
            return float(value) / float(arg)
        return 0
    except (ValueError, TypeError, ZeroDivisionError):
        return 0

@register.filter
def subtract(value, arg):
    """Subtract arg from value"""
    try:
        return float(value) - float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def add(value, arg):
    """Add arg to value"""
    try:
        return float(value) + float(arg)
    except (ValueError, TypeError):
        return 0