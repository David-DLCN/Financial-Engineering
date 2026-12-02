"""
Pairs trading con cointegración: selección de pares, señales y backtest.

Flujo del proyecto:
    1. Periodo de FORMACIÓN: se prueban pares por cointegración (Engle-Granger),
       se estima el hedge ratio y la vida media de reversión.
    2. Periodo de PRUEBA (fuera de muestra): se opera con los parámetros
       estimados en formación, sin volver a mirar los datos.

Convenciones:
    - Se trabaja con log-precios: spread_t = ln(Y_t) - beta * ln(X_t) - alpha.
    - "Largo el spread" = comprar Y y vender beta unidades (en valor) de X.
    - Las decisiones tomadas al cierre del día t se ejecutan con los
      rendimientos del día t+1, para no usar información del futuro.
"""
import itertools
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from statsmodels.tsa.stattools import coint

TRADING_DAYS = 252


# =============================================================================
# 1. Datos
# =============================================================================

def download_prices(tickers, start, end, cache_dir=None):
    """Descarga precios de cierre ajustados (por dividendos y splits) de Yahoo Finance.

    Si se indica cache_dir, guarda un CSV y lo reutiliza en ejecuciones
    posteriores, así el análisis es reproducible aunque Yahoo cambie sus datos.
    """
    if cache_dir is not None:
        cache_dir = Path(cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_file = cache_dir / f"prices_{start}_{end}_{len(tickers)}tickers.csv"
        if cache_file.exists():
            cached = pd.read_csv(cache_file, index_col=0, parse_dates=True)
            if set(tickers) <= set(cached.columns):
                return cached[list(tickers)]

    import yfinance as yf  # se importa aquí para que el resto del módulo no dependa de él
    prices = yf.download(list(tickers), start=start, end=end, auto_adjust=True, progress=False)["Close"]
    prices = prices[list(tickers)].dropna(how="all")

    if cache_dir is not None:
        prices.to_csv(cache_file)
    return prices


# =============================================================================
# 2. Estadística del spread
# =============================================================================

def hedge_ratio(log_y, log_x):
    """Regresión de cointegración por MCO: ln(Y) = alpha + beta * ln(X) + e.

    Devuelve (alpha, beta).
    """
    X = sm.add_constant(log_x.values)
    alpha, beta = sm.OLS(log_y.values, X).fit().params
    return alpha, beta


def half_life(spread):
    """Vida media de reversión a la media, en días.

    Se ajusta un AR(1) en diferencias:  Δs_t = c + λ s_{t-1} + ε_t.
    Es la versión discreta de un proceso de Ornstein-Uhlenbeck con
    velocidad de reversión -λ, de modo que la vida media es -ln(2) / λ.
    Si λ >= 0 el spread no revierte y la vida media es infinita.
    """
    s = pd.Series(spread).dropna()
    lagged = s.shift(1).iloc[1:]
    delta = s.diff().iloc[1:]
    lam = sm.OLS(delta.values, sm.add_constant(lagged.values)).fit().params[1]
    return -np.log(2) / lam if lam < 0 else np.inf


def engle_granger(log_y, log_x):
    """Prueba de cointegración de Engle-Granger en ambas direcciones.

    La prueba no es simétrica (depende de qué serie va a la izquierda de la
    regresión), así que se corre Y~X y X~Y y se reporta el p-value MÁS ALTO.
    Es un criterio conservador: el par debe ser cointegrado en los dos sentidos.
    Los p-values usan los valores críticos de MacKinnon, que son los
    correctos para residuos estimados; usar los del ADF estándar sería un error.
    """
    p_yx = coint(log_y, log_x)[1]
    p_xy = coint(log_x, log_y)[1]
    alpha, beta = hedge_ratio(log_y, log_x)
    spread = log_y - beta * log_x - alpha
    return {
        "pvalue": max(p_yx, p_xy),
        "alpha": alpha,
        "beta": beta,
        "half_life": half_life(spread),
        "spread_std": spread.std(),
        "correlation": log_y.diff().corr(log_x.diff()),  # correlación de RENDIMIENTOS
    }


def scan_pairs(log_prices, groups, fdr=0.05):
    """Prueba de cointegración para todos los pares dentro de cada grupo (sector).

    Agrega el p-value ajustado por Benjamini-Hochberg, que controla la tasa de
    falsos descubrimientos (FDR) cuando se hacen muchas pruebas a la vez.
    """
    rows = []
    for sector, tickers in groups.items():
        for y, x in itertools.combinations(tickers, 2):
            stats = engle_granger(log_prices[y], log_prices[x])
            rows.append({"sector": sector, "y": y, "x": x, **stats})

    result = pd.DataFrame(rows)
    _, p_adj, _, _ = multipletests(result["pvalue"], alpha=fdr, method="fdr_bh")
    result["pvalue_bh"] = p_adj
    return result.sort_values("pvalue").reset_index(drop=True)


# =============================================================================
# 3. Señales de trading
# =============================================================================

def zscore(spread, mean=None, std=None, window=None):
    """Z-score del spread.

    - Si se pasan mean y std (estimados en formación): z-score estático.
    - Si se pasa window: z-score móvil, con media y desviación de los últimos
      `window` días (solo usa información pasada en cada fecha).
    """
    if window is not None:
        mean = spread.rolling(window).mean()
        std = spread.rolling(window).std()
    return (spread - mean) / std


def generate_positions(z, entry=2.0, exit=0.5, stop=4.0):
    """Convierte el z-score en posiciones sobre el spread: +1 largo, -1 corto, 0 fuera.

    Reglas:
        - Entrar en corto si z > entry (spread "caro"); en largo si z < -entry.
        - Salir cuando |z| < exit (el spread volvió cerca de su media).
        - Stop-loss si |z| > stop: la relación puede haberse roto. Tras un stop
          no se vuelve a entrar hasta que |z| regrese por debajo de entry.
    """
    positions = np.zeros(len(z))
    pos, blocked = 0, False
    for t, zt in enumerate(np.asarray(z, dtype=float)):
        if np.isnan(zt):
            positions[t] = pos
            continue
        if blocked and abs(zt) < entry:
            blocked = False
        if pos != 0 and (abs(zt) < exit):
            pos = 0
        elif pos != 0 and abs(zt) > stop:
            pos, blocked = 0, True
        elif pos == 0 and not blocked:
            if zt > entry and zt < stop:
                pos = -1
            elif zt < -entry and zt > -stop:
                pos = 1
        positions[t] = pos
    return pd.Series(positions, index=getattr(z, "index", None))


# =============================================================================
# 4. Backtest
# =============================================================================

def backtest_pair(prices_y, prices_x, beta, positions, cost_bps=5.0):
    """Rendimientos diarios de operar un par.

    Por cada unidad de capital, la pierna Y tiene peso 1/(1+|beta|) y la pierna X
    tiene peso -beta/(1+|beta|), de modo que la exposición bruta es 1.
    El rendimiento del día t usa la posición decidida al cierre de t-1.
    El costo de transacción (en puntos base sobre el valor operado) se cobra
    cada vez que la posición cambia.
    """
    w_y = 1.0 / (1.0 + abs(beta))
    w_x = -beta / (1.0 + abs(beta))
    spread_return = w_y * prices_y.pct_change() + w_x * prices_x.pct_change()

    held = positions.shift(1).fillna(0)                 # sin look-ahead
    turnover = positions.diff().abs().fillna(positions.abs())
    costs = turnover.shift(1).fillna(0) * cost_bps / 1e4
    return (held * spread_return - costs).fillna(0)


def trade_log(positions, daily_returns):
    """Lista de operaciones (de la entrada a la salida) con su rendimiento y duración."""
    held = positions.shift(1).fillna(0)
    trades, start, acc = [], None, 0.0
    for date, pos in held.items():
        if pos != 0:
            if start is None:
                start, acc, side = date, 0.0, pos
            acc = (1 + acc) * (1 + daily_returns.loc[date]) - 1
        elif start is not None:
            acc = (1 + acc) * (1 + daily_returns.loc[date]) - 1  # costo de salida
            trades.append({"entrada": start, "salida": date, "lado": "largo" if side > 0 else "corto",
                           "rendimiento": acc, "dias": held.loc[start:date].size - 1})
            start = None
    if start is not None:  # operación aún abierta al final del periodo
        trades.append({"entrada": start, "salida": held.index[-1], "lado": "largo" if side > 0 else "corto",
                       "rendimiento": acc, "dias": held.loc[start:].size})
    return pd.DataFrame(trades)


def performance(returns, benchmark=None):
    """Métricas de desempeño anualizadas de una serie de rendimientos diarios."""
    equity = (1 + returns).cumprod()
    years = len(returns) / TRADING_DAYS
    ann_return = equity.iloc[-1] ** (1 / years) - 1
    ann_vol = returns.std() * np.sqrt(TRADING_DAYS)
    drawdown = equity / equity.cummax() - 1
    metrics = {
        "Rendimiento anual": ann_return,
        "Volatilidad anual": ann_vol,
        "Sharpe": returns.mean() / returns.std() * np.sqrt(TRADING_DAYS) if returns.std() > 0 else np.nan,
        "Máximo drawdown": drawdown.min(),
        "Días en el mercado": (returns != 0).mean(),
    }
    if benchmark is not None:
        aligned = pd.concat([returns, benchmark], axis=1).dropna()
        cov = np.cov(aligned.iloc[:, 0], aligned.iloc[:, 1])
        metrics["Beta vs mercado"] = cov[0, 1] / cov[1, 1]
        metrics["Correlación vs mercado"] = aligned.iloc[:, 0].corr(aligned.iloc[:, 1])
    return pd.Series(metrics)


def backtest_portfolio(selected, prices, start, end, zscore_mode="rolling", window=60,
                       entry=2.0, exit=0.5, stop=4.0, cost_bps=5.0):
    """Opera simultáneamente todos los pares seleccionados, con igual capital en cada uno.

    selected: DataFrame con columnas y, x, alpha, beta, spread_std (salida de scan_pairs).
    prices:   precios de TODO el historial; el z-score móvil necesita días previos
              a `start` para calentar la ventana (solo usa información pasada).
    zscore_mode:
        "static"  : media 0 y desviación del spread estimadas en formación.
        "rolling" : media y desviación de los últimos `window` días.

    Devuelve (rendimientos diarios por par, posiciones por par, z-scores por par).
    """
    returns, positions, zscores = {}, {}, {}
    for _, row in selected.iterrows():
        name = f"{row.y}/{row.x}"
        spread = np.log(prices[row.y]) - row.beta * np.log(prices[row.x]) - row.alpha
        if zscore_mode == "static":
            z = zscore(spread, mean=0.0, std=row.spread_std)
        elif zscore_mode == "rolling":
            z = zscore(spread, window=window)
        else:
            raise ValueError("zscore_mode debe ser 'static' o 'rolling'")
        z = z.loc[start:end]
        pos = generate_positions(z, entry, exit, stop)
        window_prices = prices.loc[start:end]
        returns[name] = backtest_pair(window_prices[row.y], window_prices[row.x], row.beta, pos, cost_bps)
        positions[name], zscores[name] = pos, z
    return pd.DataFrame(returns), pd.DataFrame(positions), pd.DataFrame(zscores)
