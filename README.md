# Detector de plagas del maíz

Aplicación de escritorio para detectar insectos visibles en fotografías y
fotogramas de cámara, dibujar sus *bounding boxes*, mostrar la confianza,
contar ejemplares por clase y mostrar el resultado de la sesión actual.

Las clases del modelo son exactamente:

| ID | Clase |
|---:|---|
| 0 | Huevo de gusano cogollero |
| 1 | Excremento de gusano cogollero |
| 2 | Larva de gusano cogollero |
| 3 | Daño causado por larva |
| 4 | Maíz sano |
| 5 | Enfermedad de rayado |
| 6 | Barrenador del tallo |

El sistema no infiere una plaga a partir de daños de las hojas. Si el modelo
no encuentra objetos sobre el umbral configurado, informa que no se
detectaron objetos. La calidad depende de fotografías reales y etiquetas
correctas; este repositorio no incluye ni inventa un dataset ni pesos
entrenados.

## Estado verificable

La implementación incluye inferencia CPU, entrenamiento con validación previa,
evaluación sobre `test`, interfaz PySide6 y pruebas de contratos. El modelo
trabaja con seis categorías del dataset de
gusano cogollero más la clase 6 de barrenador del tallo.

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
└── vision/
    ├── detectar.py
    ├── entrenar.py
    ├── evaluar.py
    └── validar_dataset.py
interfaz/
├── pantalla_deteccion.py
scripts/
├── importar_dataset.py
├── importar_barrenador.py
├── repartir_barrenador.py
├── entrenar_yolo.py
└── evaluar_yolo.py
tests/
main.py
requirements.txt
environment.yml
```

La separación `src/vision/` agrupa el código de visión del proyecto existente
y es equivalente funcional a los archivos `src/entrenar.py`, `src/detectar.py`
y `src/evaluar.py` de la estructura propuesta en el prompt.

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
fotogramas casi idénticos en conjuntos distintos. Las seis categorías
externas se mapean explícitamente a los IDs 0–5; Stem Borer se agrega como ID
6. La clase de daño se conserva como categoría visual independiente y no debe
interpretarse como identificación de un insecto por daño solamente.

Valida antes de entrenar:

```powershell
python -m src.vision.validar_dataset
```

El validador comprueba carpetas, imágenes legibles, pares imagen-etiqueta,
formato, IDs 0..6, coordenadas normalizadas, cajas dentro de la imagen y
conteo por clase. Un error detiene el entrenamiento; no se generan etiquetas.

### Importadores

Los importadores escriben el mismo catálogo completo de siete clases y no reutilizan
IDs del dataset externo:

```powershell
python -m scripts.importar_dataset "ruta/al/dataset/fall_armyworm" fa
python -m scripts.importar_barrenador "ruta/al/dataset/stem_borer"
python -m src.vision.validar_dataset
```

`scripts/importar_dataset.py` asigna explícitamente las seis categorías de
Fall-Armyworm a los IDs 0–5. `scripts/importar_barrenador.py` exige que el `data.yaml`
de origen nombre explícitamente `stem borer` o `barrenador` y lo asigna a la
clase 6. No se deben reutilizar IDs del dataset externo para Stem Borer.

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

## Pruebas y limitaciones

Con el entorno instalado:

```powershell
python -m pytest -q
```

En el equipo donde se revisó este árbol no estaban instalados todavía
`pytest`, `torch`, `ultralytics`, `opencv-python` ni `PySide6`, por lo que se
verificó sintaxis y lógica sin ejecutar una inferencia real. Además, el
dataset está vacío. Antes de declarar el detector como terminado se necesita:

1. Incorporar imágenes de campo etiquetadas por una fuente/licencia válida.
2. Revisar visualmente las siete clases y evitar fuga entre particiones.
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
