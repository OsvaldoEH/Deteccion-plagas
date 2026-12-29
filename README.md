# Detector de plagas del maíz

Aplicación de escritorio para detectar insectos visibles en fotografías y
fotogramas de cámara, dibujar sus *bounding boxes*, mostrar la confianza,
contar ejemplares por clase y mostrar el resultado de la sesión actual.

Las clases del modelo son exactamente:

| ID | Clase |
|---:|---|
| 0 | Fall Armyworm |
| 1 | Fall Armyworm egg |
| 2 | Fall Armyworm frass |
| 3 | Fall Armyworm larva |
| 4 | Fall Armyworm larva damage |
| 5 | Barrenador del tallo |

El sistema no infiere una plaga a partir de daños de las hojas. Si el modelo
no encuentra objetos sobre el umbral configurado, informa que no se
detectaron objetos. La calidad depende de fotografías reales y etiquetas
correctas; este repositorio no incluye ni inventa un dataset ni pesos
entrenados.

## Estado verificable

La implementación incluye inferencia CPU, entrenamiento con validación previa,
evaluación sobre `test`, interfaz PySide6 y pruebas de contratos. El modelo
trabaja con las cinco categorías de Fall Armyworm y la clase 5 de barrenador
del tallo.

## Arquitectura

El flujo es:

```text
imagen/cámara -> validación -> YOLO preentrenado -> cajas/clases/confianza
                                      |                  |
                                      v                  v
                              imagen anotada       estado en memoria
                                      |
                                      v
                                  PySide6
```

YOLO se usa mediante *fine-tuning*: no se construye una red desde cero.

- **Backbone:** extrae características visuales de la imagen.
- **Neck:** combina características de varias escalas, importante para
  insectos pequeños.
- **Detection head:** estima clase, confianza y caja para cada objeto.

La configuración intenta cargar `yolo26n.pt`. Si la versión instalada de
Ultralytics no conoce YOLO26, el entrenamiento usa `yolo11n.pt` y deja el
motivo en el error si ambas alternativas fallan. Toda inferencia y
entrenamiento usan `device="cpu"`; no se usa CUDA ni `device="0"`.

## Estructura

```text
dataset/
├── images/{train,val,test}/
├── labels/{train,val,test}/
└── data.yaml
models/yolo/best.pt
resultados/
src/
├── aplicacion/
├── integracion/
├── pln/
│   ├── fuentes/
│   ├── rag/
│   └── voz/
├── rna/
│   ├── busqueda_hiperparametros.py
│   ├── entrenar.py
│   ├── evaluar.py
│   ├── modelo.py
│   └── resumen_modelo.py
└── vision/
    ├── camara.py
    ├── catalogo_dataset.py
    ├── detectar.py
    └── validar_dataset.py
interfaz/
├── pantalla_deteccion.py
└── pantalla_asistente.py
scripts/
├── preparar_dataset.py
├── entrenar_yolo.py
├── evaluar_yolo.py
├── buscar_hiperparametros.py
├── entrenar_intenciones.py
├── descargar_fuentes.py
└── indexar_fuentes.py
tests/
main.py
requirements.txt
environment.yml
```

`src/vision/` contiene el tratamiento de imágenes y la cámara. El ciclo de
vida de YOLO está separado en `src/rna/`; el asistente, la voz y la
recuperación de documentos están en `src/pln/`.

## Instalación en Anaconda y VS Code

Desde la raíz del proyecto:

```powershell
conda create -n plagas_maiz python=3.11 -y
conda activate plagas_maiz
python -m pip install -r requirements.txt
python -m pip check
```

En VS Code selecciona `plagas_maiz` mediante `Python: Select Interpreter` y
abre la terminal integrada con ese entorno activo. También puedes usar:

```powershell
conda env create -f environment.yml
conda activate plagas_maiz
```

## Preparación del dataset

Cada imagen debe tener una etiqueta con el mismo nombre base:

```text
dataset/images/train/planta_001.jpg
dataset/labels/train/planta_001.txt
```

Cada línea del `.txt` usa coordenadas YOLO normalizadas:

```text
class_id x_center y_center width height
```

La división recomendada es 70 % entrenamiento, 15 % validación y 15 % prueba.
Se deben separar plantas, parcelas o secuencias para no colocar duplicados o
fotogramas casi idénticos en conjuntos distintos. Las cinco clases de
Fall Armyworm se mapean a los IDs 0–4 y Stem Borer a ID 5. La clase de daño se conserva como categoría visual independiente y no debe
interpretarse como identificación de un insecto por daño solamente.

Valida antes de entrenar:

```powershell
python -m src.vision.validar_dataset
```

El validador comprueba carpetas, imágenes legibles, pares imagen-etiqueta,
formato, IDs 0..5, coordenadas normalizadas, cajas dentro de la imagen y
conteo por clase. Un error detiene el entrenamiento; no se generan etiquetas.

### Preparación e importación

El preparador escribe el catálogo completo de seis clases y no reutiliza
IDs del dataset externo:

```powershell
python -m scripts.preparar_dataset "ruta/al/Fall-ArmyWorm" "ruta/al/Stem-Borer" --limpiar
python -m src.vision.validar_dataset
```

`scripts/preparar_dataset.py` lee los nombres de ambos `data.yaml`, asigna las
cinco clases de Fall Armyworm a 0–4 y `Stem-Borer-Larvae` a 5. Si Stem Borer
solo tiene `train`, crea `val` y `test` por grupos de imágenes aumentadas para
evitar fuga entre particiones.

Este es el único flujo de importación mantenido para combinar ambos datasets.

## Entrenamiento CPU

Prueba rápida, útil solo para comprobar el pipeline:

```powershell
python scripts/entrenar_yolo.py --quick
```

Entrenamiento principal ajustable:

```powershell
python scripts/entrenar_yolo.py --epochs 50 --imgsz 512 --batch 2 --name maiz_yolo
```

La prueba rápida no es un modelo listo para uso real. El entrenamiento CPU
puede tardar considerablemente; no se promete una duración porque depende del
dataset y del Ryzen concreto. Al terminar correctamente, el mejor peso se
copia a `models/yolo/best.pt` y los registros/gráficas quedan en
`models/runs/<nombre>/`.

## Evaluación

```powershell
python scripts/evaluar_yolo.py
```

La evaluación usa exclusivamente `dataset/images/test` y reporta precisión,
recall, mAP@0.50, mAP@0.50:0.95, métricas por clase, matriz de confusión y
tiempo de inferencia por imagen cuando Ultralytics lo proporciona. No muestra
valores ficticios si aún no existe un modelo o un dataset válido.

- **Precision:** proporción de detecciones predichas que son correctas.
- **Recall:** proporción de objetos reales que el modelo encontró.
- **mAP@0.50:** promedio de precisión media con IoU 0.50.
- **mAP@0.50:0.95:** promedio en varios umbrales IoU, más exigente.

## Aplicación

```powershell
python main.py
```

La interfaz no entrena al abrirse. En **Detección** puedes seleccionar una
imagen, ajustar confianza e IoU, abrir la cámara y guardar manualmente la
imagen anotada. Los resultados se mantienen solo en memoria durante la
sesión; no se crea ni se guarda un historial en base de datos. La cámara no
guarda cada fotograma.

El asistente puede responder por texto o voz usando el corpus local de
`data/documentos_propios/`. Para actualizar fuentes remotas se suministran
URLs explícitas en `config/fuentes.yaml` y después se ejecutan:

```powershell
python scripts/descargar_fuentes.py
python scripts/indexar_fuentes.py
```

## Pruebas y limitaciones

Con el entorno instalado:

```powershell
python -m pytest -q
```

El dataset, los pesos y los índices generados no se versionan por defecto;
deben existir en el entorno local antes de ejecutar la aplicación. Antes de
declarar el detector como terminado se necesita:

1. Incorporar imágenes de campo etiquetadas por una fuente/licencia válida.
2. Revisar visualmente las seis clases y evitar fuga entre particiones.
3. Entrenar y registrar el modelo con `test` reservado.
4. Evaluar también fotografías externas al dataset.
5. Calibrar el umbral de confianza y probar tamaños de insecto pequeños.

## Licencias

Revisa la licencia del dataset, de sus imágenes y de los pesos antes de
distribuir la aplicación. Ultralytics ofrece AGPL-3.0 y una licencia
Enterprise; una aplicación cerrada o un uso comercial puede requerir la
licencia Enterprise. Consulta la [licencia oficial de Ultralytics](https://www.ultralytics.com/license)
y las condiciones de cada dataset antes de empaquetar con PyInstaller.

## Mejoras futuras

- Añadir un manifiesto de procedencia y licencia por imagen.
- Detectar duplicados con hashes/perceptual hashing antes de dividir el
  dataset.
- Añadir calibración de confianza, validación cruzada y evaluación externa
  automatizada.
- Permitir seleccionar el peso desde la interfaz y mostrar curvas de
  entrenamiento.
- Añadir un instalador reproducible y revisión de dependencias/licencias para
  PyInstaller.
