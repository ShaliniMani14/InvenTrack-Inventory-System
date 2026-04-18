"""
Seed script to populate the database with sample data.
Run with: python manage.py shell < seed_data.py
OR use the management command: python manage.py seed_data
"""
import os
import sys
import django
from decimal import Decimal

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'inventory_system.settings')
django.setup()

from django.contrib.auth.models import User
from inventory_app.models import Category, Supplier, Product, Transaction

print("🌱 Seeding database...")

# Create superuser
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
    print("✅ Superuser created: admin / admin123")

# Categories
cats = ['Electronics', 'Clothing', 'Food & Beverages', 'Office Supplies', 'Tools & Hardware']
cat_objs = {}
for name in cats:
    obj, _ = Category.objects.get_or_create(name=name)
    cat_objs[name] = obj
print(f"✅ {len(cats)} categories created")

# Suppliers
suppliers_data = [
    {'name': 'TechWorld Distributors', 'phone': '+91-9876543210', 'email': 'info@techworld.com', 'address': '12 Tech Park, Bangalore, KA 560001'},
    {'name': 'Global Fashion Supply', 'phone': '+91-9123456789', 'email': 'orders@globalfashion.com', 'address': '45 Garment Nagar, Mumbai, MH 400001'},
    {'name': 'FreshMart Wholesale', 'phone': '+91-9988776655', 'email': 'supply@freshmart.com', 'address': '78 Market Street, Chennai, TN 600001'},
    {'name': 'OfficeKart India', 'phone': '+91-9001234567', 'email': 'sales@officekart.in', 'address': '22 Business Hub, Delhi, DL 110001'},
]
supplier_objs = []
for s in suppliers_data:
    obj, _ = Supplier.objects.get_or_create(email=s['email'], defaults=s)
    supplier_objs.append(obj)
print(f"✅ {len(suppliers_data)} suppliers created")

# Products
products_data = [
    {'name': 'Laptop 15" Pro', 'category': 'Electronics', 'price': Decimal('52999.00'), 'quantity': 25, 'supplier': supplier_objs[0]},
    {'name': 'Wireless Mouse', 'category': 'Electronics', 'price': Decimal('799.00'), 'quantity': 8, 'supplier': supplier_objs[0]},
    {'name': 'USB-C Hub 7-in-1', 'category': 'Electronics', 'price': Decimal('1499.00'), 'quantity': 45, 'supplier': supplier_objs[0]},
    {'name': 'Mechanical Keyboard', 'category': 'Electronics', 'price': Decimal('3499.00'), 'quantity': 0, 'supplier': supplier_objs[0]},
    {'name': 'Men\'s Cotton T-Shirt', 'category': 'Clothing', 'price': Decimal('499.00'), 'quantity': 120, 'supplier': supplier_objs[1]},
    {'name': 'Women\'s Denim Jeans', 'category': 'Clothing', 'price': Decimal('1299.00'), 'quantity': 5, 'supplier': supplier_objs[1]},
    {'name': 'Winter Jacket', 'category': 'Clothing', 'price': Decimal('2499.00'), 'quantity': 30, 'supplier': supplier_objs[1]},
    {'name': 'Organic Green Tea', 'category': 'Food & Beverages', 'price': Decimal('249.00'), 'quantity': 200, 'supplier': supplier_objs[2]},
    {'name': 'Mixed Nuts (500g)', 'category': 'Food & Beverages', 'price': Decimal('449.00'), 'quantity': 3, 'supplier': supplier_objs[2]},
    {'name': 'A4 Paper Ream (500 sheets)', 'category': 'Office Supplies', 'price': Decimal('349.00'), 'quantity': 60, 'supplier': supplier_objs[3]},
    {'name': 'Ball Pen Pack (10)', 'category': 'Office Supplies', 'price': Decimal('79.00'), 'quantity': 7, 'supplier': supplier_objs[3]},
    {'name': 'Sticky Notes (5 packs)', 'category': 'Office Supplies', 'price': Decimal('129.00'), 'quantity': 40, 'supplier': supplier_objs[3]},
]

product_objs = []
for p in products_data:
    cat = cat_objs[p.pop('category')]
    obj, created = Product.objects.get_or_create(
        name=p['name'],
        defaults={**p, 'category': cat}
    )
    product_objs.append(obj)
print(f"✅ {len(products_data)} products created")

# Sample transactions
admin_user = User.objects.get(username='admin')
transactions_data = [
    {'product': product_objs[0], 'transaction_type': 'SALE', 'quantity': 2, 'total_price': Decimal('105998.00')},
    {'product': product_objs[1], 'transaction_type': 'SALE', 'quantity': 5, 'total_price': Decimal('3995.00')},
    {'product': product_objs[4], 'transaction_type': 'SALE', 'quantity': 10, 'total_price': Decimal('4990.00')},
    {'product': product_objs[7], 'transaction_type': 'SALE', 'quantity': 20, 'total_price': Decimal('4980.00')},
    {'product': product_objs[2], 'transaction_type': 'RESTOCK', 'quantity': 20, 'total_price': Decimal('0')},
    {'product': product_objs[3], 'transaction_type': 'RESTOCK', 'quantity': 15, 'total_price': Decimal('0')},
]
for t in transactions_data:
    Transaction.objects.create(**t, created_by=admin_user)
print(f"✅ {len(transactions_data)} sample transactions created")

print("\n🎉 Database seeded successfully!")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("Login credentials:")
print("  Username: admin")
print("  Password: admin123")
print("  URL:      http://127.0.0.1:8000/login/")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
