from decimal import Decimal

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from accounts.roles import STAFF_GROUP
from catalogue.models import Brand, Category, Item

from .models import Order


DELIVERY = {
    "full_name": "Nikos Georgiou",
    "email": "nikos@example.com",
    "phone_prefix": "+30",
    "phone": "6900000000",
    "address": "Spyrou Louis 1",
    "city": "Marousi",
    "postal_code": "15123",
    "country": "Greece",
    "payment": "cash",
}


class CheckoutTests(TestCase):
    """Checks the checkout page (filled in from the profile, address and payment required),
    placing an order (stock reduced), the stock safety check and that users can't open
    each other's orders."""

    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Balls", slug="balls")
        brand = Brand.objects.create(name="Molten", slug="molten")
        cls.ball = Item.objects.create(
            name="Test ball",
            slug="test-ball",
            category=category,
            brand=brand,
            description="A ball for testing.",
            price="50.00",
            colour="orange",
            image="items/test.png",
            stock=3,
        )
        staff_group = Group.objects.create(name=STAFF_GROUP)
        cls.staff = User.objects.create_user(
            username="staff", password="Test-pass-2026", first_name="Nikos", last_name="Georgiou",
            email="nikos@example.com", phone_prefix="+30", phone="6900000000",
        )
        cls.staff.groups.add(staff_group)
        cls.other = User.objects.create_user(username="other", password="Test-pass-2026")
        cls.other.groups.add(staff_group)

    def setUp(self):
        self.client.force_login(self.staff)

    def add_to_cart(self, quantity):
        self.client.post(reverse("orders:cart_add", args=[self.ball.pk]), {"quantity": quantity})

    def checkout(self, **changes):
        return self.client.post(reverse("orders:checkout"), {**DELIVERY, **changes})

    def test_checkout_page_fills_contact_details_from_profile(self):
        self.add_to_cart(1)
        form = self.client.get(reverse("orders:checkout")).context["form"]

        self.assertEqual(form["full_name"].value(), "Nikos Georgiou")
        self.assertEqual(form["phone"].value(), "6900000000")
        self.assertFalse(form["address"].value())  # the address is always typed in
        self.assertFalse(form["payment"].value())  # and the payment method always chosen

    def test_address_and_payment_are_required(self):
        self.add_to_cart(1)
        response = self.checkout(address="", payment="")

        self.assertEqual(response.status_code, 200)  # the page again, with the errors
        self.assertTrue(response.context["form"].has_error("address"))
        self.assertTrue(response.context["form"].has_error("payment"))
        self.assertFalse(Order.objects.exists())

    def test_checkout_creates_order_and_reduces_stock(self):
        self.add_to_cart(2)
        response = self.checkout()

        order = Order.objects.get()
        self.assertRedirects(response, reverse("orders:detail", args=[order.pk]))
        self.assertEqual(order.total, Decimal("100.00"))
        self.assertEqual((order.city, order.payment), ("Marousi", "cash"))
        self.ball.refresh_from_db()
        self.assertEqual(self.ball.stock, 1)

    def test_checkout_is_refused_when_stock_ran_out(self):
        self.add_to_cart(2)
        Item.objects.filter(pk=self.ball.pk).update(stock=1)  # someone else bought one meanwhile
        self.checkout()

        self.assertFalse(Order.objects.exists())

    def test_other_users_order_gives_404(self):
        order = Order.objects.create(user=self.other, total="10.00")
        response = self.client.get(reverse("orders:detail", args=[order.pk]))

        self.assertEqual(response.status_code, 404)