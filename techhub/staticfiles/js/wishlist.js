// ================== CSRF TOKEN HANDLER ================== //
function getCSRFToken() {
    // Try to get from cookie first
    const cookieValue = document.cookie
        .split('; ')
        .find(row => row.startsWith('csrftoken='));
    
    if (cookieValue) {
        return cookieValue.split('=')[1];
    }
    
    // Try from meta tag
    const meta = document.querySelector('meta[name="csrf-token"]');
    if (meta) {
        return meta.getAttribute('content');
    }
    
    // Try from global variable (if set in template)
    if (window.csrfToken && !window.csrfToken.includes('{')) {
        return window.csrfToken;
    }
    
    // Try from hidden input
    const hiddenInput = document.querySelector('[name=csrfmiddlewaretoken]');
    if (hiddenInput) {
        return hiddenInput.value;
    }
    
    console.error('CSRF token not found!');
    return null;
}

// ================== TOAST SYSTEM ================== //
function showToast(message, type = "info") {
    // Create toast container if it doesn't exist
    let toastContainer = document.getElementById('toastContainer');
    if (!toastContainer) {
        toastContainer = document.createElement('div');
        toastContainer.id = 'toastContainer';
        toastContainer.className = 'toast-container';
        toastContainer.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 9999;
        `;
        document.body.appendChild(toastContainer);
    }

    // Create toast element
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.style.cssText = `
        background: ${type === 'success' ? '#4CAF50' : type === 'error' ? '#f44336' : '#2196F3'};
        color: white;
        padding: 12px 20px;
        margin-bottom: 10px;
        border-radius: 4px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.2);
        animation: slideInRight 0.3s ease-out;
    `;
    toast.textContent = message;

    // Add CSS animation if not exists
    if (!document.getElementById('toast-styles')) {
        const style = document.createElement('style');
        style.id = 'toast-styles';
        style.textContent = `
            @keyframes slideInRight {
                from { transform: translateX(100%); opacity: 0; }
                to { transform: translateX(0); opacity: 1; }
            }
            @keyframes slideOutRight {
                from { transform: translateX(0); opacity: 1; }
                to { transform: translateX(100%); opacity: 0; }
            }
        `;
        document.head.appendChild(style);
    }

    toastContainer.appendChild(toast);

    // Auto remove toast
    setTimeout(() => {
        toast.style.animation = 'slideOutRight 0.3s ease-out';
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 300);
    }, 3000);
}

// ================== WISHLIST ACTIONS ================== //

// Add product to cart from wishlist
window.addToCartFromWishlist = function (productId, productName) {
    const csrfToken = getCSRFToken();
    if (!csrfToken) {
        showToast("Security token missing. Please refresh the page.", "error");
        return;
    }

    // Show loading state
    const button = event.target;
    const originalText = button.textContent;
    button.disabled = true;
    button.textContent = "Adding...";

    fetch("/cart/add/", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
            "X-Requested-With": "XMLHttpRequest",
        },
        body: JSON.stringify({ product_id: parseInt(productId), quantity: 1 }),
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        if (data.success) {
            showToast(`${productName} added to cart 🛒`, "success");
            // Update cart count if function exists
            if (typeof updateCartCount === 'function') {
                updateCartCount();
            }
        } else {
            showToast(data.error || "Failed to add to cart", "error");
        }
    })
    .catch(err => {
        console.error("Add to cart error:", err);
        showToast("Error adding item to cart. Please try again.", "error");
    })
    .finally(() => {
        button.disabled = false;
        button.textContent = originalText;
    });
};

// Remove product from wishlist
window.removeFromWishlist = function (productId) {
    const csrfToken = getCSRFToken();
    if (!csrfToken) {
        showToast("Security token missing. Please refresh the page.", "error");
        return;
    }

    // Show loading state
    const button = event.target;
    const originalText = button.textContent;
    button.disabled = true;
    button.textContent = "Removing...";

    fetch("/wishlist/toggle/", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
            "X-Requested-With": "XMLHttpRequest",
        },
        body: JSON.stringify({ product_id: parseInt(productId) }),
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        if (data.success) {
            showToast(data.message || "Item removed from wishlist", "success");
            // Remove the item from DOM or reload page
            const wishlistItem = document.querySelector(`[data-product-id="${productId}"]`);
            if (wishlistItem) {
                wishlistItem.style.animation = 'fadeOut 0.5s ease-out';
                setTimeout(() => {
                    location.reload(); // Reload to update counts
                }, 500);
            }
        } else {
            showToast(data.error || "Failed to remove from wishlist", "error");
        }
    })
    .catch(err => {
        console.error("Remove wishlist error:", err);
        showToast("Error removing item. Please try again.", "error");
    })
    .finally(() => {
        button.disabled = false;
        button.textContent = originalText;
    });
};

// Add all wishlist items to cart
window.addAllToCart = function () {
    const items = document.querySelectorAll(".wishlist-item[data-product-id]");
    if (items.length === 0) {
        showToast("Your wishlist is empty.", "info");
        return;
    }

    const csrfToken = getCSRFToken();
    if (!csrfToken) {
        showToast("Security token missing. Please refresh the page.", "error");
        return;
    }

    // Show loading state
    const button = event.target;
    const originalText = button.textContent;
    button.disabled = true;
    button.textContent = "Adding all...";

    let promises = [];

    items.forEach(item => {
        const productId = item.dataset.productId;
        if (productId) {
            promises.push(
                fetch("/cart/add/", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": csrfToken,
                        "X-Requested-With": "XMLHttpRequest",
                    },
                    body: JSON.stringify({ product_id: parseInt(productId), quantity: 1 }),
                }).then(response => response.json())
            );
        }
    });

    Promise.all(promises)
        .then(results => {
            const successful = results.filter(r => r.success).length;
            const failed = results.length - successful;
            
            if (failed === 0) {
                showToast(`All ${successful} items added to cart! 🛒`, "success");
                setTimeout(() => {
                    window.location.href = "/cart/";
                }, 1000);
            } else {
                showToast(`${successful} items added, ${failed} failed.`, "warning");
            }
        })
        .catch(err => {
            console.error("Error adding all to cart:", err);
            showToast("Error adding items to cart.", "error");
        })
        .finally(() => {
            button.disabled = false;
            button.textContent = originalText;
        });
};

// Toggle single product in wishlist (used by the X button)
window.toggleWishlist = function (productId) {
    const csrfToken = getCSRFToken();
    if (!csrfToken) {
        showToast("Security token missing. Please refresh the page.", "error");
        return;
    }

    fetch("/wishlist/toggle/", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
            "X-Requested-With": "XMLHttpRequest",
        },
        body: JSON.stringify({ product_id: parseInt(productId) }),
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        if (data.success) {
            showToast(data.message || "Item removed from wishlist", "success");
            setTimeout(() => location.reload(), 800);
        } else {
            showToast(data.error || "Failed to update wishlist", "error");
        }
    })
    .catch(err => {
        console.error("Toggle wishlist error:", err);
        showToast("Network error updating wishlist", "error");
    });
};

// Clear all wishlist items
window.clearWishlist = function () {
    if (!confirm("Are you sure you want to clear your entire wishlist?")) {
        return;
    }

    const csrfToken = getCSRFToken();
    if (!csrfToken) {
        showToast("Security token missing. Please refresh the page.", "error");
        return;
    }

    // Show loading state
    const button = event.target;
    const originalText = button.textContent;
    button.disabled = true;
    button.textContent = "Clearing...";

    fetch("/wishlist/clear/", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken,
            "X-Requested-With": "XMLHttpRequest",
        },
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        if (data.success) {
            showToast("Wishlist cleared successfully!", "success");
            setTimeout(() => location.reload(), 800);
        } else {
            showToast(data.message || "Failed to clear wishlist.", "error");
        }
    })
    .catch(err => {
        console.error("Error clearing wishlist:", err);
        showToast("Error clearing wishlist.", "error");
    })
    .finally(() => {
        button.disabled = false;
        button.textContent = originalText;
    });
};

// ================== UI ENHANCEMENTS ================== //

// Page initialization
document.addEventListener("DOMContentLoaded", () => {
    console.log("Wishlist page loaded");
    
    // Load cart if function exists
    if (typeof loadCartFromServer === "function") {
        loadCartFromServer();
    }

    // Add hover effects to wishlist items
    const wishlistItems = document.querySelectorAll(".wishlist-item");
    wishlistItems.forEach(item => {
        item.style.transition = "transform 0.3s ease, box-shadow 0.3s ease";
        
        item.addEventListener("mouseenter", () => {
            item.style.transform = "translateY(-5px)";
            item.style.boxShadow = "0 8px 25px rgba(0,0,0,0.15)";
        });
        
        item.addEventListener("mouseleave", () => {
            item.style.transform = "translateY(0)";
            item.style.boxShadow = "0 2px 10px rgba(0,0,0,0.1)";
        });
    });

    // Add fade out animation styles
    if (!document.getElementById('wishlist-animations')) {
        const style = document.createElement('style');
        style.id = 'wishlist-animations';
        style.textContent = `
            @keyframes fadeOut {
                from { opacity: 1; transform: scale(1); }
                to { opacity: 0; transform: scale(0.8); }
            }
            .shake {
                animation: shake 0.6s ease-in-out;
            }
            @keyframes shake {
                0%, 100% { transform: translateX(0); }
                25% { transform: translateX(-5px); }
                75% { transform: translateX(5px); }
            }
        `;
        document.head.appendChild(style);
    }
});

// Utility functions
function shakeElement(element) {
    element.classList.add("shake");
    setTimeout(() => element.classList.remove("shake"), 600);
}

window.animateWishlistIcon = function () {
    const wishlistIcons = document.querySelectorAll(".wishlist-icon");
    wishlistIcons.forEach(icon => {
        shakeElement(icon);
        icon.style.transform = "scale(1.2)";
        icon.style.transition = "all 0.3s ease";
        setTimeout(() => (icon.style.transform = "scale(1)"), 300);
    });
};