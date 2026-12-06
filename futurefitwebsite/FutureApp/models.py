from django.db import models
from django.utils import timezone
from django.utils.text import slugify
from django.urls import reverse

class NewsUpdate(models.Model):
    title = models.CharField(max_length=255)
    content = models.TextField()
    cover_image = models.ImageField(upload_to='news/', null=True, blank=True)
    date_published = models.DateTimeField(auto_now_add=True)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.title


class NewsletterSubscription(models.Model):
    email = models.EmailField(unique=True)
    date_subscribed = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


class ContactUs(models.Model):
    first_name = models.CharField(max_length=100, null=True, blank=True)
    last_name = models.CharField(max_length=100, null=True, blank=True)
    email = models.EmailField()
    message = models.TextField()
    
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class Store(models.Model):
    name = models.CharField(max_length=100)
    image = models.ImageField(
        upload_to='store_images/',
        help_text='Main image, shown on the store page. Add more photos under "Additional images" below.',
    )
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2, help_text='Current selling price in Naira.')
    old_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text='Optional. The original price, shown crossed out when it is higher than the price.',
    )
    badge = models.CharField(
        max_length=30, blank=True,
        help_text='Optional label on the product photo, e.g. "New" or "New Arrival".',
    )
    slug = models.SlugField(unique=True, blank=True, null=True)

    class Meta:
        ordering = ['-id']
        verbose_name = 'Product'
        verbose_name_plural = 'Products'

    def get_absolute_url(self):
        if self.slug:
            return reverse('store_detail', args=[self.slug])
        return reverse('store_detail_by_id', args=[self.pk])

    @property
    def on_sale(self):
        return self.old_price is not None and self.old_price > self.price

    @property
    def gallery(self):
        """Main image first, then the additional images in their set order."""
        images = [self.image] if self.image else []
        images += [extra.image for extra in self.images.all() if extra.image]
        return images

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or 'item'
            slug = base
            n = 2
            while Store.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{n}'
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ProductImage(models.Model):
    product = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='store_images/')
    order = models.PositiveIntegerField(default=0, help_text='Lower numbers show first.')

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Additional image'
        verbose_name_plural = 'Additional images'

    def __str__(self):
        return f'{self.product.name} image {self.pk}'


class Order(models.Model):
    STATUS_CHOICES = [
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    address = models.TextField(help_text='Delivery address')
    note = models.TextField(blank=True)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Order #{self.pk} - {self.full_name}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Store, on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()

    @property
    def line_total(self):
        return self.price * self.quantity

    def __str__(self):
        return f'{self.quantity} x {self.product_name}'



COUNTRY_CODES = [
    ('+1', '+1 (USA)'),
    ('+44', '+44 (UK)'),
    ('+234', '+234 (Nigeria)'),
    ('+91', '+91 (India)'),
    ('+86', '+86 (China)'),
    ('+49', '+49 (Germany)'),
    ('+33', '+33 (France)'),
    ('+81', '+81 (Japan)'),
    ('+61', '+61 (Australia)'),
    ('+27', '+27 (South Africa)'),
    ('+55', '+55 (Brazil)'),
    ('+52', '+52 (Mexico)'),
    ('+7', '+7 (Russia)'),
    ('+82', '+82 (South Korea)'),
    ('+39', '+39 (Italy)'),
    ('+34', '+34 (Spain)'),
    ('+31', '+31 (Netherlands)'),
    ('+46', '+46 (Sweden)'),
    ('+47', '+47 (Norway)'),
    ('+41', '+41 (Switzerland)'),
]

# Choices for purposes in Get In Touch form
PURPOSE_CHOICES = [
    ('Partnership', 'Partnership'),
    ('General Enquiries', 'General Enquiries'),
    ('Energy Solutions Enquiries', 'Energy Solutions Enquiries'),
]

LEVEL_OF_STUDY_CHOICES = [
    ('Diploma', 'Diploma'),
    ('Undergraduate', 'Undergraduate'),
    ('Postgraduate', 'Postgraduate'),
    ('PhD', 'PhD'),
]

PROGRAM_CHOICES = [
        ('AI_ML', 'Artificial Intelligence (AI) and Machine Learning (ML) Essentials'),
        ('EMBEDDED', 'Embedded System'),
        ('3D_PRINT', '3D Design and Printing'),
        ('PYTHON_DJANGO', 'Python and Django enabled web application for content management'),
    ]


class StudyAbroadFormSubmission(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    country_code = models.CharField(max_length=5, choices=COUNTRY_CODES)
    phone_number = models.CharField(max_length=20)
    uploaded_file = models.FileField(upload_to='study_abroad_uploads/', null=True, blank=True)
    course_of_interest = models.TextField(null=True, blank=True)
    level_of_study_of_interest = models.CharField(
        max_length=20,
        choices=LEVEL_OF_STUDY_CHOICES,
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.email}"


class GetInTouchFormSubmission(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    country_code = models.CharField(max_length=5, choices=COUNTRY_CODES)
    phone_number = models.CharField(max_length=20)
    purpose = models.CharField(max_length=50, choices=PURPOSE_CHOICES)
    message = models.TextField()

    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} - {self.purpose}"



class ProgramApplication(models.Model):
    full_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=15)
    program_name = models.CharField(max_length=50, choices=PROGRAM_CHOICES)
    cover_letter = models.TextField(blank=True, null=True)
    resume = models.FileField(upload_to='resumes/')
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} - {self.program_name}"


        