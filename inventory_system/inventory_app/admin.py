from django.contrib import admin
from .models import Product, Supplier, Transaction, Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'email', 'created_at']
    search_fields = ['name', 'email']
    list_filter = ['created_at']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'quantity', 'supplier', 'stock_status', 'updated_at']
    search_fields = ['name', 'description']
    list_filter = ['category', 'supplier']
    list_editable = ['quantity', 'price']


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['product', 'transaction_type', 'quantity', 'total_price', 'date', 'created_by']
    list_filter = ['transaction_type', 'date']
    search_fields = ['product__name', 'notes']
    date_hierarchy = 'date'
