from django.urls import path
from .views import property_list, property_detail, add_property, manage_properties, property_bookings, accept_booking, reject_booking, report_property, my_reports

urlpatterns = [
    path('<int:college_id>/', property_list, name='property_list'),
    path('detail/<int:property_id>/', property_detail, name='property_detail'),
    path('add/', add_property, name='add_property'),
    path('manage/', manage_properties, name='manage_properties'),
    path('my-reports/', my_reports, name='my_reports'),
    path('<int:property_id>/bookings/', property_bookings, name='property_bookings'),
    path('bookings/<int:booking_id>/accept/', accept_booking, name='accept_booking'),
    path('bookings/<int:booking_id>/reject/', reject_booking, name='reject_booking'),
    path('<int:property_id>/report/', report_property, name='report_property'),
]
