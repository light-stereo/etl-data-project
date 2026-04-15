"""
generate_data.py
================
Generador de datos sintéticos para el proyecto E-Commerce Analytics.
Simula 12 meses de operaciones de una tienda online con +50.000 registros.

Autor: Portfolio Project - Data Analyst Junior
"""

import csv
import random
import json
import os
from datetime import datetime, timedelta

# ─── Semilla para reproducibilidad ────────────────────────────────────────────
random.seed(42)

# ─── Configuración general ─────────────────────────────────────────────────────
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
START_DATE = datetime(2024, 1, 1)
END_DATE   = datetime(2024, 12, 31)
NUM_USERS  = 5_000
NUM_ORDERS = 50_000

# ─── Catálogos de datos ────────────────────────────────────────────────────────
CATEGORIES = {
    'Electrónica':    {'products': ['Smartphone Pro', 'Laptop UltraSlim', 'Auriculares BT', 'Tablet HD', 'SmartWatch X', 'Cámara 4K', 'Monitor Curvo', 'Teclado Mecánico'], 'price_range': (29, 1299)},
    'Moda':           {'products': ['Zapatillas Urban', 'Chaqueta Premium', 'Camiseta Oversize', 'Vaqueros Slim', 'Vestido Casual', 'Bolso Cuero', 'Gafas Sol', 'Sudadera Unisex'], 'price_range': (12, 349)},
    'Hogar':          {'products': ['Silla Ergonómica', 'Lámpara LED', 'Set Sábanas', 'Robot Aspirador', 'Cafetera Smart', 'Freidora Aire', 'Cojines Deco', 'Organizador'], 'price_range': (8, 599)},
    'Deportes':       {'products': ['Bicicleta Estática', 'Mancuernas Adj.', 'Esterilla Yoga', 'Banda Elástica', 'Botella Térmica', 'Mochila Trail', 'Zapatillas Running', 'Guantes Box'], 'price_range': (6, 799)},
    'Belleza':        {'products': ['Sérum Vitamina C', 'Perfume Noche', 'Crema Hidratante', 'Paleta Maquillaje', 'Plancha Cabello', 'Afeitadora Eléc.', 'Set Skincare', 'Aceite Esencial'], 'price_range': (5, 189)},
    'Libros':         {'products': ['Python para Data', 'SQL Avanzado', 'Machine Learning', 'Clean Code', 'Atomic Habits', 'El Quijote Ed.', 'Historia del Arte', 'Finanzas Personales'], 'price_range': (7, 59)},
    'Alimentación':   {'products': ['Proteína Whey', 'Aceite Oliva AOVE', 'Café Specialty', 'Vitaminas Multi', 'Snack Saludable', 'Té Matcha', 'Granola Artesana', 'Miel Pura'], 'price_range': (3, 89)},
}

COUNTRIES = {
    'España': 0.45, 'México': 0.18, 'Argentina': 0.12,
    'Colombia': 0.08, 'Chile': 0.07, 'Perú': 0.05, 'Otros': 0.05
}

PAYMENT_METHODS = {'Tarjeta Crédito': 0.40, 'PayPal': 0.28, 'Tarjeta Débito': 0.20, 'Bizum': 0.08, 'Transferencia': 0.04}
ORDER_STATUSES  = {'Entregado': 0.72, 'Enviado': 0.12, 'Procesando': 0.08, 'Cancelado': 0.06, 'Devuelto': 0.02}
CHANNELS        = {'Orgánico': 0.30, 'Email': 0.22, 'Redes Sociales': 0.20, 'Paid Search': 0.18, 'Directo': 0.10}
DEVICES         = {'Mobile': 0.55, 'Desktop': 0.35, 'Tablet': 0.10}

# ─── Helpers ───────────────────────────────────────────────────────────────────
def weighted_choice(options: dict) -> str:
    keys   = list(options.keys())
    weights = list(options.values())
    return random.choices(keys, weights=weights, k=1)[0]

def random_date(start: datetime, end: datetime) -> datetime:
    # Simula estacionalidad: más ventas en Nov-Dic y Jul-Ago
    delta = (end - start).days
    day   = random.randint(0, delta)
    date  = start + timedelta(days=day)
    # Boost en temporada alta
    month = date.month
    if month in (11, 12) and random.random() < 0.3:
        date = start + timedelta(days=random.randint(300, delta))
    return date

# ─── Generadores ───────────────────────────────────────────────────────────────
def generate_users(n: int) -> list[dict]:
    """Genera tabla de usuarios con segmentación RFM básica."""
    users = []
    for i in range(1, n + 1):
        reg_date = random_date(START_DATE, END_DATE - timedelta(days=30))
        segment  = random.choices(
            ['VIP', 'Regular', 'Ocasional', 'Nuevo'],
            weights=[0.10, 0.35, 0.35, 0.20]
        )[0]
        users.append({
            'user_id':          i,
            'email':            f'user{i}@example.com',
            'country':          weighted_choice(COUNTRIES),
            'registration_date': reg_date.strftime('%Y-%m-%d'),
            'segment':          segment,
            'age_group':        random.choice(['18-24', '25-34', '35-44', '45-54', '55+']),
            'gender':           random.choice(['M', 'F', 'No especificado']),
            'newsletter':       random.choice([True, False]),
        })
    return users

def generate_products() -> list[dict]:
    """Genera catálogo de productos con variantes."""
    products = []
    pid = 1
    for category, info in CATEGORIES.items():
        for product_name in info['products']:
            min_p, max_p = info['price_range']
            base_price   = round(random.uniform(min_p, max_p), 2)
            products.append({
                'product_id':   pid,
                'product_name': product_name,
                'category':     category,
                'base_price':   base_price,
                'cost_price':   round(base_price * random.uniform(0.35, 0.60), 2),
                'stock':        random.randint(0, 500),
                'rating':       round(random.uniform(3.2, 5.0), 1),
                'reviews_count': random.randint(5, 2400),
                'is_active':    random.random() > 0.05,
            })
            pid += 1
    return products

def generate_orders(n: int, users: list, products: list) -> tuple[list, list]:
    """Genera pedidos y líneas de detalle (order_items)."""
    orders = []
    items  = []
    item_id = 1

    # Mapa de descuentos por temporada
    def get_discount(date: datetime, category: str) -> float:
        month = date.month
        if month == 11 and date.day >= 25:  # Black Friday
            return round(random.uniform(0.10, 0.40), 2)
        if month == 12:                      # Navidad
            return round(random.uniform(0.05, 0.25), 2)
        if month in (7, 8):                  # Rebajas verano
            return round(random.uniform(0.10, 0.30), 2)
        return round(random.uniform(0.0, 0.10), 2)

    for oid in range(1, n + 1):
        user    = random.choice(users)
        date    = random_date(START_DATE, END_DATE)
        status  = weighted_choice(ORDER_STATUSES)
        channel = weighted_choice(CHANNELS)
        device  = weighted_choice(DEVICES)
        payment = weighted_choice(PAYMENT_METHODS)

        # Cada pedido tiene entre 1 y 5 productos
        num_items    = random.choices([1, 2, 3, 4, 5], weights=[0.45, 0.28, 0.15, 0.08, 0.04])[0]
        chosen_prods = random.sample(products, min(num_items, len(products)))

        order_subtotal = 0
        for product in chosen_prods:
            qty      = random.choices([1, 2, 3], weights=[0.70, 0.22, 0.08])[0]
            discount = get_discount(date, product['category'])
            unit_price = round(product['base_price'] * (1 - discount), 2)
            line_total  = round(unit_price * qty, 2)
            order_subtotal += line_total

            items.append({
                'item_id':    item_id,
                'order_id':   oid,
                'product_id': product['product_id'],
                'quantity':   qty,
                'unit_price': unit_price,
                'discount':   discount,
                'line_total': line_total,
            })
            item_id += 1

        shipping = 0 if order_subtotal >= 50 else round(random.uniform(2.95, 5.95), 2)
        total    = round(order_subtotal + shipping, 2)

        orders.append({
            'order_id':      oid,
            'user_id':       user['user_id'],
            'order_date':    date.strftime('%Y-%m-%d'),
            'status':        status,
            'channel':       channel,
            'device':        device,
            'payment_method': payment,
            'country':       user['country'],
            'subtotal':      round(order_subtotal, 2),
            'shipping_cost': shipping,
            'total_amount':  total,
        })

    return orders, items

# ─── Escritura de archivos ─────────────────────────────────────────────────────
def write_csv(filename: str, data: list[dict]) -> None:
    if not data:
        return
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    print(f'  ✅  {filename:<30} → {len(data):>6} registros')

def write_json_summary(orders: list, items: list, products: list) -> None:
    """Genera resumen pre-agregado para el dashboard (evita carga en el navegador)."""
    # Ventas por mes
    monthly = {}
    for o in orders:
        if o['status'] == 'Cancelado':
            continue
        month = o['order_date'][:7]  # YYYY-MM
        if month not in monthly:
            monthly[month] = {'revenue': 0, 'orders': 0}
        monthly[month]['revenue'] += o['total_amount']
        monthly[month]['orders']  += 1

    # Ventas por categoría
    prod_map = {p['product_id']: p for p in products}
    cat_sales = {}
    for it in items:
        cat = prod_map[it['product_id']]['category']
        cat_sales[cat] = cat_sales.get(cat, 0) + it['line_total']

    # Top productos
    prod_sales = {}
    for it in items:
        pid = it['product_id']
        prod_sales[pid] = prod_sales.get(pid, 0) + it['line_total']
    top_products = sorted(prod_sales.items(), key=lambda x: x[1], reverse=True)[:10]
    top_products = [{'name': prod_map[pid]['product_name'], 'category': prod_map[pid]['category'], 'revenue': round(rev, 2)} for pid, rev in top_products]

    # Ventas por canal
    channel_sales = {}
    for o in orders:
        if o['status'] != 'Cancelado':
            channel_sales[o['channel']] = channel_sales.get(o['channel'], 0) + o['total_amount']

    # KPIs globales
    valid_orders = [o for o in orders if o['status'] not in ('Cancelado',)]
    total_revenue = sum(o['total_amount'] for o in valid_orders)
    avg_order     = total_revenue / len(valid_orders) if valid_orders else 0
    cancel_rate   = len([o for o in orders if o['status'] == 'Cancelado']) / len(orders) * 100

    summary = {
        'kpis': {
            'total_revenue':    round(total_revenue, 2),
            'total_orders':     len(orders),
            'valid_orders':     len(valid_orders),
            'avg_order_value':  round(avg_order, 2),
            'cancellation_rate': round(cancel_rate, 2),
            'total_customers':  NUM_USERS,
        },
        'monthly_sales': [
            {'month': m, 'revenue': round(v['revenue'], 2), 'orders': v['orders']}
            for m, v in sorted(monthly.items())
        ],
        'sales_by_category': [
            {'category': cat, 'revenue': round(rev, 2)}
            for cat, rev in sorted(cat_sales.items(), key=lambda x: x[1], reverse=True)
        ],
        'top_products': top_products,
        'sales_by_channel': [
            {'channel': ch, 'revenue': round(rev, 2)}
            for ch, rev in sorted(channel_sales.items(), key=lambda x: x[1], reverse=True)
        ],
    }

    filepath = os.path.join(OUTPUT_DIR, 'dashboard_summary.json')
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f'  ✅  dashboard_summary.json       → resumen KPIs generado')

# ─── Main ──────────────────────────────────────────────────────────────────────
def main():
    print('\n🚀  Iniciando generación de datos sintéticos...\n')

    print('📦  Generando catálogos...')
    users    = generate_users(NUM_USERS)
    products = generate_products()

    print('🛒  Generando transacciones...')
    orders, items = generate_orders(NUM_ORDERS, users, products)

    print('\n💾  Escribiendo CSVs...')
    write_csv('users.csv',        users)
    write_csv('products.csv',     products)
    write_csv('orders.csv',       orders)
    write_csv('order_items.csv',  items)
    write_json_summary(orders, items, products)

    print(f'\n✨  ¡Datos generados exitosamente!')
    print(f'    • Usuarios:     {NUM_USERS:>7,}')
    print(f'    • Productos:    {len(products):>7,}')
    print(f'    • Pedidos:      {NUM_ORDERS:>7,}')
    print(f'    • Líneas item:  {len(items):>7,}')
    print(f'    • Directorio:   {os.path.abspath(OUTPUT_DIR)}\n')

if __name__ == '__main__':
    main()
