# Diagramas de clases UML - Repositorios e Interfaz

Complementa `docs/uml_dominio.md` (entidades y cobro) y `docs/uml_persistencia_servicios.md` (modelos ORM y servicios). Muestra cómo se conectan los servicios con la base de datos y cómo está organizada la interfaz Tkinter.

## Repositorios (`database/repositories.py`)

Cada repositorio recibe una `Session` de SQLAlchemy y encapsula las consultas de un modelo ORM. Los servicios abren la sesión, crean los repositorios que necesitan y confirman o revierten la transacción.

```mermaid
classDiagram
    direction LR

    class VehiculoRepository {
        -session Session
        +obtener_por_patente(patente) VehiculoModel
        +listar_todos() list~VehiculoModel~
    }
    class SuscripcionRepository {
        -session Session
        +obtener_vigente(vehiculo_id, fecha_referencia) SuscripcionModel
        +existe_superposicion(vehiculo_id, fecha_inicio, fecha_termino) bool
        +listar_todas() list~SuscripcionModel~
    }
    class EstadiaRepository {
        -session Session
        +obtener_activa_por_vehiculo(vehiculo_id) EstadiaModel
        +listar_activas() list~EstadiaModel~
        +listar_historial() list~EstadiaModel~
    }
    class PagoRepository {
        -session Session
        +listar_todos() list~PagoModel~
    }

    class VehiculoService
    class SuscripcionService
    class EstacionamientoService

    class VehiculoModel
    class SuscripcionModel
    class EstadiaModel
    class PagoModel

    VehiculoRepository ..> VehiculoModel : consulta
    SuscripcionRepository ..> SuscripcionModel : consulta
    EstadiaRepository ..> EstadiaModel : consulta
    PagoRepository ..> PagoModel : consulta

    VehiculoService ..> VehiculoRepository : usa
    SuscripcionService ..> VehiculoRepository : usa
    SuscripcionService ..> SuscripcionRepository : usa
    EstacionamientoService ..> VehiculoRepository : usa
    EstacionamientoService ..> SuscripcionRepository : usa
    EstacionamientoService ..> EstadiaRepository : usa
    EstacionamientoService ..> PagoRepository : usa
```

## Interfaz gráfica (`ui/`)

`EstacionamientoApp` es la ventana principal y contiene cuatro pestañas. Todas heredan de `PaginaDesplazable`, que agrega desplazamiento y ajuste al tamaño de la ventana. Las pestañas no contienen reglas de negocio: leen el formulario, llaman al servicio y muestran el resultado, apoyándose en `processing/` para filtrar y dar formato a las tablas.

```mermaid
classDiagram
    class Tk {
        <<tkinter>>
    }
    class Frame {
        <<ttk>>
    }

    class EstacionamientoApp {
        +EstacionamientoApp(vehiculo_service, estacionamiento_service, suscripcion_service)
        +refrescar_vistas() void
    }
    class PaginaDesplazable {
        +PaginaDesplazable(parent, ancho_minimo, padding)
        +actualizar() void
    }
    class TabOperaciones {
        +cargar_vehiculos_activos() void
    }
    class TabVehiculos {
        +cargar_datos() void
    }
    class TabHistorial {
        +aplicar_filtros() void
    }
    class TabReportes {
        +generar_reporte() void
    }

    class VehiculoService
    class SuscripcionService
    class EstacionamientoService
    class processing {
        <<modulo>>
        funciones puras
    }

    Tk <|-- EstacionamientoApp
    Frame <|-- PaginaDesplazable
    PaginaDesplazable <|-- TabOperaciones
    PaginaDesplazable <|-- TabVehiculos
    PaginaDesplazable <|-- TabHistorial
    PaginaDesplazable <|-- TabReportes

    EstacionamientoApp *-- TabOperaciones
    EstacionamientoApp *-- TabVehiculos
    EstacionamientoApp *-- TabHistorial
    EstacionamientoApp *-- TabReportes

    TabOperaciones ..> EstacionamientoService : usa
    TabVehiculos ..> VehiculoService : usa
    TabVehiculos ..> SuscripcionService : usa
    TabHistorial ..> EstacionamientoService : usa
    TabReportes ..> EstacionamientoService : usa

    TabOperaciones ..> processing : formato de tablas
    TabVehiculos ..> processing : filtro y formato
    TabHistorial ..> processing : filtros y formato
    TabReportes ..> processing : recaudacion
```

## Lectura de los diagramas

- **Flujo completo:** pestaña → servicio → repositorio → modelo ORM → SQLite, y de vuelta a la pestaña, donde `processing/` filtra y da formato a los datos antes de mostrarlos.
- **Dependencias en un solo sentido:** la interfaz conoce a los servicios y a `processing/`, pero nunca a los repositorios ni a la base de datos.
- **Herencia en la interfaz:** `EstacionamientoApp` hereda de `tk.Tk`; `PaginaDesplazable` hereda de `ttk.Frame`; las cuatro pestañas heredan de `PaginaDesplazable`.
