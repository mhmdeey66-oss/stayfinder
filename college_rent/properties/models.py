from django.db import models
from colleges.models import College
from django.contrib.auth.models import User


class Amenity(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Property(models.Model):
    PROPERTY_TYPE = (
        ('PG', 'PG'),
        ('HOSTEL', 'Hostel'),
        ('HOME', 'Home'),
    )

    GENDER_CHOICES = (
        ('BOYS', 'Boys'),
        ('GIRLS', 'Girls'),
        ('BOTH', 'Both (Unisex)'),
    )

    FOOD_CHOICES = (
        ('VEG', 'Veg'),
        ('NON_VEG', 'Non-Veg'),
        ('BOTH', 'Both'),
        ('NONE', 'None'),
    )

    college = models.ForeignKey(
        College,
        on_delete=models.CASCADE,
        related_name='properties'
    )

    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='properties_owned',
        null=True,  # Initially allowing null for existing records
    )

    title = models.CharField(max_length=200)
    property_type = models.CharField(
        max_length=10,
        choices=PROPERTY_TYPE
    )

    gender_preference = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES,
        default='BOTH'
    )

    rent = models.PositiveIntegerField()
    deposit = models.PositiveIntegerField()
    contact_number = models.CharField(max_length=20, blank=True, null=True, help_text="Contact number for this property")

    address = models.TextField()

    food_type = models.CharField(
        max_length=10,
        choices=FOOD_CHOICES,
        default='NONE'
    )

    total_spaces = models.PositiveIntegerField(default=1)
    available_spaces = models.PositiveIntegerField(default=1)

    latitude = models.FloatField()
    longitude = models.FloatField()

    amenities = models.ManyToManyField(
        Amenity,
        blank=True,
        related_name='properties'
    )

    is_available = models.BooleanField(default=True)
    is_suspended = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['rent']
        indexes = [
            models.Index(fields=['college']),
            models.Index(fields=['property_type']),
            models.Index(fields=['is_available']),
        ]

    def update_availability(self):
        """
        Check for expired bookings and restore spaces.
        """
        from bookings.models import Booking
        from datetime import date

        # Get all currently accepted/paid bookings that have strictly passed checkout date
        # (Assuming they stay UNTIL checkout_date, so they are out AFTER it)
        expired_bookings = Booking.objects.filter(
            rental_property=self,
            status__in=['ACCEPTED', 'PAID'],
            checkout_date__lt=date.today()
        )

        if expired_bookings.exists():
            count = expired_bookings.count()
            self.available_spaces += count
            
            # Ensure we don't exceed total_spaces
            if self.available_spaces > self.total_spaces:
                self.available_spaces = self.total_spaces
                
            self.is_available = True
            self.save()
            
            # Mark these bookings as COMPLETED
            expired_bookings.update(status='COMPLETED')
            return True
        return False

    @classmethod
    def update_all_availabilities(cls):
        """
        Run update_availability on all properties.
        """
        properties = cls.objects.all()
        updated_count = 0
        for prop in properties:
            if prop.update_availability():
                updated_count += 1
        return updated_count

    def __str__(self):
        return f"{self.title} ({self.property_type})"


class PropertyImage(models.Model):
    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='images'
    )
    image = models.ImageField(upload_to='properties/gallery/')

    def __str__(self):
        return f"Image for {self.property.title}"


class PropertyReport(models.Model):
    REASON_CHOICES = (
        ('FRAUD', 'Fraudulent Activity'),
        ('INACCURATE', 'Inaccurate Information'),
        ('BEHAVIOR', 'Improper Behavior'),
        ('OTHER', 'Other'),
    )

    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_submitted')
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='reports')
    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    description = models.TextField()
    is_reviewed = models.BooleanField(default=False)
    admin_remark = models.TextField(blank=True, null=True, help_text="Internal notes on action taken")
    admin_feedback = models.TextField(blank=True, null=True, help_text="Reply sent to the reporter")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Report by {self.reporter.username} for {self.property.title}"
