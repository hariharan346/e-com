document.addEventListener("DOMContentLoaded", function () {
  // Verify the form
  const form = document.getElementById("checkoutForm");
  console.log("Form action URL:", form.action);
  console.log("Form method:", form.method);

  // Verify CSRF token
  const csrfInput = form.querySelector('input[name="csrfmiddlewaretoken"]');
  console.log("CSRF token present:", csrfInput ? "Yes" : "No");

  // Calculate totals from the page
  const subtotalElement = document.getElementById("subtotal");
  const shippingElement = document.getElementById("shipping");
  const taxElement = document.getElementById("tax");
  
  let subtotal = 0;
  let shippingCost = 50.0;
  let tax = 0;
  
  if (subtotalElement) {
    const subtotalText = subtotalElement.textContent.replace('₹', '').replace(',', '').trim();
    subtotal = parseFloat(subtotalText) || 0;
  }
  
  if (shippingElement) {
    const shippingText = shippingElement.textContent.replace('₹', '').replace(',', '').trim();
    shippingCost = parseFloat(shippingText) || 50.0;
  }

  if (taxElement) {
    const taxText = taxElement.textContent.replace('₹', '').replace(',', '').trim();
    tax = parseFloat(taxText) || 0;
  }
  
  const total = subtotal + shippingCost + tax;

  console.log("Calculated totals:", { subtotal, shippingCost, tax, total });

  // Update display if elements exist
  const finalTotalElement = document.getElementById("finalTotal");
  if (finalTotalElement) {
    finalTotalElement.textContent = "₹" + total.toFixed(2);
    console.log("Updated final total display to:", total.toFixed(2));
  }

  // Saved Address Auto-fill
  document.querySelectorAll(".address-card").forEach((card) => {
    card.addEventListener("click", function () {
      document
        .querySelectorAll(".address-card")
        .forEach((c) => c.classList.remove("selected"));
      this.classList.add("selected");

      const radio = this.querySelector('input[name="saved_address"]');
      if (radio) radio.checked = true;

      document.getElementById("email").value = this.dataset.email || "";
      document.getElementById("phone").value = this.dataset.phone || "";
      document.getElementById("shipping_address").value = this.dataset.address || "";
      document.getElementById("shipping_city").value = this.dataset.city || "";
      document.getElementById("shipping_state").value = this.dataset.state || "";
      document.getElementById("shipping_zip").value = this.dataset.zip || "";
      document.getElementById("shipping_country").value = this.dataset.country || "India";
    });
  });

  // Highlight default address
  const defaultAddressCard = document.querySelector(
    ".address-card input[checked]"
  );
  if (defaultAddressCard) {
    defaultAddressCard.closest(".address-card").classList.add("selected");
  }

  // Payment method toggle - Show/Hide UPI QR Code
  const paymentMethodRadios = document.querySelectorAll(
    'input[name="payment_method"]'
  );
  const upiOptionsDiv = document.getElementById("upiOptions");
  const paymentAmount = document.getElementById("paymentAmount");

  // UPI Data for QR Code generation
  const upiData = {
    upiId: "nithishku8877-1@okhdfcbank",
    merchantName: "TechHub",
  };

  function generateUpiUrl(upiId, merchantName, amount) {
    const orderNote = "TechHub Order Payment";
    return `upi://pay?pa=${upiId}&pn=${encodeURIComponent(merchantName)}&am=${amount.toFixed(2)}&cu=INR&tn=${encodeURIComponent(orderNote)}`;
  }

  function generateQRCode() {
    const qrWrapper = document.getElementById("qrCodeWrapper");
    
    if (!qrWrapper) {
      console.error("QR code wrapper not found");
      return;
    }

    // Check if QRCode library is loaded
    if (typeof QRCode === 'undefined') {
      console.error("QRCode library not loaded yet");
      setTimeout(generateQRCode, 100);
      return;
    }

    console.log("Generating dynamic QR Code with amount:", total);

    const upiUrl = generateUpiUrl(
      upiData.upiId,
      upiData.merchantName,
      total
    );

    console.log("UPI URL:", upiUrl);

    // Clear existing content
    qrWrapper.innerHTML = "";

    const qrContainer = document.createElement("div");
    qrContainer.style.display = "inline-block";
    qrContainer.style.padding = "10px";
    qrContainer.style.background = "rgba(0, 245, 255, 0.05)";
    qrContainer.style.borderRadius = "12px";
    qrWrapper.appendChild(qrContainer);

    try {
      new QRCode(qrContainer, {
        text: upiUrl,
        width: 250,
        height: 250,
        colorDark: "#02e1faff",
        colorLight: "black",
        correctLevel: QRCode.CorrectLevel.H,
      });
      console.log("✅ Dynamic QR Code generated successfully with amount: ₹" + total.toFixed(2));
    } catch (error) {
      console.error("Error generating QR code:", error);
    }
  } 

  function toggleUpiOptions() {
    const selectedPayment = document.querySelector(
      'input[name="payment_method"]:checked'
    );

    if (!selectedPayment) {
      if (upiOptionsDiv) upiOptionsDiv.style.display = "none";
      return;
    }

    if (selectedPayment.value === "upi") {
      if (upiOptionsDiv) {
        upiOptionsDiv.style.display = "block";
        // Update payment amount
        if (paymentAmount) {
          paymentAmount.textContent = "₹" + total.toFixed(2);
        }
        // Generate dynamic QR code with current order total
        generateQRCode();
        console.log("✅ UPI QR Code displayed");
        
        // Smooth scroll to QR code
        setTimeout(() => {
          upiOptionsDiv.scrollIntoView({
            behavior: "smooth",
            block: "nearest",
          });
        }, 100);
      }
    } else {
      if (upiOptionsDiv) upiOptionsDiv.style.display = "none";
      console.log("UPI options hidden");
    }
  }

  paymentMethodRadios.forEach((radio) => {
    radio.addEventListener("change", toggleUpiOptions);
  });

  // Initial check
  toggleUpiOptions();

  // Payment option styling
  document.querySelectorAll(".payment-option").forEach((option) => {
    option.addEventListener("click", function () {
      document.querySelectorAll(".payment-option").forEach((opt) => {
        opt.classList.remove("selected");
      });
      this.classList.add("selected");
      const radio = this.querySelector('input[type="radio"]');
      if (radio) {
        radio.checked = true;
        radio.dispatchEvent(new Event("change", { bubbles: true }));
      }
    });
  });

  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
      const cookies = document.cookie.split(";");
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === name + "=") {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }
  const csrftoken = getCookie("csrftoken");

  // Form submission - Simplified validation
  form.addEventListener("submit", function (e) {
    e.preventDefault();

    console.log("🚀 Buy Now Form submission started");
    console.log("Form action:", form.action);

    const paymentMethod = document.querySelector(
      'input[name="payment_method"]:checked'
    );
    if (!paymentMethod) {
      showError("Please select a payment method");
      return;
    }

    console.log("Payment method:", paymentMethod.value);

    const submitBtn = document.getElementById("placeOrderBtn");
    const originalText = submitBtn.textContent;
    submitBtn.disabled = true;
    submitBtn.textContent = "Processing Order...";

    const formData = new FormData(form);

    // The hidden input field with upi_provider="upi" is already in the form
    // FormData will pick it up automatically when UPI is selected

    // Debug: Log all form data
    console.log("=== Final Form Data Being Sent ===");
    for (let pair of formData.entries()) {
      console.log(pair[0] + ": " + pair[1]);
    }
    console.log("===================================");

    fetch(form.action, {
      method: "POST",
      body: formData,
      headers: {
        "X-Requested-With": "XMLHttpRequest",
        "X-CSRFToken": csrftoken,
      },
    })
      .then((response) => {
        console.log("Response status:", response.status);
        console.log("Response OK:", response.ok);

        if (!response.ok) {
          return response.text().then((text) => {
            console.error("Error response:", text);
            throw new Error(`HTTP error! status: ${response.status}`);
          });
        }
        return response.json();
      })
      .then((data) => {
        console.log("Response data:", data);

        if (data.success) {
          alert("✅ Order placed successfully! Order #" + data.order_number);

          const redirectUrl = data.redirect_url || "/orders/";
          console.log("Redirecting to:", redirectUrl);
          window.location.href = redirectUrl;
        } else {
          showError(data.error || "Failed to place order. Please try again.");
          submitBtn.disabled = false;
          submitBtn.textContent = originalText;
        }
      })
      .catch((error) => {
        console.error("Fetch error:", error);
        showError("An error occurred: " + error.message);
        submitBtn.disabled = false;
        submitBtn.textContent = originalText;
      });
  });

  function showError(message) {
    const errorContainer = document.getElementById("errorContainer");
    if (errorContainer) {
      errorContainer.innerHTML =
        '<div class="error-message" style="background: rgba(255, 0, 0, 0.1); border: 1px solid rgba(255, 0, 0, 0.3); color: #ff6b6b; padding: 12px; border-radius: 8px; margin-bottom: 20px;">' + 
        message + 
        "</div>";
      errorContainer.scrollIntoView({
        behavior: "smooth",
        block: "nearest",
      });

      setTimeout(() => {
        errorContainer.innerHTML = "";
      }, 5000);
    } else {
      alert("Error: " + message);
    }
  }

  console.log("✅ TechHub Buy Now Checkout JavaScript loaded successfully!");
});