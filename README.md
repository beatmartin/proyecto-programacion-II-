# Sistema de Gestión y Cobro de Estacionamiento

Aplicación de escritorio desarrollada en Python para administrar el ingreso y salida de vehículos, gestionar suscripciones mensuales, calcular cobros bajo distintas modalidades y consultar reportes de recaudación.

Proyecto integrador de la asignatura **Programación 2**, Departamento de Ingeniería Informática, Universidad Católica de Temuco.

**Tecnologías:** Python 3.10+, Tkinter, SQLAlchemy 2.0 y SQLite.

---

## Equipo y Distribución de Tareas

| Integrante | Usuario GitHub | Rol y Responsabilidades Principales |
| :--- | :--- | :--- |
| Patricio Salazar | `@PatricioSalazar33` | **Dominio POO y Reglas de Cobro:** Clases de dominio con encapsulamiento (`__`), validaciones en setters, clase abstracta `ModalidadCobro`, herencia, polimorfismo y diagramas UML. Casos de verificación 1 al 5. |
| Carlos Meléndez | `@MruCt` | **Persistencia y Servicios:** Modelos ORM con SQLAlchemy y SQLite, transacciones atómicas (`commit`/`rollback`), integridad de datos y generador de datos de prueba (`seed.py`). Casos de verificación 6 y 7. |
| Beatriz Martin | `@beatmartin` | **Programación Funcional e Interfaz Gráfica:** Funciones puras y operaciones con `map`, `filter`, `reduce` y `lambda` para reportes y consultas, interfaz en Tkinter, manejo de errores, `README.md` y `requirements.txt`. Casos de verificación 8 y 9. |

---

## Estructura del Proyecto

```text
proyecto-programacion-II-/
├── domain/                 # Entidades de dominio (POO) y jerarquía de modalidades de cobro
├── database/               # Conexión SQLite, modelos SQLAlchemy y repositorios
├── services/               # Casos de uso y transacciones atómicas (ingresos, salidas, suscripciones)
├── processing/             # Funciones puras: filtros, tablas y cálculo de recaudación
├── ui/                     # Ventana principal, pestañas, lectura de formularios y mensajes
├── tests/                  # Pruebas automáticas (unittest)
├── docs/                   # Informe, diagramas UML y evidencias (capturas)
├── seed.py                 # Carga de datos de ejemplo para los casos de verificación
├── main.py                 # Punto de entrada de la aplicación
└── requirements.txt        # Dependencias del proyecto
```

---

## Tarifas Configuradas

Todas las tarifas están en **pesos chilenos (CLP)** y se definen en `domain/modalidad_cobro.py`.

| Modalidad | Tarifa (CLP) | Regla de Cálculo |
| --- | --- | --- |
| **Por minuto** | `$30 / minuto` | Se cobra por minuto de permanencia; toda fracción de minuto se redondea hacia arriba (mínimo 1 minuto). |
| **Diaria** | `$12.000 / día` | Se cobra por bloque de 24 horas desde el ingreso; toda fracción adicional se cobra como día completo (mínimo 1 día). |
| **Mensual** | `$45.000 / 30 días` | Pago único al contratar la suscripción por 30 días consecutivos. Las estadías iniciadas durante su vigencia no pagan nada al salir ($0), aunque la suscripción venza con el vehículo dentro. |

La suscripción es válida desde su fecha y hora de inicio (inclusive) hasta su término (exclusive). No se permiten suscripciones superpuestas para un mismo vehículo.

---

## Requisitos e Instalación

Se necesita **Python 3.10 o superior** con Tkinter. En Windows y macOS Tkinter viene incluido; en Linux puede requerir instalar el paquete `python3-tk`.

1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/beatmartin/proyecto-programacion-II-.git
   cd proyecto-programacion-II-
   ```

2. **Crear y activar un entorno virtual (recomendado):**
   - Linux/macOS:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
   - Windows:
     ```bash
     python -m venv .venv
     .venv\Scripts\activate
     ```

3. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

---

## Ejecución y Datos de Ejemplo

Ejecute los comandos desde la carpeta raíz del proyecto: la base de datos `estacionamiento.db` se crea en la carpeta desde donde se ejecuta.

> **Si ya tenía una base de datos de una versión anterior:** borre `estacionamiento.db` y vuelva a ejecutar `python seed.py`. Las tablas se crean solo cuando no existen, así que una base antigua no tendría las restricciones nuevas (una sola estadía activa por vehículo y cada pago asociado a una estadía o a una suscripción).

### Cargar datos de prueba

```bash
python seed.py
```

Carga cinco vehículos con estadías y suscripciones que permiten revisar los casos de verificación sin esperar el paso del tiempo:

| Patente | Qué demuestra |
| --- | --- |
| `ABCD14` | Estadía por minuto de 1 min 10 s, cobrada como 2 minutos ($60). |
| `BGDA23` | Estadía diaria de 24 h exactas (1 día) y otra de 24 h 1 min (2 días). |
| `CDEF34` | Suscripción vigente y una estadía mensual activa dentro del recinto. |
| `DWTR45` | Suscripción ya vencida; su última estadía empezó antes del vencimiento y salió después, con cobro de $0. |
| `EF1635` | Estadía por minuto activa dentro del recinto. |

Si el script se ejecuta de nuevo, detecta que los datos ya existen y no los duplica.

### Iniciar la aplicación

```bash
python main.py
```

Si la base de datos aún no existe, se crean automáticamente todas las tablas. Los datos se conservan al cerrar y volver a abrir el programa.

### Ejecutar las pruebas automáticas

```bash
python -m unittest discover -s tests -t .
```

Las pruebas de los casos 8 y 9 usan una base de datos temporal y no modifican `estacionamiento.db`.

---

## Ejemplo de Uso

Las fechas se escriben como `YYYY-MM-DD HH:MM` (el botón **Ahora** completa la fecha y hora actual).

1. **Registrar vehículo:** en *Vehículos y Suscripciones*, ingresar la patente (ej. `ABCD12`), el responsable y su contacto, y presionar **Guardar Vehículo**.
2. **Contratar suscripción (opcional):** en la misma pestaña, seleccionar el vehículo en la tabla, indicar la fecha de inicio y presionar **Contratar Suscripción y Registrar Pago**. Se registra de inmediato el pago de `$45.000`.
3. **Registrar ingreso:** en *Operaciones*, ingresar la patente y la fecha/hora de entrada. Si el vehículo tiene una suscripción vigente se aplica **Mensual** automáticamente; si no, se usa la modalidad elegida (**Por minuto** o **Diaria**).
4. **Consultar vehículos presentes:** la tabla *Vehículos Actualmente en el Estacionamiento* muestra la patente, la hora de ingreso y la modalidad.
5. **Registrar salida y cobro:** seleccionar el vehículo en la tabla, indicar la fecha/hora de salida y presionar **Finalizar Estadía y Cobrar**. El sistema muestra la duración y el monto (`$0` si está cubierto por suscripción) y guarda la salida y el pago en una sola transacción.
6. **Consultar historial:** en *Historial y Consultas*, buscar por patente y filtrar por modalidad o rango de fechas. Hay una tabla para estadías y otra para pagos.
7. **Consultar recaudación:** en *Reportes de Recaudación*, indicar un período (opcional) y presionar **Calcular Recaudación** para ver el total y su distribución entre pagos por minuto, diarios y mensuales. El período considera la fecha de registro de cada pago.

Si un dato es incorrecto (patente vacía o inválida, fecha mal escrita, vehículo no registrado, ingreso duplicado, etc.), la aplicación muestra un mensaje explicando el problema y sigue funcionando.

---

## Documentación

- **`docs/Informe_tecnico.pdf`**: informe técnico final. Su fuente es `docs/INFORME.md`.
- `docs/uml/`: diagramas de clases UML en imagen (dominio, persistencia y servicios, repositorios, interfaz). Sus fuentes en Mermaid son `docs/uml_*.md`.
- `docs/informe_seccion_*.md`: secciones detalladas de cada integrante (dominio, persistencia, programación funcional e interfaz).
- `docs/evidencias/`: capturas de la aplicación en funcionamiento.
