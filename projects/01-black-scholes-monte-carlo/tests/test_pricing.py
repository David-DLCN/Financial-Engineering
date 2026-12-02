"""Pruebas automáticas del módulo pricing.py.

Ejecutar desde la carpeta del proyecto:
    pytest -q
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pricing as p  # noqa: E402

# Parámetros de referencia usados en todas las pruebas
S0, K, r, sigma, T = 100.0, 105.0, 0.05, 0.20, 1.0
N = 200_000


def test_bs_valor_de_referencia():
    # Valor de referencia conocido: call con S=100, K=100, r=5%, sigma=20%, T=1 → 10.4506
    assert p.bs_price(100, 100, 0.05, 0.2, 1.0) == pytest.approx(10.4506, abs=1e-4)


def test_paridad_put_call():
    # C - P = S0 - K e^{-rT}
    call = p.bs_price(S0, K, r, sigma, T, "call")
    put = p.bs_price(S0, K, r, sigma, T, "put")
    assert call - put == pytest.approx(S0 - K * np.exp(-r * T), abs=1e-10)


@pytest.mark.parametrize("option", ["call", "put"])
def test_greeks_vs_diferencias_finitas(option):
    g = p.bs_greeks(S0, K, r, sigma, T, option)
    h = 1e-4
    price = lambda **kw: p.bs_price(**{"S0": S0, "K": K, "r": r, "sigma": sigma, "T": T,
                                       "option": option, **kw})
    delta_fd = (price(S0=S0 + h) - price(S0=S0 - h)) / (2 * h)
    gamma_fd = (price(S0=S0 + h) - 2 * price() + price(S0=S0 - h)) / h**2
    vega_fd = (price(sigma=sigma + h) - price(sigma=sigma - h)) / (2 * h)
    rho_fd = (price(r=r + h) - price(r=r - h)) / (2 * h)
    theta_fd = -(price(T=T + h) - price(T=T - h)) / (2 * h)  # theta = -dV/dT
    assert g["delta"] == pytest.approx(delta_fd, abs=1e-6)
    assert g["gamma"] == pytest.approx(gamma_fd, abs=1e-4)
    assert g["vega"] == pytest.approx(vega_fd, abs=1e-5)
    assert g["rho"] == pytest.approx(rho_fd, abs=1e-5)
    assert g["theta"] == pytest.approx(theta_fd, abs=1e-5)


@pytest.mark.parametrize("method", ["plain", "antithetic", "control"])
@pytest.mark.parametrize("option", ["call", "put"])
def test_mc_converge_a_black_scholes(method, option):
    exact = p.bs_price(S0, K, r, sigma, T, option)
    res = p.mc_price(S0, K, r, sigma, T, N, option, method, seed=42)
    # El precio exacto debe caer a menos de 4 errores estándar de la estimación
    assert abs(res.price - exact) < 4 * res.std_error


def test_reduccion_de_varianza():
    plain = p.mc_price(S0, K, r, sigma, T, N, method="plain", seed=1)
    anti = p.mc_price(S0, K, r, sigma, T, N, method="antithetic", seed=1)
    ctrl = p.mc_price(S0, K, r, sigma, T, N, method="control", seed=1)
    assert anti.std_error < plain.std_error
    assert ctrl.std_error < plain.std_error


@pytest.mark.parametrize("method", ["pathwise", "likelihood_ratio"])
def test_delta_mc(method):
    exact = p.bs_greeks(S0, K, r, sigma, T)["delta"]
    res = p.mc_delta(S0, K, r, sigma, T, N, method=method, seed=7)
    assert abs(res.price - exact) < 4 * res.std_error


def test_asiatica_geometrica_mc_vs_formula():
    exact = p.geometric_asian_call_price(S0, K, r, sigma, T, n_fixings=12)
    res = p.mc_asian_call(S0, K, r, sigma, T, 12, N, average="geometric", seed=3)
    assert abs(res.price - exact) < 4 * res.std_error


def test_asiatica_aritmetica_variable_de_control():
    plain = p.mc_asian_call(S0, K, r, sigma, T, 12, N, seed=5)
    ctrl = p.mc_asian_call(S0, K, r, sigma, T, 12, N, control_variate=True, seed=5)
    assert ctrl.std_error < plain.std_error / 10           # reducción muy fuerte
    assert abs(ctrl.price - plain.price) < 4 * plain.std_error
    # Desigualdad AM-GM: el promedio aritmético domina al geométrico
    assert ctrl.price > p.geometric_asian_call_price(S0, K, r, sigma, T, 12)
