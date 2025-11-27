// Auto-update cart quantity with debouncing
let updateTimeout;
let isUpdating = false;

document.addEventListener('DOMContentLoaded', function () {
    const quantityInputs = document.querySelectorAll('.quantity-input');

    quantityInputs.forEach(input => {
        // Only use input event with debouncing to avoid duplicate triggers
        input.addEventListener('input', function () {
            clearTimeout(updateTimeout);
            updateTimeout = setTimeout(() => {
                if (!isUpdating) {
                    updateCartQuantity(this);
                }
            }, 800); // Wait 800ms after user stops typing
        });
    });
});

function updateCartQuantity(inputElement) {
    const itemId = inputElement.dataset.itemId;
    const quantity = parseInt(inputElement.value);
    const maxQuantity = parseInt(inputElement.dataset.max);

    if (quantity < 1) {
        showToast('Quantity must be at least 1', 'error');
        inputElement.value = 1;
        return;
    }

    if (quantity > maxQuantity) {
        showToast(`Only ${maxQuantity} items available`, 'error');
        inputElement.value = maxQuantity;
        return;
    }

    // Prevent duplicate updates
    if (isUpdating) return;
    isUpdating = true;

    showLoading();

    fetch(`/cart/update/${itemId}/`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest',
        },
        body: JSON.stringify({
            'item_id': itemId,
            'quantity': quantity
        })
    })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            isUpdating = false;

            if (data.success) {
                // Update item subtotal
                const itemTotalCell = document.querySelector(`[data-item-total="${itemId}"]`);
                if (itemTotalCell) {
                    itemTotalCell.textContent = formatCurrency(data.item_total);
                }

                // Update cart totals
                updateCartDisplay(data.cart_count, data.cart_total);

                showToast('Cart updated', 'success');
            } else {
                showToast(data.error || 'Failed to update cart', 'error');
                if (data.max_quantity) {
                    inputElement.value = data.max_quantity;
                }
            }
        })
        .catch(error => {
            hideLoading();
            isUpdating = false;
            console.error('Update error:', error);
            showToast('Error updating cart', 'error');
        });
}

function removeCartItem(itemId) {
    if (!confirm('Remove this item from your cart?')) {
        return;
    }

    showLoading();

    fetch(`/cart/remove/${itemId}/`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest',
        },
        body: JSON.stringify({
            'item_id': itemId
        })
    })
        .then(response => response.json())
        .then(data => {
            hideLoading();

            if (data.success) {
                // Remove row with animation
                const row = document.querySelector(`tr[data-item-id="${itemId}"]`);
                if (row) {
                    row.style.transition = 'opacity 0.3s, transform 0.3s';
                    row.style.opacity = '0';
                    row.style.transform = 'translateX(-20px)';

                    setTimeout(() => {
                        row.remove();

                        // Check if cart is empty
                        const tbody = document.querySelector('.cart-table tbody');
                        if (tbody && tbody.children.length === 0) {
                            location.reload();
                        }
                    }, 300);
                }

                // Update cart display
                updateCartDisplay(data.cart_count, data.cart_total);

                showToast(data.message, 'success');
            } else {
                showToast(data.error || 'Failed to remove item', 'error');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('Remove error:', error);
            showToast('Error removing item', 'error');
        });
}

function removeAllItems() {
    // Show modal instead of alert
    openConfirmModal();
}

function openConfirmModal() {
    const modal = document.getElementById('confirmModal');
    modal.style.display = 'flex';
    // Trigger animation
    setTimeout(() => {
        modal.classList.add('active');
    }, 10);
}

function closeConfirmModal() {
    const modal = document.getElementById('confirmModal');
    modal.classList.remove('active');
    setTimeout(() => {
        modal.style.display = 'none';
    }, 300);
}

function confirmRemoveAll() {
    closeConfirmModal();

    showLoading();

    fetch('/cart/clear/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest',
        }
    })
        .then(response => response.json())
        .then(data => {
            hideLoading();

            if (data.success) {
                showToast(data.message, 'success');
                setTimeout(() => {
                    location.reload();
                }, 1000);
            } else {
                showToast(data.error || 'Failed to clear cart', 'error');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('Clear cart error:', error);
            showToast('Error clearing cart', 'error');
        });
}

// Close modal when clicking outside
document.addEventListener('click', function (event) {
    const modal = document.getElementById('confirmModal');
    if (event.target === modal) {
        closeConfirmModal();
    }
});

function updateCartDisplay(count, total) {
    // Update cart count
    const cartCountEl = document.getElementById('cartCount');
    if (cartCountEl) {
        cartCountEl.textContent = count;
    }

    // Update cart total displays
    const cartTotalDisplay = document.getElementById('cartTotalDisplay');
    const finalTotalDisplay = document.getElementById('finalTotalDisplay');

    if (cartTotalDisplay) {
        cartTotalDisplay.textContent = formatCurrency(total);
    }
    if (finalTotalDisplay) {
        finalTotalDisplay.textContent = formatCurrency(total);
    }
}

function formatCurrency(amount) {
    return '₹' + parseFloat(amount).toFixed(2);
}

// Promo code functionality
function applyPromoCode() {
    const promoCode = document.getElementById('promoCode').value.trim();

    if (!promoCode) {
        showToast('Please enter a promo code', 'error');
        return;
    }

    showLoading();

    fetch('/cart/apply-promo/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest',
        },
        body: JSON.stringify({
            'promo_code': promoCode
        })
    })
        .then(response => response.json())
        .then(data => {
            hideLoading();

            if (data.success) {
                showToast(data.message, 'success');
                location.reload();
            } else {
                showToast(data.error || 'Invalid promo code', 'error');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('Promo code error:', error);
            showToast('Error applying promo code', 'error');
        });
}

// Initialize page
document.addEventListener('DOMContentLoaded', function () {
    if (typeof loadCartFromServer === 'function') {
        loadCartFromServer();
    }

    const cartItems = document.querySelectorAll('.cart-table tbody tr');
    cartItems.forEach((item, index) => {
        item.style.opacity = '0';
        item.style.transform = 'translateY(20px)';

        setTimeout(() => {
            item.style.transition = 'all 0.6s ease';
            item.style.opacity = '1';
            item.style.transform = 'translateY(0)';
        }, index * 100);
    });
});

console.log('TechHub Cart loaded successfully! 🛒');