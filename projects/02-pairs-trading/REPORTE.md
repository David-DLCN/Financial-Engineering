# Reporte: evaluación de una estrategia de pairs trading por cointegración

**Área:** Trading estadístico · Riesgo de modelo · Validación de estrategias
**Análisis completo:** [`pairs_trading.ipynb`](pairs_trading.ipynb) · **Código:** [`pairs.py`](pairs.py)

---

## 1. Resumen ejecutivo

Este reporte evalúa una estrategia de *pairs trading* (arbitraje estadístico entre acciones del mismo sector) con un protocolo de validación estricto. Los pares se seleccionaron con datos de **2021-2023** y la estrategia se evaluó con datos de **2024-2025** que no se usaron en la selección.

**Hallazgos principales**

1. **La evidencia estadística de cointegración es débil.** De 171 pares probados, solo 6 fueron significativos al 5%, menos de los ~8.6 que se esperarían por puro azar. **Ninguno sobrevive a la corrección por pruebas múltiples** (Benjamini-Hochberg).
2. **El desempeño dentro de muestra sobreestima fuertemente el real.** La versión con parámetros fijos pasó de un Sharpe de **2.96** en el periodo de selección a **−0.12** fuera de muestra.
3. **La versión adaptativa (z-score móvil) sí generaliza, aunque con rendimientos modestos:** Sharpe de **0.63** fuera de muestra, con una beta contra el mercado de **0.02**.
4. **El principal riesgo es de modelo:** las relaciones de cointegración aparecen y desaparecen con el tiempo, y durante buena parte del periodo de prueba casi ningún par era cointegrado.
5. **La rentabilidad es sensible a los costos:** desaparece prácticamente con costos de 20 pb por operación.

**Recomendación:** no asignar capital a la estrategia con parámetros fijos. La versión adaptativa podría considerarse como fuente de rendimiento descorrelacionado del mercado, solo con costos de ejecución bajos (≤ 5 pb), límites de pérdida por par y monitoreo continuo de la estabilidad de las relaciones.

---

## 2. Contexto y objetivo

El *pairs trading* apuesta a que dos acciones con una relación económica estable (por ejemplo, dos bancos regionales) se vuelven a acercar cuando sus precios se separan temporalmente. Se compra la acción relativamente barata, se vende la cara, y la posición es aproximadamente neutral a la dirección del mercado.

La literatura y los tutoriales suelen reportar resultados muy atractivos. Desde la perspectiva de un área de riesgos, la pregunta es **si esos resultados sobreviven a una validación honesta**: selección sin sesgo, evaluación fuera de muestra, costos realistas y análisis de riesgos.

## 3. Metodología

| Elemento | Especificación |
|---|---|
| Universo | 12 bancos y 15 empresas de consumo básico de EE.UU.; pares solo dentro del mismo sector (171 en total) |
| Datos | Precios diarios ajustados de Yahoo Finance; SPY como referencia del mercado |
| Formación | 2021-01-01 a 2023-12-31: pruebas de cointegración, selección y estimación del hedge ratio |
| Prueba | 2024-01-01 a 2025-12-31: operación con parámetros congelados |
| Prueba estadística | Engle-Granger en ambas direcciones (criterio conservador), con valores críticos de MacKinnon y corrección de Benjamini-Hochberg |
| Selección | p-value < 5%, vida media de reversión entre 5 y 60 días y correlación de rendimientos > 0.6 |
| Reglas | Entrada en $\lvert z\rvert > 2$, salida en $\lvert z\rvert < 0.5$, stop-loss en $\lvert z\rvert > 4$ |
| Ejecución | Señal al cierre del día *t* y ejecución en *t+1* (sin *look-ahead*); 5 pb de costo por lado |
| Portafolio | 5 pares con igual capital y exposición bruta de 1 por par |

![Correlación vs cointegración](figures/correlacion_vs_cointegracion.png)

*La figura muestra con datos simulados por qué se usa cointegración y no correlación: dos acciones pueden moverse igual día a día (alta correlación) y aun así separarse permanentemente.*

## 4. Hallazgos

### 4.1 Selección de pares: el problema de las pruebas múltiples

![Pruebas múltiples](figures/pruebas_multiples.png)

| Indicador | Valor |
|---|---|
| Pares probados | 171 |
| Significativos al 5% sin corregir | 6 |
| Falsos positivos esperados si no hubiera ninguna relación | 8.6 |
| Significativos tras la corrección de Benjamini-Hochberg | **0** |

La distribución de p-values se parece a la que se esperaría si no hubiera relaciones reales. Seleccionar los pares con menor p-value sin corregir es *data snooping*: con suficientes pruebas, siempre aparecen resultados "significativos".

Para continuar el análisis se seleccionaron los 5 pares bancarios que cumplen los criterios económicos y estadísticos, **sabiendo que no tienen significancia estadística garantizada**:

| Par | p-value | p-value corregido | Hedge ratio | Vida media (días) |
|---|---|---|---|---|
| PNC / FITB | 0.004 | 0.64 | 0.88 | 18.5 |
| BAC / PNC | 0.010 | 0.69 | 0.94 | 18.0 |
| USB / PNC | 0.022 | 0.90 | 1.11 | 19.1 |
| USB / FITB | 0.034 | 0.90 | 0.97 | 30.3 |
| FITB / KEY | 0.048 | 0.90 | 0.63 | 25.5 |

![Anatomía del par principal](figures/anatomia_par.png)

### 4.2 Desempeño dentro vs fuera de muestra

![Dentro vs fuera de muestra](figures/dentro_vs_fuera_muestra.png)

| Variante | Periodo | Rend. anual | Volatilidad | Sharpe | Máx. drawdown | Exposición media por par |
|---|---|---|---|---|---|---|
| Z-score estático | Formación | 5.7% | 1.9% | 2.96 | −1.0% | 15% |
| Z-score estático | **Prueba** | **−0.3%** | 2.2% | **−0.12** | −2.9% | 42% |
| Z-score móvil | Formación | 3.4% | 3.1% | 1.09 | −2.4% | 36% |
| Z-score móvil | **Prueba** | **1.5%** | 2.4% | **0.63** | −2.1% | 40% |

* **El z-score estático colapsa fuera de muestra.** Su media y desviación se estimaron en formación; cuando el nivel de equilibrio de los spreads se desplazó en 2024-2025, la estrategia quedó atrapada en posiciones que no revertían. La exposición media por par casi se triplicó (de 15% a 42%).
* **El z-score móvil se adapta** a cambios lentos del equilibrio y mantiene un Sharpe positivo fuera de muestra.

Detalle por par en el periodo de prueba (z-score móvil):

| Par | Rend. anual | Sharpe | Máx. drawdown | Operaciones | % ganadoras | Duración media (días) |
|---|---|---|---|---|---|---|
| PNC / FITB | 2.0% | 0.49 | −2.4% | 9 | 56% | 24.0 |
| BAC / PNC | 0.4% | 0.10 | −6.6% | 12 | 58% | 19.8 |
| USB / PNC | 1.0% | 0.24 | −4.6% | 9 | 67% | 24.3 |
| USB / FITB | 2.2% | 0.58 | −3.1% | 9 | 78% | 17.6 |
| FITB / KEY | 1.5% | 0.31 | −5.8% | 9 | 67% | 19.1 |

Los cinco pares son positivos individualmente, pero con Sharpe bajos. La diversificación entre pares eleva el Sharpe del portafolio (0.63) por encima del de cualquier par individual.

### 4.3 Perfil de riesgo

![Riesgo](figures/riesgo.png)

| Métrica (periodo de prueba, z-score móvil) | Valor |
|---|---|
| Beta contra SPY | 0.02 |
| Correlación con SPY | 0.13 |
| VaR histórico diario al 95% | 0.23% del capital |
| Peor día | −1.42% |
| Máximo drawdown | −2.1% |

* **Riesgo de mercado:** prácticamente nulo. La estrategia es neutral al mercado, como se buscaba.
* **Riesgo de modelo (principal):** el panel derecho muestra que el p-value de cointegración en ventanas de un año sube por encima de 5% durante buena parte del periodo de prueba en casi todos los pares. **Las relaciones no son estables.** Si una relación se rompe con una posición abierta, la pérdida no queda acotada por la reversión a la media, y por eso el stop-loss es indispensable.
* **Riesgo de concentración:** PNC aparece en 3 de los 5 pares y FITB en 3, así que un evento idiosincrático en cualquiera de ellos afecta a varias posiciones a la vez.
* **Escala:** la volatilidad es baja (2.4%) porque la exposición bruta es de 1 por par. En la práctica se usa apalancamiento, que escala proporcionalmente rendimiento, volatilidad y drawdowns. El Sharpe no cambia con el apalancamiento.

### 4.4 Sobreajuste y sensibilidad

![Sensibilidad](figures/sensibilidad.png)

* La mejor combinación de parámetros en formación (entrada en 2.5, ventana de 120 días) tuvo un Sharpe de 1.76 en formación y de **0.66 en prueba**, prácticamente igual que los parámetros base, que se fijaron a priori.
* La correlación entre los Sharpe de ambas mallas es **−0.07**: el orden de los parámetros en formación no predice su orden fuera de muestra. **Optimizar parámetros con datos históricos no agrega valor.**
* Hay un punto a favor: 24 de las 25 combinaciones tienen un Sharpe positivo fuera de muestra (entre −0.24 y 1.05). El resultado no depende de una calibración específica.

| Costo por lado | Rendimiento anual | Sharpe |
|---|---|---|
| 0 pb | 2.0% | 0.82 |
| 2 pb | 1.8% | 0.75 |
| 5 pb | 1.5% | 0.63 |
| 10 pb | 1.0% | 0.43 |
| 20 pb | 0.0% | 0.03 |

## 5. Limitaciones

* **Sesgo de supervivencia:** el universo se construyó con empresas que existen hoy. Las que desaparecieron (por ejemplo, bancos que quebraron en 2023) no están incluidas, lo que tiende a mejorar los resultados.
* **Costos incompletos:** no se incluyen el costo de préstamo de acciones para la venta en corto, el *slippage* ni el impacto de mercado.
* **Ejecución idealizada** al precio de cierre.
* **Hedge ratio estático** a lo largo de todo el periodo de prueba.
* **Un solo periodo de prueba** (2 años). Una validación con ventanas móviles (*walk-forward*) daría una estimación más robusta.

## 6. Conclusiones y recomendaciones

1. **Corregir siempre por pruebas múltiples.** Al evaluar muchas estrategias o pares, los p-values individuales sobreestiman la evidencia.
2. **Desconfiar del desempeño dentro de muestra.** Una caída de Sharpe de 2.96 a −0.12 ilustra el riesgo de aprobar estrategias con base en backtests calibrados sobre los mismos datos.
3. **Preferir reglas adaptativas y parámetros fijados a priori** sobre parámetros optimizados.
4. **Si se opera la estrategia, imponer controles de riesgo:**
   * Stop-loss por par y límites de concentración por emisor.
   * Monitoreo periódico de la cointegración (p-value en ventana móvil) con desactivación automática de pares que la pierdan.
   * Operar solo con costos de ejecución de 5 pb por lado o menos.
5. **Siguientes pasos:** hedge ratio dinámico con filtro de Kalman, validación *walk-forward*, canastas de más de dos activos con la prueba de Johansen y un universo libre de sesgo de supervivencia.

---

*Referencias: Engle y Granger (1987); MacKinnon (2010); Gatev, Goetzmann y Rouwenhorst (2006); Benjamini y Hochberg (1995); Harvey, Liu y Zhu (2016); Vidyamurthy (2004).*
