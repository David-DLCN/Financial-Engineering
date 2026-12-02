# Reporte: valuación de opciones por Monte Carlo bajo Black-Scholes

**Área:** Derivados · Riesgo de modelo
**Análisis completo:** [`black_scholes_monte_carlo.ipynb`](black_scholes_monte_carlo.ipynb) · **Código:** [`pricing.py`](pricing.py)

---

## 1. Resumen ejecutivo

Este reporte evalúa qué tan confiable es la simulación Monte Carlo para valuar opciones y cómo controlar su error. Se usa como referencia la fórmula cerrada de Black-Scholes, que da el precio exacto, para medir la precisión de la simulación.

**Hallazgos principales**

1. **El error de Monte Carlo se puede medir y se comporta como predice la teoría.** El intervalo de confianza al 95% contuvo el precio exacto en el **94.1%** de 1,000 experimentos, y el error disminuye a razón de $N^{-1/2}$ (pendiente estimada: −0.504).
2. **Las técnicas de reducción de varianza mejoran la precisión sin costo computacional adicional relevante.** La variable de control redujo la varianza **4.8 veces** en un call europeo y **unas 930 veces** en un call asiático.
3. **Las Greeks pueden estimarse por simulación** sin sesgo. El estimador *pathwise* tiene menos de la mitad del error que el *likelihood ratio*.
4. **Monte Carlo es indispensable en productos sin fórmula cerrada**, como la opción asiática aritmética, que se valuó con un error estándar menor a una décima de centavo.

**Recomendación:** todo precio obtenido por simulación debe reportarse con su error estándar o intervalo de confianza. Además, debe usar una técnica de reducción de varianza adecuada al producto antes de aumentar el número de simulaciones.

---

## 2. Contexto y objetivo

Muchos instrumentos que una institución financiera tiene en balance (opciones exóticas, notas estructuradas, garantías) no tienen fórmula de valuación cerrada y se valúan por simulación. Para un área de riesgos, la pregunta relevante no es solo *cuánto vale* el instrumento, sino **qué tan preciso es ese número** y si el modelo está correctamente implementado.

El objetivo del proyecto es:

* Implementar la valuación de opciones europeas con la fórmula cerrada y con Monte Carlo.
* Cuantificar el error de la simulación y verificar que los intervalos de confianza son correctos.
* Medir la ganancia de las técnicas de reducción de varianza.
* Aplicar el método a un producto dependiente de la trayectoria (opción asiática).

## 3. Metodología

| Elemento | Especificación |
|---|---|
| Modelo del subyacente | Movimiento browniano geométrico, simulado con su solución exacta (sin error de discretización) |
| Medida de valuación | Neutral al riesgo: precio = valor esperado descontado del payoff |
| Parámetros base | $S_0 = 100$, $K = 105$, $r = 5\%$, $\sigma = 20\%$, $T = 1$ año |
| Reducción de varianza | Variables antitéticas; variable de control $e^{-rT}S_T$ (martingala, valor esperado conocido $= S_0$) |
| Greeks por simulación | Estimadores *pathwise* y *likelihood ratio* para delta |
| Producto exótico | Call asiático con 12 observaciones mensuales; el asiático geométrico (con fórmula cerrada) se usa como variable de control |
| Validación | 15 pruebas automáticas: paridad put-call, Greeks contra diferencias finitas, convergencia de cada método |

## 4. Hallazgos

### 4.1 Precisión y convergencia

| Método | Precio | Error estándar | IC 95% |
|---|---|---|---|
| Black-Scholes (exacto) | 8.0214 | — | — |
| Monte Carlo, 100,000 simulaciones | 8.0310 | 0.0416 | [7.9495, 8.1125] |

![Convergencia](figures/convergencia.png)

El error estándar cae exactamente como $1/\sqrt{N}$. **Consecuencia práctica: para ganar un dígito de precisión hace falta multiplicar por 100 el número de simulaciones.** La fuerza bruta es cara, y por eso la reducción de varianza es importante.

### 4.2 Reducción de varianza

| Opción | Método | Error estándar | Reducción de varianza |
|---|---|---|---|
| Call | Estándar | 0.0416 | 1.0x |
| Call | Antitéticas | 0.0329 | 1.6x |
| Call | Variable de control | 0.0189 | 4.8x |
| Put | Estándar | 0.0327 | 1.0x |
| Put | Antitéticas | 0.0212 | 2.4x |
| Put | Variable de control | 0.0189 | 3.0x |

![Reducción de varianza](figures/reduccion_varianza.png)

Los tres estimadores están centrados en el precio correcto, así que ninguna técnica introduce sesgo, pero las mejoradas son más concentradas. La eficacia depende del producto: las antitéticas ayudan más al put porque, con este strike, su payoff es más lineal en el shock aleatorio.

### 4.3 Sensibilidades (Greeks)

![Greeks](figures/greeks.png)

| Estimador de delta | Valor | Error estándar | Valor exacto |
|---|---|---|---|
| Pathwise | 0.5421 | 0.0013 | 0.5422 |
| Likelihood ratio | 0.5415 | 0.0030 | 0.5422 |

Gamma y vega se concentran cerca del strike. Gamma aumenta al acercarse el vencimiento, lo que encarece la cobertura de opciones *at-the-money* de corto plazo. En el caso estimado por simulación, el estimador *pathwise* es preferible siempre que el payoff sea continuo.

### 4.4 Producto sin fórmula cerrada: opción asiática

| Instrumento | Método | Precio | Error estándar |
|---|---|---|---|
| Asiático geométrico | Fórmula cerrada | 3.6903 | — |
| Asiático geométrico | Monte Carlo | 3.7020 | 0.0212 |
| Asiático aritmético | Monte Carlo estándar | 3.8852 | 0.0221 |
| **Asiático aritmético** | **MC + variable de control** | **3.8729** | **0.0007** |
| Europeo (referencia) | Black-Scholes | 8.0214 | — |

![Variable de control asiática](figures/asiatica_control.png)

Los payoffs aritmético y geométrico están casi perfectamente correlacionados. Por eso usar el geométrico, cuyo precio exacto se conoce, como variable de control reduce el error **unas 30 veces con el mismo cómputo**, lo que equivale a usar unas 930 veces más simulaciones. La opción asiática vale menos de la mitad que la europea porque el promedio reduce la volatilidad efectiva del subyacente.

## 5. Riesgos y limitaciones del modelo

| Supuesto | Realidad | Impacto en riesgo |
|---|---|---|
| Volatilidad constante | La volatilidad implícita varía con el strike y el plazo (*smile*) | Subvalúa opciones muy fuera del dinero; requiere volatilidad local o estocástica (Heston) |
| Rendimientos lognormales | Colas pesadas y saltos | Subestima la probabilidad de movimientos extremos |
| Tasa constante, sin dividendos | Curva de tasas y dividendos discretos | Sesgo menor en plazos cortos y relevante en plazos largos |
| Cobertura continua sin costos | Rebalanceo discreto y con costos | El costo real de replicar es mayor que el precio teórico |
| Ejercicio europeo | Muchas opciones listadas son americanas | Requiere árboles, diferencias finitas o Longstaff-Schwartz (Proyecto 07) |

## 6. Conclusiones y recomendaciones

1. **Reportar siempre la incertidumbre.** Un precio de Monte Carlo sin error estándar está incompleto. El intervalo de confianza es confiable: tuvo una cobertura empírica de 94.1% para un nivel nominal de 95%.
2. **Usar reducción de varianza antes que fuerza bruta.** Elegir una variable de control adecuada al producto puede equivaler a cientos de veces más simulaciones.
3. **Validar contra casos con solución conocida.** Reproducir la fórmula cerrada (europeo, asiático geométrico) es una prueba indispensable antes de confiar en el modelo para productos sin fórmula.
4. **Siguientes pasos:** volatilidad estocástica (Heston), opciones americanas y Greeks de segundo orden por simulación.

---

*Referencias: Black y Scholes (1973); Glasserman (2003), Monte Carlo Methods in Financial Engineering; Hull (2021), Options, Futures, and Other Derivatives; Kemna y Vorst (1990).*
