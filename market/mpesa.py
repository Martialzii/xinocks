"""Thin Daraja client: token, STK Push, STK Push query. All secrets come from Django settings."""
import base64
import json
import re
import urllib.request
from datetime import datetime

from django.conf import settings


def _base_url():
    return 'https://api.safaricom.co.ke' if settings.MPESA_ENV == 'production' else 'https://sandbox.safaricom.co.ke'


def normalize_phone(raw):
    """Return 2547XXXXXXXX / 2541XXXXXXXX, or None if the number is not a valid Kenyan mobile."""
    digits = re.sub(r'[\s+\-]', '', raw or '')
    if digits.startswith('0'):
        digits = '254' + digits[1:]
    return digits if re.fullmatch(r'254[17]\d{8}', digits) else None


def _post(path, payload, token):
    req = urllib.request.Request(
        _base_url() + path, data=json.dumps(payload).encode(), method='POST',
        headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode())


def get_token():
    auth = base64.b64encode(f'{settings.MPESA_CONSUMER_KEY}:{settings.MPESA_CONSUMER_SECRET}'.encode()).decode()
    req = urllib.request.Request(
        _base_url() + '/oauth/v1/generate?grant_type=client_credentials',
        headers={'Authorization': f'Basic {auth}'})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode())['access_token']


def _password():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    raw = f'{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{timestamp}'
    return base64.b64encode(raw.encode()).decode(), timestamp


def stk_push(phone, amount, account_ref, description, callback_url):
    password, timestamp = _password()
    return _post('/mpesa/stkpush/v1/processrequest', {
        'BusinessShortCode': settings.MPESA_SHORTCODE, 'Password': password, 'Timestamp': timestamp,
        'TransactionType': 'CustomerPayBillOnline', 'Amount': amount, 'PartyA': phone,
        'PartyB': settings.MPESA_SHORTCODE, 'PhoneNumber': phone, 'CallBackURL': callback_url,
        'AccountReference': account_ref[:12], 'TransactionDesc': description[:13]}, get_token())


def stk_query(checkout_request_id):
    """Ask Safaricom directly whether this payment succeeded (does not trust the callback body)."""
    password, timestamp = _password()
    return _post('/mpesa/stkpushquery/v1/query', {
        'BusinessShortCode': settings.MPESA_SHORTCODE, 'Password': password, 'Timestamp': timestamp,
        'CheckoutRequestID': checkout_request_id}, get_token())
