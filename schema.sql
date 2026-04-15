-- ============================================================
-- schema.sql
-- E-Commerce Analytics – Esquema de base de datos
-- Compatible con SQLite 3.x
-- ============================================================

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- ─── Tabla de usuarios ────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    user_id           INTEGER PRIMARY KEY,
    email             TEXT    NOT NULL UNIQUE,
    country           TEXT,
    registration_date TEXT,    -- ISO 8601: YYYY-MM-DD
    segment           TEXT     CHECK(segment IN ('VIP','Regular','Ocasional','Nuevo')),
    age_group         TEXT,
    gender            TEXT,
    newsletter        INTEGER  DEFAULT 0  -- 0=No, 1=Sí
);

-- ─── Tabla de productos ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS products (
    product_id    INTEGER PRIMARY KEY,
    product_name  TEXT    NOT NULL,
    category      TEXT    NOT NULL,
    base_price    REAL    NOT NULL CHECK(base_price > 0),
    cost_price    REAL    NOT NULL CHECK(cost_price > 0),
    gross_margin  REAL,                      -- % calculado en ETL
    stock         INTEGER DEFAULT 0,
    rating        REAL    DEFAULT 0 CHECK(rating BETWEEN 0 AND 5),
    reviews_count INTEGER DEFAULT 0,
    is_active     INTEGER DEFAULT 1
);

-- ─── Tabla de pedidos ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS orders (
    order_id       INTEGER PRIMARY KEY,
    user_id        INTEGER NOT NULL REFERENCES users(user_id),
    order_date     TEXT    NOT NULL,
    year           INTEGER,
    month          INTEGER,
    quarter        INTEGER CHECK(quarter BETWEEN 1 AND 4),
    weekday        TEXT,
    status         TEXT    CHECK(status IN ('Entregado','Enviado','Procesando','Cancelado','Devuelto')),
    channel        TEXT,
    device         TEXT,
    payment_method TEXT,
    country        TEXT,
    subtotal       REAL,
    shipping_cost  REAL    DEFAULT 0,
    total_amount   REAL    NOT NULL CHECK(total_amount > 0),
    is_completed   INTEGER DEFAULT 0,
    is_outlier     INTEGER DEFAULT 0
);

-- ─── Tabla de líneas de pedido ────────────────────────────────
CREATE TABLE IF NOT EXISTS order_items (
    item_id    INTEGER PRIMARY KEY,
    order_id   INTEGER NOT NULL REFERENCES orders(order_id),
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    quantity   INTEGER NOT NULL CHECK(quantity > 0),
    unit_price REAL    NOT NULL,
    discount   REAL    DEFAULT 0 CHECK(discount BETWEEN 0 AND 1),
    line_total REAL    NOT NULL
);

-- ─── Índices de rendimiento ───────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_orders_date     ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_user     ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_status   ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_channel  ON orders(channel);
CREATE INDEX IF NOT EXISTS idx_items_order     ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_items_product   ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_users_segment   ON users(segment);
CREATE INDEX IF NOT EXISTS idx_users_country   ON users(country);

-- ─── Vista: Pedidos con información completa ──────────────────
CREATE VIEW IF NOT EXISTS v_orders_full AS
SELECT
    o.*,
    u.segment        AS user_segment,
    u.age_group,
    u.gender,
    u.newsletter
FROM orders o
JOIN users u ON o.user_id = u.user_id;

-- ─── Vista: Resumen por producto ──────────────────────────────
CREATE VIEW IF NOT EXISTS v_product_performance AS
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.base_price,
    p.gross_margin,
    p.rating,
    COUNT(DISTINCT oi.order_id)          AS total_orders,
    SUM(oi.quantity)                     AS total_units,
    ROUND(SUM(oi.line_total), 2)         AS total_revenue
FROM products p
LEFT JOIN order_items oi ON p.product_id = oi.product_id
LEFT JOIN orders      o  ON oi.order_id  = o.order_id AND o.is_completed = 1
GROUP BY p.product_id;
