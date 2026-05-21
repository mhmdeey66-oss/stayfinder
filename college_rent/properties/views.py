from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from colleges.models import College
from .models import Property
from bookings.models import Booking
import math


def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculate distance between two latitude/longitude points in KM
    """
    R = 6371  # Earth radius in kilometers

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = math.sin(dlat / 2) ** 2 + \
        math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def property_list(request, college_id):
    """
    Show properties within 2 KM of selected college
    """
    college = get_object_or_404(College, id=college_id)

    all_properties = Property.objects.filter(
        college=college
    )

    nearby_properties = []

    for prop in all_properties:
        # 🔄 Auto-update availability based on booking expiration
        prop.update_availability()

        distance = calculate_distance(
            college.latitude,
            college.longitude,
            prop.latitude,
            prop.longitude
        )

        if distance <= 2:  # 2 KM radius
            prop.distance = round(distance, 2)
            nearby_properties.append(prop)

    return render(request, 'properties/property_list.html', {
        'college': college,
        'properties': nearby_properties
    })


def property_detail(request, property_id):
    """
    Show detailed information about a single property
    """
    property = get_object_or_404(Property, id=property_id)
    
    # 🔄 Auto-update availability based on booking expiration
    property.update_availability()

    accepted_booking = None
    owner_profile = None
    
    if request.user.is_authenticated:
        # Check if the current user has an ACCEPTED or PAID booking for this property
        accepted_booking = Booking.objects.filter(
            rental_property=property, 
            user=request.user, 
            status__in=['ACCEPTED', 'PAID']
        ).first()
        
        if accepted_booking:
            # Ensure owner profile exists
            from accounts.models import Profile
            owner_profile, _ = Profile.objects.get_or_create(user=property.owner)

    return render(request, 'properties/property_detail.html', {
        'property': property,
        'accepted_booking': accepted_booking,
        'owner_profile': owner_profile
    })


@login_required
def manage_properties(request):
    """
    List properties owned by the current user
    """
    properties = Property.objects.filter(owner=request.user)
    return render(request, 'properties/manage_properties.html', {
        'properties': properties
    })


@login_required
def add_property(request):
    """
    Form to add a new property
    """
    from .forms import PropertyForm, PropertyImageForm
    
    if request.method == 'POST':
        form = PropertyForm(request.POST)
        image_form = PropertyImageForm(request.POST, request.FILES)
        
        if form.is_valid():
            property = form.save(commit=False)
            property.owner = request.user
            property.available_spaces = property.total_spaces
            property.save()
            
            # Save amenities
            form.save_m2m()
            
            # Handle multiple images
            files = request.FILES.getlist('image')
            for f in files:
                from .models import PropertyImage
                PropertyImage.objects.create(property=property, image=f)
                
            messages.success(request, 'Property added successfully!')
            return redirect('manage_properties')
    else:
        form = PropertyForm()
        image_form = PropertyImageForm()
        
    return render(request, 'properties/add_property.html', {
        'form': form,
        'image_form': image_form
    })


@login_required
def property_bookings(request, property_id):
    """
    List bookings/requests for a property managed by the owner
    """
    # Fetch property by ID first
    property = get_object_or_404(Property, id=property_id)
    
    # Authorization: Owner or Superuser only
    if not request.user.is_superuser and property.owner != request.user:
        messages.error(request, "Access denied. You can only view bookings for your own properties.")
        return redirect('manage_properties')

    bookings = Booking.objects.filter(rental_property=property).order_by('-created_at')
    
    return render(request, 'properties/property_bookings.html', {
        'property': property,
        'bookings': bookings
    })


@login_required
def accept_booking(request, booking_id):
    """
    Accept a pending booking request
    """
    if request.user.is_superuser:
        booking = get_object_or_404(Booking, id=booking_id)
    else:
        booking = get_object_or_404(Booking, id=booking_id, rental_property__owner=request.user)
    
    if booking.status == 'PENDING':
        prop = booking.rental_property
        
        if prop.available_spaces > 0:
            booking.status = 'ACCEPTED'
            booking.save()
            
            # Decrement spaces
            prop.available_spaces -= 1
            if prop.available_spaces == 0:
                prop.is_available = False
            prop.save()
            
            # Auto-reject OTHER pending requests ONLY IF no spaces left
            if prop.available_spaces == 0:
                Booking.objects.filter(
                    rental_property=prop, 
                    status='PENDING'
                ).exclude(id=booking.id).update(status='REJECTED')
            
            messages.success(request, 'Booking accepted successfully.')
        else:
            messages.error(request, 'No spaces available for this property.')
    
    return redirect('property_bookings', property_id=booking.rental_property.id)


@login_required
def reject_booking(request, booking_id):
    """
    Reject a pending booking request
    """
    if request.user.is_superuser:
        booking = get_object_or_404(Booking, id=booking_id)
    else:
        booking = get_object_or_404(Booking, id=booking_id, rental_property__owner=request.user)
    
    if booking.status == 'PENDING':
        booking.status = 'REJECTED'
        booking.save()
        messages.success(request, 'Booking request rejected.')
        
    return redirect('property_bookings', property_id=booking.rental_property.id)


@login_required
def report_property(request, property_id):
    """
    Handle property report submissions
    """
    from .models import PropertyReport
    property = get_object_or_404(Property, id=property_id)
    
    if request.method == 'POST':
        reason = request.POST.get('reason')
        description = request.POST.get('description')
        
        if not reason or not description:
            messages.error(request, "All fields are required.")
        else:
            PropertyReport.objects.create(
                reporter=request.user,
                property=property,
                reason=reason,
                description=description
            )
            messages.success(request, "Thank you for your report. Admin will review it shortly.")
            
    return redirect('property_detail', property_id=property_id)
@login_required
def my_reports(request):
    """
    Show all reports submitted by the current user
    """
    from .models import PropertyReport
    reports = PropertyReport.objects.filter(reporter=request.user).order_by('-created_at')
    return render(request, 'properties/my_reports.html', {
        'reports': reports
    })
