# Diagrama de clases UML - Persistencia (ORM) y Servicios

```mermaid
classDiagram
    direction TB

    namespace Persistencia_ORM {
        class Base {
            <<DeclarativeBase>>
        }
        class VehiculoModel {
            +int id PK
            +str patente UNIQUE
            +str responsable
            +str contacto
        }
        class EstadiaModel {
            +int id PK
            +int vehiculo_id FK
            +datetime fecha_ingreso
            +datetime fecha_salida
            +str modalidad
            +float monto_cobrado
        }
        class SuscripcionModel {
            +int id PK
            +int vehiculo_id FK
            +datetime fecha_inicio
            +datetime fecha_termino
            +float monto
        }
        class PagoModel {
            +int id PK
            +datetime fecha_pago
            +float monto
            +str modalidad
            +int estadia_id FK
            +int suscripcion_id FK
        }
    }

    namespace Servicios_Transaccionales {
        class VehiculoService {
            +registrar_vehiculo(patente, responsable, contacto) VehiculoModel
            +buscar_por_patente(patente) VehiculoModel
            +listar_vehiculos() list~VehiculoModel~
        }
        class SuscripcionService {
            +contratar_suscripcion(patente, fecha_inicio, monto) SuscripcionModel
            +listar_suscripciones() list~SuscripcionModel~
        }
        class EstacionamientoService {
            +registrar_ingreso(patente, modalidad, fecha_ingreso) EstadiaModel
            +registrar_salida(patente, fecha_salida) dict
            +listar_vehiculos_dentro() list~EstadiaModel~
            +listar_historial_estadias() list~EstadiaModel~
            +listar_pagos() list~PagoModel~
        }
    }

    Base <|-- VehiculoModel
    Base <|-- EstadiaModel
    Base <|-- SuscripcionModel
    Base <|-- PagoModel

    VehiculoModel "1" --> "0..*" EstadiaModel : estadias
    VehiculoModel "1" --> "0..*" SuscripcionModel : suscripciones
    EstadiaModel "1" --> "0..1" PagoModel : pago
    SuscripcionModel "1" --> "1" PagoModel : pago

    VehiculoService ..> VehiculoModel : persiste
    SuscripcionService ..> SuscripcionModel : persiste
    SuscripcionService ..> PagoModel : flush + commit
    EstacionamientoService ..> EstadiaModel : persiste
    EstacionamientoService ..> PagoModel : commit atomico

    note for EstadiaModel "Índice único parcial uq_estadia_activa: una sola estadía con fecha_salida NULL por vehículo."
    note for PagoModel "CHECK ck_pago_origen: cada pago pertenece a una estadía o a una suscripción, nunca a ambas ni a ninguna."
```