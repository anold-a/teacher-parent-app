from django.db import models
from django.contrib.auth.models import AbstractUser
import os
from datetime import timedelta
from django.utils import timezone

class Classroom(models.Model):                      
    level = models.CharField(max_length=30)         
    stream = models.CharField(max_length=30)        

    class Meta:
        db_table = 'classrooms'
        unique_together = ('level', 'stream')
        ordering = ['level', 'stream']

    def __str__(self):
        return f'{self.level} {self.stream}'
class User(AbstractUser):
    ROLE_CHOICES = [
        ('parent', 'Parent'),
        ('teacher', 'Teacher')
    ]
    
    
    email = models.EmailField(blank=True,null=True)
    role = models.CharField(max_length=7, choices=ROLE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    parent_to = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    classroom = models.ForeignKey(                 
        Classroom, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='teachers',
    )

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.username

    @property
    def is_online(self):
        return bool(self.last_seen) and timezone.now() - self.last_seen < timedelta(minutes=5)

class Student(models.Model):                        
    name = models.CharField(max_length=100)
    classroom = models.ForeignKey(Classroom, on_delete=models.PROTECT, related_name='students')
    parent = models.ForeignKey(User, on_delete=models.CASCADE, related_name='children')

    class Meta:
        db_table = 'students'

    def __str__(self):
        return f'{self.name} ({self.classroom})'

class Message(models.Model):
    sender = models.ForeignKey(User, related_name='sent_messages', on_delete=models.CASCADE)
    receiver = models.ForeignKey(User, related_name='received_messages', on_delete=models.CASCADE)
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    reply_to = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='replies')
    is_read = models.BooleanField(default=False)
    attachment = models.FileField(upload_to='message_files/', blank=True)


    class Meta:
        db_table = 'messages'  

    def __str__(self):
        return f"From {self.sender.username} to {self.receiver.username}"

    @property
    def filename(self):
        return os.path.basename(self.attachment.name) if self.attachment else ''



class ProgressUpdate(models.Model):
    student_name = models.CharField(max_length=100)
    update_text = models.TextField()
    teacher = models.ForeignKey(User, related_name='teacher_updates', on_delete=models.CASCADE)
    parent = models.ForeignKey(User, related_name='parent_updates', on_delete=models.CASCADE)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'progress_updates'  

    def __str__(self):
        return f"Progress update for {self.student_name}"



class Meeting(models.Model):
    teacher = models.ForeignKey(User, related_name='teacher_meetings', on_delete=models.CASCADE)
    parent = models.ForeignKey(User, related_name='parent_meetings', on_delete=models.CASCADE)
    meeting_date = models.DateTimeField()
    agenda = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'meetings'  

    def __str__(self):
        return f"Meeting between {self.teacher.username} and {self.parent.username} on {self.meeting_date}"


class UserProfile(models.Model):
    name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15) 

    def __str__(self):
        return self.name