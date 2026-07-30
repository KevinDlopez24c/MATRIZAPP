# MatrizApp

Plataforma web para evaluar el nivel de madurez en gestión de datos de una PYME mediante una encuesta basada en matriz de madurez.

## Arquitectura

La aplicación mantiene tres capas: presentación (Streamlit), lógica de negocio (servicios) y persistencia (SQLAlchemy). La interfaz no contiene SQL ni reglas de negocio.

## Requisitos

- Python 3.12 o superior

## Puesta en marcha

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

La aplicación utiliza SQLite por defecto en `database/tesis.db`. Para producción, configure `DATABASE_URL` con una URL de PostgreSQL.

## Flujo de evaluación

1. Registre la empresa en **Empresa**.
2. Cree a la persona participante en **Nueva evaluación**.
3. Complete los 37 criterios en **Encuesta de madurez**.
4. Consulte **Resultados de madurez** y descargue los reportes en **Reportes**.

## Importar la matriz de madurez

La matriz se importa desde el Excel fuente, nunca desde datos codificados en Python:

```powershell
.\.venv\Scripts\python.exe scripts\seed_from_excel.py --excel-path "C:\ruta\Matriz_Madurez_PYMES_Completa_DAMA_Scrum (1).xlsx"
```

## Estado

Etapa 0: scaffolding base terminado. Los modelos ORM y la importación de la matriz Excel se implementarán en las siguientes etapas.
