from django import forms

from accounts.models import User
from core.forms import BootstrapFormMixin

from .models import Order


class CheckoutForm(BootstrapFormMixin, forms.ModelForm):
    """The checkout page: contact details (filled in from the profile), the delivery
    address (typed in every time) and the payment method (chosen every time)."""

    class Meta:
        model = Order
        fields = [
            "full_name", "email", "phone_prefix", "phone",
            "address", "city", "postal_code", "country", "notes",
            "payment",
        ]
        widgets = {
            "payment": forms.RadioSelect,
            "notes": forms.Textarea(attrs={"rows": 2}),
        }
        help_texts = {
            "payment": "You pay the courier when your order arrives.",
            "notes": "Optional, e.g. \"Deliver to the loading dock, gate B\".",
        }

    # The browser's autofill names for each field, so saved addresses can be filled in too
    AUTOCOMPLETE = {
        "full_name": "name", "email": "email", "phone": "tel-national",
        "address": "street-address", "city": "address-level2",
        "postal_code": "postal-code", "country": "country-name",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, value in self.AUTOCOMPLETE.items():
            self.fields[name].widget.attrs["autocomplete"] = value
        # The country code sits inside the phone box (as on the profile page)
        self.fields["phone_prefix"].choices = [("", "Code")] + User.PhonePrefix.choices
        self.fields["phone_prefix"].widget.attrs.update({"class": "form-select phone-prefix", "aria-label": "Country code"})
        # Nothing chosen in advance: the user has to pick card or cash
        self.fields["payment"].initial = None