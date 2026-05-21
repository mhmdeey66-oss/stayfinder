from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from properties.models import Property, College
from .models import Booking
from datetime import date, timedelta

class BookingExpirationTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='password')
        self.college = College.objects.create(name='Test College', latitude=0, longitude=0)
        self.property = Property.objects.create(
            college=self.college,
            title='Test Property',
            property_type='HOME',
            rent=1000,
            deposit=1000,
            latitude=0,
            longitude=0,
            is_available=False
        )

    def test_booking_expiration_logic(self):
        # Create an expired booking
        expired_date = date.today() - timedelta(days=1)
        booking = Booking.objects.create(
            user=self.user,
            rental_property=self.property,
            start_date=expired_date - timedelta(days=30),
            duration_months=1,
            status='ACCEPTED'
        )
        # Use update() to bypass recalculation in save()
        Booking.objects.filter(id=booking.id).update(checkout_date=expired_date)
        booking.refresh_from_db()

        self.assertTrue(booking.is_expired)
        self.assertEqual(booking.remaining_days, 0)
        
        # Test property availability update
        self.property.update_availability()
        self.property.refresh_from_db()
        self.assertTrue(self.property.is_available)

    def test_active_booking_logic(self):
        # Create an active booking
        future_date = date.today() + timedelta(days=5)
        booking = Booking.objects.create(
            user=self.user,
            rental_property=self.property,
            start_date=date.today() - timedelta(days=25),
            duration_months=1,
            status='ACCEPTED'
        )
        # Use update() to bypass the save() method's recalculation logic
        Booking.objects.filter(id=booking.id).update(
            checkout_date=date.today() + timedelta(days=5)
        )
        booking.refresh_from_db()

        self.assertFalse(booking.is_expired)
        self.assertEqual(booking.remaining_days, 5)
        
        # Property should NOT become available
        self.property.is_available = False
        self.property.save()
        self.property.update_availability()
        self.property.refresh_from_db()
        self.assertFalse(self.property.is_available)

    def test_download_contract_pdf(self):
        # Create an accepted booking for the user
        booking = Booking.objects.create(
            user=self.user,
            rental_property=self.property,
            start_date=date.today(),
            duration_months=1,
            status='ACCEPTED'
        )
        
        # Test download as owner
        self.client.login(username='testuser', password='password')
        response = self.client.get(reverse('bookings:download_contract', args=[booking.id]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        
        # Test download for non-accepted booking
        booking.status = 'PENDING'
        booking.save()
        response = self.client.get(reverse('bookings:download_contract', args=[booking.id]))
        self.assertEqual(response.status_code, 404)
        
        # Test download by another user
        another_user = User.objects.create_user(username='another', password='password')
        self.client.login(username='another', password='password')
        booking.status = 'ACCEPTED'
        booking.save()
        response = self.client.get(reverse('bookings:download_contract', args=[booking.id]))
        self.assertEqual(response.status_code, 404)

    def test_property_gender_preference(self):
        # Create a property with a specific gender preference
        prop = Property.objects.create(
            college=self.college,
            owner=self.user,
            title="Girls Only PG",
            property_type='PG',
            gender_preference='GIRLS',
            rent=5000,
            deposit=10000,
            latitude=12.9716,
            longitude=77.5946
        )
        self.assertEqual(prop.gender_preference, 'GIRLS')
        self.assertEqual(prop.get_gender_preference_display(), 'Girls')
