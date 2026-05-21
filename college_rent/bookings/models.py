from django.db import models
from django.contrib.auth.models import User
from properties.models import Property
from datetime import date, datetime
from dateutil.relativedelta import relativedelta


class Booking(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('ACCEPTED', 'Accepted'),
        ('PAID', 'Paid'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled'),
        ('COMPLETED', 'Completed'),
        ('EXTENDED', 'Extended'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rental_property = models.ForeignKey(Property, on_delete=models.CASCADE)

    start_date = models.DateField()
    duration_months = models.PositiveIntegerField()
    checkout_date = models.DateField(blank=True, null=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    additional_message = models.TextField(blank=True, null=True)

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    is_paid = models.BooleanField(default=False)
    payment_date = models.DateTimeField(null=True, blank=True)
    transaction_id = models.CharField(max_length=100, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if isinstance(self.start_date, str):
            self.start_date = datetime.strptime(
                self.start_date, "%Y-%m-%d"
            ).date()

        if self.start_date and self.duration_months:
            self.checkout_date = self.start_date + relativedelta(
                months=self.duration_months
            )

        super().save(*args, **kwargs)

    @property
    def calculated_checkout_date(self):
        if self.checkout_date:
            return self.checkout_date
        return self.start_date + relativedelta(months=self.duration_months)

    @property
    def is_expired(self):
        """
        Check if an accepted or paid booking has passed its checkout date.
        """
        if self.status not in ['ACCEPTED', 'PAID'] or not self.checkout_date:
            return False
        return date.today() >= self.checkout_date

    @property
    def remaining_days(self):
        if self.status not in ['ACCEPTED', 'PAID'] or not self.checkout_date:
            return 0
        return max((self.checkout_date - date.today()).days, 0)

    @property
    def days_until_next_rent(self):
        if self.status != 'ACCEPTED':
            return None
        
        today = date.today()
        if self.checkout_date and today >= self.checkout_date:
            return None
            
        next_due = self.start_date
        while next_due < today:
            next_due += relativedelta(months=1)
            
        if self.checkout_date and next_due > self.checkout_date:
            return None
            
        return (next_due - today).days

    @property
    def rent_total(self):
        return self.rental_property.rent * self.duration_months

    @property
    def total_amount(self):
        return self.rent_total + self.rental_property.deposit

    def __str__(self):
        return f"{self.user.username} - {self.rental_property.title}"
