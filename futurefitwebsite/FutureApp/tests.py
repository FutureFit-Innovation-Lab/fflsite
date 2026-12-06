import io
import shutil
import tempfile
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Order, ProductImage, Store

TEMP_MEDIA = tempfile.mkdtemp()


def make_image(name='test.jpg', color='red'):
    buf = io.BytesIO()
    Image.new('RGB', (40, 40), color).save(buf, 'JPEG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/jpeg')


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class StoreTestBase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def make_product(self, name='Wind Turbines', price='200000', old_price=None, badge='New', extra_images=0):
        product = Store.objects.create(
            name=name, image=make_image(), description='The Wind Turbines 600W, 800W, 1000W.',
            price=Decimal(price), old_price=Decimal(old_price) if old_price else None, badge=badge,
        )
        for i in range(extra_images):
            ProductImage.objects.create(product=product, image=make_image(f'extra{i}.jpg', 'blue'), order=i)
        return product


class ProductModelTests(StoreTestBase):
    def test_slug_is_generated_and_unique(self):
        a = self.make_product(name='NFC kit')
        b = self.make_product(name='NFC kit')
        self.assertEqual(a.slug, 'nfc-kit')
        self.assertEqual(b.slug, 'nfc-kit-2')

    def test_editing_saves_changes(self):
        p = self.make_product()
        p.price = Decimal('150000')
        p.save()
        p.refresh_from_db()
        self.assertEqual(p.price, Decimal('150000'))

    def test_gallery_has_main_then_extra_images(self):
        p = self.make_product(extra_images=2)
        self.assertEqual(len(p.gallery), 3)
        self.assertEqual(p.gallery[0], p.image)

    def test_on_sale(self):
        self.assertTrue(self.make_product(price='8000', old_price='11250').on_sale)
        self.assertFalse(self.make_product(price='8000').on_sale)


class AdminTests(StoreTestBase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser('admin', 'admin@example.com', 'pass12345')
        self.client.force_login(self.admin)

    def test_admin_add_product_with_multiple_images(self):
        url = reverse('admin:FutureApp_store_add')
        self.assertEqual(self.client.get(url).status_code, 200)
        data = {
            'name': 'ESP32 devkit', 'image': make_image('main.jpg'), 'description': 'Wi-Fi board',
            'price': '35000', 'old_price': '51000', 'badge': 'New', 'slug': '',
            'images-TOTAL_FORMS': '3', 'images-INITIAL_FORMS': '0',
            'images-MIN_NUM_FORMS': '0', 'images-MAX_NUM_FORMS': '1000',
            'images-0-image': make_image('a.jpg'), 'images-0-order': '0',
            'images-1-image': make_image('b.jpg'), 'images-1-order': '1',
            'images-2-order': '0',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302, getattr(response, 'context', None) and response.context.get('errors'))
        product = Store.objects.get(name='ESP32 devkit')
        self.assertEqual(product.images.count(), 2)
        self.assertEqual(len(product.gallery), 3)
        self.assertEqual(product.slug, 'esp32-devkit')

    def test_admin_changelist_and_orders_load(self):
        self.make_product(extra_images=1)
        self.assertEqual(self.client.get(reverse('admin:FutureApp_store_changelist')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin:FutureApp_order_changelist')).status_code, 200)


class StorePageTests(StoreTestBase):
    def test_store_lists_products_with_naira_prices_and_badges(self):
        self.make_product(name='Arduino development module', price='8000', old_price='11250', badge='New Arrival')
        r = self.client.get(reverse('store'))
        self.assertContains(r, 'Arduino development module')
        self.assertContains(r, '₦8,000.00')
        self.assertContains(r, '<s aria-label="Was ₦11,250.00">₦11,250.00</s>', html=True)
        self.assertContains(r, 'New Arrival')
        self.assertContains(r, 'data-cart-open')  # nav cart button

    def test_empty_store(self):
        self.assertContains(self.client.get(reverse('store')), 'New products are on the way')

    def test_detail_page_shows_all_images(self):
        p = self.make_product(extra_images=2)
        r = self.client.get(p.get_absolute_url())
        self.assertContains(r, 'Wind Turbines')
        self.assertContains(r, '₦200,000.00')
        self.assertContains(r, 'class="gallery-thumb"', count=3)
        self.assertContains(r, 'Add to Cart')

    def test_detail_by_id_and_404(self):
        p = self.make_product()
        self.assertEqual(self.client.get(reverse('store_detail_by_id', args=[p.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('store_detail', args=['nope'])).status_code, 404)


class CartTests(StoreTestBase):
    def setUp(self):
        self.p1 = self.make_product(name='Wind Turbines', price='200000')
        self.p2 = self.make_product(name='OLED', price='6000')

    def add(self, product, qty):
        return self.client.post(reverse('add_to_cart', args=[product.pk]), {'quantity': qty}).json()

    def test_add_accumulates_and_totals(self):
        self.add(self.p1, 1)
        data = self.add(self.p1, 2)
        self.assertEqual(data['count'], 3)
        self.assertEqual(data['total_display'], '₦600,000.00')
        self.assertEqual(data['items'][0]['line_total_display'], '₦600,000.00')
        data = self.add(self.p2, 1)
        self.assertEqual(data['count'], 4)
        self.assertEqual(data['total_display'], '₦606,000.00')

    def test_update_remove_and_bad_input(self):
        self.add(self.p1, 3)
        data = self.client.post(reverse('update_cart', args=[self.p1.pk]), {'quantity': 1}).json()
        self.assertEqual(data['count'], 1)
        data = self.client.post(reverse('add_to_cart', args=[self.p2.pk]), {'quantity': 'abc'}).json()
        self.assertEqual(data['count'], 2)  # invalid quantity falls back to 1
        data = self.client.post(reverse('remove_from_cart', args=[self.p1.pk])).json()
        self.assertEqual([i['name'] for i in data['items']], ['OLED'])
        data = self.client.post(reverse('update_cart', args=[self.p2.pk]), {'quantity': 0}).json()
        self.assertEqual(data['count'], 0)

    def test_quantity_is_capped(self):
        data = self.add(self.p1, 500)
        self.assertEqual(data['count'], 99)

    def test_get_not_allowed_on_add(self):
        self.assertEqual(self.client.get(reverse('add_to_cart', args=[self.p1.pk])).status_code, 405)

    def test_deleted_product_drops_out_of_cart(self):
        self.add(self.p1, 1)
        self.add(self.p2, 1)
        self.p1.delete()
        data = self.client.get(reverse('cart_data')).json()
        self.assertEqual(data['count'], 1)

    def test_old_session_format_still_works(self):
        session = self.client.session
        session['cart'] = {str(self.p1.pk): {'name': 'x', 'price': 1.0, 'quantity': 2}}
        session.save()
        self.assertEqual(self.client.get(reverse('cart_data')).json()['count'], 2)

    def test_cart_page_and_nav_count(self):
        self.add(self.p1, 2)
        r = self.client.get(reverse('cart'))
        self.assertContains(r, 'id="cart-initial"')
        self.assertEqual(r.context['cart_count'], 2)

    def test_csrf_enforced(self):
        from django.test import Client
        c = Client(enforce_csrf_checks=True)
        self.assertEqual(c.post(reverse('add_to_cart', args=[self.p1.pk]), {'quantity': 1}).status_code, 403)


class CheckoutTests(StoreTestBase):
    def setUp(self):
        self.p1 = self.make_product(name='NFC kit', price='5000')

    def test_empty_cart_redirects(self):
        r = self.client.get(reverse('checkout'))
        self.assertRedirects(r, reverse('cart'))

    def test_checkout_creates_order_and_clears_cart(self):
        self.client.post(reverse('add_to_cart', args=[self.p1.pk]), {'quantity': 3})
        self.assertContains(self.client.get(reverse('checkout')), '₦15,000.00')

        r = self.client.post(reverse('checkout'), {'full_name': 'Ada'})
        self.assertEqual(r.status_code, 200)  # missing fields -> form errors
        self.assertEqual(Order.objects.count(), 0)

        r = self.client.post(reverse('checkout'), {
            'full_name': 'Ada Obi', 'email': 'ada@example.com', 'phone': '08012345678',
            'address': '12 Test Street, Abuja', 'note': '',
        })
        self.assertRedirects(r, reverse('order_complete'))
        order = Order.objects.get()
        self.assertEqual(order.total, Decimal('15000'))
        self.assertEqual(order.items.get().quantity, 3)
        self.assertEqual(self.client.get(reverse('cart_data')).json()['count'], 0)
        self.assertContains(self.client.get(reverse('order_complete')), f'#{order.pk}')
