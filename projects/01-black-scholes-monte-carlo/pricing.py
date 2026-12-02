"""
Valuación de opciones europeas y asiáticas bajo el modelo de Black-Scholes.

Contiene:
    - Fórmula cerrada de Black-Scholes y sus Greeks.
    - Simulación del Movimiento Browniano Geométrico (GBM).
    - Pricing por Monte Carlo con intervalos de confianza.
    - Técnicas de reducción de varianza (variables antitéticas y de control).
    - Greeks por Monte Carlo (pathwise y likelihood ratio).
    - Opciones asiáticas (geométrica con solución cerrada, aritmética por Monte Carlo).

Notación usada en todo el módulo:
    S0    : precio actual del subyacente
    K     : precio de ejercicio (strike)
    r     : tasa libre de riesgo continua (anual)
    sigma : volatilidad anual del subyacente
    T     : tiempo al vencimiento (en años)
"""
from dataclasses import dataclass

import numpy as np
from scipy.stats import norm


# =============================================================================
# 1. Fórmula cerrada de Black-Scholes
# =============================================================================

def _d1_d2(S0, K, r, sigma, T):
    """Calcula los términos d1 y d2 de la fórmula de Black-Scholes."""
    d1 = (np.log(S0 / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    return d1, d2


def bs_price(S0, K, r, sigma, T, option="call"):
    """Precio exacto de una opción europea según Black-Scholes.

    Acepta escalares o arrays de numpy (por ejemplo, un vector de precios S0)
    gracias a la vectorización de numpy.
    """
    d1, d2 = _d1_d2(S0, K, r, sigma, T)
    discount = np.exp(-r * T)
    if option == "call":
        return S0 * norm.cdf(d1) - K * discount * norm.cdf(d2)
    if option == "put":
        return K * discount * norm.cdf(-d2) - S0 * norm.cdf(-d1)
    raise ValueError("option debe ser 'call' o 'put'")


def bs_greeks(S0, K, r, sigma, T, option="call"):
    """Greeks analíticas de una opción europea.

    Devuelve un diccionario con:
        delta : dV/dS
        gamma : d2V/dS2
        vega  : dV/dsigma            (por unidad de volatilidad, no por 1%)
        theta : dV/dt                (por año; negativa = el tiempo resta valor)
        rho   : dV/dr                (por unidad de tasa)
    """
    d1, d2 = _d1_d2(S0, K, r, sigma, T)
    pdf_d1 = norm.pdf(d1)
    discount = np.exp(-r * T)

    # Gamma y vega son iguales para call y put
    gamma = pdf_d1 / (S0 * sigma * np.sqrt(T))
    vega = S0 * pdf_d1 * np.sqrt(T)
    time_decay = -S0 * pdf_d1 * sigma / (2 * np.sqrt(T))

    if option == "call":
        delta = norm.cdf(d1)
        theta = time_decay - r * K * discount * norm.cdf(d2)
        rho = K * T * discount * norm.cdf(d2)
    elif option == "put":
        delta = norm.cdf(d1) - 1
        theta = time_decay + r * K * discount * norm.cdf(-d2)
        rho = -K * T * discount * norm.cdf(-d2)
    else:
        raise ValueError("option debe ser 'call' o 'put'")

    return {"delta": delta, "gamma": gamma, "vega": vega, "theta": theta, "rho": rho}


# =============================================================================
# 2. Simulación del subyacente
# =============================================================================

def simulate_terminal_prices(S0, r, sigma, T, n_sims, rng, antithetic=False):
    """Simula el precio del subyacente al vencimiento, S_T, bajo la medida neutral al riesgo.

    Usa la solución exacta del GBM, por lo que no hay error de discretización:
        S_T = S0 * exp((r - sigma^2/2) * T + sigma * sqrt(T) * Z),   Z ~ N(0, 1)

    Si antithetic=True, la mitad de las simulaciones usa Z y la otra mitad -Z.

    Devuelve (S_T, Z) para poder reutilizar los shocks (por ejemplo, en las Greeks).
    """
    if antithetic:
        half = rng.standard_normal(n_sims // 2)
        Z = np.concatenate([half, -half])
    else:
        Z = rng.standard_normal(n_sims)
    S_T = S0 * np.exp((r - 0.5 * sigma**2) * T + sigma * np.sqrt(T) * Z)
    return S_T, Z


def simulate_paths(S0, r, sigma, T, n_steps, n_sims, rng):
    """Simula trayectorias completas del GBM en una malla de n_steps fechas.

    Devuelve un array de forma (n_sims, n_steps + 1); la columna 0 es S0.
    Cada incremento es exacto (no es una aproximación de Euler), así que el
    único "error" proviene del muestreo aleatorio.
    """
    dt = T / n_steps
    Z = rng.standard_normal((n_sims, n_steps))
    log_increments = (r - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * Z
    log_paths = np.cumsum(log_increments, axis=1)
    paths = S0 * np.exp(log_paths)
    return np.hstack([np.full((n_sims, 1), S0), paths])


# =============================================================================
# 3. Pricing por Monte Carlo
# =============================================================================

@dataclass
class MCResult:
    """Resultado de una estimación por Monte Carlo."""
    price: float       # estimación puntual
    std_error: float   # error estándar de la estimación
    n_sims: int        # número de simulaciones usadas

    @property
    def ci95(self):
        """Intervalo de confianza al 95% (aproximación normal por el TLC)."""
        half_width = 1.96 * self.std_error
        return (self.price - half_width, self.price + half_width)

    def __repr__(self):
        lo, hi = self.ci95
        return (f"MCResult(price={self.price:.4f}, std_error={self.std_error:.4f}, "
                f"IC95=[{lo:.4f}, {hi:.4f}], n_sims={self.n_sims:,})")


def payoff(S_T, K, option="call"):
    """Payoff de una opción europea al vencimiento."""
    if option == "call":
        return np.maximum(S_T - K, 0.0)
    if option == "put":
        return np.maximum(K - S_T, 0.0)
    raise ValueError("option debe ser 'call' o 'put'")


def _summarize(samples):
    """Convierte una muestra de payoffs descontados en un MCResult."""
    n = len(samples)
    return MCResult(price=samples.mean(), std_error=samples.std(ddof=1) / np.sqrt(n), n_sims=n)


def mc_price(S0, K, r, sigma, T, n_sims, option="call", method="plain", seed=None):
    """Precio de una opción europea por Monte Carlo.

    method:
        "plain"       : Monte Carlo estándar.
        "antithetic"  : variables antitéticas (Z y -Z).
        "control"     : variable de control usando S_T, cuyo valor esperado
                        descontado es conocido: E[e^{-rT} S_T] = S0.
    """
    rng = np.random.default_rng(seed)
    discount = np.exp(-r * T)

    if method == "plain":
        S_T, _ = simulate_terminal_prices(S0, r, sigma, T, n_sims, rng)
        return _summarize(discount * payoff(S_T, K, option))

    if method == "antithetic":
        # Las parejas (Z, -Z) no son independientes entre sí, así que el error
        # estándar se calcula sobre el promedio de cada pareja (que sí son i.i.d.).
        S_T, _ = simulate_terminal_prices(S0, r, sigma, T, n_sims, rng, antithetic=True)
        disc_payoff = discount * payoff(S_T, K, option)
        half = n_sims // 2
        pair_means = 0.5 * (disc_payoff[:half] + disc_payoff[half:])
        result = _summarize(pair_means)
        result.n_sims = 2 * half
        return result

    if method == "control":
        S_T, _ = simulate_terminal_prices(S0, r, sigma, T, n_sims, rng)
        Y = discount * payoff(S_T, K, option)   # lo que queremos estimar
        X = discount * S_T                      # variable de control, E[X] = S0
        b = np.cov(Y, X)[0, 1] / X.var(ddof=1)  # coeficiente óptimo
        return _summarize(Y - b * (X - S0))

    raise ValueError("method debe ser 'plain', 'antithetic' o 'control'")


# =============================================================================
# 4. Greeks por Monte Carlo
# =============================================================================

def mc_delta(S0, K, r, sigma, T, n_sims, option="call", method="pathwise", seed=None):
    """Delta de una opción europea estimada por Monte Carlo.

    method:
        "pathwise"         : deriva el payoff respecto a S0 trayectoria por trayectoria.
                             Para un call: e^{-rT} * 1{S_T > K} * S_T / S0.
        "likelihood_ratio" : deriva la densidad de S_T en lugar del payoff.
                             Peso: payoff * Z / (S0 * sigma * sqrt(T)).
                             No requiere que el payoff sea continuo (sirve para digitales).
    """
    rng = np.random.default_rng(seed)
    discount = np.exp(-r * T)
    S_T, Z = simulate_terminal_prices(S0, r, sigma, T, n_sims, rng)

    if method == "pathwise":
        if option == "call":
            samples = discount * (S_T > K) * S_T / S0
        elif option == "put":
            samples = -discount * (S_T < K) * S_T / S0
        else:
            raise ValueError("option debe ser 'call' o 'put'")
    elif method == "likelihood_ratio":
        samples = discount * payoff(S_T, K, option) * Z / (S0 * sigma * np.sqrt(T))
    else:
        raise ValueError("method debe ser 'pathwise' o 'likelihood_ratio'")

    return _summarize(samples)


# =============================================================================
# 5. Opciones asiáticas (dependientes de la trayectoria)
# =============================================================================

def geometric_asian_call_price(S0, K, r, sigma, T, n_fixings):
    """Precio exacto de un call asiático con promedio GEOMÉTRICO discreto.

    El promedio geométrico de n_fixings precios lognormales es lognormal, con:
        media de ln G    = ln S0 + (r - sigma^2/2) * T * (n+1) / (2n)
        varianza de ln G = sigma^2 * T * (n+1) * (2n+1) / (6 n^2)
    lo que permite una fórmula cerrada tipo Black-Scholes.
    """
    n = n_fixings
    mu_G = np.log(S0) + (r - 0.5 * sigma**2) * T * (n + 1) / (2 * n)
    var_G = sigma**2 * T * (n + 1) * (2 * n + 1) / (6 * n**2)
    sd_G = np.sqrt(var_G)

    d2 = (mu_G - np.log(K)) / sd_G
    d1 = d2 + sd_G
    expected_G = np.exp(mu_G + 0.5 * var_G)
    return np.exp(-r * T) * (expected_G * norm.cdf(d1) - K * norm.cdf(d2))


def mc_asian_call(S0, K, r, sigma, T, n_fixings, n_sims, average="arithmetic",
                  control_variate=False, seed=None):
    """Call asiático con promedio discreto (fechas T/n, 2T/n, ..., T) por Monte Carlo.

    average: "arithmetic" (sin fórmula cerrada) o "geometric" (para validar).
    control_variate: si es True y average="arithmetic", usa el asiático geométrico
        como variable de control. Ambos promedios están muy correlacionados y el
        geométrico tiene precio exacto conocido, lo que reduce mucho la varianza.
    """
    rng = np.random.default_rng(seed)
    discount = np.exp(-r * T)
    paths = simulate_paths(S0, r, sigma, T, n_fixings, n_sims, rng)[:, 1:]  # sin S0

    arith_avg = paths.mean(axis=1)
    geo_avg = np.exp(np.log(paths).mean(axis=1))

    Y_arith = discount * np.maximum(arith_avg - K, 0.0)
    Y_geo = discount * np.maximum(geo_avg - K, 0.0)

    if average == "geometric":
        return _summarize(Y_geo)
    if average != "arithmetic":
        raise ValueError("average debe ser 'arithmetic' o 'geometric'")
    if not control_variate:
        return _summarize(Y_arith)

    exact_geo = geometric_asian_call_price(S0, K, r, sigma, T, n_fixings)
    b = np.cov(Y_arith, Y_geo)[0, 1] / Y_geo.var(ddof=1)
    return _summarize(Y_arith - b * (Y_geo - exact_geo))
