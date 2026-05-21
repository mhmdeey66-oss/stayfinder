import csv
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from bookings.models import Booking

# "Accepted" analytics/export should include progressed states too.
ACCEPTED_LIKE_STATUSES = ['ACCEPTED', 'PAID', 'COMPLETED', 'EXTENDED']

@staff_member_required
def admin_dashboard(request):
    from django.contrib.auth.models import User
    from properties.models import Property, PropertyReport
    from colleges.models import College
    
    # --- Analytics Section ---
    now = timezone.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=now.weekday())
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    stats = {
        'total': {
            'daily': Booking.objects.filter(created_at__gte=today_start).count(),
            'weekly': Booking.objects.filter(created_at__gte=week_start).count(),
            'monthly': Booking.objects.filter(created_at__gte=month_start).count(),
            'all_time': Booking.objects.count(),
        },
        'accepted': {
            'daily': Booking.objects.filter(status__in=ACCEPTED_LIKE_STATUSES, updated_at__gte=today_start).count(),
            'weekly': Booking.objects.filter(status__in=ACCEPTED_LIKE_STATUSES, updated_at__gte=week_start).count(),
            'monthly': Booking.objects.filter(status__in=ACCEPTED_LIKE_STATUSES, updated_at__gte=month_start).count(),
            'all_time': Booking.objects.filter(status__in=ACCEPTED_LIKE_STATUSES).count(),
        }
    }

    # --- Management Section ---
    users = User.objects.all().order_by('-date_joined')
    properties = Property.objects.annotate(report_count=Count('reports')).order_by('-created_at')
    reports = PropertyReport.objects.all().select_related('property__owner__profile', 'reporter').order_by('-created_at')
    colleges = College.objects.all().order_by('name')
    
    # Process emails for display
    for u in users:
        u.short_email = u.email.split('@')[0] if u.email else u.username
    for r in reports:
        r.reporter.short_email = r.reporter.email.split('@')[0] if r.reporter.email else r.reporter.username

    context = {
        'stats': stats,
        'users': users,
        'properties': properties,
        'reports': reports,
        'colleges': colleges,
        'active_tab': request.GET.get('tab', 'overview')
    }

    return render(request, 'admin/admin_dashboard.html', context)

def admin_login(request):
    """
    Dedicated Login for Administrators
    """
    from django.contrib.auth import authenticate, login
    from django.contrib.auth.forms import AuthenticationForm
    from django.contrib import messages

    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect('admin_dashboard')
        return redirect('home')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None and user.is_superuser:
                login(request, user)
                messages.success(request, f"Welcome back, Admin {user.username}!")
                return redirect('admin_dashboard')
            else:
                messages.error(request, "Access denied. This login is for administrators only.")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    
    return render(request, 'admin/admin_login.html', {'form': form})

@staff_member_required
def toggle_user_status(request, user_id):
    from django.contrib.auth.models import User
    from django.contrib import messages
    user = User.objects.get(id=user_id)
    if user.is_superuser:
        messages.error(request, "Cannot deactivate a superuser.")
    else:
        user.is_active = not user.is_active
        user.save()
        status = "activated" if user.is_active else "deactivated"
        messages.success(request, f"User {user.username} has been {status}.")
    return redirect(f"{reverse('admin_dashboard')}?tab=users")

@staff_member_required
def toggle_property_suspension(request, property_id):
    from properties.models import Property
    from django.contrib import messages
    property = Property.objects.get(id=property_id)
    property.is_suspended = not property.is_suspended
    property.save()
    status = "suspended" if property.is_suspended else "restored"
    messages.success(request, f"Property '{property.title}' has been {status}.")
    return redirect(f"{reverse('admin_dashboard')}?tab=properties")

@staff_member_required
def resolve_report(request, report_id):
    from properties.models import PropertyReport
    from django.contrib import messages
    report = PropertyReport.objects.get(id=report_id)
    
    if request.method == 'POST':
        remark = request.POST.get('admin_remark')
        feedback = request.POST.get('admin_feedback')
        
        report.admin_remark = remark
        report.admin_feedback = feedback
        report.is_reviewed = True
        report.save()
        messages.success(request, f"Report #{report.id} has been reviewed and reporter has been notified.")
        
    return redirect(f"{reverse('admin_dashboard')}?tab=reports")

@staff_member_required
def export_data(request):
    """
    Enhanced Export: Supports CSV/PDF, Periodic filtering, and multiple data types
    """
    import io
    from xhtml2pdf import pisa
    from django.template.loader import get_template
    from properties.models import PropertyReport

    export_type = request.GET.get('type', 'requests')
    period = request.GET.get('period', 'all_time')
    export_format = request.GET.get('format', 'csv')

    now = timezone.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    
    if period == 'weekly':
        start_date = today_start - timedelta(days=now.weekday())
    elif period == 'monthly':
        start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    else:
        start_date = None

    # Determine Data and Headers
    data = []
    headers = []
    title = ""

    if export_type == 'reports':
        title = "Fraud/Property Reports"
        headers = ['ID', 'Property', 'Reporter', 'Reason', 'Description', 'Date', 'Status']
        queryset = PropertyReport.objects.all().select_related('property', 'reporter')
        if start_date:
            queryset = queryset.filter(created_at__gte=start_date)
        
        for r in queryset:
            data.append([
                r.id,
                r.property.title,
                r.reporter.email.split('@')[0] if r.reporter.email else r.reporter.username,
                r.get_reason_display(),
                r.description,
                r.created_at.strftime("%Y-%m-%d"),
                "Reviewed" if r.is_reviewed else "Pending"
            ])
    else:
        # Bookings (Total or Accepted)
        title = "Accepted Bookings" if export_type == 'accepted' else "Total Bookings/Requests"
        headers = ['ID', 'Property', 'User', 'Status', 'Date', 'Phone', 'Duration']
        queryset = Booking.objects.all().select_related('rental_property', 'user')
        if export_type == 'accepted':
            queryset = queryset.filter(status__in=ACCEPTED_LIKE_STATUSES)
        if start_date:
            queryset = queryset.filter(created_at__gte=start_date)

        for b in queryset:
            data.append([
                b.id,
                b.rental_property.title,
                b.user.email.split('@')[0] if b.user.email else b.user.username,
                b.status,
                b.created_at.strftime("%Y-%m-%d"),
                b.phone_number or "-",
                f"{b.duration_months} mo"
            ])

    # --- CSV Export ---
    if export_format == 'csv':
        response = HttpResponse(content_type='text/csv')
        filename = f"{export_type}_{period}_{now.strftime('%Y%m%d')}.csv"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response)
        writer.writerow(headers)
        writer.writerows(data)
        return response

    # --- PDF Export ---
    else:
        template = get_template('admin/export_template.html')
        html = template.render({
            'title': title,
            'period': period,
            'headers': headers,
            'data': data,
            'now': now
        })
        
        result = io.BytesIO()
        pdf = pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), result)
        
        if not pdf.err:
            filename = f"{export_type}_{period}_{now.strftime('%Y%m%d')}.pdf"
            response = HttpResponse(result.getvalue(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        
        return HttpResponse("Error generating PDF", status=500)


@staff_member_required
def add_college(request):
    """
    Handle adding a new college from the admin dashboard
    """
    from colleges.forms import CollegeForm
    from django.contrib import messages

    if request.method == 'POST':
        form = CollegeForm(request.POST)
        if form.is_valid():
            college = form.save()
            messages.success(request, f"College '{college.name}' added successfully.")
            return redirect(f"{reverse('admin_dashboard')}?tab=colleges")
        else:
            messages.error(request, "Error adding college. Please check the form.")
    
    # If GET, just redirect back (or show a separate page, but we'll use a modal in dashboard)
    return redirect(f"{reverse('admin_dashboard')}?tab=colleges")
