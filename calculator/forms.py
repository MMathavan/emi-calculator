from decimal import Decimal

from django import forms

from .services import calculate_emi

MIN_AMOUNT = Decimal("1000")
MAX_AMOUNT = Decimal("1000000000")  # ₹100 crore
MAX_RATE = Decimal("50")
MAX_YEARS = 40
MAX_MONTHS = MAX_YEARS * 12


class EMIForm(forms.Form):
    amount = forms.DecimalField(
        label="Loan amount",
        min_value=MIN_AMOUNT,
        max_value=MAX_AMOUNT,
        max_digits=12,
        decimal_places=2,
        error_messages={
            "required": "Enter the loan amount.",
            "invalid": "Enter the loan amount as a number.",
            "min_value": "Amount must be at least ₹1,000.",
            "max_value": "Amount cannot be more than ₹100 crore.",
            "max_digits": "Enter a smaller amount.",
            "max_decimal_places": "Use at most 2 decimal places for the amount.",
        },
        widget=forms.NumberInput(
            attrs={
                "id": "amount",
                "class": "field__input",
                "inputmode": "decimal",
                "min": "1000",
                "max": "1000000000",
                "step": "0.01",
                "placeholder": "500000",
                "autocomplete": "off",
                "aria-describedby": "amount-hint amount-error",
            }
        ),
    )
    interest_rate = forms.DecimalField(
        label="Annual interest rate",
        min_value=Decimal("0"),
        max_value=MAX_RATE,
        max_digits=12,
        decimal_places=2,
        error_messages={
            "required": "Enter the annual interest rate.",
            "invalid": "Enter the interest rate as a number.",
            "min_value": "Interest rate cannot be negative.",
            "max_value": "Interest rate cannot be more than 50%% per year.",
            "max_digits": "Enter a smaller interest rate.",
            "max_decimal_places": "Use at most 2 decimal places for the rate.",
        },
        widget=forms.NumberInput(
            attrs={
                "id": "interest_rate",
                "class": "field__input field__input--rate",
                "inputmode": "decimal",
                "min": "0",
                "max": "50",
                "step": "0.01",
                "placeholder": "10.5",
                "autocomplete": "off",
                "aria-describedby": "interest_rate-hint interest_rate-error",
            }
        ),
    )
    tenure = forms.IntegerField(
        label="Tenure",
        min_value=1,
        max_value=MAX_MONTHS,
        error_messages={
            "required": "Enter the tenure.",
            "invalid": "Enter the tenure as a whole number.",
            "min_value": "Tenure must be at least 1.",
            "max_value": "Tenure cannot be more than 480 months (40 years).",
        },
        widget=forms.NumberInput(
            attrs={
                "id": "tenure",
                "class": "field__input field__input--tenure",
                "inputmode": "numeric",
                "min": "1",
                "max": "480",
                "step": "1",
                "placeholder": "5",
                "autocomplete": "off",
                "aria-describedby": "tenure-hint tenure-error",
            }
        ),
    )
    tenure_unit = forms.ChoiceField(
        label="Tenure unit",
        choices=[("years", "Years"), ("months", "Months")],
        initial="years",
        error_messages={
            "required": "Choose years or months.",
            "invalid_choice": "Choose years or months.",
        },
        widget=forms.Select(
            attrs={
                "id": "tenure_unit",
                "class": "field__select",
                "aria-label": "Tenure unit",
            }
        ),
    )

    def clean(self):
        cleaned = super().clean()
        tenure = cleaned.get("tenure")
        unit = cleaned.get("tenure_unit")
        if tenure is None or unit not in {"years", "months"}:
            return cleaned

        if unit == "years" and tenure > MAX_YEARS:
            self.add_error("tenure", "Tenure cannot be more than 40 years.")
            return cleaned

        months = tenure * 12 if unit == "years" else tenure
        if months > MAX_MONTHS:
            self.add_error("tenure", "Tenure cannot be more than 480 months (40 years).")
            return cleaned

        cleaned["months"] = months
        return cleaned

    def calculate(self):
        """Run the EMI formula. Call only after is_valid() is True."""
        data = self.cleaned_data
        return calculate_emi(data["amount"], data["interest_rate"], data["months"])
