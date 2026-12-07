import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import seaborn as sns
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


API_URL = "https://meteometrics.rlopez.org/historical-data/MAD"
OUTPUT_DIR = Path(__file__).resolve().parent / "output"
MONTH_NAMES = [
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
]


def load_data():
    response = requests.get(API_URL, timeout=30)
    response.raise_for_status()
    records = response.json()
    if not isinstance(records, list) or not records:
        raise ValueError("La API no devolvió una lista de registros meteorológicos.")

    data = pd.json_normalize(records)
    columns = {
        "year": "year",
        "month": "month",
        "metrics.temperature.max": "temperature_max",
        "metrics.temperature.avg": "temperature_avg",
        "metrics.precipitation.avg": "precipitation_avg",
        "metrics.uv_index_max": "uv_index_max",
    }
    missing_columns = set(columns).difference(data.columns)
    if missing_columns:
        raise ValueError(
            "Faltan campos requeridos en la respuesta de la API: "
            + ", ".join(sorted(missing_columns))
        )

    data = data.rename(columns=columns)[list(columns.values())].copy()
    for column in columns.values():
        data[column] = pd.to_numeric(
            data[column].astype(str).str.replace(",", ".", regex=False),
            errors="coerce",
        )

    data = data.dropna(subset=["year", "month"])
    data["year"] = data["year"].astype(int)
    data["month"] = data["month"].astype(int)
    data = data[data["month"].between(1, 12)]
    data["temperature_max"] = data["temperature_max"].replace(-999, np.nan)

    # Consolidate duplicate API entries and average only valid measurements.
    data = data.groupby(["year", "month"], as_index=False)[
        [
            "temperature_max",
            "temperature_avg",
            "precipitation_avg",
            "uv_index_max",
        ]
    ].mean()
    if data.empty:
        raise ValueError("No hay registros con un año y un mes válidos.")
    return data


def save_august_temperature(data):
    august = data.loc[data["month"] == 8].dropna(subset=["temperature_max"])
    if august.empty:
        raise ValueError("No hay temperaturas máximas válidas para el mes de agosto.")

    figure, axis = plt.subplots(figsize=(10, 6))
    sns.lineplot(
        data=august.sort_values("year"),
        x="year",
        y="temperature_max",
        color="red",
        marker="o",
        ax=axis,
    )
    axis.set_title("Temperatura máxima en agosto por año")
    axis.set_xlabel("Año")
    axis.set_ylabel("Temperatura máxima (°C)")
    axis.grid(True, linestyle="--", alpha=0.4)
    figure.tight_layout()
    figure.savefig(OUTPUT_DIR / "temperatura_maxima_agosto.png", dpi=150)
    plt.close(figure)


def save_august_climograph(data):
    august = data.loc[data["month"] == 8].dropna(
        subset=["temperature_avg", "precipitation_avg"]
    ).sort_values("year")
    if august.empty:
        raise ValueError("No hay datos válidos de temperatura y lluvia para agosto.")

    august = august.copy()
    august["year_text"] = august["year"].astype(str)
    figure, temperature_axis = plt.subplots(figsize=(11, 6))
    precipitation_axis = temperature_axis.twinx()

    sns.barplot(
        data=august,
        x="year_text",
        y="temperature_avg",
        color="salmon",
        errorbar=None,
        ax=temperature_axis,
    )
    precipitation_axis.plot(
        august["year_text"],
        august["precipitation_avg"],
        color="royalblue",
        marker="o",
        linewidth=2,
    )

    temperature_axis.set_title("Climograma de agosto: temperatura y precipitación")
    temperature_axis.set_xlabel("Año")
    temperature_axis.set_ylabel("Temperatura media (°C)")
    precipitation_axis.set_ylabel("Precipitación media (mm)")
    temperature_axis.tick_params(axis="x", rotation=45)
    temperature_axis.legend(
        handles=[
            Patch(facecolor="salmon", label="Temperatura media"),
            Line2D(
                [0],
                [0],
                color="royalblue",
                marker="o",
                label="Precipitación media",
            ),
        ],
        loc="upper left",
    )
    figure.tight_layout()
    figure.savefig(OUTPUT_DIR / "climograma_agosto.png", dpi=150)
    plt.close(figure)


def save_temperature_heatmap(data):
    heatmap_data = data.pivot(
        index="month", columns="year", values="temperature_avg"
    ).reindex(index=range(1, 13))
    heatmap_data.index = [MONTH_NAMES[month - 1] for month in heatmap_data.index]
    if heatmap_data.isna().all().all():
        raise ValueError("No hay temperaturas medias válidas para crear el mapa de calor.")

    figure, axis = plt.subplots(figsize=(13, 8))
    sns.heatmap(
        heatmap_data,
        cmap="YlOrRd",
        annot=True,
        fmt=".1f",
        linewidths=0.5,
        mask=heatmap_data.isna(),
        cbar_kws={"label": "Temperatura media (°C)"},
        ax=axis,
    )
    axis.set_title("Mapa de calor de la temperatura media mensual por año")
    axis.set_xlabel("Año")
    axis.set_ylabel("Mes")
    figure.tight_layout()
    figure.savefig(OUTPUT_DIR / "mapa_calor_temperaturas.png", dpi=150)
    plt.close(figure)


def save_temperature_uv_scatter(data):
    scatter_data = data.dropna(subset=["temperature_max", "uv_index_max"])
    if scatter_data.empty:
        raise ValueError("No hay datos válidos para comparar temperatura e índice UV.")

    figure, axis = plt.subplots(figsize=(10, 7))
    sns.scatterplot(
        data=scatter_data,
        x="temperature_max",
        y="uv_index_max",
        hue="month",
        hue_norm=Normalize(vmin=1, vmax=12),
        palette="viridis",
        legend=False,
        s=75,
        edgecolor="black",
        linewidth=0.4,
        ax=axis,
    )

    colorbar = figure.colorbar(
        ScalarMappable(norm=Normalize(vmin=1, vmax=12), cmap="viridis"),
        ax=axis,
        ticks=range(1, 13),
    )
    colorbar.ax.set_yticklabels(MONTH_NAMES)
    colorbar.set_label("Mes")

    highest_temperature = scatter_data["temperature_max"].max()
    highest_uv = scatter_data["uv_index_max"].max()
    maxima_coincide = (
        (scatter_data["temperature_max"] == highest_temperature)
        & (scatter_data["uv_index_max"] == highest_uv)
    ).any()
    axis.text(
        0.02,
        0.98,
        "Ambos máximos en el mismo registro: "
        + ("Sí" if maxima_coincide else "No"),
        transform=axis.transAxes,
        va="top",
        bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "gray"},
    )
    axis.set_title("Temperatura máxima e índice UV máximo por registro mensual")
    axis.set_xlabel("Temperatura máxima (°C)")
    axis.set_ylabel("Índice UV máximo")
    figure.tight_layout()
    figure.savefig(OUTPUT_DIR / "temperatura_maxima_vs_indice_uv.png", dpi=150)
    plt.close(figure)


def main():
    sns.set_theme(style="whitegrid")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    data = load_data()
    save_august_temperature(data)
    save_august_climograph(data)
    save_temperature_heatmap(data)
    save_temperature_uv_scatter(data)
    print(f"Gráficas creadas correctamente en: {OUTPUT_DIR}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error al crear las gráficas: {error}", file=sys.stderr)
        raise
