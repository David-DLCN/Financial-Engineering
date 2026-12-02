"""Estilo gráfico común para todos los notebooks del portafolio."""
import matplotlib.pyplot as plt

# Paleta sobria y consistente entre proyectos
COLORS = {
    "primary": "#1f4e79",    # azul oscuro: serie principal / resultado teórico
    "secondary": "#c0504d",  # rojo: estimación / simulación
    "accent": "#2e8b57",     # verde: comparación / mejora
    "neutral": "#7f7f7f",    # gris: referencias, bandas de confianza
}


def set_style() -> None:
    """Aplica un estilo limpio y legible a todos los gráficos de matplotlib."""
    plt.rcParams.update({
        "figure.figsize": (10, 5.5),
        "figure.dpi": 110,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "legend.frameon": False,
        "font.size": 10,
    })
