from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from .models import Product, Supplier, Transaction, Category
from .forms import (
    LoginForm, ProductForm, SupplierForm,
    TransactionForm, StockUpdateForm, CategoryForm
)


# ─── AUTH ──────────────────────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'inventory_app/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


# ─── DASHBOARD ─────────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    total_products = Product.objects.count()
    total_suppliers = Supplier.objects.count()
    low_stock_products = Product.objects.filter(quantity__lte=Product.LOW_STOCK_THRESHOLD)
    out_of_stock = Product.objects.filter(quantity=0).count()

    # Sales in last 30 days
    thirty_days_ago = timezone.now() - timedelta(days=30)
    recent_sales = Transaction.objects.filter(
        transaction_type='SALE',
        date__gte=thirty_days_ago
    )
    total_sales_amount = recent_sales.aggregate(total=Sum('total_price'))['total'] or Decimal('0')
    total_sales_count = recent_sales.count()

    # Total inventory value
    products = Product.objects.all()
    inventory_value = sum(p.price * p.quantity for p in products)

    # Recent transactions
    recent_transactions = Transaction.objects.select_related('product').order_by('-date')[:8]

    # Category breakdown
    categories = Category.objects.annotate(product_count=Count('product')).order_by('-product_count')[:5]

    context = {
        'total_products': total_products,
        'total_suppliers': total_suppliers,
        'low_stock_count': low_stock_products.count(),
        'out_of_stock': out_of_stock,
        'total_sales_amount': total_sales_amount,
        'total_sales_count': total_sales_count,
        'inventory_value': inventory_value,
        'recent_transactions': recent_transactions,
        'low_stock_products': low_stock_products[:5],
        'categories': categories,
    }
    return render(request, 'inventory_app/dashboard.html', context)


# ─── PRODUCTS ──────────────────────────────────────────────────────────────────

@login_required
def product_list(request):
    query = request.GET.get('q', '')
    category_id = request.GET.get('category', '')
    stock_filter = request.GET.get('stock', '')

    products = Product.objects.select_related('category', 'supplier').all()

    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )
    if category_id:
        products = products.filter(category_id=category_id)
    if stock_filter == 'low':
        products = products.filter(quantity__lte=Product.LOW_STOCK_THRESHOLD, quantity__gt=0)
    elif stock_filter == 'out':
        products = products.filter(quantity=0)

    categories = Category.objects.all()
    context = {
        'products': products,
        'categories': categories,
        'query': query,
        'selected_category': category_id,
        'stock_filter': stock_filter,
    }
    return render(request, 'inventory_app/products.html', context)


@login_required
def product_add(request):
    form = ProductForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Product "{product.name}" added successfully!')
            return redirect('product_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    return render(request, 'inventory_app/product_form.html', {'form': form, 'title': 'Add Product'})


@login_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, f'Product "{product.name}" updated successfully!')
            return redirect('product_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    return render(request, 'inventory_app/product_form.html', {
        'form': form, 'product': product, 'title': 'Edit Product'
    })


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        name = product.name
        product.delete()
        messages.success(request, f'Product "{name}" deleted.')
        return redirect('product_list')
    return render(request, 'inventory_app/confirm_delete.html', {
        'object': product, 'type': 'Product'
    })


@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    transactions = Transaction.objects.filter(product=product).order_by('-date')[:20]
    stock_form = StockUpdateForm()

    if request.method == 'POST':
        stock_form = StockUpdateForm(request.POST)
        if stock_form.is_valid():
            qty_change = stock_form.cleaned_data['quantity']
            notes = stock_form.cleaned_data.get('notes', '')
            new_qty = product.quantity + qty_change
            if new_qty < 0:
                messages.error(request, 'Stock cannot go below zero.')
            else:
                product.quantity = new_qty
                product.save()
                Transaction.objects.create(
                    product=product,
                    transaction_type='ADJUSTMENT',
                    quantity=abs(qty_change),
                    total_price=0,
                    notes=notes or f'Manual adjustment: {qty_change:+d}',
                    created_by=request.user
                )
                messages.success(request, f'Stock updated to {new_qty} units.')
                return redirect('product_detail', pk=pk)

    return render(request, 'inventory_app/product_detail.html', {
        'product': product,
        'transactions': transactions,
        'stock_form': stock_form,
    })


# ─── SUPPLIERS ─────────────────────────────────────────────────────────────────

@login_required
def supplier_list(request):
    query = request.GET.get('q', '')
    suppliers = Supplier.objects.annotate(product_count=Count('product'))
    if query:
        suppliers = suppliers.filter(
            Q(name__icontains=query) | Q(email__icontains=query)
        )
    return render(request, 'inventory_app/suppliers.html', {
        'suppliers': suppliers, 'query': query
    })


@login_required
def supplier_add(request):
    form = SupplierForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            supplier = form.save()
            messages.success(request, f'Supplier "{supplier.name}" added!')
            return redirect('supplier_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    return render(request, 'inventory_app/supplier_form.html', {'form': form, 'title': 'Add Supplier'})


@login_required
def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    form = SupplierForm(request.POST or None, instance=supplier)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, f'Supplier "{supplier.name}" updated!')
            return redirect('supplier_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    return render(request, 'inventory_app/supplier_form.html', {
        'form': form, 'supplier': supplier, 'title': 'Edit Supplier'
    })


@login_required
def supplier_delete(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        name = supplier.name
        supplier.delete()
        messages.success(request, f'Supplier "{name}" deleted.')
        return redirect('supplier_list')
    return render(request, 'inventory_app/confirm_delete.html', {
        'object': supplier, 'type': 'Supplier'
    })


# ─── TRANSACTIONS ──────────────────────────────────────────────────────────────

@login_required
def transaction_list(request):
    t_type = request.GET.get('type', '')
    transactions = Transaction.objects.select_related('product', 'created_by').all()
    if t_type:
        transactions = transactions.filter(transaction_type=t_type)

    total_sales = Transaction.objects.filter(transaction_type='SALE').aggregate(
        total=Sum('total_price'), count=Count('id')
    )
    return render(request, 'inventory_app/transactions.html', {
        'transactions': transactions,
        'type_filter': t_type,
        'total_sales': total_sales,
        'transaction_types': Transaction.TRANSACTION_TYPES,
    })


@login_required
def record_sale(request):
    form = TransactionForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.created_by = request.user

            product = transaction.product
            qty = transaction.quantity
            t_type = transaction.transaction_type

            if t_type == 'SALE':
                transaction.total_price = product.price * qty
                product.quantity -= qty
            elif t_type == 'RESTOCK':
                transaction.total_price = 0
                product.quantity += qty
            elif t_type == 'ADJUSTMENT':
                transaction.total_price = 0

            product.save()
            transaction.save()
            messages.success(request, f'Transaction recorded! Stock for "{product.name}" updated.')
            return redirect('transaction_list')
        else:
            messages.error(request, 'Please correct the errors below.')
    return render(request, 'inventory_app/transaction_form.html', {
        'form': form, 'title': 'Record Transaction'
    })


# ─── REPORTS ───────────────────────────────────────────────────────────────────

@login_required
def reports(request):
    # Product summary
    total_products = Product.objects.count()
    total_categories = Category.objects.count()
    low_stock = Product.objects.filter(quantity__lte=Product.LOW_STOCK_THRESHOLD, quantity__gt=0)
    out_of_stock = Product.objects.filter(quantity=0)

    # Sales summary
    all_sales = Transaction.objects.filter(transaction_type='SALE')
    total_revenue = all_sales.aggregate(total=Sum('total_price'))['total'] or 0
    total_units_sold = all_sales.aggregate(total=Sum('quantity'))['total'] or 0

    # Top-selling products
    top_products = (
        Transaction.objects.filter(transaction_type='SALE')
        .values('product__name')
        .annotate(total_qty=Sum('quantity'), total_rev=Sum('total_price'))
        .order_by('-total_qty')[:10]
    )

    # Monthly sales (last 6 months)
    six_months_ago = timezone.now() - timedelta(days=180)
    monthly_sales = (
        Transaction.objects.filter(transaction_type='SALE', date__gte=six_months_ago)
        .extra(select={'month': "strftime('%%Y-%%m', date)"})
        .values('month')
        .annotate(revenue=Sum('total_price'), count=Count('id'))
        .order_by('month')
    )

    # Category inventory value
    category_values = []
    for cat in Category.objects.all():
        prods = Product.objects.filter(category=cat)
        val = sum(p.price * p.quantity for p in prods)
        category_values.append({'name': cat.name, 'value': val, 'count': prods.count()})
    category_values.sort(key=lambda x: x['value'], reverse=True)

    # Inventory value
    products = Product.objects.all()
    inventory_value = sum(p.price * p.quantity for p in products)

    context = {
        'total_products': total_products,
        'total_categories': total_categories,
        'low_stock': low_stock,
        'out_of_stock': out_of_stock,
        'total_revenue': total_revenue,
        'total_units_sold': total_units_sold,
        'top_products': top_products,
        'monthly_sales': list(monthly_sales),
        'category_values': category_values[:6],
        'inventory_value': inventory_value,
    }
    return render(request, 'inventory_app/reports.html', context)


# ─── CATEGORIES ────────────────────────────────────────────────────────────────

@login_required
def category_list(request):
    categories = Category.objects.annotate(product_count=Count('product'))
    form = CategoryForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'Category added!')
            return redirect('category_list')
    return render(request, 'inventory_app/categories.html', {
        'categories': categories, 'form': form
    })


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Category deleted.')
        return redirect('category_list')
    return render(request, 'inventory_app/confirm_delete.html', {
        'object': category, 'type': 'Category'
    })
