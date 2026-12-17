from decimal import Decimal, ROUND_HALF_UP

from django.test import Client, SimpleTestCase

from .forms import EMIForm
from .services import calculate_emi, format_inr


class FormatInrTests(SimpleTestCase):
    def test_groups_by_indian_numbering(self):
        self.assertEqual(format_inr(Decimal("1054990.68")), "₹10,54,990.68")
        self.assertEqual(format_inr(Decimal("87915.89")), "₹87,915.89")
        self.assertEqual(format_inr(Decimal("999")), "₹999.00")


class CalculateEmiTests(SimpleTestCase):
    def test_known_one_percent_monthly_rate(self):
        # 12% nominal annual rate is exactly 1% per month.
        # EMI = 100000 * 0.01 * (1.01^12) / (1.01^12 - 1) = 8884.8788...
        result = calculate_emi(Decimal("100000"), Decimal("12"), 12)
        self.assertEqual(result["emi"], Decimal("8884.88"))
        self.assertEqual(result["total_payment"], Decimal("106618.56"))
        self.assertEqual(result["total_interest"], Decimal("6618.56"))

    def test_rounded_emi_matches_the_formula(self):
        principal = Decimal("500000")
        annual_rate = Decimal("10.5")
        months = 60
        result = calculate_emi(principal, annual_rate, months)

        monthly_rate = annual_rate / Decimal(12) / Decimal(100)
        growth = (1 + monthly_rate) ** months
        raw = principal * monthly_rate * growth / (growth - 1)
        self.assertEqual(result["emi"], raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        self.assertEqual(result["total_interest"], result["emi"] * months - principal)
        self.assertEqual(result["months"], 60)

    def test_zero_interest_splits_the_principal(self):
        result = calculate_emi(Decimal("10000"), Decimal("0"), 10)
        self.assertEqual(result["emi"], Decimal("1000.00"))
        self.assertEqual(result["total_interest"], Decimal("0.00"))
        self.assertEqual(result["total_payment"], Decimal("10000.00"))
        self.assertEqual(result["interest_share"], Decimal("0.0"))

    def test_zero_interest_puts_the_paisa_gap_on_the_last_instalment(self):
        result = calculate_emi(Decimal("1000"), Decimal("0"), 3)
        self.assertEqual(result["emi"], Decimal("333.33"))
        self.assertEqual(result["total_interest"], Decimal("0.00"))
        self.assertEqual(result["last_instalment"], Decimal("333.34"))

    def test_rejects_impossible_inputs(self):
        with self.assertRaises(ValueError):
            calculate_emi(Decimal("0"), Decimal("10"), 12)
        with self.assertRaises(ValueError):
            calculate_emi(Decimal("10000"), Decimal("-1"), 12)
        with self.assertRaises(ValueError):
            calculate_emi(Decimal("10000"), Decimal("10"), 0)


class EMIFormTests(SimpleTestCase):
    def _data(self, **overrides):
        data = {
            "amount": "500000",
            "interest_rate": "10.5",
            "tenure": "5",
            "tenure_unit": "years",
        }
        data.update(overrides)
        return data

    def test_years_become_months(self):
        form = EMIForm(self._data())
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["months"], 60)

    def test_months_stay_months(self):
        form = EMIForm(self._data(tenure="18", tenure_unit="months"))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["months"], 18)

    def test_amount_below_minimum(self):
        form = EMIForm(self._data(amount="999"))
        self.assertFalse(form.is_valid())
        self.assertIn("at least ₹1,000", form.errors["amount"][0])

    def test_negative_rate(self):
        form = EMIForm(self._data(interest_rate="-1"))
        self.assertFalse(form.is_valid())
        self.assertIn("cannot be negative", form.errors["interest_rate"][0])

    def test_rate_above_ceiling(self):
        form = EMIForm(self._data(interest_rate="50.01"))
        self.assertFalse(form.is_valid())
        self.assertIn("50%", form.errors["interest_rate"][0])

    def test_fifty_percent_is_accepted(self):
        form = EMIForm(self._data(interest_rate="50"))
        self.assertTrue(form.is_valid(), form.errors)

    def test_years_above_forty(self):
        form = EMIForm(self._data(tenure="41", tenure_unit="years"))
        self.assertFalse(form.is_valid())
        self.assertIn("40 years", form.errors["tenure"][0])

    def test_too_many_months(self):
        form = EMIForm(self._data(tenure="481", tenure_unit="months"))
        self.assertFalse(form.is_valid())
        self.assertIn("480", form.errors["tenure"][0])

    def test_blank_submission(self):
        form = EMIForm({"amount": "", "interest_rate": "", "tenure": "", "tenure_unit": "years"})
        self.assertFalse(form.is_valid())
        self.assertIn("amount", form.errors)
        self.assertIn("interest_rate", form.errors)
        self.assertIn("tenure", form.errors)

    def test_too_many_decimal_places(self):
        form = EMIForm(self._data(interest_rate="10.555"))
        self.assertFalse(form.is_valid())
        self.assertIn("2 decimal", form.errors["interest_rate"][0])


class IndexViewTests(SimpleTestCase):
    def setUp(self):
        self.client = Client()

    def test_get_renders_the_form(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "EMI Calculator")
        self.assertContains(response, "Total interest")

    def test_post_renders_emi_and_interest(self):
        response = self.client.post(
            "/",
            {
                "amount": "100000",
                "interest_rate": "12",
                "tenure": "12",
                "tenure_unit": "months",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "₹8,884.88")
        self.assertContains(response, "₹6,618.56")

    def test_post_shows_validation_errors(self):
        response = self.client.post(
            "/",
            {"amount": "10", "interest_rate": "", "tenure": "0", "tenure_unit": "years"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "at least ₹1,000")
        self.assertContains(response, "Enter the annual interest rate.")

    def test_json_success(self):
        response = self.client.post(
            "/",
            data='{"amount":"100000","interest_rate":"12","tenure":"1","tenure_unit":"years"}',
            content_type="application/json",
            HTTP_X_REQUESTED_WITH="fetch",
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["emi_display"], "₹8,884.88")
        self.assertEqual(payload["total_interest_display"], "₹6,618.56")
        self.assertEqual(payload["months"], 12)

    def test_json_zero_interest_names_the_last_instalment(self):
        response = self.client.post(
            "/",
            data='{"amount":"1000","interest_rate":"0","tenure":"3","tenure_unit":"months"}',
            content_type="application/json",
        )
        payload = response.json()
        self.assertEqual(payload["emi_display"], "₹333.33")
        self.assertEqual(payload["total_interest_display"], "₹0.00")
        self.assertEqual(payload["last_instalment_display"], "₹333.34")

    def test_json_validation_error(self):
        response = self.client.post(
            "/",
            data='{"amount":"","interest_rate":"10","tenure":"5","tenure_unit":"years"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        payload = response.json()
        self.assertFalse(payload["ok"])
        self.assertIn("amount", payload["errors"])
