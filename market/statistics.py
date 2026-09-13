from django.db.models import Avg, Count, Sum

from .models import Category, Product


class MarketStatisticsSource:
    """Build market statistics from the currently visible product source."""

    def __init__(self, product_model=Product, category_model=Category):
        self.product_model = product_model
        self.category_model = category_model

    def build(self):
        available_products = self.product_model.objects.filter(available=True)
        summary = available_products.aggregate(
            average_price=Avg('price'),
            inventory_units=Sum('stock'),
        )
        category_breakdown = available_products.values('category__name').annotate(
            product_count=Count('id')
        ).order_by('category__name')

        return {
            'available_products': available_products.count(),
            'categories': self.category_model.objects.filter(
                products__available=True
            ).distinct().count(),
            'average_price': summary['average_price'],
            'inventory_units': summary['inventory_units'] or 0,
            'in_stock_products': available_products.filter(stock__gt=0).count(),
            'out_of_stock_products': available_products.filter(stock__lte=0).count(),
            'category_breakdown': [
                {
                    'name': item['category__name'],
                    'product_count': item['product_count'],
                }
                for item in category_breakdown
            ],
        }


def build_market_statistics():
    return MarketStatisticsSource().build()