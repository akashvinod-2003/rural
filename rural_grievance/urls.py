from django.contrib import admin
from django.urls import path, include
from grievance import views as grievance_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', grievance_views.home, name='home'),
    path('', include('grievance.urls')),
]
