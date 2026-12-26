import re
from django import forms
from .models import DeliveryZone, Order


def normalize_phone(raw):
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("0") and len(digits) == 10:
        digits = "254" + digits[1:]
    elif len(digits) == 9 and digits[0] in "17":
        digits = "254" + digits
    if not re.fullmatch(r"254[17]\d{8}", digits):
        raise forms.ValidationError("Enter a valid phone number, e.g. 0712345678.")
    return digits


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["customer_name", "phone", "delivery_zone", "delivery_address"]
        labels = {
            "customer_name": "Full name",
            "phone": "M-Pesa phone number",
            "delivery_zone": "Delivery area",
            "delivery_address": "Delivery address / pickup point",
        }
        help_texts = {"phone": "e.g. 0712345678"}
        widgets = {
            "delivery_address": forms.Textarea(attrs={
                "rows": 3, "placeholder": "e.g. Moi Avenue, Bazaar Plaza 3rd floor / Kisumu - Easy Coach stage"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["delivery_zone"].queryset = DeliveryZone.objects.filter(is_active=True)
        self.fields["delivery_zone"].empty_label = "Choose your area"
        for name in ["customer_name", "phone", "delivery_address"]:
            self.fields[name].widget.attrs["class"] = "form-control"
        self.fields["delivery_zone"].widget.attrs["class"] = "form-select"

    def clean_phone(self):
        return normalize_phone(self.cleaned_data["phone"])


class MpesaCodeForm(forms.Form):
    mpesa_code = forms.CharField(
        max_length=10, label="M-Pesa confirmation code",
        widget=forms.TextInput(attrs={"class": "form-control text-uppercase",
                                      "placeholder": "e.g. SLK4AB12CD"}))

    def clean_mpesa_code(self):
        code = self.cleaned_data["mpesa_code"].strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{10}", code):
            raise forms.ValidationError("M-Pesa codes have 10 letters and numbers, e.g. SLK4AB12CD.")
        return code