from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots


DATA_DIR = Path(__file__).resolve().parent / "data"
COLORES = {"Madrid": "#d62728", "London": "#1f77b4"}
NOMBRES = {"Madrid": "Madrid", "London": "Londres"}
MESES = {
	1: "Ene",
	2: "Feb",
	3: "Mar",
	4: "Abr",
	5: "May",
	6: "Jun",
	7: "Jul",
	8: "Ago",
	9: "Sep",
	10: "Oct",
	11: "Nov",
	12: "Dic",
}

st.set_page_config(page_title="Clima: Madrid y Londres", layout="wide")
st.title("Comparativa climática: Madrid y Londres")

archivos = {
	"df_total": DATA_DIR / "df_total.parquet",
	"resumen_ciudad": DATA_DIR / "resumen_ciudad.parquet",
	"resumen_anual": DATA_DIR / "resumen_anual.parquet",
}
faltantes = [ruta.name for ruta in archivos.values() if not ruta.is_file()]
if faltantes:
	st.error(
		"Faltan datos Parquet en la carpeta `data`: "
		+ ", ".join(faltantes)
		+ ". Ejecuta primero `python app.py`."
	)
	st.stop()

df_total = pd.read_parquet(archivos["df_total"], engine="pyarrow")
resumen_ciudad = pd.read_parquet(archivos["resumen_ciudad"], engine="pyarrow")
resumen_anual = pd.read_parquet(archivos["resumen_anual"], engine="pyarrow")
df_total["fecha"] = pd.to_datetime(
	dict(year=df_total["year"], month=df_total["month"], day=1)
)

# Resumen instantáneo antes de explorar las gráficas.
st.subheader("Resumen instantáneo")
periodo = f"{df_total['year'].min()}–{df_total['year'].max()}"
metricas_generales = st.columns(3)
metricas_generales[0].metric("Registros mensuales", f"{len(df_total):,}")
metricas_generales[1].metric("Periodo", periodo)
metricas_generales[2].metric("Años-ciudad", f"{len(resumen_anual):,}")

resumen_por_ciudad = resumen_ciudad.set_index("city")
columnas_ciudad = st.columns(2)
for columna, ciudad in zip(columnas_ciudad, ("Madrid", "London")):
	if ciudad in resumen_por_ciudad.index:
		datos_ciudad = resumen_por_ciudad.loc[ciudad]
		columna.metric(
			f"{NOMBRES[ciudad]} · temperatura media histórica",
			f"{datos_ciudad['temperatura_media_historica']:.1f} °C",
		)
		columna.metric(
			f"{NOMBRES[ciudad]} · precipitación acumulada",
			f"{datos_ciudad['lluvia_total_mm']:,.0f} mm",
		)

# La banda une los extremos mensuales; la línea central representa la media.
st.subheader("Evolución de la temperatura")
fig_evolucion = go.Figure()
for ciudad, color, relleno in (
	("Madrid", COLORES["Madrid"], "rgba(214, 39, 40, 0.16)"),
	("London", COLORES["London"], "rgba(31, 119, 180, 0.16)"),
):
	datos_ciudad = df_total[df_total["city"] == ciudad].sort_values("fecha")
	if datos_ciudad.empty:
		continue
	fig_evolucion.add_trace(
		go.Scatter(
			x=datos_ciudad["fecha"],
			y=datos_ciudad["metrics.temperature.min"],
			mode="lines",
			line=dict(color=color, width=0),
			hoverinfo="skip",
			showlegend=False,
			legendgroup=ciudad,
		)
	)
	fig_evolucion.add_trace(
		go.Scatter(
			x=datos_ciudad["fecha"],
			y=datos_ciudad["metrics.temperature.max"],
			mode="lines",
			line=dict(color=color, width=0),
			fill="tonexty",
			fillcolor=relleno,
			name=f"{NOMBRES[ciudad]} · rango mín.–máx.",
			legendgroup=ciudad,
			hoverinfo="skip",
		)
	)
	fig_evolucion.add_trace(
		go.Scatter(
			x=datos_ciudad["fecha"],
			y=datos_ciudad["metrics.temperature.avg"],
			mode="lines",
			line=dict(color=color, width=2),
			name=f"{NOMBRES[ciudad]} · media",
			legendgroup=ciudad,
			hovertemplate="%{x|%b %Y}: %{y:.1f} °C<extra>%{fullData.name}</extra>",
		)
	)

fig_evolucion.update_layout(
	xaxis_title="Mes",
	yaxis_title="Temperatura (°C)",
	hovermode="x unified",
	legend_title="Ciudad",
	margin=dict(t=20, b=20),
)
st.plotly_chart(fig_evolucion, use_container_width=True)

oscilacion_media = df_total.groupby("city")["thermal_range"].mean()
ciudad_mayor_oscilacion = oscilacion_media.idxmax()
registro_maximo = df_total.loc[df_total["metrics.temperature.max"].idxmax()]
st.markdown(
	f"La banda muestra los extremos mensuales y la línea la media. "
	f"{ciudad_mayor_oscilacion} presenta una oscilación media mensual mayor "
	f"({oscilacion_media[ciudad_mayor_oscilacion]:.1f} °C). "
	f"El máximo mensual del periodo fue de "
	f"{registro_maximo['metrics.temperature.max']:.1f} °C en "
	f"{NOMBRES[registro_maximo['city']]}, "
	f"{MESES[int(registro_maximo['month'])]} "
	f"{int(registro_maximo['year'])}."
)

# Compara las medias de cada mes a través de todos los años disponibles.
st.subheader("Perfil climático mensual")
perfil_mensual = (
	df_total.groupby(["city", "month"], as_index=False)
	.agg(
		temperatura_media=("metrics.temperature.avg", "mean"),
		precipitacion_media=("metrics.precipitation.avg", "mean"),
	)
	.sort_values(["city", "month"])
)
fig_radial = make_subplots(
	rows=1,
	cols=2,
	specs=[[{"type": "polar"}, {"type": "polar"}]],
	subplot_titles=("Temperatura media (°C)", "Precipitación media (mm)"),
)

for ciudad in ("Madrid", "London"):
	datos_ciudad = perfil_mensual[perfil_mensual["city"] == ciudad]
	if datos_ciudad.empty:
		continue
	meses = datos_ciudad["month"].map(MESES).tolist()
	meses_cerrados = meses + meses[:1]
	color = COLORES[ciudad]
	fig_radial.add_trace(
		go.Scatterpolar(
			r=datos_ciudad["temperatura_media"].tolist()
			+ datos_ciudad["temperatura_media"].tolist()[:1],
			theta=meses_cerrados,
			mode="lines+markers",
			fill="toself",
			fillcolor="rgba(214, 39, 40, 0.12)"
			if ciudad == "Madrid"
			else "rgba(31, 119, 180, 0.12)",
			line=dict(color=color, width=2),
			name=NOMBRES[ciudad],
			legendgroup=ciudad,
		),
		row=1,
		col=1,
	)
	fig_radial.add_trace(
		go.Scatterpolar(
			r=datos_ciudad["precipitacion_media"].tolist()
			+ datos_ciudad["precipitacion_media"].tolist()[:1],
			theta=meses_cerrados,
			mode="lines+markers",
			fill="toself",
			fillcolor="rgba(214, 39, 40, 0.12)"
			if ciudad == "Madrid"
			else "rgba(31, 119, 180, 0.12)",
			line=dict(color=color, width=2),
			name=NOMBRES[ciudad],
			legendgroup=ciudad,
			showlegend=False,
		),
		row=1,
		col=2,
	)

fig_radial.update_layout(
	polar=dict(radialaxis=dict(title="°C", rangemode="tozero")),
	polar2=dict(radialaxis=dict(title="mm", rangemode="tozero")),
	legend_title="Ciudad",
	margin=dict(t=70, b=20),
)
st.plotly_chart(fig_radial, use_container_width=True)

meses_mas_calidos = perfil_mensual.loc[
	perfil_mensual.groupby("city")["temperatura_media"].idxmax()
]
meses_mas_lluviosos = perfil_mensual.loc[
	perfil_mensual.groupby("city")["precipitacion_media"].idxmax()
]
interpretacion_calor = "; ".join(
	f"{NOMBRES[fila.city]}: {MESES[int(fila.month)]} "
	f"({fila.temperatura_media:.1f} °C)"
	for fila in meses_mas_calidos.itertuples()
)
interpretacion_lluvia = "; ".join(
	f"{NOMBRES[fila.city]}: {MESES[int(fila.month)]} "
	f"({fila.precipitacion_media:.1f} mm)"
	for fila in meses_mas_lluviosos.itertuples()
)
st.markdown(
	"El radar resume el comportamiento medio de cada mes a lo largo del periodo. "
	f"El mes más cálido por ciudad es {interpretacion_calor}; "
	f"el más lluvioso es {interpretacion_lluvia}. "
	"Temperatura y precipitación se muestran en radares separados para mantener "
	"sus unidades y escalas interpretables."
)
