# Proyecto 01 — Valuación de opciones: Black-Scholes y Monte Carlo

Valuación de opciones europeas con la fórmula cerrada de Black-Scholes y con simulación Monte Carlo. El proyecto mide el error de la simulación, lo reduce con técnicas de reducción de varianza y aplica el método a una opción asiática aritmética, que no tiene fórmula cerrada.

📄 **Reporte de hallazgos:** [`REPORTE.md`](REPORTE.md)  
📓 **Notebook:** [`black_scholes_monte_carlo.ipynb`](black_scholes_monte_carlo.ipynb)

## Qué se hace

| Sección | Contenido |
|---|---|
| Modelo | Movimiento browniano geométrico, lema de Itô y valuación neutral al riesgo |
| Black-Scholes | Fórmula cerrada para call y put, verificación de la paridad put-call |
| Greeks | Delta, gamma, vega, theta y rho analíticas, validadas contra diferencias finitas |
| Monte Carlo | Simulación exacta del GBM, distribución lognormal de $S_T$, precio con intervalo de confianza |
| Convergencia | Error de orden $N^{-1/2}$ y cobertura empírica del intervalo de confianza al 95% |
| Reducción de varianza | Variables antitéticas y variable de control ($e^{-rT}S_T$, martingala) |
| Greeks por simulación | Estimadores *pathwise* y *likelihood ratio* de delta |
| Opción asiática | Promedio geométrico (fórmula cerrada) como variable de control del aritmético |

## Resultados principales

Parámetros: $S_0 = 100$, $K = 105$, $r = 5\%$, $\sigma = 20\%$, $T = 1$ año.

* **Call europeo:** Black-Scholes da 8.0214. Monte Carlo con 100,000 simulaciones da 8.0310 ± 0.082 (IC 95%), que contiene el valor exacto.
* **Convergencia:** la pendiente log-log del error estándar es −0.504, contra −0.5 teórica. La cobertura empírica del IC 95% fue de 94.1% en 1,000 experimentos.
* **Reducción de varianza (call):** las antitéticas reducen la varianza 1.6 veces y la variable de control 4.8 veces.
* **Delta por simulación:** el estimador *pathwise* tiene menos de la mitad del error estándar que el *likelihood ratio*.
* **Asiático aritmético (12 fijaciones mensuales):** 3.8729. Usar el asiático geométrico como variable de control reduce la varianza unas **930 veces**.

## Estructura

```
01-black-scholes-monte-carlo/
├── REPORTE.md                        # reporte ejecutivo de hallazgos y riesgos
├── black_scholes_monte_carlo.ipynb   # análisis completo con teoría, código y gráficos
├── figures/                          # figuras usadas en el reporte
├── pricing.py                        # funciones de valuación reutilizables
└── tests/test_pricing.py             # 15 pruebas automáticas (pytest)
```

## Cómo ejecutar

Desde la raíz del repositorio, con las dependencias de `requirements.txt` instaladas:

```bash
cd projects/01-black-scholes-monte-carlo
pytest -q                                   # corre las pruebas
jupyter notebook black_scholes_monte_carlo.ipynb
```

El proyecto no necesita descargar datos. Todos los resultados son reproducibles porque usan una semilla fija.

## Referencias

* Black, F. y Scholes, M. (1973). *The Pricing of Options and Corporate Liabilities*.
* Glasserman, P. (2003). *Monte Carlo Methods in Financial Engineering*.
* Hull, J. (2021). *Options, Futures, and Other Derivatives*.
* Kemna, A. y Vorst, A. (1990). *A Pricing Method for Options Based on Average Asset Values*.
* Inspiración inicial: [aldodec/Black-Scholes-Option-Pricing-with-Monte-Carlo-](https://github.com/aldodec/Black-Scholes-Option-Pricing-with-Monte-Carlo-). Este proyecto extiende esa idea con intervalos de confianza, reducción de varianza, Greeks y opciones asiáticas.
