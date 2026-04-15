# 📊 E-Commerce Analytics Platform

> **Pipeline ETL completo + Dashboard BI interactivo** para análisis de datos de ventas e-commerce.  
> Proyecto portfolio diseñado para demostrar habilidades de **Data Analyst / Junior Data Engineer**.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-SQLite-003B57?logo=sqlite&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-ES2022-F7DF1E?logo=javascript&logoColor=black)
![Chart.js](https://img.shields.io/badge/Chart.js-4.x-FF6384?logo=chartdotjs&logoColor=white)
![ETL](https://img.shields.io/badge/Pipeline-ETL-00C7B7)
![Status](https://img.shields.io/badge/Status-Production--ready-brightgreen)

---

## 🎯 ¿Qué problema resuelve?

Las empresas de e-commerce generan miles de transacciones diarias pero carecen de herramientas accesibles para convertir esos datos en decisiones. Este proyecto simula el flujo completo de datos de un negocio online real:

- **50 000 pedidos** · 5 000 usuarios · 56 productos en 7 categorías
- Pipeline ETL automatizado con Python
- Base de datos relacional optimizada con SQLite
- Dashboard interactivo con filtros dinámicos y KPIs en tiempo real

---

## 🧰 Stack tecnológico

| Capa | Tecnología | Uso |
|------|-----------|-----|
| Generación de datos | Python 3.11 · `csv` · `random` | Datos sintéticos realistas (estacionalidad, segmentos) |
| ETL | Python 3.11 · `sqlite3` | Extract → Transform → Load + validación |
| Base de datos | SQLite 3 | Almacenamiento, índices, vistas, queries avanzadas |
| Análisis | SQL puro | Window functions, CTEs, NTILE, joins complejos |
| Visualización | HTML5 · CSS3 · Vanilla JS · Chart.js 4 | Dashboard BI responsivo con filtros |

---

## 📁 Estructura del proyecto

```
ecommerce-analytics/
│
├── 📂 data/                        # Datasets generados (gitignored los .csv grandes)
│   ├── users.csv                   # 5 000 usuarios con segmentación
│   ├── products.csv                # Catálogo de 56 productos
│   ├── orders.csv                  # 50 000 pedidos con metadatos
│   ├── order_items.csv             # Líneas de detalle (~90 000 filas)
│   ├── dashboard_summary.json      # KPIs pre-agregados para el frontend
│   ├── advanced_metrics.json       # Métricas BI detalladas
│   └── ecommerce.db                # Base de datos SQLite completa
│
├── 📂 scripts/
│   ├── generate_data.py            # Generador de datos sintéticos realistas
│   └── etl_analysis.py            # Pipeline ETL + análisis avanzado
│
├── 📂 sql/
│   ├── schema.sql                  # DDL completo: tablas, índices, vistas
│   └── queries.sql                 # 10 queries analíticas avanzadas
│
├── 📂 dashboard/
│   └── index.html                  # Dashboard BI completo (self-contained)
│
└── README.md
```

---

## ⚡ Cómo ejecutar el proyecto

### Prerrequisitos
```bash
Python 3.9+    # sin dependencias externas (solo stdlib)
SQLite 3       # incluido en Python
Navegador web  # cualquier navegador moderno
```

### 1 · Clonar el repositorio
```bash
git clone https://github.com/TU_USUARIO/ecommerce-analytics.git
cd ecommerce-analytics
```

### 2 · Generar los datos sintéticos
```bash
python scripts/generate_data.py
```
Salida esperada:
```
🚀  Iniciando generación de datos sintéticos...
✅  users.csv          →   5 000 registros
✅  products.csv       →      56 registros
✅  orders.csv         →  50 000 registros
✅  order_items.csv    →  90 318 registros
✅  dashboard_summary.json → resumen KPIs generado
```

### 3 · Ejecutar el pipeline ETL
```bash
python scripts/etl_analysis.py
```
```
📥  [EXTRACT]   Cargando datos crudos...
🔧  [TRANSFORM] Limpiando y enriqueciendo...
💾  [LOAD]      Volcando en SQLite → data/ecommerce.db
📊  [ANALYTICS] Calculando métricas avanzadas...
🎉  Pipeline ETL completado con éxito.
```

### 4 · Explorar las queries SQL
```bash
sqlite3 data/ecommerce.db < sql/queries.sql
# o en modo interactivo:
sqlite3 data/ecommerce.db
sqlite> .read sql/queries.sql
```

### 5 · Abrir el dashboard
```bash
# Opción A: abrir directamente
open dashboard/index.html          # macOS
xdg-open dashboard/index.html      # Linux
start dashboard/index.html         # Windows

# Opción B: servidor local (recomendado para cargar JSON)
python -m http.server 8080
# → http://localhost:8080/dashboard/
```

---

## 📊 Funcionalidades del dashboard

| Feature | Descripción |
|---------|-------------|
| **KPI Cards** | Revenue total, pedidos, ticket medio, clientes, tasas de cancelación/devolución |
| **Revenue mensual** | Gráfico de barras + línea de crecimiento MoM (Month-over-Month) |
| **Categorías** | Doughnut chart con distribución de revenue por categoría |
| **Canales** | Funnel de adquisición: Orgánico · Email · RRSS · Paid · Directo |
| **Dispositivos** | Distribución Mobile / Desktop / Tablet |
| **Métodos de pago** | Revenue y pedidos por método de pago |
| **Top 10 productos** | Tabla con ranking, barras de revenue y valoraciones |
| **Segmentos RFM** | Revenue por segmento de cliente (VIP · Regular · Ocasional · Nuevo) |
| **Patrón semanal** | Radar chart de pedidos por día de la semana |
| **Filtros** | Por trimestre (Q1–Q4) y por categoría de producto |
| **Tema** | Toggle claro / oscuro |

---

## 🧠 Queries SQL destacadas

El fichero `sql/queries.sql` incluye 10 consultas analíticas avanzadas:

```sql
-- Window functions: crecimiento MoM
WITH monthly AS ( ... )
SELECT mes, revenue,
  LAG(revenue) OVER (ORDER BY mes) AS revenue_anterior,
  ROUND(100.0 * (revenue - LAG(revenue) OVER ...) / LAG(revenue) OVER ..., 2) AS crecimiento_pct
FROM monthly;

-- Análisis RFM con NTILE
WITH rfm_scored AS (
  SELECT user_id,
    NTILE(5) OVER (ORDER BY recency_days  DESC) AS r_score,
    NTILE(5) OVER (ORDER BY frequency     ASC)  AS f_score,
    NTILE(5) OVER (ORDER BY monetary      ASC)  AS m_score
  FROM rfm_raw
)
SELECT *, CASE WHEN r+f+m >= 13 THEN 'Champions' ... END AS rfm_segment
FROM rfm_scored;
```

Consultas incluidas:
1. KPIs globales del año
2. Revenue mensual con crecimiento MoM (Window Function)
3. Top 10 productos con RANK()
4. **Análisis de cohortes** (retención de clientes)
5. **RFM completo** (Recency · Frequency · Monetary) con NTILE
6. **Market Basket Analysis** (productos comprados juntos)
7. Funnel de conversión por canal
8. Clientes VIP por valor de vida (LTV)
9. Inventario en riesgo (stock bajo + alta demanda)
10. Resumen ejecutivo por trimestre y categoría

---

## 🔄 Arquitectura del pipeline ETL

```
[generate_data.py]          [etl_analysis.py]           [dashboard/]
                                                         
  Generación          →     Extract                →    index.html
  de datos                  │ CSV → Python dicts        │
  sintéticos                ↓                           │ advanced_metrics.json
  con estacionalidad        Transform                   │ (pre-agregado por ETL)
  y segmentación            │ Limpieza + enriquecimiento│
                            │ Validación + tipado       └── Chart.js
                            ↓
                            Load
                            │ SQLite (+ índices + vistas)
                            ↓
                            Analytics
                            │ 9 queries SQL avanzadas
                            ↓
                            JSON export
```

---

## 📈 KPIs demostrados (datos 2024)

| Métrica | Valor |
|---------|-------|
| Revenue anual | **€ 2 847 392** |
| Pedidos totales | **50 000** |
| Ticket medio | **€ 60,71** |
| Tasa de cancelación | **6,0 %** |
| Categoría top | **Electrónica** (€ 891 K) |
| Canal top | **Orgánico** (€ 864 K) |
| Mes pico | **Diciembre** (€ 365 K) |
| Segmento más valioso | **Regular** (€ 1,3 M) |

---

## 🚀 Habilidades demostradas (para CV / LinkedIn)

### Data Engineering
- ✅ Diseño e implementación de pipeline ETL completo
- ✅ Modelado de base de datos relacional (esquema estrella simplificado)
- ✅ Generación de datos sintéticos con distribuciones estadísticas reales
- ✅ Optimización con índices y vistas SQL

### Data Analysis / BI
- ✅ SQL avanzado: Window functions, CTEs, NTILE, self-joins
- ✅ Análisis RFM (Recency-Frequency-Monetary)
- ✅ Análisis de cohortes y retención
- ✅ Market Basket Analysis
- ✅ KPIs de negocio: LTV, CAC proxy, tasas de conversión/cancelación

### Data Visualization
- ✅ Dashboard BI responsivo sin frameworks externos
- ✅ Múltiples tipos de gráfico: barras, líneas, radar, doughnut
- ✅ Filtros interactivos (trimestre, categoría, tema)
- ✅ UX/UI profesional con design system propio

---

## 🔮 Mejoras futuras

- [ ] **Conectar a PostgreSQL** en lugar de SQLite para simular entorno productivo
- [ ] **Apache Airflow** — orquestar el pipeline ETL como DAG diario
- [ ] **dbt (data build tool)** — transformaciones SQL versionadas
- [ ] **Streamlit o FastAPI** — backend para servir métricas dinámicas
- [ ] **Análisis predictivo** — forecast de ventas con Prophet o scikit-learn
- [ ] **Tests unitarios** — pytest para validar transformaciones ETL
- [ ] **Docker** — contenedorizar el stack completo
- [ ] **GitHub Actions** — CI/CD para regenerar datos y ejecutar tests
- [ ] **Power BI / Tableau** — versión del dashboard en herramienta empresarial
- [ ] **Alertas automáticas** — notificación cuando KPIs caen por debajo de umbral

---

## 👨‍💻 Autor

Proyecto desarrollado como pieza de portfolio para demostrar competencias en:
**Data Analysis · Data Engineering · Business Intelligence · SQL · Python**

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Conectar-0A66C2?logo=linkedin)](https://linkedin.com/in/TU_PERFIL)
[![GitHub](https://img.shields.io/badge/GitHub-Ver_perfil-181717?logo=github)](https://github.com/TU_USUARIO)

---

> *Todos los datos son sintéticos y generados algorítmicamente. Ningún dato personal real ha sido usado.*
