"""
etl_analysis.py
===============
Pipeline ETL completo:
  1. Extract  → Carga los CSVs generados
  2. Transform → Limpieza, enriquecimiento y validación
  3. Load      → Vuelca los datos limpios en SQLite y genera métricas JSON

Autor: Portfolio Project - Data Analyst Junior
"""
"""
ETL Data Pipeline

Autor: Marileysis Peña Aquino
GitHub: https://github.com/light-stereo
"""

import os
import json
import sqlite3
import csv
from datetime import datetime, date

# ─── Rutas ─────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR   = os.path.join(BASE_DIR, 'data')
SQL_DIR    = os.path.join(BASE_DIR, 'sql')
DB_PATH    = os.path.join(DATA_DIR, 'ecommerce.db')

# ═══════════════════════════════════════════════════════════════════════════════
# EXTRACT – Lectura de CSVs
# ═══════════════════════════════════════════════════════════════════════════════

def read_csv(filename: str) -> list[dict]:
    """Lee un CSV y devuelve lista de diccionarios tipados básicamente."""
    filepath = os.path.join(DATA_DIR, filename)
    with open(filepath, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        return list(reader)

def extract() -> dict:
    print('\n📥  [EXTRACT] Cargando datos crudos...')
    data = {
        'users':    read_csv('users.csv'),
        'products': read_csv('products.csv'),
        'orders':   read_csv('orders.csv'),
        'items':    read_csv('order_items.csv'),
    }
    for name, rows in data.items():
        print(f'    {name:<12} → {len(rows):>7,} filas cargadas')
    return data

# ═══════════════════════════════════════════════════════════════════════════════
# TRANSFORM – Limpieza y enriquecimiento
# ═══════════════════════════════════════════════════════════════════════════════

def clean_users(rows: list[dict]) -> list[dict]:
    """
    Limpieza de usuarios:
    - Castea tipos
    - Elimina duplicados por email
    - Marca usuarios activos (han comprado alguna vez)
    """
    seen_emails = set()
    clean = []
    for r in rows:
        email = r['email'].strip().lower()
        if email in seen_emails:
            continue  # duplicado → descartado
        seen_emails.add(email)
        clean.append({
            'user_id':           int(r['user_id']),
            'email':             email,
            'country':           r['country'].strip(),
            'registration_date': r['registration_date'],
            'segment':           r['segment'].strip(),
            'age_group':         r['age_group'].strip(),
            'gender':            r['gender'].strip(),
            'newsletter':        r['newsletter'].strip().lower() in ('true', '1', 'yes'),
        })
    return clean

def clean_products(rows: list[dict]) -> list[dict]:
    """
    Limpieza de productos:
    - Castea numéricos
    - Calcula margen bruto
    - Valida precios coherentes (cost < base)
    """
    clean = []
    for r in rows:
        base  = float(r['base_price'])
        cost  = float(r['cost_price'])
        # Corrección: si coste >= precio venta, ajustamos coste al 45%
        if cost >= base:
            cost = round(base * 0.45, 2)
        margin = round((base - cost) / base * 100, 2) if base > 0 else 0
        clean.append({
            'product_id':    int(r['product_id']),
            'product_name':  r['product_name'].strip(),
            'category':      r['category'].strip(),
            'base_price':    base,
            'cost_price':    cost,
            'gross_margin':  margin,
            'stock':         int(r['stock']),
            'rating':        float(r['rating']),
            'reviews_count': int(r['reviews_count']),
            'is_active':     r['is_active'].strip().lower() in ('true', '1'),
        })
    return clean

def clean_orders(rows: list[dict]) -> list[dict]:
    """
    Limpieza de pedidos:
    - Castea y valida importes > 0
    - Extrae campos de fecha (year, month, quarter, weekday)
    - Añade flag is_completed
    - Detecta outliers de importe (> p99) y los marca
    """
    valid_statuses = {'Entregado', 'Enviado', 'Procesando', 'Cancelado', 'Devuelto'}
    totals = [float(r['total_amount']) for r in rows if float(r['total_amount']) > 0]
    totals_sorted = sorted(totals)
    p99_idx = int(len(totals_sorted) * 0.99)
    p99_val = totals_sorted[p99_idx] if totals_sorted else 9999

    clean = []
    for r in rows:
        total = float(r['total_amount'])
        if total <= 0:
            continue  # dato inválido
        status = r['status'].strip()
        if status not in valid_statuses:
            status = 'Procesando'  # valor por defecto
        od = datetime.strptime(r['order_date'], '%Y-%m-%d')
        clean.append({
            'order_id':       int(r['order_id']),
            'user_id':        int(r['user_id']),
            'order_date':     r['order_date'],
            'year':           od.year,
            'month':          od.month,
            'quarter':        (od.month - 1) // 3 + 1,
            'weekday':        od.strftime('%A'),
            'status':         status,
            'channel':        r['channel'].strip(),
            'device':         r['device'].strip(),
            'payment_method': r['payment_method'].strip(),
            'country':        r['country'].strip(),
            'subtotal':       float(r['subtotal']),
            'shipping_cost':  float(r['shipping_cost']),
            'total_amount':   total,
            'is_completed':   status in ('Entregado', 'Enviado'),
            'is_outlier':     total > p99_val,
        })
    return clean

def clean_items(rows: list[dict]) -> list[dict]:
    """Castea tipos y valida cantidades positivas."""
    clean = []
    for r in rows:
        qty = int(r['quantity'])
        if qty <= 0:
            continue
        clean.append({
            'item_id':    int(r['item_id']),
            'order_id':   int(r['order_id']),
            'product_id': int(r['product_id']),
            'quantity':   qty,
            'unit_price': float(r['unit_price']),
            'discount':   float(r['discount']),
            'line_total': float(r['line_total']),
        })
    return clean

def transform(raw: dict) -> dict:
    print('\n🔧  [TRANSFORM] Limpiando y enriqueciendo datos...')
    clean = {
        'users':    clean_users(raw['users']),
        'products': clean_products(raw['products']),
        'orders':   clean_orders(raw['orders']),
        'items':    clean_items(raw['items']),
    }
    for name, rows in clean.items():
        removed = len(raw[name]) - len(rows)
        print(f'    {name:<12} → {len(rows):>7,} filas limpias  (descartadas: {removed})')
    return clean

# ═══════════════════════════════════════════════════════════════════════════════
# LOAD – Volcado a SQLite
# ═══════════════════════════════════════════════════════════════════════════════

DDL_USERS = """
CREATE TABLE IF NOT EXISTS users (
    user_id           INTEGER PRIMARY KEY,
    email             TEXT    NOT NULL UNIQUE,
    country           TEXT,
    registration_date TEXT,
    segment           TEXT,
    age_group         TEXT,
    gender            TEXT,
    newsletter        INTEGER  -- 0/1 (boolean en SQLite)
);"""

DDL_PRODUCTS = """
CREATE TABLE IF NOT EXISTS products (
    product_id    INTEGER PRIMARY KEY,
    product_name  TEXT    NOT NULL,
    category      TEXT,
    base_price    REAL,
    cost_price    REAL,
    gross_margin  REAL,
    stock         INTEGER,
    rating        REAL,
    reviews_count INTEGER,
    is_active     INTEGER
);"""

DDL_ORDERS = """
CREATE TABLE IF NOT EXISTS orders (
    order_id       INTEGER PRIMARY KEY,
    user_id        INTEGER REFERENCES users(user_id),
    order_date     TEXT,
    year           INTEGER,
    month          INTEGER,
    quarter        INTEGER,
    weekday        TEXT,
    status         TEXT,
    channel        TEXT,
    device         TEXT,
    payment_method TEXT,
    country        TEXT,
    subtotal       REAL,
    shipping_cost  REAL,
    total_amount   REAL,
    is_completed   INTEGER,
    is_outlier     INTEGER
);"""

DDL_ITEMS = """
CREATE TABLE IF NOT EXISTS order_items (
    item_id    INTEGER PRIMARY KEY,
    order_id   INTEGER REFERENCES orders(order_id),
    product_id INTEGER REFERENCES products(product_id),
    quantity   INTEGER,
    unit_price REAL,
    discount   REAL,
    line_total REAL
);"""

def bulk_insert(conn: sqlite3.Connection, table: str, rows: list[dict]) -> None:
    if not rows:
        return
    cols        = list(rows[0].keys())
    placeholders = ', '.join(['?'] * len(cols))
    sql         = f"INSERT OR REPLACE INTO {table} ({', '.join(cols)}) VALUES ({placeholders})"
    values = [tuple(r[c] for c in cols) for r in rows]
    conn.executemany(sql, values)

def load(clean: dict) -> None:
    print(f'\n💾  [LOAD] Volcando datos en SQLite → {DB_PATH}')
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    conn.execute('PRAGMA journal_mode=WAL;')
    conn.execute('PRAGMA foreign_keys=ON;')

    for ddl in (DDL_USERS, DDL_PRODUCTS, DDL_ORDERS, DDL_ITEMS):
        conn.execute(ddl)

    bulk_insert(conn, 'users',       clean['users'])
    bulk_insert(conn, 'products',    clean['products'])
    bulk_insert(conn, 'orders',      clean['orders'])
    bulk_insert(conn, 'order_items', clean['items'])

    # Índices para acelerar las queries del dashboard
    indexes = [
        'CREATE INDEX IF NOT EXISTS idx_orders_date    ON orders(order_date);',
        'CREATE INDEX IF NOT EXISTS idx_orders_status  ON orders(status);',
        'CREATE INDEX IF NOT EXISTS idx_orders_user    ON orders(user_id);',
        'CREATE INDEX IF NOT EXISTS idx_items_order    ON order_items(order_id);',
        'CREATE INDEX IF NOT EXISTS idx_items_product  ON order_items(product_id);',
    ]
    for idx in indexes:
        conn.execute(idx)

    conn.commit()
    conn.close()
    size_mb = os.path.getsize(DB_PATH) / 1_048_576
    print(f'    ✅  Base de datos creada  ({size_mb:.1f} MB)')

# ═══════════════════════════════════════════════════════════════════════════════
# MÉTRICAS AVANZADAS – Análisis BI
# ═══════════════════════════════════════════════════════════════════════════════

def compute_advanced_metrics() -> None:
    """
    Ejecuta queries SQL analíticas sobre la BD recién creada y
    exporta los resultados como JSON para el dashboard.
    """
    print('\n📊  [ANALYTICS] Calculando métricas avanzadas...')
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    metrics = {}

    # 1. Ventas mensuales con crecimiento MoM
    rows = conn.execute("""
        SELECT
            strftime('%Y-%m', order_date) AS month,
            COUNT(*)                       AS orders,
            ROUND(SUM(total_amount), 2)    AS revenue,
            ROUND(AVG(total_amount), 2)    AS avg_ticket
        FROM orders
        WHERE is_completed = 1
        GROUP BY month
        ORDER BY month
    """).fetchall()
    monthly = [dict(r) for r in rows]
    # Añadir crecimiento MoM
    for i, m in enumerate(monthly):
        if i > 0:
            prev = monthly[i-1]['revenue']
            m['mom_growth'] = round((m['revenue'] - prev) / prev * 100, 2) if prev else 0
        else:
            m['mom_growth'] = 0
    metrics['monthly_revenue'] = monthly

    # 2. Revenue por categoría con margen estimado
    rows = conn.execute("""
        SELECT
            p.category,
            COUNT(DISTINCT o.order_id)          AS orders,
            ROUND(SUM(oi.line_total), 2)         AS revenue,
            ROUND(SUM(oi.quantity), 0)           AS units_sold,
            ROUND(AVG(p.gross_margin), 2)        AS avg_margin_pct,
            ROUND(SUM(oi.line_total) * AVG(p.gross_margin) / 100, 2) AS gross_profit
        FROM order_items oi
        JOIN orders   o ON oi.order_id   = o.order_id
        JOIN products p ON oi.product_id = p.product_id
        WHERE o.is_completed = 1
        GROUP BY p.category
        ORDER BY revenue DESC
    """).fetchall()
    metrics['by_category'] = [dict(r) for r in rows]

    # 3. Top 10 productos
    rows = conn.execute("""
        SELECT
            p.product_name,
            p.category,
            SUM(oi.quantity)             AS units_sold,
            ROUND(SUM(oi.line_total), 2) AS revenue,
            ROUND(AVG(oi.unit_price), 2) AS avg_price,
            p.rating
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN orders   o ON oi.order_id   = o.order_id
        WHERE o.is_completed = 1
        GROUP BY p.product_id
        ORDER BY revenue DESC
        LIMIT 10
    """).fetchall()
    metrics['top_products'] = [dict(r) for r in rows]

    # 4. Funnel por canal de adquisición
    rows = conn.execute("""
        SELECT
            channel,
            COUNT(*)                                            AS total_orders,
            SUM(CASE WHEN status = 'Entregado' THEN 1 ELSE 0 END) AS delivered,
            SUM(CASE WHEN status = 'Cancelado' THEN 1 ELSE 0 END) AS cancelled,
            ROUND(SUM(total_amount), 2)                         AS revenue,
            ROUND(AVG(total_amount), 2)                         AS avg_ticket
        FROM orders
        GROUP BY channel
        ORDER BY revenue DESC
    """).fetchall()
    metrics['by_channel'] = [dict(r) for r in rows]

    # 5. Distribución por dispositivo
    rows = conn.execute("""
        SELECT device, COUNT(*) AS orders, ROUND(SUM(total_amount), 2) AS revenue
        FROM orders WHERE is_completed = 1
        GROUP BY device ORDER BY revenue DESC
    """).fetchall()
    metrics['by_device'] = [dict(r) for r in rows]

    # 6. Segmentación de clientes (RFM simplificado)
    rows = conn.execute("""
        SELECT
            u.segment,
            COUNT(DISTINCT u.user_id)           AS customers,
            COUNT(o.order_id)                   AS orders,
            ROUND(SUM(o.total_amount), 2)        AS revenue,
            ROUND(AVG(o.total_amount), 2)        AS avg_ticket
        FROM users u
        LEFT JOIN orders o ON u.user_id = o.user_id AND o.is_completed = 1
        GROUP BY u.segment
        ORDER BY revenue DESC
    """).fetchall()
    metrics['customer_segments'] = [dict(r) for r in rows]

    # 7. KPIs globales
    kpi_row = conn.execute("""
        SELECT
            COUNT(DISTINCT user_id)                                AS total_customers,
            COUNT(*)                                               AS total_orders,
            ROUND(SUM(CASE WHEN is_completed=1 THEN total_amount ELSE 0 END), 2) AS total_revenue,
            ROUND(AVG(CASE WHEN is_completed=1 THEN total_amount END), 2)        AS avg_order_value,
            ROUND(100.0 * SUM(CASE WHEN status='Cancelado' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate,
            ROUND(100.0 * SUM(CASE WHEN status='Devuelto'  THEN 1 ELSE 0 END) / COUNT(*), 2) AS return_rate
        FROM orders
    """).fetchone()
    metrics['kpis'] = dict(kpi_row)

    # 8. Ventas por día de la semana
    rows = conn.execute("""
        SELECT weekday, COUNT(*) AS orders, ROUND(AVG(total_amount), 2) AS avg_ticket
        FROM orders WHERE is_completed = 1
        GROUP BY weekday
    """).fetchall()
    metrics['by_weekday'] = [dict(r) for r in rows]

    # 9. Distribución de métodos de pago
    rows = conn.execute("""
        SELECT payment_method, COUNT(*) AS orders, ROUND(SUM(total_amount),2) AS revenue
        FROM orders WHERE is_completed = 1
        GROUP BY payment_method ORDER BY revenue DESC
    """).fetchall()
    metrics['by_payment'] = [dict(r) for r in rows]

    conn.close()

    # Guardar métricas para el dashboard
    out_path = os.path.join(DATA_DIR, 'advanced_metrics.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print(f'    ✅  advanced_metrics.json exportado  ({len(metrics)} secciones)')

# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    raw   = extract()
    clean = transform(raw)
    load(clean)
    compute_advanced_metrics()
    print('\n🎉  Pipeline ETL completado con éxito.\n')

if __name__ == '__main__':
    main()
