import json

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from .forms import EMIForm
from .services import format_inr


def _wants_json(request):
    if request.headers.get("X-Requested-With") == "fetch":
        return True
    content_type = request.content_type or ""
    return "application/json" in content_type


def _payload(request):
    content_type = request.content_type or ""
    if "application/json" in content_type:
        try:
            data = json.loads(request.body.decode() or "{}")
        except json.JSONDecodeError:
            return {}
        return data if isinstance(data, dict) else {}
    return request.POST


def _error_map(form):
    return {field: [str(message) for message in messages] for field, messages in form.errors.items()}


def _mark_invalid(form):
    for name in form.errors:
        field = form.fields.get(name)
        if field is None:
            continue
        classes = field.widget.attrs.get("class", "")
        if "is-invalid" not in classes.split():
            field.widget.attrs["class"] = f"{classes} is-invalid".strip()
        field.widget.attrs["aria-invalid"] = "true"


def _present(result):
    last_differs = result["last_instalment"] != result["emi"]
    presented = {
        "emi_display": format_inr(result["emi"]),
        "total_interest_display": format_inr(result["total_interest"]),
        "total_payment_display": format_inr(result["total_payment"]),
        "principal_display": format_inr(result["principal"]),
        "rate_display": f"{result['annual_rate']:.2f}",
        "months": result["months"],
        "principal_share": f"{result['principal_share']:.1f}",
        "interest_share": f"{result['interest_share']:.1f}",
        "last_instalment_display": format_inr(result["last_instalment"]) if last_differs else "",
    }
    presented.update(result)
    return presented


@require_http_methods(["GET", "POST"])
def index(request):
    result = None
    if request.method == "POST":
        form = EMIForm(_payload(request))
        if form.is_valid():
            result = _present(form.calculate())
            if _wants_json(request):
                return JsonResponse(
                    {
                        "ok": True,
                        "emi_display": result["emi_display"],
                        "total_interest_display": result["total_interest_display"],
                        "total_payment_display": result["total_payment_display"],
                        "principal_display": result["principal_display"],
                        "rate_display": result["rate_display"],
                        "months": result["months"],
                        "principal_share": result["principal_share"],
                        "interest_share": result["interest_share"],
                        "last_instalment_display": result["last_instalment_display"],
                    }
                )
        elif _wants_json(request):
            return JsonResponse({"ok": False, "errors": _error_map(form)}, status=400)
        else:
            _mark_invalid(form)
    else:
        form = EMIForm(
            initial={
                "amount": "500000",
                "interest_rate": "10.50",
                "tenure": 5,
                "tenure_unit": "years",
            }
        )

    return render(request, "calculator/index.html", {"form": form, "result": result})
