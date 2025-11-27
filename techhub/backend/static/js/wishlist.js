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
    
    const icons = {
        success: '✅',
        error: '❌',
        warning: '⚠️',
        info: 'ℹ️'
    };
    
    toast.style.cssText = `
        display: flex;
        align-items: center;
        gap: 10px;
        background: ${type === 'success' ? '#4CAF50' : type === 'error' ? '#f44336' : type === 'warning' ? '#ff9800' : '#2196F3'};
        color: white;
        padding: 12px 20px;
        margin-bottom: 10px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        animation: slideInRight 0.3s ease-out;
        font-weight: 500;
    `;
    toast.innerHTML = `
        <span style="font-size: 1.2rem;">${icons[type] || icons.info}</span>
        <span>${message}</span>
    `;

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

// ================== LOADING SPINNER ================== //
function showLoadingSpinner() {
    const spinner = document.getElementById('loadingSpinner');
    if (spinner) {
        spinner.style.display = 'flex';
    }
}

function hideLoadingSpinner() {
    const spinner = document.getElementById('loadingSpinner');
    if (spinner) {
        spinner.style.display = 'none';
    }
}

// ================== MODAL FUNCTIONS ================== //

// Show Clear Wishlist Modal
window.clearWishlist = function() {
    const modal = document.getElementById('clearWishlistModal');
    if (modal) {
        modal.classList.add('show');
        document.body.style.overflow = 'hidden';
    }
}

// Close Clear Wishlist Modal
window.closeClearWishlistModal = function() {
    const modal = document.getElementById('clearWishlistModal');
    if (modal) {
        modal.classList.remove('show');
        document.body.style.overflow = '';
    }
}

// Confirm Clear Wishlist
window.confirmClearWishlist = function() {
    const csrfToken = getCSRFToken();
    if (!csrfToken) {
        showToast("Security token missing. Please refresh the page.", "error");
        closeClearWishlistModal();
        return;
    }

    showLoadingSpinner();
    
    fetch('/wishlist/clear/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
            'X-Requested-With': 'XMLHttpRequest',
        }
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        hideLoadingSpinner();
        closeClearWishlistModal();
        
        if (data.success) {
            showToast(data.message || 'Wishlist cleared successfully!', 'success');
            // Reload page after a short delay
            setTimeout(() => {
                window.location.reload();
            }, 1000);
        } else {
            showToast(data.error || 'Failed to clear wishlist', 'error');
        }
    })
    .catch(error => {
        hideLoadingSpinner();
        closeClearWishlistModal();
        console.error('Error clearing wishlist:', error);
        showToast('An error occurred. Please try again.', 'error');
    });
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
            // Update cart count if element exists
            const cartCountElement = document.getElementById('cartCount');
            if (cartCountElement && data.cart_count !== undefined) {
                cartCountElement.textContent = data.cart_count;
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
            // Remove the item from DOM with animation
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
    
    showLoadingSpinner();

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
            
            hideLoadingSpinner();
            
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
            hideLoadingSpinner();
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

// ================== UI ENHANCEMENTS ================== //

// Page initialization
document.addEventListener("DOMContentLoaded", () => {
    console.log("Wishlist page loaded");
    
    // Hide loading spinner on page load
    hideLoadingSpinner();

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

// Close modal when pressing Escape key
document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
        closeClearWishlistModal();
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

// Console log for debugging
console.log('Wishlist.js loaded successfully');