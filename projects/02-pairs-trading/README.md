# Proyecto 02 — Pairs trading con cointegración

Estrategia de *pairs trading* evaluada con un protocolo riguroso: los pares se seleccionan con pruebas de cointegración en un periodo de **formación** (2021-2023) y la estrategia se evalúa **fuera de muestra** (2024-2025), con costos de transacción y análisis de riesgo.

📄 **Reporte de hallazgos:** [`REPORTE.md`](REPORTE.md)  
📓 **Notebook:** [`pairs_trading.ipynb`](pairs_trading.ipynb)

## Qué se hace

| Sección | Contenido |
|---|---|
| Teoría | Raíz unitaria (ADF), cointegración de Engle-Granger con valores críticos de MacKinnon, proceso de Ornstein-Uhlenbeck y vida media |
| Correlación vs cointegración | Dos ejemplos simulados que muestran que una no implica la otra |
| Selección de pares | 171 pruebas dentro de dos sectores (bancos y consumo básico), corrección por pruebas múltiples (Benjamini-Hochberg) |
| Estrategia | Señales por z-score (entrada en ±2, salida en ±0.5, stop-loss en ±4), ejecución al día siguiente y costos de 5 pb por lado |
| Backtest | z-score estático vs móvil, dentro y fuera de muestra |
| Riesgo | Beta contra el mercado, drawdown, VaR histórico y estabilidad de la cointegración en el tiempo |
| Sobreajuste | Malla de parámetros dentro vs fuera de muestra y sensibilidad a los costos |

## Resultados principales

* **Pruebas múltiples:** de 171 pares, solo 6 tienen p-value < 5% (se esperarían ~8.6 por azar) y **ninguno sobrevive a la corrección de Benjamini-Hochberg**. Seleccionar por p-value mínimo sin corregir es *data snooping*.
* **Dentro vs fuera de muestra** (portafolio de 5 pares bancarios):

| Z-score | Sharpe en formación | Sharpe en prueba |
|---|---|---|
| Estático | 2.96 | −0.12 |
| Móvil (60 días) | 1.09 | 0.63 |

* **Neutralidad al mercado:** la beta contra SPY es 0.02 en el periodo de prueba.
* **Riesgo de modelo:** la cointegración entra y sale con el tiempo. En ventanas móviles de 1 año, casi ningún par es cointegrado durante buena parte del periodo de prueba.
* **Sobreajuste:** la mejor combinación de parámetros en formación (Sharpe 1.76) cae a 0.66 en prueba. La correlación entre las mallas de Sharpe dentro y fuera de muestra es −0.07.
* **Costos:** el Sharpe pasa de 0.82 sin costos a 0.63 con 5 pb por lado, y prácticamente desaparece con 20 pb.

## Estructura

```
02-pairs-trading/
├── REPORTE.md             # reporte ejecutivo de hallazgos y riesgos
├── pairs_trading.ipynb    # análisis completo con teoría, código y gráficos
├── figures/               # figuras usadas en el reporte
├── pairs.py               # selección de pares, señales, backtest y métricas
└── tests/test_pairs.py    # 8 pruebas automáticas con datos sintéticos (pytest)
```

## Cómo ejecutar

```bash
cd projects/02-pairs-trading
pytest -q                          # no requiere internet
jupyter notebook pairs_trading.ipynb
```

El notebook descarga los precios de Yahoo Finance la primera vez y los guarda en `data/` en la raíz del repositorio. Las ejecuciones siguientes reutilizan esa copia.

## Limitaciones

Sesgo de supervivencia en el universo, sin costo de préstamo de acciones ni *slippage*, ejecución a precio de cierre y hedge ratio estático. El notebook detalla cada una y propone extensiones (filtro de Kalman, prueba de Johansen).

## Referencias

* Engle, R. y Granger, C. (1987). *Co-integration and Error Correction*. Econometrica.
* Gatev, E., Goetzmann, W. y Rouwenhorst, K. (2006). *Pairs Trading: Performance of a Relative-Value Arbitrage Rule*. Review of Financial Studies.
* Benjamini, Y. y Hochberg, Y. (1995). *Controlling the False Discovery Rate*. JRSS B.
* Inspiración inicial: [KidQuant/Pairs-Trading-With-Python](https://github.com/KidQuant/Pairs-Trading-With-Python). Este proyecto añade la separación formación/prueba, la corrección por pruebas múltiples, la ejecución sin *look-ahead*, los costos de transacción y el análisis de riesgo.
