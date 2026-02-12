from django.contrib import messages
from django.contrib.auth import login, logout as auth_logout
from django.contrib.auth.models import Group, User
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .decorators import get_user_role, has_role, role_required
from .forms import (
    ComplaintCreateForm,
    FeedbackForm,
    OfficerUpdateForm,
    RegistrationForm,
    WorkerRegistrationForm,
    WorkerApprovalForm,
    WorkerUpdateForm,
)
from .models import Complaint, WorkerProfile
from .services import auto_assign_worker, detect_category, detect_priority, find_duplicate


def home(request):
    return render(request, 'grievance/home.html')


def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            group, _ = Group.objects.get_or_create(name='citizen')
            group.user_set.add(user)
            login(request, user)
            messages.success(request, 'Account created. You can file a complaint now.')
            return redirect('grievance:dashboard')
    else:
        form = RegistrationForm()
    return render(request, 'grievance/signup.html', {'form': form})


def worker_register(request):
    if request.method == 'POST':
        form = WorkerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            group, _ = Group.objects.get_or_create(name='worker')
            group.user_set.add(user)
            messages.success(
                request,
                'Application submitted! Please wait for officer approval.'
            )
            return redirect('grievance:home')
    else:
        form = WorkerRegistrationForm()
    return render(request, 'grievance/worker_register.html', {'form': form})


def dashboard(request):
    if not request.user.is_authenticated:
        return redirect('login')
    role = get_user_role(request.user)
    if role == 'officer':
        return redirect('grievance:officer_dashboard')
    if role == 'worker':
        return redirect('grievance:worker_dashboard')
    if role == 'citizen':
        return redirect('grievance:citizen_dashboard')
    return render(request, 'grievance/access_denied.html', status=403)


@role_required('citizen')
def citizen_dashboard(request):
    complaints = Complaint.objects.filter(citizen=request.user).order_by('-created_at')
    return render(
        request,
        'grievance/dashboard_citizen.html',
        {'complaints': complaints},
    )


@role_required('officer')
def officer_dashboard(request):
    complaints = Complaint.objects.select_related('citizen', 'assigned_worker').order_by(
        '-created_at'
    )
    return render(
        request,
        'grievance/dashboard_officer.html',
        {'complaints': complaints},
    )


@role_required('officer')
def worker_applications(request):
    pending_applications = WorkerProfile.objects.filter(status='PENDING').select_related('user').order_by('-applied_at')
    approved_workers = WorkerProfile.objects.filter(status='APPROVED').select_related('user').order_by('-approved_at')
    rejected_workers = WorkerProfile.objects.filter(status='REJECTED').select_related('user').order_by('-approved_at')
    
    context = {
        'pending_applications': pending_applications,
        'approved_workers': approved_workers,
        'rejected_workers': rejected_workers,
    }
    return render(request, 'grievance/worker_applications.html', context)


@role_required('worker')
def worker_dashboard(request):
    complaints = Complaint.objects.filter(assigned_worker=request.user).order_by('-created_at')
    return render(
        request,
        'grievance/dashboard_worker.html',
        {'complaints': complaints},
    )


@role_required('citizen')
def complaint_create(request):
    if request.method == 'POST':
        form = ComplaintCreateForm(request.POST)
        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.citizen = request.user
            combined_text = f'{complaint.title} {complaint.description}'
            complaint.category = detect_category(combined_text)
            complaint.priority = detect_priority(complaint.category, combined_text)
            duplicate = find_duplicate(complaint.category, complaint.location, complaint.title)
            if duplicate:
                complaint.status = 'DUPLICATE'
                complaint.duplicate_of = duplicate
            complaint.save()
            if not duplicate:
                auto_assign_worker(complaint)
            messages.success(
                request,
                'Complaint submitted. Your ID is %s.' % complaint.complaint_id,
            )
            return redirect('grievance:complaint_detail', pk=complaint.pk)
    else:
        form = ComplaintCreateForm()
    return render(request, 'grievance/complaint_form.html', {'form': form})


def complaint_detail(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    can_view = (
        complaint.citizen == request.user
        or complaint.assigned_worker == request.user
        or has_role(request.user, 'officer')
        or request.user.is_superuser
    )
    if not can_view:
        return render(request, 'grievance/access_denied.html', status=403)
    return render(request, 'grievance/complaint_detail.html', {'complaint': complaint})


def complaint_update(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    if has_role(request.user, 'officer') or request.user.is_superuser:
        form_class = OfficerUpdateForm
    elif complaint.assigned_worker == request.user:
        form_class = WorkerUpdateForm
    else:
        return render(request, 'grievance/access_denied.html', status=403)

    form_kwargs = {'instance': complaint}
    if form_class is OfficerUpdateForm:
        form_kwargs['complaint'] = complaint

    if request.method == 'POST':
        form = form_class(request.POST, **form_kwargs)
        if form.is_valid():
            form.save()
            messages.success(request, 'Complaint updated.')
            return redirect('grievance:complaint_detail', pk=complaint.pk)
    else:
        form = form_class(**form_kwargs)
    return render(request, 'grievance/complaint_update.html', {'form': form, 'complaint': complaint})


@role_required('citizen')
def feedback(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk, citizen=request.user)
    if complaint.status != 'RESOLVED':
        messages.info(request, 'Feedback is available after resolution.')
        return redirect('grievance:complaint_detail', pk=complaint.pk)
    if complaint.feedback_rating:
        messages.info(request, 'Feedback already submitted.')
        return redirect('grievance:complaint_detail', pk=complaint.pk)

    if request.method == 'POST':
        form = FeedbackForm(request.POST, instance=complaint)
        if form.is_valid():
            complaint.feedback_rating = int(form.cleaned_data['feedback_rating'])
            complaint.feedback_comment = form.cleaned_data.get('feedback_comment', '')
            complaint.save(update_fields=['feedback_rating', 'feedback_comment'])
            messages.success(request, 'Thanks for the feedback.')
            return redirect('grievance:complaint_detail', pk=complaint.pk)
    else:
        form = FeedbackForm(instance=complaint)
    return render(request, 'grievance/feedback_form.html', {'form': form, 'complaint': complaint})


def access_denied(request):
    return render(request, 'grievance/access_denied.html', status=403)


@require_POST
def logout_view(request):
    auth_logout(request)
    return redirect('home')


@role_required('officer')
def approve_worker(request, worker_id):
    worker_profile = get_object_or_404(WorkerProfile, pk=worker_id)
    if request.method == 'POST':
        form = WorkerApprovalForm(request.POST, instance=worker_profile)
        if form.is_valid():
            status = form.cleaned_data['status']
            if status == 'APPROVED':
                worker_profile.status = 'APPROVED'
                worker_profile.approved_at = timezone.now()
                worker_profile.rejection_reason = ''
                worker_profile.save()
                messages.success(request, f'Worker {worker_profile.user.username} approved!')
            elif status == 'REJECTED':
                worker_profile.status = 'REJECTED'
                worker_profile.approved_at = timezone.now()
                worker_profile.rejection_reason = form.cleaned_data.get('rejection_reason', '')
                worker_profile.save()
                messages.warning(request, f'Worker {worker_profile.user.username} rejected.')
            return redirect('grievance:worker_applications')
    else:
        form = WorkerApprovalForm(instance=worker_profile)
    
    return render(
        request,
        'grievance/approve_worker.html',
        {'form': form, 'worker_profile': worker_profile}
    )
