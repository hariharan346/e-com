from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q, Count, F, Sum
from django.core.paginator import Paginator
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.forms import PasswordChangeForm
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.views.decorators.http import require_POST, require_GET, require_http_methods
from django.middleware.csrf import get_token
from django.utils import timezone
from django.db import transaction
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from decimal import Decimal, InvalidOperation
import json
import logging
import traceback

from .decorators import rate_limit, smart_rate_limit
from .models import (
    Product, Category, Brand, Cart, CartItem, Wishlist, 
    NewsletterSubscription, ContactMessage, Review,
    ProductImage, ProductSpecification, Order, OrderItem, Address
)

logger = logging.getLogger(__name__)

# ============= Helper Functions =============

@ensure_csrf_cookie
def get_csrf_token(request):
    return JsonResponse({'csrfToken': get_token(request)})

def get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        cart, _ = Cart.objects.get_or_create(session_key=session_key)
    return cart

# ============= Authentication =============

def login_page(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "").strip()
        user = authenticate(request, username=username, password=password)
        
        if user:
            login(request, user)
            return redirect("home")
        else:
            messages.error(request, "Invalid username or password.")
    
    return render(request, "index.html")

@rate_limit('ajax_login', limit=5, period=300)
def ajax_login_view(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request method."}, status=405)

    try:
        data = json.loads(request.body)
        username = data.get("username", "").strip()
        password = data.get("password", "").strip()

        if not username or not password:
            return JsonResponse({"success": False, "error": "Username and password are required."}, status=400)

        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return JsonResponse({"success": True, "redirect_url": "/home/"})
        
        return JsonResponse({"success": False, "error": "Invalid username or password."}, status=401)

    except json.JSONDecodeError:
        return JsonResponse({"success": False, "error": "Invalid JSON."}, status=400)
    except Exception as e:
        logger.error(f"AJAX login error: {str(e)}")
        return JsonResponse({"success": False, "error": "An error occurred during login."}, status=500)

def logout_view(request):
    logout(request)
    return render(request,"index.html")

def create_account(request):
    if request.method == "POST":
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()

        if not all([username, email, password]):
            error = 'All fields are required.'
        elif User.objects.filter(username=username).exists():
            error = 'Username already exists.'
        elif User.objects.filter(email=email).exists():
            error = 'Email already registered.'
        else:
            error = None
        
        if error:
            return render(request, 'createacc.html', {'error': error})

        try:
            User.objects.create_user(username=username, email=email, password=password)
            messages.success(request, 'Account created successfully! Please log in.')
            return redirect('login')
        except Exception as e:
            logger.error(f"Registration error: {str(e)}")
            return render(request, 'createacc.html', {'error': 'Something went wrong. Please try again.'})

    return render(request, 'createacc.html')

def forgot_password_view(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        
        try:
            User.objects.get(username=username)
            request.session['reset_username'] = username
            return redirect('forgot_password_reset')
        except User.DoesNotExist:
            messages.error(request, "Username not found. Please check and try again.")
            return redirect('forgot_password')

    return render(request, 'forgotpwrd.html')

def reset_password_view(request):
    username = request.session.get('reset_username')

    if not username:
        messages.error(request, "Session expired. Please try again.")
        return redirect('forgot_password')

    if request.method == 'POST':
        password = request.POST.get('password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()

        if password != confirm_password:
            messages.error(request, "Passwords do not match. Please try again.")
            return redirect('forgot_password_reset')

        try:
            user = User.objects.get(username=username)
            user.set_password(password)
            user.save()
            del request.session['reset_username']
            messages.success(request, "Password has been reset successfully.")
            return redirect('login')
        except User.DoesNotExist:
            messages.error(request, "User not found.")
            return redirect('forgot_password')

    return render(request, 'forgotpwrd2.html')

# ============= Main Pages =============

@login_required
def home(request):
    try:
        # Get featured products with proper relationships
        featured_products = Product.objects.filter(
            is_active=True, 
            is_featured=True, 
            stock_quantity__gt=0
        ).select_related('category', 'brand').prefetch_related('images').distinct()[:8]
        
        # Get categories - DON'T annotate, use the @property method instead
        categories = Category.objects.filter(is_active=True).order_by('sort_order', 'name')[:6]
        
        # Get or create cart
        cart = get_or_create_cart(request)
        
        # Get wishlist count and IDs
        wishlist_count = Wishlist.objects.filter(user=request.user).count()
        user_wishlist = list(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True))
        
        return render(request, 'home.html', {
            'featured_products': featured_products, 
            'categories': categories,
            'cart': cart,
            'wishlist_count': wishlist_count,
            'user_wishlist': user_wishlist,
        })
    except Exception as e:
        logger.error(f"Home view error: {str(e)}\n{traceback.format_exc()}")
        messages.error(request, 'An error occurred loading the page.')
        return render(request, 'home.html', {
            'featured_products': [], 
            'categories': [], 
            'cart': None,
            'wishlist_count': 0,
            'user_wishlist': [],
        })

def about_view(request):
    return render(request, 'about.html')

def contact_view(request):
    if request.method == 'POST':
        try:
            name = request.POST.get('name', '').strip()
            email = request.POST.get('email', '').strip()
            phone = request.POST.get('phone', '').strip()
            subject = request.POST.get('subject', '').strip()
            message = request.POST.get('message', '').strip()

            if not all([name, email, subject, message]):
                return JsonResponse({'success': False, 'error': 'Please fill in all required fields'}, status=400)

            try:
                validate_email(email)
            except ValidationError:
                return JsonResponse({'success': False, 'error': 'Invalid email address'}, status=400)

            ContactMessage.objects.create(name=name, email=email, phone=phone, subject=subject, message=message)
            return JsonResponse({'success': True, 'message': 'Thank you! We\'ll get back to you soon.'})
        except Exception as e:
            logger.error(f"Contact form error: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return render(request, 'contact.html')

# ============= Products & Categories =============

def categories_view(request):
    """Fixed version with proper product counting"""
    from django.db.models import Count, Q
    
    # Get categories and annotate with product counts
    categories = Category.objects.filter(is_active=True).annotate(
        active_products_count=Count('products', filter=Q(products__is_active=True))
    ).order_by('name')
    
    # Calculate total statistics
    total_products_count = Product.objects.filter(is_active=True).count()
    active_brands = Brand.objects.filter(is_active=True).distinct().count()
    
    return render(request, 'categories.html', {
        'categories': categories,
        'total_products_count': total_products_count,
        'active_brands': active_brands,
    })
def category_products_view(request, slug):
    category = get_object_or_404(Category, slug=slug, is_active=True)
    products = Product.objects.filter(category=category, is_active=True).select_related('brand').prefetch_related('images')
    
    sort = request.GET.get('sort', 'name')
    if sort in ['name', '-name', 'price', '-price', '-created_at']:
        products = products.order_by(sort)
    
    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    
    return render(request, 'category_products.html', {'category': category, 'page_obj': page_obj, 'current_sort': sort})

@login_required
def products_view(request):
    query = request.GET.get('q', '').strip()
    sort = request.GET.get('sort', 'name')
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    category_slugs = request.GET.getlist('category')
    brand_slugs = request.GET.getlist('brand')
    
    # Base queryset
    products = Product.objects.filter(is_active=True).select_related('category', 'brand').prefetch_related('images')
    
    # Apply search filter
    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(description__icontains=query) |
            Q(short_description__icontains=query) | Q(category__name__icontains=query) |
            Q(brand__name__icontains=query)
        )
    
    # Apply category filter
    if category_slugs:
        products = products.filter(category__slug__in=category_slugs)
    
    # Apply brand filter
    if brand_slugs:
        products = products.filter(brand__slug__in=brand_slugs)
    
    # Apply price filters
    if min_price:
        try:
            products = products.filter(price__gte=Decimal(min_price))
        except (ValueError, TypeError, InvalidOperation):
            min_price = ''
    
    if max_price:
        try:
            products = products.filter(price__lte=Decimal(max_price))
        except (ValueError, TypeError, InvalidOperation):
            max_price = ''
    
    # Apply sorting
    valid_sorts = ['name', '-name', 'price', '-price', '-created_at']
    products = products.order_by(sort if sort in valid_sorts else 'name')
    
    # Pagination
    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    
    # Get categories with product counts (FIXED)
    categories = Category.objects.filter(is_active=True).annotate(
        active_products_count=Count('products', filter=Q(products__is_active=True))
    ).order_by('name')
    
    # Get brands with product counts (FIXED)
    brands = Brand.objects.filter(is_active=True).annotate(
        active_products_count=Count('products', filter=Q(products__is_active=True))
    ).order_by('name')
    
    # Get user's wishlist
    user_wishlist = list(Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True))
    cart = get_or_create_cart(request)
    
    return render(request, 'products.html', {
        'page_obj': page_obj,
        'current_query': query,
        'current_sort': sort,
        'categories': categories,
        'brands': brands,
        'user_wishlist': user_wishlist,
        'wishlist_count': len(user_wishlist),
        'selected_categories': category_slugs,
        'selected_brands': brand_slugs,
        'min_price': min_price,
        'max_price': max_price,
        'cart': cart,
    })

def product_detail(request, slug):
    try:
        product = get_object_or_404(Product, slug=slug, is_active=True)
        Product.objects.filter(id=product.id).update(views_count=F('views_count') + 1)
        product.refresh_from_db()
        
        related_products = Product.objects.filter(
            category=product.category, is_active=True
        ).exclude(id=product.id).select_related('category', 'brand').prefetch_related('images')[:4]
        
        same_brand_products = Product.objects.filter(
            brand=product.brand, is_active=True
        ).exclude(id=product.id).select_related('category', 'brand').prefetch_related('images')[:4]
        
        price_min = product.price * Decimal('0.8')
        price_max = product.price * Decimal('1.2')
        similar_price_products = Product.objects.filter(
            price__gte=price_min, price__lte=price_max, is_active=True
        ).exclude(id=product.id).select_related('category', 'brand').prefetch_related('images')[:4]
        
        recently_viewed = []
        if request.user.is_authenticated:
            viewed_ids = request.session.get('recently_viewed', [])
            if product.id in viewed_ids:
                viewed_ids.remove(product.id)
            viewed_ids.insert(0, product.id)
            request.session['recently_viewed'] = viewed_ids[:10]
            request.session.modified = True
            
            if len(viewed_ids) > 1:
                recently_viewed = Product.objects.filter(
                    id__in=viewed_ids[1:5], is_active=True
                ).select_related('category', 'brand').prefetch_related('images')
        
        bestsellers = Product.objects.filter(
            is_active=True, is_featured=True
        ).exclude(id=product.id).select_related('category', 'brand').prefetch_related('images')[:4]
        
        on_sale = Product.objects.filter(is_active=True).exclude(
            original_price__isnull=True
        ).exclude(original_price__lte=F('price')).exclude(
            id=product.id
        ).select_related('category', 'brand').prefetch_related('images')[:4]
        
        in_wishlist = False
        if request.user.is_authenticated:
            in_wishlist = Wishlist.objects.filter(user=request.user, product=product).exists()
        
        reviews = Review.objects.filter(
            product=product, is_approved=True
        ).select_related('user').order_by('-created_at')[:5]
        
        return render(request, 'product_detail.html', {
            'product': product,
            'related_products': related_products,
            'same_brand_products': same_brand_products,
            'similar_price_products': similar_price_products,
            'recently_viewed': recently_viewed,
            'bestsellers': bestsellers,
            'on_sale': on_sale,
            'in_wishlist': in_wishlist,
            'reviews': reviews,
        })        
    except Exception as e:
        logger.error(f"Product detail error: {str(e)}")
        messages.error(request, 'Error loading product details.')
        return redirect('products')

def deals_view(request):
    products = Product.objects.filter(is_active=True).exclude(
        original_price__isnull=True
    ).exclude(original_price__lte=F('price')).select_related('category', 'brand')
    
    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'deals.html', {'page_obj': page_obj})

@smart_rate_limit(authenticated_limit=100, anonymous_limit=20, period=60)
def search_view(request):
    query = request.GET.get('q', '').strip()
    products = Product.objects.none()
    
    if query:
        products = Product.objects.filter(
            Q(name__icontains=query) | Q(description__icontains=query) |
            Q(brand__name__icontains=query) | Q(category__name__icontains=query),
            is_active=True
        ).select_related('category', 'brand').distinct()
    
    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'search_results.html', {'page_obj': page_obj, 'query': query})

# ============= Cart =============

def cart_view(request):
    cart = get_or_create_cart(request)
    cart_items = cart.items.all()
    return render(request, 'cart.html', {'cart': cart, 'cart_items': cart_items})

@require_GET
def cart_api(request):
    try:
        cart = get_or_create_cart(request)
        items = [
            {
                'id': item.id,
                'product_id': item.product.id,
                'product_name': item.product.name,
                'price': float(item.product.price),
                'quantity': item.quantity,
                'total': float(item.total_price),
            }
            for item in cart.items.select_related('product').all()
        ]
        return JsonResponse({
            'success': True, 
            'items': items,
            'cart_count': cart.total_items,
            'cart_total': float(cart.total_price)
        })
    except Exception as e:
        logger.error(f"Cart API error: {str(e)}")
        return JsonResponse({'success': False, 'error': 'Failed to load cart data'}, status=500)

@rate_limit('add_to_cart', limit=20, period=60)
@login_required
@require_POST
def add_to_cart(request):
    try:
        data = json.loads(request.body)
        product_id = data.get('product_id')
        quantity = int(data.get('quantity', 1))
        
        if not product_id:
            return JsonResponse({'success': False, 'error': 'Product ID is required.'}, status=400)
        
        if quantity <= 0:
            return JsonResponse({'success': False, 'error': 'Quantity must be greater than 0.'}, status=400)
        
        product = get_object_or_404(Product, id=product_id, is_active=True)
        
        if not product.is_in_stock:
            return JsonResponse({'success': False, 'error': f'{product.name} is out of stock.'}, status=400)
        
        if quantity > product.stock_quantity:
            return JsonResponse({'success': False, 'error': f'Only {product.stock_quantity} items available.'}, status=400)
        
        cart = get_or_create_cart(request)
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart, product=product, defaults={'quantity': quantity}
        )
        
        if not created:
            new_quantity = cart_item.quantity + quantity
            if new_quantity > product.stock_quantity:
                return JsonResponse({
                    'success': False,
                    'error': f'Cannot add more. Only {product.stock_quantity} items available.'
                }, status=400)
            cart_item.quantity = new_quantity
            cart_item.save()
        
        return JsonResponse({
            'success': True,
            'message': f'{product.name} added to cart successfully!',
            'cart_count': cart.total_items,
            'cart_total': float(cart.total_price)
        })
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data.'}, status=400)
    except ValueError:
        return JsonResponse({'success': False, 'error': 'Invalid quantity value.'}, status=400)
    except Exception as e:
        logger.error(f"Cart error: {str(e)}")
        return JsonResponse({'success': False, 'error': 'An unexpected error occurred.'}, status=500)

@login_required
@csrf_exempt
@require_POST
def clear_cart(request):
    try:
        cart = get_or_create_cart(request)
        item_count = cart.items.count()
        cart.items.all().delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Removed {item_count} items from cart',
            'cart_count': 0,
            'cart_total': 0
        })
    except Exception as e:
        logger.error(f"Clear cart error: {str(e)}")
        return JsonResponse({'success': False, 'error': 'An unexpected error occurred while clearing cart.'}, status=500)

@csrf_exempt
@require_POST
def remove_from_cart(request, item_id=None):
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body)
            item_id = data.get('item_id')
        
        if not item_id:
            return JsonResponse({'success': False, 'error': 'Item ID is required.'}, status=400)
        
        cart = get_or_create_cart(request)
        cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
        product_name = cart_item.product.name
        cart_item.delete()
        
        if request.content_type == 'application/json':
            return JsonResponse({
                'success': True,
                'message': f'{product_name} removed from cart',
                'cart_count': cart.total_items,
                'cart_total': float(cart.total_price)
            })
        else:
            messages.success(request, f'{product_name} removed from cart')
            return redirect('cart')
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data.'}, status=400)
    except Exception as e:
        logger.error(f"Remove from cart error: {str(e)}")
        if request.content_type == 'application/json':
            return JsonResponse({'success': False, 'error': 'An unexpected error occurred.'}, status=500)
        else:
            messages.error(request, 'An error occurred while removing the item.')
            return redirect('cart')

@csrf_exempt
@require_POST
def update_cart_quantity(request, item_id=None):
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body)
            item_id = data.get('item_id')
            quantity = int(data.get('quantity', 1))
        else:
            quantity = int(request.POST.get('quantity', 1))
        
        if not item_id:
            return JsonResponse({'success': False, 'error': 'Item ID is required.'}, status=400)
        
        if quantity <= 0:
            return JsonResponse({'success': False, 'error': 'Quantity must be greater than 0.'}, status=400)
        
        cart = get_or_create_cart(request)
        cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
        
        if quantity > cart_item.product.stock_quantity:
            return JsonResponse({
                'success': False,
                'error': f'Only {cart_item.product.stock_quantity} items available.',
                'max_quantity': cart_item.product.stock_quantity
            }, status=400)
        
        cart_item.quantity = quantity
        cart_item.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Cart updated successfully',
            'item_total': float(cart_item.total_price),
            'cart_count': cart.total_items,
            'cart_total': float(cart.total_price)
        })
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data.'}, status=400)
    except ValueError:
        return JsonResponse({'success': False, 'error': 'Invalid quantity value.'}, status=400)
    except Exception as e:
        logger.error(f"Update cart error: {str(e)}")
        return JsonResponse({'success': False, 'error': 'An unexpected error occurred.'}, status=500)

# ============= Wishlist =============

@login_required
def wishlist_view(request):
    try:
        wishlist_items = Wishlist.objects.filter(
            user=request.user
        ).select_related('product', 'product__brand').prefetch_related('product__images').order_by('-created_at')
        
        total_value = sum(
            float(item.product.price) if item.product and item.product.price else 0
            for item in wishlist_items
        )
        
        return render(request, 'wishlist.html', {'wishlist_items': wishlist_items, 'total_value': total_value})
    except Exception as e:
        logger.error(f"Wishlist view error: {str(e)}")
        messages.error(request, 'Error loading wishlist.')
        return render(request, 'wishlist.html', {'wishlist_items': [], 'total_value': 0})

@login_required
@require_GET
def wishlist_api(request):
    try:
        wishlist_items = Wishlist.objects.filter(user=request.user).select_related('product')
        items = [
            {
                'id': item.id,
                'product_id': item.product.id,
                'product_name': item.product.name,
                'product_price': float(item.product.price),
                'added_at': item.created_at.isoformat() if hasattr(item, 'created_at') else None,
            }
            for item in wishlist_items
        ]
        return JsonResponse({'success': True, 'items': items})
    except Exception as e:
        logger.error(f"Wishlist API error: {str(e)}")
        return JsonResponse({'success': False, 'error': 'Failed to load wishlist data'}, status=500)

@rate_limit('toggle_wishlist', limit=30, period=60)
@login_required
@require_POST
def toggle_wishlist(request):
    try:
        data = json.loads(request.body)
        product_id = data.get('product_id')
        
        if not product_id:
            return JsonResponse({'success': False, 'error': 'Product ID is required.'}, status=400)
        
        product = get_object_or_404(Product, id=product_id, is_active=True)
        wishlist_item = Wishlist.objects.filter(user=request.user, product=product).first()
        
        if wishlist_item:
            wishlist_item.delete()
            message = f'{product.name} removed from wishlist'
            added = False
        else:
            Wishlist.objects.create(user=request.user, product=product)
            message = f'{product.name} added to wishlist'
            added = True
        
        wishlist_count = Wishlist.objects.filter(user=request.user).count()
        
        return JsonResponse({
            'success': True,
            'message': message,
            'added': added,
            'wishlist_count': wishlist_count
        })
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data.'}, status=400)
    except Exception as e:
        logger.error(f"Wishlist toggle error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({'success': False, 'error': 'An unexpected error occurred.'}, status=500)

@login_required
@csrf_exempt
@require_POST
def clear_wishlist(request):
    try:
        deleted_count, _ = Wishlist.objects.filter(user=request.user).delete()
        return JsonResponse({'success': True, 'message': f'Cleared {deleted_count} items from wishlist'})
    except Exception as e:
        logger.error(f"Clear wishlist error: {str(e)}")
        return JsonResponse({'success': False, 'error': 'An unexpected error occurred while clearing wishlist.'}, status=500)

# ============= Address Management =============

@login_required
def manage_addresses(request):
    """View and manage all saved addresses"""
    addresses = Address.objects.filter(user=request.user)
    return render(request, 'manage_addresses.html', {'addresses': addresses})


@login_required
def add_address(request):
    """Add new address - supports both form display (GET) and submission (POST)"""
    if request.method == 'POST':
        try:
            full_name = request.POST.get('full_name', '').strip()
            phone = request.POST.get('phone', '').strip()
            email = request.POST.get('email', '').strip()
            address_line1 = request.POST.get('address_line1', '').strip()
            city = request.POST.get('city', '').strip()
            state = request.POST.get('state', '').strip()
            zip_code = request.POST.get('zip_code', '').strip()
            
            # Validation
            if not all([full_name, phone, email, address_line1, city, state, zip_code]):
                return JsonResponse(
                    {'success': False, 'error': 'All fields are required.'}, 
                    status=400
                )
            
            Address.objects.create(
                user=request.user,
                full_name=full_name,
                phone=phone,
                email=email,
                address_line1=address_line1,
                address_line2=request.POST.get('address_line2', '').strip(),
                city=city,
                state=state,
                zip_code=zip_code,
                country=request.POST.get('country', 'India').strip(),
                is_default=request.POST.get('is_default') == 'on'
            )
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True, 
                    'message': 'Address added successfully!'
                })
            else:
                messages.success(request, 'Address added successfully!')
                return redirect('manage_addresses')
                
        except Exception as e:
            logger.error(f"Add address error: {str(e)}")
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse(
                    {'success': False, 'error': 'Failed to add address.'}, 
                    status=500
                )
            else:
                messages.error(request, 'Failed to add address.')
                return redirect('add_address')
    
    # GET request - display form
    return render(request, 'add_address.html')


@login_required
def edit_address(request, address_id):
    """Edit existing address - supports both form display (GET) and submission (POST)"""
    address = get_object_or_404(Address, id=address_id, user=request.user)
    
    if request.method == 'POST':
        try:
            full_name = request.POST.get('full_name', '').strip()
            phone = request.POST.get('phone', '').strip()
            email = request.POST.get('email', '').strip()
            address_line1 = request.POST.get('address_line1', '').strip()
            city = request.POST.get('city', '').strip()
            state = request.POST.get('state', '').strip()
            zip_code = request.POST.get('zip_code', '').strip()
            
            # Validation
            if not all([full_name, phone, email, address_line1, city, state, zip_code]):
                return JsonResponse(
                    {'success': False, 'error': 'All fields are required.'}, 
                    status=400
                )
            
            address.full_name = full_name
            address.phone = phone
            address.email = email
            address.address_line1 = address_line1
            address.address_line2 = request.POST.get('address_line2', '').strip()
            address.city = city
            address.state = state
            address.zip_code = zip_code
            address.country = request.POST.get('country', 'India').strip()
            address.is_default = request.POST.get('is_default') == 'on'
            address.save()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True, 
                    'message': 'Address updated successfully!'
                })
            else:
                messages.success(request, 'Address updated successfully!')
                return redirect('manage_addresses')
                
        except Exception as e:
            logger.error(f"Edit address error: {str(e)}")
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse(
                    {'success': False, 'error': 'Failed to update address.'}, 
                    status=500
                )
            else:
                messages.error(request, 'Failed to update address.')
                return redirect('edit_address', address_id=address_id)
    
    # GET request - display form with existing data
    return render(request, 'edit_address.html', {'address': address})


@login_required
@require_POST
def delete_address(request, address_id):
    """Delete an address"""
    try:
        address = get_object_or_404(Address, id=address_id, user=request.user)
        was_default = address.is_default
        address.delete()
        
        # If deleted address was default, set first remaining address as default
        if was_default:
            first_address = Address.objects.filter(user=request.user).first()
            if first_address:
                first_address.is_default = True
                first_address.save()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True, 
                'message': 'Address deleted successfully!'
            })
        else:
            messages.success(request, 'Address deleted successfully!')
            return redirect('manage_addresses')
            
    except Exception as e:
        logger.error(f"Delete address error: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse(
                {'success': False, 'error': 'Failed to delete address.'}, 
                status=500
            )
        else:
            messages.error(request, 'Failed to delete address.')
            return redirect('manage_addresses')


@login_required
@require_POST
def set_default_address(request, address_id):
    """Set an address as default"""
    try:
        address = get_object_or_404(Address, id=address_id, user=request.user)
        
        # Unset all other defaults for this user
        Address.objects.filter(user=request.user).update(is_default=False)
        
        # Set this one as default
        address.is_default = True
        address.save()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True, 
                'message': 'Default address updated successfully!'
            })
        else:
            messages.success(request, 'Default address updated successfully!')
            return redirect('manage_addresses')
            
    except Exception as e:
        logger.error(f"Set default address error: {str(e)}")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse(
                {'success': False, 'error': 'Failed to update default address.'}, 
                status=500
            )
        else:
            messages.error(request, 'Failed to update default address.')
            return redirect('manage_addresses')
# ============= Checkout & Orders =============

@login_required
def checkout_view(request):
    cart = get_or_create_cart(request)
    
    if not cart.items.exists():
        messages.error(request, 'Your cart is empty.')
        return redirect('cart')
    
    default_address = Address.objects.filter(user=request.user, is_default=True).first()
    if not default_address:
        default_address = Address.objects.filter(user=request.user).first()
    
    return render(request, 'checkout.html', {'cart': cart, 'default_address': default_address})

@login_required
def buy_now_checkout(request, product_id):
    """Checkout for single product - NO TAX"""
    try:
        product = get_object_or_404(Product, id=product_id, is_active=True)
        quantity = int(request.GET.get('quantity', 1))
        
        if quantity <= 0 or quantity > product.stock_quantity:
            messages.error(request, 'Invalid quantity.')
            return redirect('product_detail', slug=product.slug)
        
        temp_cart_item = {
            'product': product,
            'quantity': quantity,
            'unit_price': product.price,
            'total_price': product.price * quantity
        }
        
        subtotal = product.price * quantity
        shipping_cost = Decimal('50.00')
        tax = Decimal('0.00')  # NO TAX
        total = subtotal + shipping_cost  # No tax added
        
        return render(request, 'buy_now_checkout.html', {
            'buy_now_mode': True,
            'buy_now_item': temp_cart_item,
            'cart_total_price': subtotal,
            'shipping_cost': shipping_cost,
            'tax': tax,
            'final_total': total,
            'user': request.user,
        })
    except Exception as e:
        logger.error(f"Buy now checkout error: {str(e)}")
        messages.error(request, 'An error occurred.')
        return redirect('home')

@rate_limit('place_order', limit=5, period=300)
@login_required
@require_POST
def place_order(request):
    """Place order from cart - NO TAX"""
    try:
        cart = get_or_create_cart(request)
        
        if not cart.items.exists():
            return JsonResponse({'success': False, 'error': 'Your cart is empty.'}, status=400)
        
        required_fields = {
            'shipping_address': 'Shipping address',
            'shipping_city': 'City',
            'shipping_state': 'State',
            'shipping_zip': 'ZIP code',
            'email': 'Email',
            'phone': 'Phone number'
        }
        
        form_data = {}
        errors = []
        
        for field, label in required_fields.items():
            value = request.POST.get(field, '').strip()
            if not value:
                errors.append(f'{label} is required.')
            form_data[field] = value
        
        if errors:
            return JsonResponse({'success': False, 'error': ' '.join(errors)}, status=400)
        
        try:
            validate_email(form_data['email'])
        except ValidationError:
            return JsonResponse({'success': False, 'error': 'Invalid email address.'}, status=400)
        
        if len(form_data['phone']) < 10:
            return JsonResponse({'success': False, 'error': 'Invalid phone number.'}, status=400)
        
        payment_method = request.POST.get('payment_method', 'cod').strip()
        
        # FIX: Better UPI provider handling
        upi_provider = ''
        if payment_method == 'upi':
            upi_provider = request.POST.get('upi_provider', '').strip()
            
            # Debug logging
            logger.info(f"UPI payment selected. Provider from POST: {upi_provider}")
            logger.info(f"All POST data: {request.POST.dict()}")
            
            if not upi_provider:
                return JsonResponse({
                    'success': False, 
                    'error': 'Please select a UPI provider (Google Pay, PhonePe, Paytm, or BHIM).'
                }, status=400)
            
            # Validate UPI provider
            valid_providers = ['googlepay', 'phonepe', 'paytm', 'bhim']
            if upi_provider not in valid_providers:
                return JsonResponse({
                    'success': False, 
                    'error': 'Invalid UPI provider selected.'
                }, status=400)
        
        if payment_method not in ['cod', 'upi']:
            return JsonResponse({'success': False, 'error': 'Invalid payment method.'}, status=400)
        
        with transaction.atomic():
            for cart_item in cart.items.select_related('product').select_for_update():
                if cart_item.product.track_inventory:
                    if cart_item.quantity > cart_item.product.stock_quantity:
                        return JsonResponse({
                            'success': False,
                            'error': f'Insufficient stock for {cart_item.product.name}. Only {cart_item.product.stock_quantity} available.'
                        }, status=400)
            
            # Calculate totals WITHOUT TAX
            subtotal = cart.total_price
            shipping_cost = Decimal('50.00')
            tax = Decimal('0.00')  # NO TAX
            total = subtotal + shipping_cost  # No tax added
            
            order = Order.objects.create(
                user=request.user,
                status='pending',
                payment_status='pending',
                subtotal=subtotal,
                shipping_cost=shipping_cost,
                tax=tax,
                total=total,
                payment_method=payment_method,
                upi_provider=upi_provider if payment_method == 'upi' else '',
                shipping_address=form_data['shipping_address'],
                shipping_city=form_data['shipping_city'],
                shipping_state=form_data['shipping_state'],
                shipping_zip=form_data['shipping_zip'],
                shipping_country=request.POST.get('shipping_country', 'India').strip(),
                email=form_data['email'],
                phone=form_data['phone'],
                notes=request.POST.get('notes', '').strip()
            )
            
            for cart_item in cart.items.all():
                OrderItem.objects.create(
                    order=order,
                    product=cart_item.product,
                    variant=getattr(cart_item, 'variant', ''),
                    price=cart_item.unit_price,
                    quantity=cart_item.quantity
                )
                
                # Update inventory directly using F() without assigning to instance
                if cart_item.product.track_inventory:
                    Product.objects.filter(id=cart_item.product.id).update(
                        stock_quantity=F('stock_quantity') - cart_item.quantity,
                        sales_count=F('sales_count') + cart_item.quantity
                    )
            
            cart.items.all().delete()
            
            logger.info(f"Order {order.order_number} placed - User: {request.user.username}, Payment: {payment_method}, UPI Provider: {upi_provider}, Total: {total}")
            
            return JsonResponse({
                'success': True,
                'message': f'Order {order.order_number} placed successfully!',
                'order_number': order.order_number,
                'payment_method': payment_method,
                'redirect_url': '/orders/'
            })
            
    except Exception as e:
        logger.error(f"Order placement error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({
            'success': False, 
            'error': f'An error occurred while placing your order. Please try again.'
        }, status=500)

@login_required
@csrf_exempt
@require_POST
def place_buy_now_order(request):
    """Place buy now order - NO TAX"""
    try:
        product_id = request.POST.get('product_id')
        quantity = int(request.POST.get('quantity', 1))
        product = get_object_or_404(Product, id=product_id, is_active=True)
        
        if quantity > product.stock_quantity:
            return JsonResponse({
                'success': False, 
                'error': f'Only {product.stock_quantity} items available.'
            }, status=400)
        
        required_fields = ['shipping_address', 'shipping_city', 'shipping_state', 'shipping_zip', 'email', 'phone']
        form_data = {field: request.POST.get(field, '').strip() for field in required_fields}
        
        if not all(form_data.values()):
            return JsonResponse({
                'success': False, 
                'error': 'All shipping fields are required.'
            }, status=400)
        
        try:
            validate_email(form_data['email'])
        except ValidationError:
            return JsonResponse({
                'success': False, 
                'error': 'Invalid email address.'
            }, status=400)
        
        payment_method = request.POST.get('payment_method', 'cod').strip()
        upi_provider = request.POST.get('upi_provider', '').strip() if payment_method == 'upi' else ''
        
        # Calculate totals WITHOUT TAX
        subtotal = product.price * quantity
        shipping_cost = Decimal('50.00')
        tax = Decimal('0.00')  # NO TAX
        total = subtotal + shipping_cost  # No tax added
        
        with transaction.atomic():
            order = Order.objects.create(
                user=request.user,
                status='pending',
                payment_status='pending',
                subtotal=subtotal,
                shipping_cost=shipping_cost,
                tax=tax,
                total=total,
                payment_method=payment_method,
                upi_provider=upi_provider,
                shipping_address=form_data['shipping_address'],
                shipping_city=form_data['shipping_city'],
                shipping_state=form_data['shipping_state'],
                shipping_zip=form_data['shipping_zip'],
                shipping_country=request.POST.get('shipping_country', 'India').strip(),
                email=form_data['email'],
                phone=form_data['phone'],
                notes=request.POST.get('notes', '').strip()
            )
            
            OrderItem.objects.create(
                order=order,
                product=product,
                price=product.price,
                quantity=quantity
            )
            
            if product.track_inventory:
                product.stock_quantity -= quantity
                product.sales_count += quantity
                product.save(update_fields=['stock_quantity', 'sales_count'])
            
            logger.info(f"Buy Now Order {order.order_number} created by {request.user.username}")
            
            return JsonResponse({
                'success': True,
                'message': f'Order {order.order_number} placed successfully!',
                'order_number': order.order_number,
                'redirect_url': '/orders/'
            })
    except Exception as e:
        logger.error(f"Place buy now order error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({
            'success': False, 
            'error': f'An error occurred while placing your order: {str(e)}'
        }, status=500)



@login_required
def orders_view(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product').order_by('-created_at')
    return render(request, 'orders.html', {'orders': orders})

@login_required
def order_details(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'order_details.html', {'order': order})

@login_required
@csrf_exempt
@require_POST
def cancel_order(request, order_id):
    """Cancel an order and restore inventory"""
    try:
        order = get_object_or_404(Order, id=order_id, user=request.user)
        
        # Check if order can be cancelled
        if order.status not in ['pending', 'processing']:
            return JsonResponse({
                'success': False,
                'error': f'Cannot cancel order. Current status: {order.get_status_display()}'
            }, status=400)
        
        # Update order status
        order.status = 'cancelled'
        order.save()
        
        # Restore inventory for all items using direct database update
        for item in order.items.all():
            if item.product.track_inventory:
                Product.objects.filter(id=item.product.id).update(
                    stock_quantity=F('stock_quantity') + item.quantity,
                    sales_count=F('sales_count') - item.quantity
                )
        
        logger.info(f"Order {order.order_number} cancelled by user {request.user.username}")
        
        return JsonResponse({
            'success': True, 
            'message': f'Order {order.order_number} has been cancelled successfully.'
        })
    except Exception as e:
        logger.error(f"Cancel order error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({
            'success': False, 
            'error': f'An error occurred while cancelling the order: {str(e)}'
        }, status=500)

@login_required
@require_http_methods(["GET"])
def track_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    status_history = getattr(order, 'status_history', None)
    if status_history:
        status_history = status_history.all().order_by('created_at')
    return render(request, 'orders/track_order.html', {'order': order, 'status_history': status_history})

@login_required
@require_http_methods(["GET"])
def get_order_status(request, order_id):
    try:
        order = get_object_or_404(Order, id=order_id, user=request.user)
        status_history = []
        if hasattr(order, 'status_history'):
            status_history = list(order.status_history.all().order_by('created_at').values(
                'status', 'description', 'location', 'created_at'
            ))
        
        estimated_delivery = None
        if hasattr(order, 'estimated_delivery_date') and order.estimated_delivery_date:
            estimated_delivery = order.estimated_delivery_date.strftime('%B %d, %Y')
        
        return JsonResponse({
            'success': True,
            'order': {
                'id': order.id,
                'order_number': order.order_number,
                'status': order.status,
                'created_at': order.created_at.strftime('%B %d, %Y at %I:%M %p'),
                'updated_at': order.updated_at.strftime('%B %d, %Y at %I:%M %p'),
                'estimated_delivery': estimated_delivery,
                'tracking_number': getattr(order, 'tracking_number', None),
                'carrier': getattr(order, 'carrier', None),
            },
            'status_history': status_history,
            'can_cancel': order.status in ['pending', 'processing'],
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@login_required
@require_http_methods(["POST"])
def subscribe_order_updates(request, order_id):
    try:
        order = get_object_or_404(Order, id=order_id, user=request.user)
        data = json.loads(request.body)
        notification_method = data.get('method', 'email')
        
        if not hasattr(order, 'notification_preferences'):
            return JsonResponse({'success': False, 'error': 'Notification preferences not supported'}, status=400)
        
        order.notification_preferences = {
            'method': notification_method,
            'subscribed': True,
            'subscribed_at': timezone.now().isoformat()
        }
        order.save()
        
        return JsonResponse({'success': True, 'message': f'You will receive updates via {notification_method}'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

# ============= User Profile =============

@login_required
def profile_view(request):
    try:
        recent_orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
        wishlist_items = Wishlist.objects.filter(
            user=request.user
        ).select_related('product', 'product__brand').prefetch_related('product__images')[:10]
        
        total_orders = Order.objects.filter(user=request.user).count()
        wishlist_count = Wishlist.objects.filter(user=request.user).count()
        
        total_spent_amount = Order.objects.filter(user=request.user).aggregate(total=Sum('total'))['total'] or Decimal('0.00')
        total_spent = f'₹{total_spent_amount:.2f}'
        member_since = request.user.date_joined.year
        user_addresses = Address.objects.filter(user=request.user)
        
        return render(request, 'profile.html', {
            'user': request.user,
            'recent_orders': recent_orders,
            'wishlist_items': wishlist_items,
            'user_addresses': user_addresses,
            'total_orders': total_orders,
            'wishlist_count': wishlist_count,
            'total_spent': total_spent,
            'member_since': member_since,
        })
    except Exception as e:
        logger.error(f"Profile view error: {str(e)}\n{traceback.format_exc()}")
        messages.error(request, 'Error loading profile.')
        return render(request, 'profile.html', {
            'user': request.user,
            'recent_orders': [],
            'wishlist_items': [],
            'user_addresses': [],
            'total_orders': 0,
            'wishlist_count': 0,
            'total_spent': '₹0.00',
            'member_since': request.user.date_joined.year if hasattr(request.user, 'date_joined') else 2025,
        })

@login_required
def edit_profile(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', '').strip()
        user.last_name = request.POST.get('last_name', '').strip()
        user.email = request.POST.get('email', '').strip()
        user.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile')
    
    return render(request, 'edit_profile.html', {'user': request.user})

@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password was successfully updated!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    
    return render(request, 'change_password.html', {'form': form})

@login_required
def account_settings(request):
    return render(request, 'account_settings.html', {'user': request.user})

@login_required
@require_POST
def upload_avatar(request):
    """Upload and save user avatar"""
    try:
        if not request.FILES.get('avatar'):
            return JsonResponse({
                'success': False, 
                'error': 'No file uploaded.'
            }, status=400)
        
        avatar = request.FILES['avatar']
        
        # Validate file type
        if not avatar.content_type.startswith('image/'):
            return JsonResponse({
                'success': False, 
                'error': 'Please upload a valid image file (JPG, PNG, GIF).'
            }, status=400)
        
        # Validate file size (5MB max)
        if avatar.size > 5 * 1024 * 1024:
            return JsonResponse({
                'success': False, 
                'error': 'File size too large. Maximum 5MB allowed.'
            }, status=400)
        
        # Get or create user profile
        from .models import UserProfile
        profile, created = UserProfile.objects.get_or_create(user=request.user)
        
        # Delete old avatar if exists
        if profile.avatar:
            import os
            old_avatar_path = profile.avatar.path
            if os.path.exists(old_avatar_path):
                os.remove(old_avatar_path)
        
        # Save new avatar
        profile.avatar = avatar
        profile.save()
        
        logger.info(f"Avatar uploaded successfully for user: {request.user.username}")
        
        return JsonResponse({
            'success': True, 
            'avatar_url': profile.avatar.url,
            'message': 'Avatar updated successfully!'
        })
        
    except Exception as e:
        logger.error(f"Avatar upload error: {str(e)}\n{traceback.format_exc()}")
        return JsonResponse({
            'success': False, 
            'error': f'Failed to upload avatar: {str(e)}'
        }, status=500)

# ============= Static Pages =============

def support_view(request):
    return render(request, 'support.html')

def shipping_info_view(request):
    return render(request, 'shipping_info.html')

def returns_view(request):
    return render(request, 'returns.html')

def warranty_view(request):
    return render(request, 'warranty.html')

def faq_view(request):
    return render(request, 'faq.html')

def privacy_policy_view(request):
    return render(request, 'privacy_policy.html')

def terms_of_service_view(request):
    return render(request, 'terms_of_service.html')

def cookie_policy_view(request):
    return render(request, 'cookie_policy.html')

def refund_policy_view(request):
    return render(request, 'refund_policy.html')

def handler404(request, exception):
    return render(request, '404.html', status=404)

def handler500(request):
    return render(request, '500.html', status=500)