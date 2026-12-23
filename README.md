# Real Estate Lead Triage Bot

MVP local para priorizar consultas de potenciales compradores de lotes y terrenos en Perú. El proyecto demuestra automatización de clasificación, extracción de señales comerciales, generación de borradores y derivación de casos sensibles.

## Problema que resuelve

Los equipos comerciales reciben consultas desde distintos canales. Revisarlas una por una dificulta priorizar oportunidades y detectar asuntos que requieren atención especializada. Este bot procesa un CSV y devuelve una ficha estructurada por lead.

## Funcionalidades

- Lectura de CSV con `name`, `channel`, `budget_pen`, `zone` y `message`.
- Validación de columnas y tolerancia a valores individuales vacíos.
- Clasificación en `CALIENTE`, `TIBIO`, `FALTA_INFO` y `REVISION_HUMANA`.
- Extracción de interés, urgencia y posibles objeciones mediante reglas transparentes.
- Borradores cortos en español; no envía mensajes automáticamente.
- Exportación de `output_leads.json` y `output_summary.md`.

## Requisitos

- Python 3.10 o superior.
- No requiere paquetes externos: utiliza la biblioteca estándar.

## Instalación y ejecución

Desde la carpeta del proyecto:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python bot.py --dry-run
```

macOS/Linux:

```bash
source .venv/bin/activate
pip install -r requirements.txt
python bot.py --dry-run
```

El modo `--dry-run` no realiza llamadas de red ni consume créditos.

## Procesar otro archivo

```bash
python bot.py --dry-run --input mis_leads.csv --output-dir resultados
```

El CSV debe contener las cinco columnas requeridas. Las celdas pueden estar vacías.

## Criterios de clasificación

| Categoría | Criterio general | Acción sugerida |
|---|---|---|
| CALIENTE | Intención concreta más urgencia o presupuesto | Contactar primero y calificar |
| TIBIO | Interés identificable, falta confirmar datos | Continuar conversación |
| FALTA_INFO | Datos insuficientes o mensaje ausente | Solicitar información |
| REVISION_HUMANA | Reclamo, asunto legal, pago/contrato o mensaje ambiguo | Derivar a un responsable |

Las reglas son una primera aproximación y deben calibrarse con ejemplos reales autorizados por la empresa.

## Seguridad y límites

- No contiene API keys ni credenciales.
- `COMPANY_NAME` se puede configurar mediante variable de entorno.
- La versión actual usa reglas deterministas; no está conectada a ChatGPT, Claude ni otro LLM.
- Los borradores requieren aprobación humana.
- No inventa precios, disponibilidad, titularidad, saneamiento ni condiciones comerciales.
- No procesa ni almacena datos en servicios externos.

## Estructura

```text
real-estate-lead-triage-bot/
├── bot.py
├── requirements.txt
├── sample_leads.csv
├── README.md
└── SOP.md
```

## Mejoras siguientes

1. Añadir pruebas automatizadas y medir precisión sobre casos etiquetados.
2. Incorporar un proveedor LLM opcional mediante API y variables de entorno, con límites y validación humana.
3. Integrar formularios, Google Sheets, CRM o WhatsApp solo con credenciales y permisos autorizados.
4. Añadir deduplicación cuando exista un identificador confiable del contacto.

## Demo

Ejecuta el comando de dry-run y revisa los dos archivos generados. Los seis registros del CSV son ficticios y sirven únicamente como datos de demostración.


## Pruebas automatizadas

Ejecuta la suite incluida con Python:

```bash
python -m unittest discover -s tests -v
```

GitHub Actions ejecuta estas pruebas automáticamente en cada push a `main` y en cada pull request dirigido a esa rama.
