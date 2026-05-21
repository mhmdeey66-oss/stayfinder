"""
URL configuration for college_rent project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from .views import home
from django.conf import settings
from django.conf.urls.static import static

from .admin_views import admin_dashboard, admin_login, export_data, toggle_user_status, toggle_property_suspension, resolve_report, add_college

urlpatterns = [
    path('admin/login/', admin_login, name='admin_login'),
    path('admin/analytics/', admin_dashboard, name='admin_dashboard'),
    path('admin/analytics/export/', export_data, name='export_data'),
    path('admin/user/<int:user_id>/toggle/', toggle_user_status, name='toggle_user_status'),
    path('admin/property/<int:property_id>/toggle/', toggle_property_suspension, name='toggle_property_suspension'),
    path('admin/report/<int:report_id>/resolve/', resolve_report, name='resolve_report'),
    path('admin/college/add/', add_college, name='add_college'),
    path('admin/', admin.site.urls),
    path('colleges/', include('colleges.urls')),
    path('properties/', include('properties.urls')),
    path('accounts/', include('django.contrib.auth.urls')),
    path('accounts/', include('accounts.urls')),
    path('bookings/', include('bookings.urls')),
    path('chat/', include('chat.urls')),
    path('pages/', include('pages.urls')),
    path('', home, name='home'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
