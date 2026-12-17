(function () {
  const form = document.getElementById("emi-form");
  if (!form) return;

  const fields = {
    amount: document.getElementById("amount"),
    interest_rate: document.getElementById("interest_rate"),
    tenure: document.getElementById("tenure"),
    tenure_unit: document.getElementById("tenure_unit"),
  };

  const alertBox = document.getElementById("form-alert");
  const submitButton = form.querySelector(".submit");
  const emptyState = document.getElementById("result-empty");
  const resultBody = document.getElementById("result-body");

  const MIN_AMOUNT = 1000;
  const MAX_AMOUNT = 1000000000;
  const MAX_RATE = 50;
  const MAX_YEARS = 40;
  const MAX_MONTHS = 480;

  function errorElement(name) {
    return document.getElementById(name + "-error");
  }

  function clearErrors() {
    Object.keys(fields).forEach(function (name) {
      const error = errorElement(name);
      if (error) {
        error.textContent = "";
        error.hidden = true;
      }
      fields[name].classList.remove("is-invalid");
      fields[name].removeAttribute("aria-invalid");
    });
    alertBox.hidden = true;
  }

  function showErrors(errors) {
    clearErrors();
    const names = Object.keys(errors);
    if (!names.length) return;
    names.forEach(function (name) {
      const messages = errors[name];
      const error = errorElement(name);
      if (error && messages && messages.length) {
        error.textContent = messages[0];
        error.hidden = false;
      }
      if (fields[name]) {
        fields[name].classList.add("is-invalid");
        fields[name].setAttribute("aria-invalid", "true");
      }
    });
    alertBox.textContent = "Check the highlighted fields and try again.";
    alertBox.hidden = false;
    const firstInvalid = form.querySelector(".is-invalid");
    if (firstInvalid) firstInvalid.focus();
  }

  function decimalPlaces(value) {
    const parts = value.split(".");
    return parts[1] ? parts[1].length : 0;
  }

  function validate() {
    const errors = {};
    const amountRaw = fields.amount.value.trim();
    const rateRaw = fields.interest_rate.value.trim();
    const tenureRaw = fields.tenure.value.trim();
    const unit = fields.tenure_unit.value;

    if (!amountRaw) {
      errors.amount = ["Enter the loan amount."];
    } else if (!/^-?\d+(\.\d+)?$/.test(amountRaw)) {
      errors.amount = ["Enter the loan amount as a number."];
    } else if (decimalPlaces(amountRaw) > 2) {
      errors.amount = ["Use at most 2 decimal places for the amount."];
    } else {
      const amount = Number(amountRaw);
      if (amount < MIN_AMOUNT) errors.amount = ["Amount must be at least ₹1,000."];
      else if (amount > MAX_AMOUNT) errors.amount = ["Amount cannot be more than ₹100 crore."];
    }

    if (!rateRaw) {
      errors.interest_rate = ["Enter the annual interest rate."];
    } else if (!/^-?\d+(\.\d+)?$/.test(rateRaw)) {
      errors.interest_rate = ["Enter the interest rate as a number."];
    } else if (decimalPlaces(rateRaw) > 2) {
      errors.interest_rate = ["Use at most 2 decimal places for the rate."];
    } else {
      const rate = Number(rateRaw);
      if (rate < 0) errors.interest_rate = ["Interest rate cannot be negative."];
      else if (rate > MAX_RATE) errors.interest_rate = ["Interest rate cannot be more than 50% per year."];
    }

    if (!tenureRaw) {
      errors.tenure = ["Enter the tenure."];
    } else if (!/^-?\d+$/.test(tenureRaw)) {
      errors.tenure = ["Enter the tenure as a whole number."];
    } else {
      const tenure = Number(tenureRaw);
      if (tenure < 1) {
        errors.tenure = ["Tenure must be at least 1."];
      } else if (unit === "years" && tenure > MAX_YEARS) {
        errors.tenure = ["Tenure cannot be more than 40 years."];
      } else if (unit === "months" && tenure > MAX_MONTHS) {
        errors.tenure = ["Tenure cannot be more than 480 months (40 years)."];
      }
    }

    if (unit !== "years" && unit !== "months") {
      errors.tenure_unit = ["Choose years or months."];
    }

    return errors;
  }

  function csrfToken() {
    const input = form.querySelector("[name=csrfmiddlewaretoken]");
    return input ? input.value : "";
  }

  function showResult(data) {
    document.getElementById("emi-value").textContent = data.emi_display;
    document.getElementById("interest-value").textContent = data.total_interest_display;
    document.getElementById("payable-value").textContent = data.total_payment_display;
    document.getElementById("principal-value").textContent = data.principal_display;
    document.getElementById("result-meta").textContent =
      data.rate_display + "% per year for " + data.months + " months";
    document.getElementById("bar-principal").style.width = data.principal_share + "%";
    document.getElementById("bar-interest").style.width = data.interest_share + "%";
    document.getElementById("split-caption").textContent =
      "Principal " + data.principal_share + "% · Interest " + data.interest_share + "%";
    document.getElementById("split-bar").setAttribute(
      "aria-label",
      "Principal " + data.principal_share + " percent, interest " + data.interest_share + " percent"
    );

    const note = document.getElementById("adjustment-note");
    if (data.last_instalment_display) {
      note.textContent = "The last instalment is " + data.last_instalment_display + " so the principal is repaid exactly.";
      note.hidden = false;
    } else {
      note.textContent = "";
      note.hidden = true;
    }

    emptyState.hidden = true;
    resultBody.hidden = false;
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    const errors = validate();
    if (Object.keys(errors).length) {
      showErrors(errors);
      return;
    }
    clearErrors();
    submitButton.disabled = true;

    fetch(form.action, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken(),
        "X-Requested-With": "fetch",
      },
      body: JSON.stringify({
        amount: fields.amount.value.trim(),
        interest_rate: fields.interest_rate.value.trim(),
        tenure: fields.tenure.value.trim(),
        tenure_unit: fields.tenure_unit.value,
      }),
    })
      .then(function (response) {
        return response.json().then(function (data) {
          return { ok: response.ok, data: data };
        });
      })
      .then(function (result) {
        if (!result.ok || !result.data.ok) {
          showErrors(result.data.errors || { amount: ["The calculation could not be completed."] });
          return;
        }
        showResult(result.data);
      })
      .catch(function () {
        alertBox.textContent = "The calculator could not reach the server. Submit the form again.";
        alertBox.hidden = false;
      })
      .finally(function () {
        submitButton.disabled = false;
      });
  });

  Object.keys(fields).forEach(function (name) {
    fields[name].addEventListener("input", function () {
      const error = errorElement(name);
      if (error) {
        error.textContent = "";
        error.hidden = true;
      }
      fields[name].classList.remove("is-invalid");
      fields[name].removeAttribute("aria-invalid");
    });
  });
})();
