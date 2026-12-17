/**
 * Minimal frontend enhancements for the VELORA reservation system.
 * All business rules and validation remain strictly server-side in Django.
 */

document.addEventListener("DOMContentLoaded", function () {
  // 1. Copy booking reference button on the confirmation page
  const copyButton = document.querySelector("[data-copy-reference]");
  if (copyButton) {
    copyButton.addEventListener("click", function () {
      const reference = copyButton.getAttribute("data-copy-reference");
      if (!reference) return;

      const originalLabel = copyButton.textContent;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard
          .writeText(reference)
          .then(function () {
            copyButton.textContent = "Copied";
            window.setTimeout(function () {
              copyButton.textContent = originalLabel;
            }, 1800);
          })
          .catch(function () {
            copyButton.textContent = reference;
          });
      }
    });
  }

  // 2. Inline confirmation guard for state-changing reject/cancel forms
  const confirmForms = document.querySelectorAll("form[data-confirm-message]");
  confirmForms.forEach(function (form) {
    form.addEventListener("submit", function (event) {
      const message = form.getAttribute("data-confirm-message");
      const confirmTarget = form.querySelector("[data-inline-confirm]");

      // Use a clean two-step button confirmation so dialogs work inside sandboxed iframes too
      if (confirmTarget && confirmTarget.dataset.armed !== "true") {
        event.preventDefault();
        confirmTarget.dataset.armed = "true";
        confirmTarget.dataset.originalText = confirmTarget.textContent;
        confirmTarget.textContent = message || "Click again to confirm";
        confirmTarget.classList.add("fw-semibold");

        window.setTimeout(function () {
          if (confirmTarget.dataset.armed === "true") {
            confirmTarget.dataset.armed = "false";
            confirmTarget.textContent = confirmTarget.dataset.originalText;
            confirmTarget.classList.remove("fw-semibold");
          }
        }, 4500);
      }
    });
  });

  // 3. Disable double-submit on primary booking form
  const bookingForm = document.querySelector("[data-booking-form]");
  if (bookingForm) {
    bookingForm.addEventListener("submit", function () {
      const submitBtn = bookingForm.querySelector('button[type="submit"]');
      if (submitBtn && !submitBtn.disabled) {
        submitBtn.disabled = true;
        submitBtn.textContent = "Submitting Reservation...";
      }
    });
  }
});
