from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import models

from .models import Complaint, WorkerProfile


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=30)
    last_name = forms.CharField(max_length=30)
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')


class ComplaintCreateForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ('title', 'description', 'location')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
        }


class OfficerUpdateForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ('assigned_worker', 'status')

    def __init__(self, *args, **kwargs):
        complaint = kwargs.pop('complaint', None)
        super().__init__(*args, **kwargs)
        queryset = User.objects.filter(groups__name='worker', worker_profile__status='APPROVED')
        if complaint:
            queryset = queryset.filter(
                models.Q(worker_profile__category=complaint.category)
                | models.Q(worker_profile__category__isnull=True)
                | models.Q(worker_profile__category='')
            )
        self.fields['assigned_worker'].queryset = queryset.order_by('username')
        self.fields['assigned_worker'].required = False


class WorkerUpdateForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ('status',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        allowed = {'IN_PROGRESS', 'COMPLETED'}
        self.fields['status'].choices = [
            choice for choice in self.fields['status'].choices if choice[0] in allowed
        ]


class FeedbackForm(forms.ModelForm):
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]
    feedback_rating = forms.ChoiceField(choices=RATING_CHOICES)

    class Meta:
        model = Complaint
        fields = ('feedback_rating', 'feedback_comment')
        widgets = {
            'feedback_comment': forms.Textarea(attrs={'rows': 3}),
        }


class WorkerRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    email = forms.EmailField(required=True)
    category = forms.ChoiceField(
        choices=[('', '--- Select Category (Optional) ---')] + list(WorkerProfile._meta.get_field('category').choices),
        required=False,
        help_text='Select your work category if specialized, or leave blank for general assignments.',
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=True)
        category = self.cleaned_data.get('category')
        WorkerProfile.objects.create(user=user, category=category or '', status='PENDING')
        return user


class WorkerApprovalForm(forms.ModelForm):
    class Meta:
        model = WorkerProfile
        fields = ('status', 'rejection_reason')
        widgets = {
            'rejection_reason': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['rejection_reason'].required = False
