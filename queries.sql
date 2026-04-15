-- ============================================================
-- queries.sql
-- E-Commerce Analytics – Consultas SQL Avanzadas
-- Base de datos: SQLite (ecommerce.db)
-- Autor: Portfolio Project – Data Analyst Junior
-- ============================================================
-- Cómo ejecutar:
--   sqlite3 data/ecommerce.db < sql/queries.sql
-- ============================================================


-- ────────────────────────────────────────────────────────────
-- 1. KPIs GLOBALES DEL AÑO
-- ────────────────────────────────────────────────────────────
SELECT
    COUNT(DISTINCT o.user_id)                                              AS clientes_activos,
    COUNT(o.order_id)                                                      AS total_pedidos,
    ROUND(SUM(CASE WHEN o.is_completed = 1 THEN o.total_amount ELSE 0 END), 2) AS revenue_total,
    ROUND(AVG(CASE WHEN o.is_completed = 1 THEN o.total_amount END), 2)    AS ticket_medio,
    ROUND(100.0 * SUM(CASE WHEN o.status = 'Cancelado' THEN 1 ELSE 0 END)
              / COUNT(*), 2)                                                AS tasa_cancelacion_pct,
    ROUND(100.0 * SUM(CASE WHEN o.status = 'Devuelto'  THEN 1 ELSE 0 END)
              / COUNT(*), 2)                                                AS tasa_devolucion_pct
FROM orders o;


-- ────────────────────────────────────────────────────────────
-- 2. REVENUE MENSUAL CON CRECIMIENTO MOM (Window Function)
-- ────────────────────────────────────────────────────────────
WITH monthly AS (
    SELECT
        strftime('%Y-%m', order_date)   AS mes,
        COUNT(*)                        AS pedidos,
        ROUND(SUM(total_amount), 2)     AS revenue
    FROM orders
    WHERE is_completed = 1
    GROUP BY mes
)
SELECT
    mes,
    pedidos,
    revenue,
    LAG(revenue) OVER (ORDER BY mes)                                          AS revenue_mes_anterior,
    ROUND(
        100.0 * (revenue - LAG(revenue) OVER (ORDER BY mes))
              / LAG(revenue) OVER (ORDER BY mes), 2
    )                                                                          AS crecimiento_mom_pct
FROM monthly
ORDER BY mes;


-- ────────────────────────────────────────────────────────────
-- 3. TOP 10 PRODUCTOS POR REVENUE CON RANKING
-- ────────────────────────────────────────────────────────────
SELECT
    RANK() OVER (ORDER BY SUM(oi.line_total) DESC) AS ranking,
    p.product_name,
    p.category,
    SUM(oi.quantity)              AS unidades_vendidas,
    ROUND(SUM(oi.line_total), 2)  AS revenue,
    ROUND(AVG(oi.unit_price), 2)  AS precio_medio,
    ROUND(AVG(oi.discount) * 100, 1) AS descuento_medio_pct,
    p.rating
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders   o ON oi.order_id   = o.order_id
WHERE o.is_completed = 1
GROUP BY p.product_id
ORDER BY revenue DESC
LIMIT 10;


-- ────────────────────────────────────────────────────────────
-- 4. ANÁLISIS DE COHORTES – Retención de clientes por mes
--    (mes registro vs mes primera compra)
-- ────────────────────────────────────────────────────────────
WITH first_order AS (
    SELECT
        user_id,
        MIN(order_date) AS first_order_date
    FROM orders
    WHERE is_completed = 1
    GROUP BY user_id
),
cohort AS (
    SELECT
        u.user_id,
        strftime('%Y-%m', u.registration_date)   AS cohort_month,
        strftime('%Y-%m', fo.first_order_date)   AS first_order_month
    FROM users u
    JOIN first_order fo ON u.user_id = fo.user_id
)
SELECT
    cohort_month,
    COUNT(*)   AS usuarios_registrados,
    SUM(CASE WHEN cohort_month = first_order_month THEN 1 ELSE 0 END) AS compran_mismo_mes,
    ROUND(
        100.0 * SUM(CASE WHEN cohort_month = first_order_month THEN 1 ELSE 0 END) / COUNT(*), 2
    )          AS tasa_conversion_pct
FROM cohort
GROUP BY cohort_month
ORDER BY cohort_month;


-- ────────────────────────────────────────────────────────────
-- 5. ANÁLISIS RFM – Recency, Frequency, Monetary
-- ────────────────────────────────────────────────────────────
WITH rfm_raw AS (
    SELECT
        user_id,
        -- Recency: días desde el último pedido (respecto al máximo del dataset)
        CAST(
            julianday((SELECT MAX(order_date) FROM orders))
            - julianday(MAX(order_date))
        AS INTEGER)                              AS recency_days,
        COUNT(*)                                 AS frequency,
        ROUND(SUM(total_amount), 2)              AS monetary
    FROM orders
    WHERE is_completed = 1
    GROUP BY user_id
),
rfm_scored AS (
    SELECT
        user_id,
        recency_days,
        frequency,
        monetary,
        NTILE(5) OVER (ORDER BY recency_days  DESC) AS r_score,  -- menor recency = mejor
        NTILE(5) OVER (ORDER BY frequency     ASC)  AS f_score,
        NTILE(5) OVER (ORDER BY monetary      ASC)  AS m_score
    FROM rfm_raw
)
SELECT
    user_id,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    r_score + f_score + m_score          AS rfm_total,
    CASE
        WHEN r_score + f_score + m_score >= 13 THEN 'Champions'
        WHEN r_score + f_score + m_score >= 10 THEN 'Loyal Customers'
        WHEN r_score + f_score + m_score >= 7  THEN 'Potential Loyalists'
        WHEN r_score + f_score + m_score >= 4  THEN 'At Risk'
        ELSE 'Lost'
    END                                   AS rfm_segment
FROM rfm_scored
ORDER BY rfm_total DESC
LIMIT 50;


-- ────────────────────────────────────────────────────────────
-- 6. ANÁLISIS BASKET – Productos más frecuentes juntos
--    (Market Basket Analysis simplificado)
-- ────────────────────────────────────────────────────────────
SELECT
    p1.product_name   AS producto_a,
    p2.product_name   AS producto_b,
    COUNT(*)          AS veces_juntos
FROM order_items oi1
JOIN order_items oi2 ON oi1.order_id   = oi2.order_id
                     AND oi1.product_id < oi2.product_id   -- evita duplicados
JOIN products    p1  ON oi1.product_id  = p1.product_id
JOIN products    p2  ON oi2.product_id  = p2.product_id
GROUP BY oi1.product_id, oi2.product_id
ORDER BY veces_juntos DESC
LIMIT 15;


-- ────────────────────────────────────────────────────────────
-- 7. FUNNEL DE CONVERSIÓN POR CANAL
-- ────────────────────────────────────────────────────────────
SELECT
    channel,
    COUNT(*)                                                       AS total_pedidos,
    SUM(CASE WHEN status = 'Entregado' THEN 1 ELSE 0 END)         AS entregados,
    SUM(CASE WHEN status = 'Cancelado' THEN 1 ELSE 0 END)         AS cancelados,
    ROUND(SUM(total_amount), 2)                                    AS revenue,
    ROUND(AVG(total_amount), 2)                                    AS ticket_medio,
    ROUND(
        100.0 * SUM(CASE WHEN status = 'Entregado' THEN 1 ELSE 0 END) / COUNT(*), 2
    )                                                              AS tasa_entrega_pct
FROM orders
GROUP BY channel
ORDER BY revenue DESC;


-- ────────────────────────────────────────────────────────────
-- 8. CLIENTES VIP – Top 20 por valor de vida (LTV)
-- ────────────────────────────────────────────────────────────
SELECT
    u.user_id,
    u.email,
    u.country,
    u.segment,
    u.age_group,
    COUNT(o.order_id)           AS total_pedidos,
    ROUND(SUM(o.total_amount), 2) AS ltv,
    ROUND(AVG(o.total_amount), 2) AS ticket_medio,
    MIN(o.order_date)           AS primera_compra,
    MAX(o.order_date)           AS ultima_compra
FROM users u
JOIN orders o ON u.user_id = o.user_id AND o.is_completed = 1
GROUP BY u.user_id
ORDER BY ltv DESC
LIMIT 20;


-- ────────────────────────────────────────────────────────────
-- 9. INVENTARIO EN RIESGO – Stock bajo + alta demanda
-- ────────────────────────────────────────────────────────────
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.stock                      AS stock_actual,
    SUM(oi.quantity)             AS unidades_pedidas,
    ROUND(SUM(oi.line_total), 2) AS revenue_generado,
    ROUND(p.stock * 1.0 / NULLIF(SUM(oi.quantity) / 12.0, 0), 1) AS meses_stock_restante
FROM products p
JOIN order_items oi ON p.product_id = oi.product_id
JOIN orders      o  ON oi.order_id  = o.order_id AND o.is_completed = 1
WHERE p.is_active = 1
GROUP BY p.product_id
HAVING meses_stock_restante < 3 OR p.stock = 0
ORDER BY meses_stock_restante ASC
LIMIT 20;


-- ────────────────────────────────────────────────────────────
-- 10. RESUMEN EJECUTIVO POR TRIMESTRE Y CATEGORÍA (Pivot-like)
-- ────────────────────────────────────────────────────────────
SELECT
    o.quarter,
    p.category,
    COUNT(DISTINCT o.order_id)          AS pedidos,
    ROUND(SUM(oi.line_total), 2)        AS revenue,
    ROUND(AVG(oi.unit_price), 2)        AS precio_medio,
    ROUND(AVG(p.gross_margin), 2)       AS margen_medio_pct
FROM orders      o
JOIN order_items oi ON o.order_id   = oi.order_id
JOIN products    p  ON oi.product_id = p.product_id
WHERE o.is_completed = 1
GROUP BY o.quarter, p.category
ORDER BY o.quarter, revenue DESC;
