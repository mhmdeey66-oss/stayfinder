from django.urls import path
from .views import (
    create_booking, 
    my_bookings, 
    cancel_booking, 
    download_contract,
    process_payment,
    download_invoice,
    extend_booking
)

app_name = 'bookings'

urlpatterns = [
    path('create/<int:property_id>/', create_booking, name='create_booking'),
    path('my/', my_bookings, name='my_bookings'),
    path('cancel/<int:booking_id>/', cancel_booking, name='cancel_booking'),
    path('contract/<int:booking_id>/', download_contract, name='download_contract'),
    path('payment/<int:booking_id>/', process_payment, name='process_payment'),
    path('invoice/<int:booking_id>/', download_invoice, name='download_invoice'),
    path('extend/<int:booking_id>/', extend_booking, name='extend_booking'),
]
