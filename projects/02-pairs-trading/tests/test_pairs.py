"""Pruebas automáticas de pairs.py con datos sintéticos (no requieren internet).

Ejecutar desde la carpeta del proyecto:
    pytest -q
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pairs as P  # noqa: E402


def make_cointegrated_pair(n=1500, beta=0.8, theta=0.05, seed=0):
    """ln X es una caminata aleatoria; ln Y = beta ln X + u, con u un AR(1) estacionario."""
    rng = np.random.default_rng(seed)
    log_x = np.cumsum(rng.normal(0, 0.01, n)) + 4
    u = np.zeros(n)
    for t in range(1, n):
        u[t] = (1 - theta) * u[t - 1] + rng.normal(0, 0.005)
    log_y = 1.0 + beta * log_x + u
    idx = pd.bdate_range("2020-01-01", periods=n)
    return pd.Series(log_y, idx), pd.Series(log_x, idx), u


def test_detecta_cointegracion_y_recupera_beta():
    log_y, log_x, _ = make_cointegrated_pair()
    res = P.engle_granger(log_y, log_x)
    assert res["pvalue"] < 0.01
    assert res["beta"] == pytest.approx(0.8, abs=0.05)


def test_no_detecta_cointegracion_en_caminatas_independientes():
    rng = np.random.default_rng(1)
    pvalues = []
    for _ in range(40):
        a = pd.Series(np.cumsum(rng.normal(size=1000)))
        b = pd.Series(np.cumsum(rng.normal(size=1000)))
        pvalues.append(P.engle_granger(a, b)["pvalue"])
    # Con el criterio conservador (ambas direcciones) los falsos positivos al 5% son escasos
    assert np.mean(np.array(pvalues) < 0.05) <= 0.10


def test_vida_media_de_un_ar1():
    theta = 0.05
    _, _, u = make_cointegrated_pair(n=20_000, theta=theta, seed=2)
    expected = -np.log(2) / np.log(1 - theta)  # vida media exacta del AR(1)
    assert P.half_life(u) == pytest.approx(expected, rel=0.15)


def test_vida_media_infinita_sin_reversion():
    rng = np.random.default_rng(3)
    walk = np.cumsum(rng.normal(size=5000))
    # Una caminata aleatoria no revierte. Por el sesgo de Dickey-Fuller la estimación
    # de lambda tiende a ser ligeramente negativa, pero la vida media resultante es
    # mucho mayor que cualquier umbral de selección razonable (aquí, más de un año).
    assert P.half_life(walk) > 252


def test_reglas_de_posicion():
    z = pd.Series([0, 2.5, 1.0, 0.3, 0, -2.5, -1.0, -4.5, -3.0, -1.5, -2.2, 0.2])
    pos = P.generate_positions(z, entry=2.0, exit=0.5, stop=4.0)
    expected = [0, -1, -1, 0, 0, 1, 1, 0, 0, 0, 1, 0]
    # índice 7: stop-loss; 8: bloqueado (|z| > entry); 9: se desbloquea; 10: reentra
    assert pos.tolist() == expected


def test_backtest_sin_look_ahead():
    idx = pd.bdate_range("2024-01-01", periods=4)
    y = pd.Series([100, 110, 121, 133.1], idx)   # +10% diario
    x = pd.Series([100, 100, 100, 100.0], idx)
    pos = pd.Series([1, 1, 0, 0.0], idx)          # largo al cierre de los días 0 y 1
    rets = P.backtest_pair(y, x, beta=0.0, positions=pos, cost_bps=0)
    # Se gana el rendimiento de los días 1 y 2 (posición decidida el día anterior), no el del día 3
    assert rets.tolist() == pytest.approx([0, 0.10, 0.10, 0])


def test_costos_de_transaccion():
    idx = pd.bdate_range("2024-01-01", periods=4)
    flat = pd.Series([100.0] * 4, idx)
    pos = pd.Series([1, 1, 0, 0.0], idx)
    rets = P.backtest_pair(flat, flat, beta=1.0, positions=pos, cost_bps=10)
    # Entrada y salida: dos cobros de 10 pb sobre exposición bruta 1
    assert rets.sum() == pytest.approx(-0.002)


def test_metricas_de_desempeno():
    rets = pd.Series([0.01, -0.02, 0.01, 0.0])
    perf = P.performance(rets)
    # Capital: 1.01 -> 0.9898 -> ...; caída máxima desde el pico = 0.9898 / 1.01 - 1 = -2%
    assert perf["Máximo drawdown"] == pytest.approx(-0.02, abs=1e-12)
    assert perf["Días en el mercado"] == pytest.approx(0.75)
