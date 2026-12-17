"""Reducing-balance EMI calculation.

The standard loan EMI formula treats the annual rate as a nominal rate and
compounds it monthly:

    monthly_rate = annual_rate / 12 / 100
    EMI = P * r * (1 + r)^n / ((1 + r)^n - 1)

P is the principal, r is the monthly rate, and n is the tenure in months.
When the annual rate is 0, the principal is split evenly across the months.

Money is rounded half-up to the nearest paisa (₹0.01). Total interest is
derived from the rounded instalment so that:

    total payable = monthly EMI * months
    total interest = total payable - principal

At 0% the rounded instalments can miss the principal by a paisa or two.
In that case interest stays ₹0.00 and the last instalment absorbs the gap.
"""

from decimal import Decimal, ROUND_HALF_UP

TWOPLACES = Decimal("0.01")
ZERO = Decimal("0.00")
HUNDRED = Decimal("100")
MONTHS_IN_YEAR = Decimal("12")
SHARE_PLACES = Decimal("0.1")


def format_inr(amount):
    """Format a decimal as Indian currency, e.g. ₹10,54,990.68."""
    quantized = Decimal(amount).quantize(TWOPLACES, rounding=ROUND_HALF_UP)
    sign = "-" if quantized < 0 else ""
    whole, fraction = f"{abs(quantized):f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while head:
            groups.append(head[-2:])
            head = head[:-2]
        whole = ",".join(reversed(groups)) + "," + tail
    return f"{sign}₹{whole}.{fraction}"


def calculate_emi(principal, annual_rate, months):
    """Return EMI, total interest, and the figures needed to display them.

    principal and annual_rate are Decimals. months is an int.
    Raises ValueError when the inputs cannot produce an EMI.
    """
    principal = Decimal(principal)
    annual_rate = Decimal(annual_rate)
    months = int(months)

    if principal <= 0:
        raise ValueError("Amount must be greater than zero.")
    if annual_rate < 0:
        raise ValueError("Interest rate cannot be negative.")
    if months < 1:
        raise ValueError("Tenure must be at least 1 month.")

    if annual_rate == 0:
        emi = (principal / Decimal(months)).quantize(TWOPLACES, rounding=ROUND_HALF_UP)
        total_payment = principal.quantize(TWOPLACES, rounding=ROUND_HALF_UP)
        total_interest = ZERO
        last_instalment = (principal - emi * (months - 1)).quantize(
            TWOPLACES, rounding=ROUND_HALF_UP
        )
    else:
        monthly_rate = annual_rate / MONTHS_IN_YEAR / HUNDRED
        growth = (1 + monthly_rate) ** months
        raw_emi = principal * monthly_rate * growth / (growth - 1)
        emi = raw_emi.quantize(TWOPLACES, rounding=ROUND_HALF_UP)
        total_payment = emi * months
        total_interest = (total_payment - principal).quantize(
            TWOPLACES, rounding=ROUND_HALF_UP
        )
        last_instalment = emi

    if total_payment == 0:
        principal_share = ZERO
    else:
        principal_share = (principal / total_payment * HUNDRED).quantize(
            SHARE_PLACES, rounding=ROUND_HALF_UP
        )
    interest_share = (HUNDRED - principal_share).quantize(
        SHARE_PLACES, rounding=ROUND_HALF_UP
    )

    return {
        "principal": principal.quantize(TWOPLACES, rounding=ROUND_HALF_UP),
        "annual_rate": annual_rate.quantize(TWOPLACES, rounding=ROUND_HALF_UP),
        "months": months,
        "emi": emi,
        "total_interest": total_interest,
        "total_payment": total_payment.quantize(TWOPLACES, rounding=ROUND_HALF_UP),
        "last_instalment": last_instalment,
        "principal_share": principal_share,
        "interest_share": interest_share,
    }
