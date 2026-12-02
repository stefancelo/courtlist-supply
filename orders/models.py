from django.conf import settings
from django.db import models

from accounts.models import User, phone_validator


class Order(models.Model):
    """One checkout by a staff member, with where to deliver it and how it will be paid.
    The total is stored so it never changes later."""

    class Payment(models.TextChoices):
        CARD = "card", "Credit/Debit Card"
        CASH = "cash", "Cash on delivery"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    created_at = models.DateTimeField(auto_now_add=True)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    # Contact details: filled in from the profile at checkout, and can be changed there
    full_name = models.CharField(max_length=150, default="")
    email = models.EmailField(default="")
    phone_prefix = models.CharField("country code", max_length=5, choices=User.PhonePrefix.choices, default="")
    phone = models.CharField("phone number", max_length=14, default="", validators=[phone_validator])

    # Delivery address: typed in at every checkout
    address = models.CharField("street address", max_length=200, default="")
    city = models.CharField(max_length=100, default="")
    postal_code = models.CharField(max_length=10, default="")
    country = models.CharField(max_length=60, default="")
    notes = models.CharField("delivery notes", max_length=200, blank=True)

    payment = models.CharField("payment method", max_length=4, choices=Payment.choices, default=Payment.CARD)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk} by {self.user}"


class OrderItem(models.Model):
    """One line of an order. The price is copied at checkout, so later price
    changes in the shop never change what was paid."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey("catalogue.Item", on_delete=models.PROTECT, related_name="order_lines")
    size = models.CharField(max_length=20, blank=True)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.item}"

    @property
    def line_total(self):
        """Price of this line: unit price times quantity."""
        return self.unit_price * self.quantity