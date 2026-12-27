"""Búsqueda pequeña de hiperparámetros con Optuna y CPU.

No crea una base de datos de análisis de usuarios. Guarda únicamente el mejor
conjunto de parámetros de entrenamiento en JSON para reproducibilidad.
"""

import json
from pathlib import Path

from config.settings import DATASET, MODELO_BASE_YOLO, MODELOS
from src.vision.validar_dataset import validar


def optimizar(
    n_trials: int = 5,
    epocas: int = 10,
    modelo_base: str | None = None,
    semilla: int = 42,
):
    if n_trials <= 0 or epocas <= 0:
        raise ValueError("n_trials y epocas deben ser mayores que cero")
    errores, _ = validar()
    if errores:
        raise ValueError("El dataset no está listo para optimizar:\n" + "\n".join(errores[:12]))
    try:
        import optuna
        from ultralytics import YOLO
    except ImportError as exc:
        raise ImportError("Instala optuna y ultralytics para buscar hiperparámetros.") from exc

    carpeta = MODELOS / "optuna"
    carpeta.mkdir(parents=True, exist_ok=True)

    def objetivo(trial):
        parametros = {
            "imgsz": trial.suggest_categorical("imgsz", [416, 512, 640]),
            "batch": trial.suggest_categorical("batch", [1, 2, 4]),
            "lr0": trial.suggest_float("lr0", 1e-4, 1e-2, log=True),
            "weight_decay": trial.suggest_float("weight_decay", 1e-6, 1e-3, log=True),
            "degrees": trial.suggest_float("degrees", 0.0, 8.0),
            "scale": trial.suggest_float("scale", 0.0, 0.25),
            "hsv_s": trial.suggest_float("hsv_s", 0.3, 0.8),
            "hsv_v": trial.suggest_float("hsv_v", 0.2, 0.6),
        }
        try:
            modelo = YOLO(modelo_base or MODELO_BASE_YOLO)
        except Exception:
            # La búsqueda conserva la misma política de compatibilidad que el
            # entrenamiento principal.
            modelo = YOLO("yolo11n.pt")
        modelo.train(
            data=str(DATASET / "data.yaml"),
            epochs=epocas,
            device="cpu",
            workers=0,
            project=str(carpeta),
            name=f"trial_{trial.number}",
            exist_ok=True,
            seed=semilla,
            patience=max(3, min(epocas, 10)),
            plots=False,
            cache=False,
            **parametros,
        )
        metricas = modelo.val(data=str(DATASET / "data.yaml"), split="val", device="cpu", plots=False)
        valor = float(metricas.box.map)
        trial.set_user_attr("map50", float(metricas.box.map50))
        return valor

    estudio = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=semilla),
        study_name="plagas_maiz_cpu",
    )
    estudio.optimize(objetivo, n_trials=n_trials)
    salida = {
        "best_value_map50_95": estudio.best_value,
        "best_params": estudio.best_params,
        "n_trials": len(estudio.trials),
    }
    ruta = carpeta / "mejores_parametros.json"
    ruta.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    return salida
