# admin.py - Complete Admin Configuration for TechHub
# Location: C:\Users\Nithish kumar\projects\electrokart\backend\electrokart\admin.py

from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from django.urls import reverse
from .models import (
    Category, Brand, Product, ProductImage, ProductSpecification, ProductVariant,
    ProductCollection, ProductTag, Cart, CartItem, Wishlist, Review, 
    Order, OrderItem, OrderStatusHistory, Address,
    NewsletterSubscription, ContactMessage
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'icon', 'parent', 'product_count', 'is_active', 'sort_order', 'created_at']
    list_filter = ['is_active', 'parent', 'created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['created_at', 'updated_at']
    list_editable = ['sort_order', 'is_active']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'parent', 'icon', 'description')
        }),
        ('SEO', {
            'fields': ('meta_title', 'meta_description'),
            'classes': ('collapse',)
        }),
        ('Settings', {
            'fields': ('is_active', 'sort_order')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def product_count(self, obj):
        count = obj.product_count if hasattr(obj, 'product_count') else obj.products.filter(is_active=True).count()
        return format_html('<span style="color: green; font-weight: bold;">{}</span>', count)
    product_count.short_description = 'Active Products'


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'website', 'country', 'product_count', 'is_active', 'created_at']
    list_filter = ['is_active', 'country', 'created_at']
    search_fields = ['name', 'description', 'website']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'logo', 'description', 'website')
        }),
        ('Additional Info', {
            'fields': ('country', 'established_year')
        }),
        ('Settings', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        })
    )
    
    def product_count(self, obj):
        count = obj.product_count if hasattr(obj, 'product_count') else obj.products.filter(is_active=True).count()
        return format_html('<span style="color: blue; font-weight: bold;">{}</span>', count)
    product_count.short_description = 'Active Products'


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'image_preview', 'alt_text', 'is_primary', 'order', 'caption']
    readonly_fields = ['created_at', 'image_preview']
    
    def image_preview(self, obj):
        """Show thumbnail preview of uploaded image"""
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 80px; max-width: 120px; '
                'object-fit: cover; border-radius: 4px; border: 1px solid #ddd;" />',
                obj.image.url
            )
        return format_html('<span style="color: #999;">No image uploaded</span>')
    image_preview.short_description = 'Preview'


class ProductSpecificationInline(admin.TabularInline):
    model = ProductSpecification
    extra = 1
    fields = ['specification_group', 'name', 'value', 'order']


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0
    fields = ['name', 'sku', 'price_adjustment', 'stock_quantity', 'color', 'size', 'is_active']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'image_preview', 'category', 'brand', 'price_display', 'stock_info', 
        'stock_status', 'is_featured', 'is_active', 'created_at'
    ]
    list_filter = [
        'category', 'brand', 'stock_status', 'is_featured', 
        'is_active', 'product_type', 'is_digital', 'created_at'
    ]
    search_fields = ['name', 'description', 'sku', 'barcode']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = [
        'created_at', 'updated_at', 'views_count', 'sales_count', 
        'discount_percentage', 'average_rating', 'review_count'
    ]
    list_editable = ['is_featured', 'is_active', 'stock_status']
    inlines = [ProductImageInline, ProductSpecificationInline, ProductVariantInline]
    
    actions = ['mark_as_featured', 'unmark_as_featured', 'activate_products', 'deactivate_products']
    
    def image_preview(self, obj):
        primary_image = obj.images.filter(is_primary=True).first()
        if primary_image and primary_image.image:
            return format_html(
                '<img src="{}" width="50" height="50" style="object-fit: cover; border-radius: 4px;" />',
                primary_image.image.url
            )
        first_image = obj.images.first()
        if first_image and first_image.image:
            return format_html(
                '<img src="{}" width="50" height="50" style="object-fit: cover; border-radius: 4px;" />',
                first_image.image.url
            )
        return 'No image'
    image_preview.short_description = 'Preview'
    
    def price_display(self, obj):
        if obj.is_on_sale:
            return format_html(
                '<span style="color: red; text-decoration: line-through;">₹{}</span> <span style="color: green; font-weight: bold;">₹{}</span>',
                f'{float(obj.original_price):,.2f}', f'{float(obj.price):,.2f}'
            )
        return format_html('<span style="color: green; font-weight: bold;">₹{}</span>', f'{float(obj.price):,.2f}')
    price_display.short_description = 'Price'
    
    def stock_info(self, obj):
        if obj.stock_quantity <= 0:
            color = 'red'
            status = 'Out of Stock'
        elif obj.is_low_stock:
            color = 'orange'
            status = f'Low ({obj.stock_quantity})'
        else:
            color = 'green'
            status = f'In Stock ({obj.stock_quantity})'
        
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, status
        )
    stock_info.short_description = 'Stock'
    
    def mark_as_featured(self, request, queryset):
        queryset.update(is_featured=True)
        self.message_user(request, f'{queryset.count()} products marked as featured.')
    mark_as_featured.short_description = 'Mark as featured'
    
    def unmark_as_featured(self, request, queryset):
        queryset.update(is_featured=False)
        self.message_user(request, f'{queryset.count()} products unmarked as featured.')
    unmark_as_featured.short_description = 'Remove featured status'
    
    def activate_products(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f'{queryset.count()} products activated.')
    activate_products.short_description = 'Activate selected products'
    
    def deactivate_products(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f'{queryset.count()} products deactivated.')
    deactivate_products.short_description = 'Deactivate selected products'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('category', 'brand').prefetch_related('images')


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ['product', 'alt_text', 'is_primary', 'order', 'image_preview', 'created_at']
    list_filter = ['is_primary', 'created_at']
    search_fields = ['product__name', 'alt_text', 'caption']
    list_select_related = ['product']
    list_editable = ['is_primary', 'order']
    
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="50" height="50" style="object-fit: cover; border-radius: 4px;" />',
                obj.image.url
            )
        return 'No image'
    image_preview.short_description = 'Preview'


@admin.register(ProductSpecification)
class ProductSpecificationAdmin(admin.ModelAdmin):
    list_display = ['product', 'specification_group', 'name', 'value', 'order']
    list_filter = ['specification_group']
    search_fields = ['product__name', 'name', 'value']
    list_select_related = ['product']
    list_editable = ['order']


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ['parent_product', 'name', 'sku', 'final_price', 'stock_quantity', 'is_active', 'created_at']
    list_filter = ['is_active', 'color', 'size', 'created_at']
    search_fields = ['parent_product__name', 'name', 'sku']
    list_select_related = ['parent_product']
    readonly_fields = ['final_price', 'created_at', 'updated_at']


@admin.register(ProductCollection)
class ProductCollectionAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'product_count', 'is_active', 'is_featured', 'sort_order', 'created_at']
    list_filter = ['is_active', 'is_featured', 'created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ['products']
    list_editable = ['is_active', 'is_featured', 'sort_order']
    
    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Products'


@admin.register(ProductTag)
class ProductTagAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'color']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ['total_price', 'total_weight']
    fields = ['product', 'variant', 'quantity', 'total_price', 'total_weight']


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['user_display', 'session_key', 'total_items', 'total_price_display', 'created_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['user__username', 'session_key']
    readonly_fields = ['total_items', 'total_price', 'total_weight', 'created_at', 'updated_at']
    inlines = [CartItemInline]
    
    def user_display(self, obj):
        return obj.user.username if obj.user else f'Anonymous ({obj.session_key[:8]}...)'
    user_display.short_description = 'User'
    
    def total_price_display(self, obj):
        return format_html('<span style="color: green; font-weight: bold;">₹{}</span>', f'{float(obj.total_price):,.2f}')
    total_price_display.short_description = 'Total Price'


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['cart', 'product', 'variant', 'quantity', 'unit_price', 'total_price_display', 'created_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['product__name', 'cart__user__username']
    readonly_fields = ['unit_price', 'total_price', 'total_weight']
    
    def total_price_display(self, obj):
        return format_html('<span style="color: green; font-weight: bold;">₹{}</span>', obj.total_price)
    total_price_display.short_description = 'Total'


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'quantity', 'total_price_display', 'created_at']
    list_filter = ['created_at', 'user']
    search_fields = ['user__username', 'product__name']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at', 'total_price']
    
    def total_price_display(self, obj):
        return format_html('<span style="color: green; font-weight: bold;">₹{}</span>', obj.total_price)
    total_price_display.short_description = 'Total Price'


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = [
        'product', 'user', 'rating_display', 'title', 'is_verified_purchase', 
        'is_approved', 'helpful_count', 'created_at'
    ]
    list_filter = ['rating', 'is_verified_purchase', 'is_approved', 'created_at']
    search_fields = ['product__name', 'user__username', 'title', 'comment']
    readonly_fields = ['helpful_count', 'rating_stars', 'created_at', 'updated_at']
    actions = ['approve_reviews', 'disapprove_reviews']
    list_editable = ['is_approved']
    
    def rating_display(self, obj):
        stars = '⭐' * obj.rating + '☆' * (5 - obj.rating)
        return format_html('<span title="{} stars">{}</span>', obj.rating, stars)
    rating_display.short_description = 'Rating'
    
    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)
        self.message_user(request, f'{queryset.count()} reviews approved.')
    approve_reviews.short_description = 'Approve selected reviews'
    
    def disapprove_reviews(self, request, queryset):
        queryset.update(is_approved=False)
        self.message_user(request, f'{queryset.count()} reviews disapproved.')
    disapprove_reviews.short_description = 'Disapprove selected reviews'


# ==================== ADDRESS ADMIN ====================

@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'user', 'city', 'state', 'country', 'is_default', 'created_at']
    list_filter = ['is_default', 'country', 'state', 'created_at']
    search_fields = ['full_name', 'user__username', 'email', 'phone', 'city', 'state', 'address_line1']
    list_editable = ['is_default']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Contact Information', {
            'fields': ('user', 'full_name', 'email', 'phone')
        }),
        ('Address', {
            'fields': ('address_line1', 'address_line2', 'city', 'state', 'zip_code', 'country')
        }),
        ('Settings', {
            'fields': ('is_default',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


# ==================== ORDER ADMIN WITH TRACKING ====================

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product', 'quantity', 'price', 'get_total']
    can_delete = False
    fields = ['product', 'variant', 'quantity', 'price', 'get_total']
    
    def get_total(self, obj):
        return format_html('<span style="color: green; font-weight: bold;">₹{}</span>', obj.total_price)
    get_total.short_description = 'Total'
    
    def has_add_permission(self, request, obj=None):
        return False


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ['status_icon', 'status', 'description', 'location', 'created_at']
    can_delete = False
    ordering = ['-created_at']
    fields = ['status_icon', 'status', 'description', 'location', 'created_at']
    
    def status_icon(self, obj):
        return format_html('<span style="font-size: 20px;">{}</span>', obj.get_status_icon())
    status_icon.short_description = ''
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'order_number_link', 
        'user', 
        'status_badge', 
        'total_display',
        'tracking_info',
        'payment_status_badge',
        'created_at_display'
    ]
    list_filter = [
        'status', 
        'payment_status', 
        'payment_method',
        'created_at',
        'carrier'
    ]
    search_fields = [
        'order_number', 
        'user__username', 
        'user__email',
        'email',
        'phone',
        'tracking_number'
    ]
    readonly_fields = [
        'order_number',
        'created_at',
        'updated_at',
        'subtotal',
        'tax',
        'total',
        'progress_bar'
    ]
    
    fieldsets = (
        ('Order Information', {
            'fields': (
                'order_number',
                'user',
                'status',
                'payment_status',
                'payment_method',
                'upi_provider',
                'progress_bar',
            )
        }),
        ('Customer Details', {
            'fields': (
                'email',
                'phone',
            )
        }),
        ('Shipping Address', {
            'fields': (
                'shipping_address',
                'shipping_city',
                'shipping_state',
                'shipping_zip',
                'shipping_country',
            )
        }),
        ('Tracking Information', {
            'fields': (
                'tracking_number',
                'carrier',
                'estimated_delivery_date',
                'actual_delivery_date',
            ),
            'classes': ('wide',)
        }),
        ('Pricing', {
            'fields': (
                'subtotal',
                'shipping_cost',
                'tax',
                'total',
            )
        }),
        ('Additional Information', {
            'fields': (
                'notes',
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',)
        }),
    )
    
    inlines = [OrderItemInline, OrderStatusHistoryInline]
    
    date_hierarchy = 'created_at'
    
    actions = [
        'mark_as_confirmed',
        'mark_as_processing',
        'mark_as_packed',
        'mark_as_shipped',
        'mark_as_out_for_delivery',
        'mark_as_delivered',
        'mark_as_cancelled',
    ]
    
    def order_number_link(self, obj):
        # FIXED: Using correct app_label
        url = reverse('admin:backend_order_change', args=[obj.pk])
        return format_html('<a href="{}" style="font-weight: bold; color: #00f5ff;">{}</a>', url, obj.order_number)
    order_number_link.short_description = 'Order Number'
    
    def status_badge(self, obj):
        colors = {
            'pending': '#FFA500',
            'confirmed': '#00BFFF',
            'processing': '#3B82F6',
            'packed': '#9D4EDD',
            'shipped': '#7B2CBF',
            'out_for_delivery': '#9333EA',
            'delivered': '#22C55E',
            'cancelled': '#EF4444',
            'returned': '#F59E0B',
        }
        color = colors.get(obj.status, '#999')
        icon = obj.get_status_icon()
        return format_html(
            '<span style="background-color: {}; color: white; padding: 6px 14px; '
            'border-radius: 15px; font-weight: bold; font-size: 11px; '
            'text-transform: uppercase; display: inline-block;">{} {}</span>',
            color,
            icon,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def payment_status_badge(self, obj):
        colors = {
            'pending': '#FFA500',
            'paid': '#22C55E',
            'failed': '#EF4444',
            'refunded': '#999',
        }
        color = colors.get(obj.payment_status, '#999')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 10px; '
            'border-radius: 12px; font-weight: bold; font-size: 10px;">{}</span>',
            color,
            obj.get_payment_status_display()
        )
    payment_status_badge.short_description = 'Payment'
    
    def total_display(self, obj):
        return format_html('<span style="color: green; font-weight: bold; font-size: 13px;">₹{}</span>', f'{float(obj.total):,.2f}')
    total_display.short_description = 'Total'
    total_display.admin_order_field = 'total'
    
    def tracking_info(self, obj):
        if obj.tracking_number:
            return format_html(
                '<div style="line-height: 1.6;"><strong style="color: #00f5ff;">{}</strong><br>'
                '<small style="color: #666;">{}</small></div>',
                obj.tracking_number,
                obj.carrier or 'N/A'
            )
        return format_html('<span style="color: #999;">Not shipped yet</span>')
    tracking_info.short_description = 'Tracking'
    
    def created_at_display(self, obj):
        return obj.created_at.strftime('%b %d, %Y %I:%M %p')
    created_at_display.short_description = 'Order Date'
    created_at_display.admin_order_field = 'created_at'
    
    def progress_bar(self, obj):
        percentage = obj.get_progress_percentage()
        icon = obj.get_status_icon()
        description = obj.get_status_description()
        
        color = '#22c55e' if percentage == 100 else '#00f5ff'
        
        return format_html(
            '<div style="margin: 20px 0;">'
            '<div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">'
            '<span style="font-size: 2rem;">{}</span>'
            '<div style="flex: 1;">'
            '<div style="font-size: 1.2rem; font-weight: bold; color: {};">{}</div>'
            '<div style="color: #666; margin-top: 5px;">{}</div>'
            '</div>'
            '</div>'
            '<div style="width:100%; background:#e0e0e0; border-radius:10px; height:20px; overflow:hidden;">'
            '<div style="width:{}%; background:{}; height:100%; display:flex; align-items:center; '
            'justify-content:center; color:#fff; font-weight:bold; font-size:0.85rem; transition: width 0.3s ease;">'
            '{}%</div>'
            '</div>'
            '</div>',
            icon, color, obj.get_status_display(), description, 
            percentage, color, percentage
        )
    progress_bar.short_description = 'Order Progress'
    
    # Admin Actions
    def mark_as_confirmed(self, request, queryset):
        for order in queryset.filter(status='pending'):
            order.status = 'confirmed'
            order.save()
        count = queryset.filter(status='confirmed').count()
        self.message_user(request, f'{count} orders marked as confirmed.')
    mark_as_confirmed.short_description = '✅ Mark as Confirmed'
    
    def mark_as_processing(self, request, queryset):
        for order in queryset.filter(status__in=['pending', 'confirmed']):
            order.status = 'processing'
            order.save()
        count = queryset.filter(status='processing').count()
        self.message_user(request, f'{count} orders marked as processing.')
    mark_as_processing.short_description = '⚙️ Mark as Processing'
    
    def mark_as_packed(self, request, queryset):
        for order in queryset.filter(status='processing'):
            order.status = 'packed'
            order.save()
        count = queryset.filter(status='packed').count()
        self.message_user(request, f'{count} orders marked as packed.')
    mark_as_packed.short_description = '📦 Mark as Packed'
    
    def mark_as_shipped(self, request, queryset):
        for order in queryset.filter(status='packed'):
            order.status = 'shipped'
            order.save()
        count = queryset.filter(status='shipped').count()
        self.message_user(request, f'{count} orders marked as shipped.')
    mark_as_shipped.short_description = '🚚 Mark as Shipped'
    
    def mark_as_out_for_delivery(self, request, queryset):
        for order in queryset.filter(status='shipped'):
            order.status = 'out_for_delivery'
            order.save()
        count = queryset.filter(status='out_for_delivery').count()
        self.message_user(request, f'{count} orders marked as out for delivery.')
    mark_as_out_for_delivery.short_description = '🚛 Mark as Out for Delivery'
    
    def mark_as_delivered(self, request, queryset):
        for order in queryset.filter(status='out_for_delivery'):
            order.status = 'delivered'
            order.actual_delivery_date = timezone.now()
            order.save()
        count = queryset.filter(status='delivered').count()
        self.message_user(request, f'{count} orders marked as delivered.')
    mark_as_delivered.short_description = '🎉 Mark as Delivered'
    
    def mark_as_cancelled(self, request, queryset):
        for order in queryset.filter(status__in=['pending', 'confirmed', 'processing']):
            order.status = 'cancelled'
            order.save()
        count = queryset.filter(status='cancelled').count()
        self.message_user(request, f'{count} orders cancelled.')
    mark_as_cancelled.short_description = '❌ Cancel Orders'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user').prefetch_related('items__product')


@admin.register(OrderStatusHistory)
class OrderStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ['order', 'status_with_icon', 'description', 'location', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['order__order_number', 'description', 'location']
    readonly_fields = ['order', 'status', 'description', 'location', 'created_at']
    
    def status_with_icon(self, obj):
        return format_html('{} {}', obj.get_status_icon(), obj.get_status_display())
    status_with_icon.short_description = 'Status'
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False


# ==================== OTHER ADMINS ====================

@admin.register(NewsletterSubscription)
class NewsletterSubscriptionAdmin(admin.ModelAdmin):
    list_display = ['email', 'first_name', 'is_active', 'subscribed_at', 'unsubscribed_at']
    list_filter = ['is_active', 'subscribed_at']
    search_fields = ['email', 'first_name']
    readonly_fields = ['subscribed_at', 'unsubscribed_at', 'created_at', 'updated_at']
    actions = ['activate_subscriptions', 'deactivate_subscriptions']
    
    def activate_subscriptions(self, request, queryset):
        queryset.update(is_active=True, unsubscribed_at=None)
        self.message_user(request, f'{queryset.count()} subscriptions activated.')
    activate_subscriptions.short_description = 'Activate selected subscriptions'
    
    def deactivate_subscriptions(self, request, queryset):
        queryset.update(is_active=False, unsubscribed_at=timezone.now())
        self.message_user(request, f'{queryset.count()} subscriptions deactivated.')
    deactivate_subscriptions.short_description = 'Deactivate selected subscriptions'


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'subject', 'priority', 'is_responded', 'created_at']
    list_filter = ['subject', 'priority', 'is_responded', 'created_at']
    search_fields = ['name', 'email', 'message']
    readonly_fields = ['created_at', 'ip_address', 'user_agent', 'responded_at']
    actions = ['mark_as_responded', 'mark_as_not_responded']
    
    def mark_as_responded(self, request, queryset):
        queryset.update(
            is_responded=True, 
            responded_at=timezone.now(),
            responded_by=request.user
        )
        self.message_user(request, f'{queryset.count()} messages marked as responded.')
    mark_as_responded.short_description = 'Mark as responded'
    
    def mark_as_not_responded(self, request, queryset):
        queryset.update(is_responded=False, responded_at=None, responded_by=None)
        self.message_user(request, f'{queryset.count()} messages marked as not responded.')
    mark_as_not_responded.short_description = 'Mark as not responded'


# Customize admin site
admin.site.site_header = "TechHub Administration"
admin.site.site_title = "TechHub Admin Portal"
admin.site.index_title = "Welcome to TechHub Administration Dashboard"