from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Category, Product, SubscriptionPlan, UserProfile
from .views import build_market_statistics


class MarketStatisticsTests(TestCase):
    def setUp(self):
        active_category = Category.objects.create(name='Active')
        inactive_category = Category.objects.create(name='Inactive')
        Product.objects.create(
            category=active_category,
            name='Available one',
            price='10.00',
            stock=3,
            available=True,
        )
        Product.objects.create(
            category=active_category,
            name='Available two',
            price='20.00',
            stock=5,
            available=True,
        )
        Product.objects.create(
            category=inactive_category,
            name='Hidden product',
            price='99.00',
            stock=20,
            available=False,
        )

    def test_statistics_only_include_available_market_inventory(self):
        statistics = build_market_statistics()

        self.assertEqual(statistics['available_products'], 2)
        self.assertEqual(statistics['categories'], 1)
        self.assertEqual(statistics['average_price'], 15)
        self.assertEqual(statistics['inventory_units'], 8)
        self.assertEqual(statistics['in_stock_products'], 2)
        self.assertEqual(statistics['out_of_stock_products'], 0)
        self.assertEqual(statistics['category_breakdown'], [
            {'name': 'Active', 'product_count': 2},
        ])

    def test_statistics_endpoint_returns_json_summary(self):
        response = self.client.get(reverse('market:market_statistics'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['available_products'], 2)
        self.assertEqual(response.json()['average_price'], '15')


class CreatePaypalOrderTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='tester', password='secret123')
        self.plan = SubscriptionPlan.objects.create(price='12.50')

    def test_authenticated_user_receives_order_payload(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('market:create_paypal_order'))

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['verified_price'], '12.50')
        self.assertEqual(data['currency'], 'USD')
        self.assertIn('order_id', data)
        self.assertEqual(data['payee_email'], 'cyrussifa@yahoo.com')


class PaymentSuccessTests(TestCase):
    def test_pending_user_in_session_is_marked_premium(self):
        user = get_user_model().objects.create_user(username='premium-user', password='secret123')
        session = self.client.session
        session['pending_premium_user_id'] = user.id
        session.save()

        response = self.client.get(reverse('market:payment_success'))

        self.assertEqual(response.status_code, 200)
        profile = UserProfile.objects.get(user=user)
        self.assertTrue(profile.is_premium)
