import json
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from . import mpesa
from .models import Payment, SubscriptionPlan, UserProfile

TOKEN = 'cb-secret-token'
MPESA = dict(MPESA_CALLBACK_TOKEN=TOKEN, MPESA_CALLBACK_BASE_URL='https://example.ngrok.app', MPESA_PRICE_KES=100)


def callback_body(checkout_id, code=0, amount=100, receipt='QWE123'):
    stk = {'MerchantRequestID': 'm1', 'CheckoutRequestID': checkout_id, 'ResultCode': code, 'ResultDesc': 'x'}
    if code == 0:
        stk['CallbackMetadata'] = {'Item': [{'Name': 'Amount', 'Value': amount},
                                            {'Name': 'MpesaReceiptNumber', 'Value': receipt}]}
    return json.dumps({'Body': {'stkCallback': stk}})


class PaymentSuccessPageTests(TestCase):
    def test_success_page_never_grants_premium(self):
        user = get_user_model().objects.create_user(username='u', password='x')
        self.client.force_login(user)
        session = self.client.session
        session['pending_premium_user_id'] = user.id  # the old exploit path
        session.save()
        self.assertEqual(self.client.get(reverse('market:payment_success')).status_code, 200)
        self.assertFalse(UserProfile.objects.filter(user=user, is_premium=True).exists())

    def test_anonymous_visit_grants_nothing(self):
        self.client.get(reverse('market:payment_success'))
        self.assertEqual(UserProfile.objects.filter(is_premium=True).count(), 0)


class PhoneTests(TestCase):
    def test_normalize(self):
        self.assertEqual(mpesa.normalize_phone('0712 345 678'), '254712345678')
        self.assertEqual(mpesa.normalize_phone('+254112345678'), '254112345678')
        self.assertIsNone(mpesa.normalize_phone('12345'))
        self.assertIsNone(mpesa.normalize_phone(None))


@override_settings(**MPESA)
class InitiateTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='u', password='x')

    def test_requires_login(self):
        r = self.client.post(reverse('market:mpesa_pay'), {'phone': '0712345678'})
        self.assertEqual(r.status_code, 302)

    def test_amount_comes_from_server_not_browser(self):
        self.client.force_login(self.user)
        with mock.patch('market.views.mpesa.stk_push', return_value={'ResponseCode': '0', 'CheckoutRequestID': 'ws_1', 'MerchantRequestID': 'm'}) as push:
            r = self.client.post(reverse('market:mpesa_pay'), {'phone': '0712345678', 'amount': '1'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(push.call_args[0][1], 100)
        self.assertEqual(Payment.objects.get().amount, 100)
        self.assertTrue(push.call_args[0][4].endswith(f'/mpesa/callback/{TOKEN}/'))

    def test_bad_phone_rejected(self):
        self.client.force_login(self.user)
        r = self.client.post(reverse('market:mpesa_pay'), {'phone': 'abc'})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)


@override_settings(**MPESA)
class CallbackTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='u', password='x')
        SubscriptionPlan.objects.create(price='1.00', duration_months=1)
        self.p = Payment.objects.create(user=self.user, phone='254712345678', amount=100, checkout_request_id='ws_1')
        self.url = reverse('market:mpesa_callback', args=[TOKEN])

    def post(self, body, url=None):
        return self.client.post(url or self.url, body, content_type='application/json')

    def premium(self):
        return UserProfile.objects.filter(user=self.user, is_premium=True).exists()

    def test_verified_success_grants_premium_with_expiry(self):
        with mock.patch('market.views.mpesa.stk_query', return_value={'ResultCode': '0'}):
            self.assertEqual(self.post(callback_body('ws_1')).status_code, 200)
        self.p.refresh_from_db()
        self.assertEqual((self.p.status, self.p.mpesa_receipt), ('success', 'QWE123'))
        self.assertTrue(self.premium())
        self.assertIsNotNone(UserProfile.objects.get(user=self.user).subscription_end)

    def test_wrong_token_is_404_and_changes_nothing(self):
        r = self.post(callback_body('ws_1'), reverse('market:mpesa_callback', args=['guess']))
        self.assertEqual(r.status_code, 404)
        self.assertFalse(self.premium())

    def test_forged_success_rejected_when_mpesa_does_not_confirm(self):
        with mock.patch('market.views.mpesa.stk_query', return_value={'ResultCode': '1032'}):
            self.post(callback_body('ws_1'))
        self.p.refresh_from_db()
        self.assertEqual(self.p.status, 'failed')
        self.assertFalse(self.premium())

    def test_amount_mismatch_rejected(self):
        with mock.patch('market.views.mpesa.stk_query', return_value={'ResultCode': '0'}):
            self.post(callback_body('ws_1', amount=1))
        self.assertFalse(self.premium())
        self.p.refresh_from_db()
        self.assertEqual(self.p.status, 'failed')

    def test_failed_payment_does_not_grant(self):
        self.post(callback_body('ws_1', code=1032))
        self.p.refresh_from_db()
        self.assertEqual(self.p.status, 'failed')
        self.assertFalse(self.premium())

    def test_unknown_checkout_id_ignored(self):
        with mock.patch('market.views.mpesa.stk_query', return_value={'ResultCode': '0'}) as q:
            self.assertEqual(self.post(callback_body('ws_unknown')).status_code, 200)
        q.assert_not_called()
        self.assertFalse(self.premium())

    def test_replay_does_not_extend_twice(self):
        with mock.patch('market.views.mpesa.stk_query', return_value={'ResultCode': '0'}) as q:
            self.post(callback_body('ws_1'))
            end1 = UserProfile.objects.get(user=self.user).subscription_end
            self.post(callback_body('ws_1'))
        self.assertEqual(q.call_count, 1)
        self.assertEqual(UserProfile.objects.get(user=self.user).subscription_end, end1)

    def test_query_error_leaves_payment_pending(self):
        with mock.patch('market.views.mpesa.stk_query', side_effect=OSError('down')):
            self.assertEqual(self.post(callback_body('ws_1')).status_code, 200)
        self.p.refresh_from_db()
        self.assertEqual(self.p.status, 'pending')
        self.assertFalse(self.premium())

    def test_malformed_body_is_harmless(self):
        self.assertEqual(self.post('not json').status_code, 200)
        self.assertEqual(self.post('{"Body": {}}').status_code, 200)

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)


@override_settings(**MPESA)
class StatusTests(TestCase):
    def test_user_cannot_see_someone_elses_payment(self):
        U = get_user_model()
        a, b = U.objects.create_user('a', password='x'), U.objects.create_user('b', password='x')
        p = Payment.objects.create(user=a, phone='254712345678', amount=100, checkout_request_id='ws_9')
        self.client.force_login(b)
        self.assertEqual(self.client.get(reverse('market:payment_status', args=[p.id])).status_code, 404)
        self.client.force_login(a)
        self.assertEqual(self.client.get(reverse('market:payment_status', args=[p.id])).json(), {'status': 'pending'})


class CreatePaypalOrderTests(TestCase):
    def test_authenticated_user_receives_order_payload(self):
        user = get_user_model().objects.create_user(username='tester', password='secret123')
        SubscriptionPlan.objects.create(price='12.50')
        self.client.force_login(user)
        data = self.client.post(reverse('market:create_paypal_order')).json()
        self.assertEqual(data['verified_price'], '12.50')
        self.assertEqual(data['payee_email'], settings.PAYPAL_RECEIVER_EMAIL)


@override_settings(**MPESA)
class PagesTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='u', password='x')

    def test_subscribe_page_has_mpesa_form_and_server_price(self):
        self.client.force_login(self.user)
        html = self.client.get(reverse('market:subscription_checkout')).content.decode()
        self.assertIn(reverse('market:mpesa_pay'), html)
        self.assertIn('name="phone"', html)
        self.assertIn('csrfmiddlewaretoken', html)
        self.assertIn('KES 100', html)
        self.assertNotIn('paypal', html.lower())

    def test_subscribe_requires_login(self):
        r = self.client.get(reverse('market:subscription_checkout'))
        self.assertEqual(r.status_code, 302)
        self.assertIn('/login/', r['Location'])

    def test_success_page_text_follows_real_status(self):
        self.client.force_login(self.user)
        self.assertIn('not confirmed', self.client.get(reverse('market:payment_success')).content.decode())
        UserProfile.objects.create(user=self.user, is_premium=True)
        self.assertIn('now active', self.client.get(reverse('market:payment_success')).content.decode())
