from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = 'grievance'

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('signup/', views.register, name='signup'),
    path('register/', views.register, name='register'),
    path('register/worker/', views.worker_register, name='worker_register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('citizen/', views.citizen_dashboard, name='citizen_dashboard'),
    path('officer/', views.officer_dashboard, name='officer_dashboard'),
    path('worker/', views.worker_dashboard, name='worker_dashboard'),
    path('worker-applications/', views.worker_applications, name='worker_applications'),
    path('worker-applications/<int:worker_id>/approve/', views.approve_worker, name='approve_worker'),
    path('complaints/new/', views.complaint_create, name='complaint_create'),
    path('complaints/<int:pk>/', views.complaint_detail, name='complaint_detail'),
    path('complaints/<int:pk>/update/', views.complaint_update, name='complaint_update'),
    path('complaints/<int:pk>/feedback/', views.feedback, name='feedback'),
    path('denied/', views.access_denied, name='access_denied'),
]
