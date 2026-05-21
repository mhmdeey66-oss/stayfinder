from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.template.loader import get_template
from properties.models import Property
from .models import Booking
from datetime import date
import io
from xhtml2pdf import pisa
from django.utils import timezone
import uuid
# from django.conf import settings  # Removed Razorpay settings
# import razorpay  # Removed Razorpay
from django.views.decorators.csrf import csrf_exempt


@login_required
def create_booking(request, property_id):
    rental_property = get_object_or_404(Property, id=property_id)

    # 🚫 Block if no spaces available
    if rental_property.available_spaces <= 0 or not rental_property.is_available:
        messages.error(request, "This property is no longer available.")
        return redirect('property_detail', property_id=property_id)

    if request.method == 'POST':
        start_date = request.POST.get('start_date')
        duration_months = request.POST.get('duration_months')
        phone_number = request.POST.get('phone_number')
        additional_message = request.POST.get('additional_message')

        # Validation
        if not start_date or not duration_months or not phone_number:
            messages.error(request, "All fields are required.")
        else:
            try:
                duration_months = int(duration_months)
                if duration_months <= 0:
                    messages.error(request, "Duration must be greater than 0.")
                elif date.fromisoformat(start_date) < date.today():
                    messages.error(request, "Start date cannot be in the past.")
                elif Booking.objects.filter(
                    user=request.user,
                    rental_property=rental_property,
                    status__in=['PENDING', 'ACCEPTED']
                ).exists():
                    messages.error(request, "You already have an active booking for this property.")
                elif rental_property.owner == request.user:
                    messages.error(request, "You cannot book your own property.")
                else:
                    # Success
                    Booking.objects.create(
                        user=request.user,
                        rental_property=rental_property,
                        start_date=start_date,
                        duration_months=duration_months,
                        phone_number=phone_number,
                        additional_message=additional_message
                    )
                    url = reverse('property_detail', args=[property_id])
                    return redirect(f'{url}?booking_success=true')
            except ValueError:
                messages.error(request, "Invalid input data.")

    return redirect('property_detail', property_id=property_id)


@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(
        user=request.user
    ).order_by('-created_at')

    # 🔄 Auto-update availability for properties the user has booked
    # This ensures they see the most up-to-date status (e.g. if a contract just ended)
    for booking in bookings:
        booking.rental_property.update_availability()

    return render(request, 'bookings/my_bookings.html', {
        'bookings': bookings
    })


@login_required
def extend_booking(request, booking_id):
    """
    Allow a tenant to request a stay extension.
    This creates a NEW booking request starting from the current checkout date.
    """
    old_booking = get_object_or_404(
        Booking,
        id=booking_id,
        user=request.user,
        status__in=['ACCEPTED', 'PAID']
    )

    if request.method == 'POST':
        duration_months = request.POST.get('duration_months')
        
        if duration_months:
            duration_months = int(duration_months)
            
            # Create a new booking starting from old_booking.checkout_date
            new_booking = Booking.objects.create(
                user=request.user,
                rental_property=old_booking.rental_property,
                start_date=old_booking.checkout_date,
                duration_months=duration_months,
                phone_number=old_booking.phone_number,
                status='PENDING' # Needs owner approval
            )
            
            # Optional: Mark old booking as followed-up/extended
            # old_booking.status = 'EXTENDED'
            # old_booking.save()
            
            messages.success(request, f"Extension request for {duration_months} months submitted successfully. Waiting for owner approval.")
            return redirect('bookings:my_bookings')
        else:
            messages.error(request, "Please specify duration.")

    return redirect('bookings:my_bookings')


@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        user=request.user
    )

    # If the booking was previously accepted or paid, restore a space
    if booking.status in ['ACCEPTED', 'PAID']:
        booking.rental_property.available_spaces += 1
        booking.rental_property.is_available = True
        booking.rental_property.save()

    # Cancel booking
    booking.status = 'CANCELLED'
    booking.save()

    return redirect('bookings:my_bookings')


@login_required
def download_contract(request, booking_id):
    """
    Generate and download a PDF contract for an accepted booking.
    """
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        user=request.user,
        status__in=['ACCEPTED', 'PAID', 'COMPLETED']
    )

    template_path = 'bookings/contract_pdf.html'
    context = {
        'booking': booking,
        'today': date.today(),
    }

    # Create a Django response object, and specify content_type as pdf
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Contract_{booking.id}.pdf"'

    # Find the template and render it.
    template = get_template(template_path)
    html = template.render(context)

    # Create a pdf
    pisa_status = pisa.CreatePDF(
       html, dest=response
    )

    # If error then show some funny view
    if pisa_status.err:
       return HttpResponse('We had some errors <pre>' + html + '</pre>')
    return response


@login_required
def process_payment(request, booking_id):
    """
    Handle the custom payment process.
    """
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        user=request.user,
        status='ACCEPTED'
    )

    if request.method == 'POST':
        # Simulated payment completion
        booking.status = 'PAID'
        booking.is_paid = True
        booking.payment_date = timezone.now()
        booking.transaction_id = f"PAY-{uuid.uuid4().hex[:10].upper()}"
        booking.save()
        
        return render(request, 'bookings/payment_success.html', {
            'booking': booking
        })

    return render(request, 'bookings/payment.html', {
        'booking': booking,
        'amount': booking.total_amount,
        'property': booking.rental_property
    })


@login_required
def download_invoice(request, booking_id):
    """
    Generate and download a PDF invoice for a paid booking.
    """
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        user=request.user,
        status='PAID'
    )

    template_path = 'bookings/invoice_pdf.html'
    context = {
        'booking': booking,
        'today': date.today(),
        'invoice_number': f"INV-{booking.id}-{booking.payment_date.strftime('%Y%m%d')}"
    }

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Invoice_{booking.id}.pdf"'

    template = get_template(template_path)
    html = template.render(context)

    pisa_status = pisa.CreatePDF(
       html, dest=response
    )

    if pisa_status.err:
       return HttpResponse('Error generating invoice <pre>' + html + '</pre>')
    return response


@csrf_exempt
def payment_verify(request):
    """
    OBSOLETE: Replaced by custom flow.
    """
    return redirect('bookings:my_bookings')
