from django.contrib import admin
from django.utils.html import format_html
from .models import NewsUpdate, NewsletterSubscription, ContactUs, Store, ProductImage, Order, OrderItem, StudyAbroadFormSubmission, GetInTouchFormSubmission, ProgramApplication

admin.site.register(NewsUpdate)
admin.site.register(NewsletterSubscription)
admin.site.register(StudyAbroadFormSubmission)
admin.site.register(GetInTouchFormSubmission)
admin.site.register(ProgramApplication)
@admin.register(ContactUs)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'created_at')
    search_fields = ('first_name', 'last_name', 'email')
    list_filter = ('created_at',)

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3
    fields = ('preview', 'image', 'order')
    readonly_fields = ('preview',)

    @admin.display(description='Preview')
    def preview(self, obj):
        if obj.pk and obj.image:
            return format_html('<img src="{}" style="height:60px;border-radius:4px;">', obj.image.url)
        return ''


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ('thumbnail', 'name', 'price', 'old_price', 'badge', 'image_count')
    list_display_links = ('thumbnail', 'name')
    list_editable = ('price', 'old_price', 'badge')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    fields = ('name', 'image', 'description', 'price', 'old_price', 'badge', 'slug')
    inlines = [ProductImageInline]

    @admin.display(description='')
    def thumbnail(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:40px;width:40px;object-fit:cover;border-radius:4px;">', obj.image.url)
        return ''

    @admin.display(description='Photos')
    def image_count(self, obj):
        return len(obj.gallery)

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('images')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ('product_name', 'price', 'quantity', 'line_total')
    readonly_fields = ('product_name', 'price', 'quantity', 'line_total')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'phone', 'email', 'total', 'status', 'created_at')
    list_editable = ('status',)
    list_filter = ('status', 'created_at')
    search_fields = ('full_name', 'email', 'phone')
    readonly_fields = ('full_name', 'email', 'phone', 'address', 'note', 'total', 'created_at')
    inlines = [OrderItemInline]
