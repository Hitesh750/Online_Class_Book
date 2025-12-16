from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from datetime import date, timedelta, time, datetime

class User(AbstractUser):
    ROLE_CHOICES = (
        ('student', 'Student'),
        ('teacher', 'Teacher'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    phone = models.CharField(max_length=15, blank=True)
    age = models.PositiveIntegerField(null=True, blank=True)
    subject = models.CharField(max_length=50, blank=True)  # for teachers

    def __str__(self):
        return self.username

class Availability(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': 'teacher'})
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()

    def clean(self):
        tomorrow = date.today() + timedelta(days=1)
        if self.date != tomorrow:
            raise ValidationError("Availability can only be set for the next day.")
        if self.start_time >= self.end_time:
            raise ValidationError("Start time must be before end time.")

    def __str__(self):
        return f"{self.teacher} - {self.date} ({self.start_time} to {self.end_time})"

class Booking(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings', limit_choices_to={'role': 'student'})
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='teacher_bookings', limit_choices_to={'role': 'teacher'})
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()

    def clean(self):
    
        slot_start = datetime.combine(self.date, self.start_time)
        slot_end = slot_start + timedelta(hours=1)
        if self.end_time != slot_end.time():
            raise ValidationError("Booking must be exactly 1 hour.")

        tomorrow = date.today() + timedelta(days=1)
        if self.date != tomorrow:
            raise ValidationError("Bookings can only be made for the next day.")

        # Check availability
        try:
            availability = Availability.objects.get(teacher=self.teacher, date=self.date)
            if not (self.start_time >= availability.start_time and self.end_time <= availability.end_time):
                raise ValidationError("Slot is outside teacher's availability.")
        except Availability.DoesNotExist:
            raise ValidationError("No availability set for this teacher on this date.")

        # Check for overlaps
        overlaps = Booking.objects.filter(
            teacher=self.teacher,
            date=self.date,
        ).filter(
            models.Q(start_time__lt=slot_end.time()) & models.Q(end_time__gt=self.start_time)
        )
        if overlaps.exists():
            raise ValidationError("Slot overlaps with an existing booking.")

    def __str__(self):
        return f"{self.student} booked {self.teacher} on {self.date} ({self.start_time} to {self.end_time})"