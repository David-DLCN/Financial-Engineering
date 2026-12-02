# Financial Engineering

Portafolio de proyectos de **ingeniería financiera, análisis cuantitativo y gestión de riesgos** implementados en Python.

Cada proyecto combina cuatro cosas:

1. **Teoría**: el modelo matemático detrás de la técnica, explicado con rigor.
2. **Implementación desde cero**: el código se escribe a mano con `numpy`/`scipy` antes de usar librerías especializadas.
3. **Validación**: los resultados se contrastan contra soluciones cerradas, librerías estándar o datos reales, y se discuten sus limitaciones.
4. **Reporte**: un documento ejecutivo (`REPORTE.md`) con los hallazgos, los riesgos identificados y las recomendaciones, en formato de nota de riesgos.

## Proyectos

| # | Proyecto | Área | Estado | Reporte |
|---|----------|------|--------|---------|
| 01 | [Valuación de opciones: Black-Scholes y Monte Carlo](projects/01-black-scholes-monte-carlo) | Derivados | ✅ Completado | [Leer](projects/01-black-scholes-monte-carlo/REPORTE.md) |
| 02 | [Pairs trading con cointegración](projects/02-pairs-trading) | Trading estadístico | ✅ Completado | [Leer](projects/02-pairs-trading/REPORTE.md) |
| 03 | Optimización de portafolios (Markowitz) | Gestión de portafolios | Planeado | |
| 04 | Value at Risk y Expected Shortfall | Riesgo de mercado | Planeado | |
| 05 | Modelado de volatilidad (GARCH) | Riesgo de mercado | Planeado | |
| 06 | Stress testing y análisis de escenarios | Riesgo de mercado | Planeado | |
| 07 | Pricing numérico: árboles binomiales y diferencias finitas | Derivados | Planeado | |
| 08 | Modelos de probabilidad de incumplimiento (PD) | Riesgo de crédito | Planeado | |
| 09 | Modelo estructural de Merton | Riesgo de crédito | Planeado | |
| 10 | Dashboard integrado de riesgos | Integración | Planeado | |

## Estructura del repositorio

```
Financial-Engineering/
├── README.md
├── requirements.txt
├── src/            # utilidades compartidas entre proyectos (estilo de gráficos, métricas, etc.)
├── data/           # datos descargados (no se versionan; se regeneran desde los notebooks)
└── projects/       # un directorio por proyecto: notebook, código y README propio
```

Cada proyecto vive en su propia carpeta dentro de `projects/`, con un README que resume sus resultados principales.

## Cómo ejecutar

```bash
git clone https://github.com/David-DLCN/Financial-Engineering.git
cd Financial-Engineering
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
jupyter notebook
```

## Tecnologías

Python · NumPy · pandas · SciPy · statsmodels · matplotlib · Jupyter · pytest
