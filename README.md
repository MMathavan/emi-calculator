# EMI Calculator

A small loan EMI calculator built with Django, HTML, CSS, and JavaScript.

Enter a loan amount, an annual interest rate, and a tenure. The page checks the inputs, then shows the monthly EMI and the total interest over the full tenure.

## Formula

The calculator uses the standard reducing-balance EMI formula. The annual rate is a nominal rate, converted to a monthly rate:

```
monthly rate (r) = annual rate / 12 / 100
EMI = P × r × (1 + r)^n / ((1 + r)^n − 1)
```

- **P** is the loan amount.
- **r** is the monthly interest rate.
- **n** is the tenure in months.

Total interest is the rounded monthly EMI multiplied by the number of months, minus the principal. Figures are rounded half-up to the nearest paisa (₹0.01).

At 0% interest the principal is split evenly. If rounding leaves a paisa short, the last instalment makes up the difference and total interest stays ₹0.00.

Worked example: ₹1,00,000 at 12% per year for 12 months.

- Monthly rate is exactly 1%.
- Monthly EMI is **₹8,884.88**.
- Total interest is **₹6,618.56**.

## Validation

| Field | Rules |
| --- | --- |
| Loan amount | Required. Number from ₹1,000 to ₹100 crore. At most 2 decimal places. |
| Annual interest rate | Required. 0% to 50%, at most 2 decimal places. |
| Tenure | Required whole number. Up to 40 years, or 480 months. |

The browser checks these rules before the request is sent. Django checks them again on the server, which is the source of the EMI figure. The page still works if JavaScript is turned off: the form posts normally and the result is rendered by Django.

## Run it

Python 3.12 or newer, and Django 6.0.

```powershell
cd "C:\Users\HP\Desktop\EMI Calculator"
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py test
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

Django is already available on this machine, so `python manage.py runserver` is enough if you do not want a virtual environment.

## Project layout

```
manage.py
config/                 Django settings and root URLs
calculator/services.py  EMI formula and rupee formatting
calculator/forms.py     Input validation
calculator/views.py     Page and JSON response
calculator/templates/   HTML
calculator/static/      CSS and JavaScript
calculator/tests.py     Formula, validation, and view tests
```

There is no database. Each calculation is done from the values submitted on the form.
