from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import Classroom, Message, Meeting, ProgressUpdate, Student

User = get_user_model()


class AdminUserCreationForm(UserCreationForm):
    role = forms.ChoiceField(
        choices=[('', 'Select a role'), ('parent', 'Parent'), ('teacher', 'Teacher')]
    )
    classroom = forms.ModelChoiceField(
        queryset=Classroom.objects.all(), required=False,
        label='Class and stream', empty_label='Select class and stream',
    )
    student_name = forms.CharField(
        max_length=100, required=False, label="Student's full name"
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('role', 'username', 'first_name', 'last_name', 'email')

    field_order = ['role', 'username', 'first_name', 'last_name',
                   'classroom', 'student_name', 'email', 'password1', 'password2']

    def clean(self):
        data = super().clean()
        role = data.get('role')
        if role in ('teacher', 'parent') and not data.get('classroom'):
            self.add_error('classroom', 'Choose a class and stream.')
        if role == 'parent' and not (data.get('student_name') or '').strip():
            self.add_error('student_name', "Enter the student's name.")
        return data

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data['role']
        if user.role == 'teacher':
            user.classroom = self.cleaned_data['classroom']
        user.save()
        if user.role == 'parent':
            Student.objects.create(
                name=self.cleaned_data['student_name'].strip(),
                classroom=self.cleaned_data['classroom'],
                parent=user,
            )
        return user


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['receiver', 'content']
        widgets = {
            'content': forms.Textarea(
                attrs={'placeholder': 'Type your message here...', 'rows': 4}
            ),
        }


class ProgressUpdateForm(forms.ModelForm):
    class Meta:
        model = ProgressUpdate
        fields = ['student_name', 'update_text', 'parent']
        widgets = {
            'update_text': forms.Textarea(
                attrs={'placeholder': 'Enter progress update...', 'rows': 4}
            ),
        }


class MeetingForm(forms.ModelForm):
    class Meta:
        model = Meeting
        fields = ['parent', 'meeting_date', 'agenda']
        widgets = {
            'agenda': forms.Textarea(
                attrs={'placeholder': 'Enter agenda for the meeting...', 'rows': 4}
            ),
        }