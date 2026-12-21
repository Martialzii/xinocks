
import base64
import hmac
import json
import logging
import os
import urllib.request
from datetime import timedelta

from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt

from . import mpesa
from .models import Category, Payment, Product, SubscriptionPlan, UserProfile


def product_list(request):
    categories = Category.objects.all()
    products = Product.objects.filter(available=True)
    return render(request, 'market/product/list.html', {
        'categories': categories,
        'products': products
    })


def product_detail(request, id, slug):
    product = get_object_or_404(Product, id=id, slug=slug, available=True)
    return render(request, 'market/product/detail.html', {'product': product})


@login_required
def subscription_checkout(request):
    plan = SubscriptionPlan.objects.first() or SubscriptionPlan.objects.create()
    return render(request, 'market/subscribe.html', {
        'plan': plan,
        'price_kes': settings.MPESA_PRICE_KES,
    })


def payment_success(request):
    """Display-only page. It never grants premium: only a verified M-Pesa callback does (see mpesa_callback)."""
    is_premium = request.user.is_authenticated and UserProfile.objects.filter(
        user=request.user, is_premium=True).exists()
    return render(request, 'market/success.html', {'is_premium': is_premium})


@csrf_exempt
def create_paypal_order(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    plan = SubscriptionPlan.objects.first() or SubscriptionPlan.objects.create()
    price = str(plan.price) if plan else '9.99'

    client_id = getattr(settings, 'PAYPAL_CLIENT_ID', None) or os.getenv('PAYPAL_CLIENT_ID', '')
    client_secret = getattr(settings, 'PAYPAL_CLIENT_SECRET', None) or os.getenv('PAYPAL_CLIENT_SECRET', '')
    api_base_url = getattr(settings, 'PAYPAL_API_BASE_URL', 'https://api-m.sandbox.paypal.com').rstrip('/')

    if client_id and client_secret:
        try:
            auth_header = base64.b64encode(f'{client_id}:{client_secret}'.encode()).decode()
            token_request = urllib.request.Request(
                f'{api_base_url}/v1/oauth2/token',
                data=b'grant_type=client_credentials',
                method='POST',
                headers={
                    'Authorization': f'Basic {auth_header}',
                    'Accept': 'application/json',
                    'Accept-Language': 'en_US',
                },
            )
            with urllib.request.urlopen(token_request, timeout=20) as token_response:
                token_payload = json.loads(token_response.read().decode())

            access_token = token_payload.get('access_token')
            if not access_token:
                raise RuntimeError('PayPal access token was not returned')

            order_payload = {
                'intent': 'CAPTURE',
                'purchase_units': [{
                    'amount': {
                        'currency_code': 'USD',
                        'value': price,
                    }
                }],
                'application_context': {
                    'return_url': request.build_absolute_uri(reverse('market:payment_success')),
                    'cancel_url': request.build_absolute_uri(reverse('market:subscription_checkout')),
                },
            }
            order_request = urllib.request.Request(
                f'{api_base_url}/v2/checkout/orders',
                data=json.dumps(order_payload).encode(),
                method='POST',
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {access_token}',
                },
            )
            with urllib.request.urlopen(order_request, timeout=20) as order_response:
                order_data = json.loads(order_response.read().decode())

            return JsonResponse({
                'verified_price': price,
                'currency': 'USD',
                'order_id': order_data.get('id', f'demo-{plan.id}'),
                'payee_email': settings.PAYPAL_RECEIVER_EMAIL,
            })
        except Exception as exc:
            return JsonResponse({
                'verified_price': price,
                'currency': 'USD',
                'order_id': f'demo-{plan.id}',
                'payee_email': settings.PAYPAL_RECEIVER_EMAIL,
                'error': str(exc),
            }, status=502)

    return JsonResponse({
        'verified_price': price,
        'currency': 'USD',
        'order_id': f'demo-{plan.id}',
        'payee_email': settings.PAYPAL_RECEIVER_EMAIL,
    })


def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('market:product_list')
    else:
        form = UserCreationForm()
    return render(request, 'market/signup.html', {'form': form})


logger = logging.getLogger(__name__)
ACK = {'ResultCode': 0, 'ResultDesc': 'Accepted'}


def _activate_premium(user):
    plan = SubscriptionPlan.objects.first()
    months = plan.duration_months if plan else 1
    profile, _ = UserProfile.objects.get_or_create(user=user)
    start = max(timezone.now(), profile.subscription_end or timezone.now())
    profile.is_premium = True
    profile.subscription_end = start + timedelta(days=30 * months)
    profile.save()


@login_required
@require_POST
def mpesa_pay(request):
    """Start an STK Push. The amount is fixed by the server, never taken from the browser."""
    phone = mpesa.normalize_phone(request.POST.get('phone'))
    if not phone:
        return JsonResponse({'error': 'Enter a valid Safaricom number, e.g. 07XXXXXXXX'}, status=400)
    if not settings.MPESA_CALLBACK_BASE_URL or not settings.MPESA_CALLBACK_TOKEN:
        return JsonResponse({'error': 'Payments are not configured'}, status=503)
    callback_url = settings.MPESA_CALLBACK_BASE_URL.rstrip('/') + reverse(
        'market:mpesa_callback', args=[settings.MPESA_CALLBACK_TOKEN])
    amount = settings.MPESA_PRICE_KES
    try:
        result = mpesa.stk_push(phone, amount, 'Xinocks', 'Premium', callback_url)
    except Exception:
        logger.exception('STK push failed')
        return JsonResponse({'error': 'Could not reach M-Pesa, try again'}, status=502)
    if str(result.get('ResponseCode')) != '0' or not result.get('CheckoutRequestID'):
        return JsonResponse({'error': 'M-Pesa rejected the request'}, status=502)
    payment = Payment.objects.create(
        user=request.user, phone=phone, amount=amount,
        checkout_request_id=result['CheckoutRequestID'],
        merchant_request_id=result.get('MerchantRequestID', ''))
    return JsonResponse({'payment_id': payment.id, 'status': payment.status})


@csrf_exempt
@require_POST
def mpesa_callback(request, token):
    """Safaricom calls this. Nothing in the body is trusted until Safaricom confirms it via STK query."""
    if not settings.MPESA_CALLBACK_TOKEN or not hmac.compare_digest(token, settings.MPESA_CALLBACK_TOKEN):
        return JsonResponse({'error': 'not found'}, status=404)
    try:
        body = json.loads(request.body.decode())['Body']['stkCallback']
        checkout_id = body['CheckoutRequestID']
        result_code = str(body['ResultCode'])
    except (ValueError, KeyError, TypeError):
        return JsonResponse(ACK)  # malformed: acknowledge, change nothing

    with transaction.atomic():
        payment = Payment.objects.select_for_update().filter(checkout_request_id=checkout_id).first()
        if payment is None or payment.status != Payment.PENDING:
            return JsonResponse(ACK)  # unknown id or replay: nothing to do

        if result_code != '0':
            payment.status = Payment.FAILED
            payment.result_desc = str(body.get('ResultDesc', ''))[:255]
            payment.save()
            return JsonResponse(ACK)

        items = {i.get('Name'): i.get('Value') for i in body.get('CallbackMetadata', {}).get('Item', [])}
        try:
            paid_ok = float(items.get('Amount', -1)) == float(payment.amount)
        except (TypeError, ValueError):
            paid_ok = False
        try:
            confirmed = str(mpesa.stk_query(checkout_id).get('ResultCode')) == '0'
        except Exception:
            logger.exception('STK query failed; leaving payment pending')
            return JsonResponse(ACK)

        if paid_ok and confirmed:
            payment.status = Payment.SUCCESS
            payment.mpesa_receipt = str(items.get('MpesaReceiptNumber', ''))[:40]
            payment.save()
            _activate_premium(payment.user)
        else:
            payment.status = Payment.FAILED
            payment.result_desc = 'Amount mismatch or not confirmed by M-Pesa'
            payment.save()
            logger.warning('Payment %s rejected: amount_ok=%s confirmed=%s', payment.id, paid_ok, confirmed)
    return JsonResponse(ACK)


@login_required
@require_GET
def payment_status(request, payment_id):
    """Frontend polls this. A user can only see their own payments."""
    payment = get_object_or_404(Payment, id=payment_id, user=request.user)
    return JsonResponse({'status': payment.status})
