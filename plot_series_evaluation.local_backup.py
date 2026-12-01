"""Evaluación gráfica compatible con Graf_evaluacion.py.

Calcula y grafica la señal %dif = (Produccion - Estimado_modelo) / Produccion.
"""
from __future__ import annotations
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")


SUPPORTED_INPUT_EXTENSIONS = {".csv", ".xlsx", ".xls", ".xlsm"}
RECENT_WEEKS = 4
MIN_RECENT_FACTOR = 0.85
MAX_RECENT_FACTOR = 1.15


def _area_percentages(area_positive, area_negative):
    positive = max(float(area_positive), 0.0)
    negative = abs(min(float(area_negative), 0.0))
    total = positive + negative
    if total == 0:
        return 0.0, 0.0
    return 100.0 * positive / total, 100.0 * negative / total


def _cumulative_data_percentage(values, limit=0.25):
    values = [float(value) for value in values]
    if not values:
        return 0.0
    return 100.0 * sum(abs(value) <= limit for value in values) / len(values)


def _read_dataframe(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_INPUT_EXTENSIONS:
        raise ValueError(f"Formato no compatible: {path.suffix}")
    if suffix == ".csv":
        return pd.read_csv(path)
    return pd.read_excel(path)


def _find_column(df, name):
    wanted = str(name).strip().casefold()
    return next((c for c in df.columns if str(c).strip().casefold() == wanted), None)


def calculate_evaluation(df: pd.DataFrame) -> pd.DataFrame:
    production = _find_column(df, "Produccion")
    estimate = _find_column(df, "Estimado_modelo")
    if production is None or estimate is None:
        raise ValueError("El archivo requiere Produccion y Estimado_modelo.")
    result = df.copy()
    real = pd.to_numeric(result[production], errors="coerce")
    predicted = pd.to_numeric(result[estimate], errors="coerce")
    valid = real.notna() & predicted.notna() & ~np.isclose(real, 0.0)
    result["%dif"] = np.nan
    result.loc[valid, "%dif"] = (real[valid] - predicted[valid]) / real[valid]
    result["error_relativo"] = result["%dif"]
    result["area_subestimacion"] = result["%dif"].clip(lower=0).fillna(0.0)
    result["area_sobreestimacion"] = result["%dif"].clip(upper=0).fillna(0.0)
    result["area_neta"] = result["area_subestimacion"] + \
        result["area_sobreestimacion"]
    return _add_recent_adjustment(result)


def _add_recent_adjustment(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula el factor de las últimas cuatro semanas durante la evaluación."""
    result = df.copy()
    result["Factor_ajuste_reciente_4_semanas"] = np.nan
    result["Semanas_ajuste_reciente"] = 0
    if not {"Anio", "Semana", "%dif"}.issubset(result.columns):
        return result

    result["__anio"] = pd.to_numeric(result["Anio"], errors="coerce")
    result["__semana"] = pd.to_numeric(result["Semana"], errors="coerce")
    result["__dif"] = pd.to_numeric(result["%dif"], errors="coerce")
    if {"Bloque", "Variedad"}.issubset(result.columns):
        result["__caso"] = (
            result["Bloque"].astype(str).str.strip()
            + result["Variedad"].astype(str).str.strip()
        )
    elif "Bloque&Varid" in result.columns:
        result["__caso"] = result["Bloque&Varid"].astype(str).str.strip()
    else:
        result["__caso"] = "__global__"

    for _, positions in result.groupby("__caso", sort=False).groups.items():
        valid = result.loc[list(positions)].dropna(
            subset=["__anio", "__semana", "__dif"]
        ).sort_values(["__anio", "__semana"])
        recent = valid.tail(RECENT_WEEKS)
        if recent.empty:
            continue
        factor = float(np.clip(
            1.0 + recent["__dif"].mean(),
            MIN_RECENT_FACTOR,
            MAX_RECENT_FACTOR,
        ))
        result.loc[recent.index, "Factor_ajuste_reciente_4_semanas"] = factor
        result.loc[recent.index, "Semanas_ajuste_reciente"] = len(recent)

    return result.drop(columns=["__anio", "__semana", "__dif", "__caso"])


def generar_grafica(df: pd.DataFrame, output_path: str | Path, title=None):
    if "%dif" not in df.columns:
        df = calculate_evaluation(df)
    values = pd.to_numeric(df["%dif"], errors="coerce").dropna().tolist()
    if not values:
        raise ValueError("No hay valores validos de %dif para graficar.")
    values = sorted(values, reverse=True)
    x = np.arange(1, len(values) + 1)
    positive = sum(max(v, 0.0) for v in values)
    negative = sum(min(v, 0.0) for v in values)
    positive_pct, negative_pct = _area_percentages(positive, negative)
    metrics = "\n".join([
        f"Area positiva: {positive:.3f}",
        f"Area negativa: {negative:.3f}",
        f"Areas: positiva {positive_pct:.1f}% | negativa {negative_pct:.1f}%",
        f"Datos acumulados entre +/-25%: {_cumulative_data_percentage(values):.1f}%",
    ])
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(x, values, color="#1f77b4", linewidth=1.5)
    ax.fill_between(x, values, 0, where=np.asarray(
        values) >= 0, color="#2ca02c", alpha=.18)
    ax.fill_between(x, values, 0, where=np.asarray(
        values) < 0, color="#d62728", alpha=.18)
    ax.axhline(0, color="black", linewidth=.8)
    ax.set_title(title or "EVALUACION MODELO VS REALES")
    ax.set_xlabel("Número de caso")
    ax.set_ylabel("%dif")
    ax.grid(True, alpha=.3)
    ax.text(.02, .02, metrics, transform=ax.transAxes, va="bottom", ha="left",
            bbox=dict(boxstyle="round,pad=.3", facecolor="white", alpha=.85))
    fig.tight_layout()
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=200)
    plt.close(fig)
    return output


def evaluar_archivo(input_path: str | Path, output_path: str | Path):
    evaluation = calculate_evaluation(_read_dataframe(input_path))
    output = Path(output_path)
    evaluation_path = Path(__file__).with_name("Evaluacion") / (
        "errores_evaluacion_modelo.csv"
    )
    evaluation_path.parent.mkdir(parents=True, exist_ok=True)
    evaluation.to_csv(evaluation_path, index=False, encoding="utf-8-sig")
    generar_grafica(evaluation, output)
    return evaluation


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Genera la evaluación gráfica de %dif")
    parser.add_argument("archivo")
    parser.add_argument("salida", nargs="?", default="ultima_serie.pdf")
    args = parser.parse_args()
    evaluar_archivo(args.archivo, Path(args.salida))
