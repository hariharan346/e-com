from functools import wraps
from django.core.cache import cache
from django.http import JsonResponse
import logging

logger = logging.getLogger(__name__)


def rate_limit(key_prefix, limit=10, period=60):
    """
    Rate limiting decorator to prevent abuse
    
    Args:
        key_prefix (str): Unique identifier for this rate limit (e.g., 'add_to_cart')
        limit (int): Maximum number of requests allowed
        period (int): Time period in seconds
    
    Usage:
        @rate_limit('add_to_cart', limit=20, period=60)
        def add_to_cart(request):
            pass
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            # Create unique cache key based on user or IP
            if request.user.is_authenticated:
                cache_key = f"rate_limit:{key_prefix}:user_{request.user.id}"
            else:
                ip_address = request.META.get('REMOTE_ADDR', 'unknown')
                cache_key = f"rate_limit:{key_prefix}:ip_{ip_address}"
            
            # Get current request count
            request_count = cache.get(cache_key, 0)
            
            # Check if limit exceeded
            if request_count >= limit:
                logger.warning(f"Rate limit exceeded for {cache_key}")
                return JsonResponse({
                    'success': False,
                    'error': f'Too many requests. Please try again in {period} seconds.',
                    'retry_after': period
                }, status=429)
            
            # Increment counter
            if request_count == 0:
                # First request - set with expiration
                cache.set(cache_key, 1, period)
            else:
                # Increment existing counter
                cache.incr(cache_key)
            
            # Call the actual view
            return view_func(request, *args, **kwargs)
        
        return wrapped
    return decorator


# Alternative: More flexible rate limiter with multiple tiers
def smart_rate_limit(authenticated_limit=50, anonymous_limit=10, period=60):
    """
    Smart rate limiter with different limits for authenticated/anonymous users
    
    Usage:
        @smart_rate_limit(authenticated_limit=50, anonymous_limit=10, period=60)
        def my_view(request):
            pass
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if request.user.is_authenticated:
                limit = authenticated_limit
                cache_key = f"rate_limit:{view_func.__name__}:user_{request.user.id}"
            else:
                limit = anonymous_limit
                ip_address = request.META.get('REMOTE_ADDR', 'unknown')
                cache_key = f"rate_limit:{view_func.__name__}:ip_{ip_address}"
            
            request_count = cache.get(cache_key, 0)
            
            if request_count >= limit:
                logger.warning(f"Rate limit exceeded for {cache_key}")
                return JsonResponse({
                    'success': False,
                    'error': f'Too many requests. Please try again in {period} seconds.',
                    'limit': limit,
                    'retry_after': period
                }, status=429)
            
            if request_count == 0:
                cache.set(cache_key, 1, period)
            else:
                cache.incr(cache_key)
            
            return view_func(request, *args, **kwargs)
        
        return wrapped
    return decorator
