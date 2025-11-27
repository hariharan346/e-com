// ============== Global Variables ==============
let cartItems = [];
let cartCount = 0;
let wishlistItems = [];
const cartModal = document.getElementById('cartModal');
const cartCountElement = document.getElementById('cartCount');
const cartItemsElement = document.getElementById('cartItems');
const cartTotalElement = document.getElementById('cartTotal');
const loadingSpinner = document.getElementById('loadingSpinner');
const toastContainer = document.getElementById('toastContainer');

// ============== CSRF Token Helper ==============
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith(name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
const csrftoken = getCookie('csrftoken');

// ============== Initialization ==============
document.addEventListener('DOMContentLoaded', () => {
    initializeCart();
    initializeWishlist();
    initializeEventListeners();
    loadCartFromServer();
    handleScrollEffects();
    initializeAnimations();
});

// ============== Cart Functions ==============
function addToCart(productId, productName, price = 0) {
    if (!productId || !productName) {
        showToast('Invalid product information', 'error');
        return;
    }
    if (window.cartProcessing) return;
    window.cartProcessing = true;
    showLoading();

    fetch('/cart/add/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken,
            'X-Requested-With': 'XMLHttpRequest',
        },
        body: JSON.stringify({ product_id: productId, quantity: 1 })
    })
    .then(res => res.ok ? res.json() : Promise.reject(`HTTP ${res.status}`))
    .then(data => {
        hideLoading();
        window.cartProcessing = false;
        if (data.success) {
            updateLocalCart(productId, productName, price, 1);
            cartCount = data.cart_count || cartCount + 1;
            updateCartUI();
            animateAddToCart(productId);
            showToast(data.message || `${productName} added to cart!`, 'success');
        } else {
            showToast(data.error || 'Failed to add item to cart', 'error');
        }
    })
    .catch(err => {
        hideLoading();
        window.cartProcessing = false;
        console.error('Error adding to cart:', err);
        showToast('Error adding item to cart. Please try again.', 'error');
    });
}

function removeFromCart(itemId) {
    if (window.cartProcessing) return;
    window.cartProcessing = true;
    showLoading();

    fetch('/cart/remove/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken,
            'X-Requested-With': 'XMLHttpRequest',
        },
        body: JSON.stringify({ item_id: itemId })
    })
    .then(res => res.ok ? res.json() : Promise.reject(`HTTP ${res.status}`))
    .then(data => {
        hideLoading();
        window.cartProcessing = false;
        if (data.success) {
            cartItems = cartItems.filter(item => item.id != itemId);
            cartCount = data.cart_count || Math.max(0, cartCount - 1);
            updateCartUI();
            loadCartItems();
            showToast(data.message || 'Item removed from cart', 'success');
        } else {
            showToast(data.error || 'Failed to remove item', 'error');
        }
    })
    .catch(err => {
        hideLoading();
        window.cartProcessing = false;
        console.error('Error removing from cart:', err);
        showToast('Error removing item from cart', 'error');
    });
}

function updateCartQuantity(itemId, quantity) {
    if (quantity <= 0) {
        removeFromCart(itemId);
        return;
    }
    if (window.cartProcessing) return;
    window.cartProcessing = true;
    showLoading();

    fetch('/cart/update/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrftoken,
            'X-Requested-With': 'XMLHttpRequest',
        },
        body: JSON.stringify({ item_id: itemId, quantity })
    })
    .then(res => res.ok ? res.json() : Promise.reject(`HTTP ${res.status}`))
    .then(data => {
        hideLoading();
        window.cartProcessing = false;
        if (data.success) {
            const item = cartItems.find(i => i.id == itemId);
            if (item) item.quantity = quantity;
            cartCount = data.cart_count || cartItems.reduce((sum, i) => sum + i.quantity, 0);
            updateCartUI();
            loadCartItems();
            showToast('Cart updated successfully', 'success');
        } else {
            showToast(data.error || 'Failed to update quantity', 'error');
        }
    })
    .catch(err => {
        hideLoading();
        window.cartProcessing = false;
        console.error('Error updating cart:', err);
        showToast('Error updating cart', 'error');
    });
}

function updateLocalCart(productId, productName, price, quantity) {
    const existing = cartItems.find(i => i.product_id == productId);
    if (existing) existing.quantity += quantity;
    else cartItems.push({ id: Date.now(), product_id: productId, product_name: productName, name: productName, price, quantity });
    saveCartToStorage();
}

// ============== Wishlist Functions ==============
function toggleWishlist(productId) {
    if (!isAuthenticated) { showToast('Please login to add items to wishlist', 'error'); return; }
    if (window.wishlistProcessing) return;
    window.wishlistProcessing = true;
    showLoading();

    fetch('/wishlist/toggle/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrftoken, 'X-Requested-With': 'XMLHttpRequest' },
        body: JSON.stringify({ product_id: productId })
    })
    .then(res => res.ok ? res.json() : Promise.reject(`HTTP ${res.status}`))
    .then(data => {
        hideLoading();
        window.wishlistProcessing = false;
        if (data.success) {
            updateWishlistUI(productId, data.added);
            updateWishlistCount();
            animateWishlistIcon();
            showToast(data.message, 'success');
        } else {
            showToast(data.error || 'Failed to update wishlist', 'error');
        }
    })
    .catch(err => { hideLoading(); window.wishlistProcessing = false; console.error(err); showToast('Error updating wishlist', 'error'); });
}

function animateWishlistIcon() {
    const icons = document.querySelectorAll('.wishlist-icon');
    icons.forEach(icon => {
        icon.classList.add('shake');
        icon.style.transform = 'scale(1.2)';
        icon.style.transition = 'all 0.3s ease';
        icon.style.filter = 'drop-shadow(0 0 8px #ff4757)';
        setTimeout(() => { icon.classList.remove('shake'); icon.style.transform = ''; icon.style.filter = ''; }, 600);
    });
}
window.animateWishlistIcon = animateWishlistIcon;

function updateWishlistUI(productId, added) {
    const buttons = document.querySelectorAll(`[onclick*="toggleWishlist(${productId})"]`);
    buttons.forEach(button => {
        const heart = button.querySelector('.heart') || button;
        if (added) { heart.textContent = '❤️'; heart.style.color = '#ff4757'; button.setAttribute('data-in-wishlist','true'); wishlistItems.includes(productId) || wishlistItems.push(productId); }
        else { heart.textContent = '🤍'; heart.style.color = '#fff'; button.setAttribute('data-in-wishlist','false'); wishlistItems = wishlistItems.filter(id => id != productId); }
    });
}

// ============== Server Communication ==============
function loadCartFromServer() {
    fetch('/api/cart/', { method: 'GET', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
    .then(res => res.ok ? res.json() : Promise.reject(`HTTP ${res.status}`))
    .then(data => { if (data.success) { cartItems = data.items || []; cartCount = data.cart_count || 0; updateCartUI(); saveCartToStorage(); } })
    .catch(err => { console.error('Error loading cart:', err); initializeCart(); });
}

function loadWishlistFromServer() {
    if (!isAuthenticated) return;
    fetch('/api/wishlist/', { method: 'GET', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
    .then(res => res.ok ? res.json() : Promise.reject(`HTTP ${res.status}`))
    .then(data => { if (data.success) { wishlistItems = data.items.map(i => i.product_id) || []; updateWishlistCount(); updateWishlistButtons(); } })
    .catch(err => console.error('Error loading wishlist:', err));
}

function updateWishlistButtons() {
    wishlistItems.forEach(pid => {
        document.querySelectorAll(`[onclick*="toggleWishlist(${pid})"]`).forEach(button => {
            const heart = button.querySelector('.heart') || button;
            heart.textContent = '❤️';
            heart.style.color = '#ff4757';
            button.setAttribute('data-in-wishlist', 'true');
        });
    });
}

// ============== UI Functions ==============
function initializeCart() {
    const saved = getCartFromStorage();
    if (saved && saved.timestamp && (Date.now() - saved.timestamp < 24*60*60*1000)) { cartItems = saved.items || []; cartCount = saved.count || 0; updateCartUI(); }
}

function toggleCart() { cartModal && (cartModal.classList.contains('active') ? closeCart() : openCart()); }

function openCart() {
    if (!cartModal) return;
    loadCartItems();
    cartModal.classList.add('active');
    document.body.style.overflow = 'hidden';
    setTimeout(() => document.addEventListener('click', handleOutsideClick), 100);
}

function closeCart() { if (!cartModal) return; cartModal.classList.remove('active'); document.body.style.overflow = ''; document.removeEventListener('click', handleOutsideClick); }

function handleOutsideClick(event) { if (cartModal && !cartModal.contains(event.target)) closeCart(); }

function loadCartItems() {
    if (!cartItemsElement) return;
    if (cartItems.length === 0) {
        cartItemsElement.innerHTML = `<div class="empty-cart"><div class="empty-cart-icon">🛒</div><p>Your cart is empty</p><button onclick="closeCart()" class="continue-shopping">Continue Shopping</button></div>`;
        cartTotalElement && (cartTotalElement.textContent = '0.00');
        return;
    }
    let total = 0;
    const cartHTML = cartItems.map(item => {
        const price = parseFloat(item.price || 0);
        const qty = parseInt(item.quantity || 1);
        total += price*qty;
        return `<div class="cart-item" data-item-id="${item.id}">
            <div class="cart-item-image"><span class="product-icon">📱</span></div>
            <div class="cart-item-info">
                <div class="cart-item-name">${item.product_name || item.name || 'Product'}</div>
                <div class="cart-item-price">$${price.toFixed(2)}</div>
                <div class="cart-item-controls">
                    <button class="qty-btn" onclick="updateCartQuantity(${item.id}, ${qty-1})">-</button>
                    <span class="cart-item-quantity">${qty}</span>
                    <button class="qty-btn" onclick="updateCartQuantity(${item.id}, ${qty+1})">+</button>
                </div>
            </div>
            <div class="cart-item-total">$${(price*qty).toFixed(2)}</div>
            <button class="remove-item" onclick="removeFromCart(${item.id})" title="Remove item"><span class="remove-icon">×</span></button>
        </div>`;
    }).join('');
    cartItemsElement.innerHTML = cartHTML;
    cartTotalElement && (cartTotalElement.textContent = total.toFixed(2));
}

function updateCartUI() {
    if (cartCountElement) {
        cartCountElement.textContent = cartCount;
        cartCountElement.style.display = cartCount>0?'flex':'none';
        if (cartCount>0){ cartCountElement.style.animation='bounce 0.3s ease'; setTimeout(()=>cartCountElement.style.animation='',300);}
    }
    document.querySelectorAll('.cart-count').forEach(icon => { icon.textContent=cartCount; icon.style.display=cartCount>0?'flex':'none'; });
}

function updateWishlistCount() { document.querySelectorAll('.wishlist-count').forEach(el => { el.textContent=wishlistItems.length; el.style.display=wishlistItems.length>0?'flex':'none'; }); }

function animateAddToCart(productId) {
    const productCard = document.querySelector(`[data-product-id="${productId}"]`);
    const cartIcon = document.querySelector('.cart-icon');
    if (productCard && cartIcon) {
        const btn = productCard.querySelector('.add-to-cart');
        if (btn) {
            btn.style.transform='scale(0.95)';
            btn.style.background='linear-gradient(135deg, #2ed573 0%, #1abc9c 100%)';
            const txt=btn.textContent; btn.textContent='Added!'; btn.disabled=true;
            setTimeout(()=>{ btn.style.transform='scale(1)'; btn.style.background=''; btn.textContent=txt; btn.disabled=false; },1500);
        }
        cartIcon.style.transform='scale(1.2) rotate(10deg)'; cartIcon.style.transition='all 0.3s ease';
        setTimeout(()=>{cartIcon.style.transform='scale(1) rotate(0deg)';},300);
    }
}

// ============== Utility Functions ==============
function showToast(message,type='info') {
    if(!toastContainer) return;
    const toast=document.createElement('div'); toast.className=`toast toast-${type}`;
    const icon={'success':'✅','error':'❌','info':'ℹ️','warning':'⚠️'}[type]||'ℹ️';
    toast.innerHTML=`<span class="toast-icon">${icon}</span><span class="toast-message">${message}</span><button class="toast-close" onclick="this.parentElement.remove()">×</button>`;
    toastContainer.appendChild(toast);
    setTimeout(()=>toast.classList.add('show'),100);
    setTimeout(()=>{ toast.classList.remove('show'); setTimeout(()=>toast.remove(),300); },5000);
}
function showLoading(){loadingSpinner && loadingSpinner.classList.add('active');}
function hideLoading(){loadingSpinner && loadingSpinner.classList.remove('active');}
function saveCartToStorage(){ localStorage.setItem('techub_cart', JSON.stringify({items:cartItems,count:cartCount,timestamp:Date.now()})); }
function getCartFromStorage(){ const stored=localStorage.getItem('techub_cart'); return stored?JSON.parse(stored):null; }

// ============== Animations & Scroll Effects ==============
function initializeAnimations() {
    const observer=new IntersectionObserver((entries)=>{
        entries.forEach(entry=>{ if(entry.isIntersecting){ entry.target.classList.add('animate-in'); entry.target.style.opacity='1'; entry.target.style.transform='translateY(0)'; }});
    },{ threshold:0.1, rootMargin:'0px 0px -50px 0px' });
    document.querySelectorAll('.product-card,.category-card,.section-title,.feature-card').forEach(el=>{ el.style.opacity='0'; el.style.transform='translateY(30px)'; el.style.transition='all 0.6s ease'; observer.observe(el); });
}
function handleScrollEffects(){
    let ticking=false;
    window.addEventListener('scroll',()=>{ if(!ticking){ requestAnimationFrame(()=>{ const header=document.querySelector('.header'); if(header){ const scrollY=window.scrollY; if(scrollY>100){ header.style.background='linear-gradient(135deg, rgba(26,26,26,0.95) 0%, rgba(45,45,45,0.95) 100%)'; header.style.backdropFilter='blur(20px)'; header.classList.add('scrolled'); } else { header.style.background='linear-gradient(135deg, #1a1a1a 0%, #2d2d2d 100%)'; header.style.backdropFilter='blur(10px)'; header.classList.remove('scrolled'); } } ticking=false; },false); ticking=true; } },{passive:true}); 
}

// ============== Initialize Wishlist & Event Listeners ==============
function initializeWishlist(){ if(isAuthenticated) loadWishlistFromServer(); }
function initializeEventListeners(){
    document.addEventListener('keydown', e=>{ if(e.key==='Escape') closeCart(); });
    document.querySelectorAll('form').forEach(form=>{ form.addEventListener('submit', ()=>{ if(!form.querySelector('[name="csrfmiddlewaretoken"]') && csrftoken){ const hiddenInput=document.createElement('input'); hiddenInput.type='hidden'; hiddenInput.name='csrfmiddlewaretoken'; hiddenInput.value=csrftoken; form.appendChild(hiddenInput); } }); });
    document.querySelectorAll('.product-card').forEach(card=>{ card.addEventListener('mouseenter',()=>card.style.transform='translateY(-10px)'); card.addEventListener('mouseleave',()=>card.style.transform='translateY(0)'); });
}

// ============== Global Function Exports ==============
window.addToCart=addToCart;
window.removeFromCart=removeFromCart;
window.updateCartQuantity=updateCartQuantity;
window.toggleCart=toggleCart;
window.toggleWishlist=toggleWishlist;
window.showToast=showToast;

console.log('TechHub Cart & Wishlist initialized successfully! 🚀');
