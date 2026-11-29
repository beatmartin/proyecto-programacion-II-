from datetime import datetime, timedelta
from database.connection import SessionLocal, inicializar_bd
from database.repositories import VehiculoRepository
from services.estacionamiento_service import EstacionamientoService
from services.suscripcion_service import SuscripcionService
from services.vehiculo_service import VehiculoService


def cargar_datos_ejemplo() -> None:
    inicializar_bd()

    with SessionLocal() as session:
        if VehiculoRepository(session).obtener_por_patente("ABCD14") is not None:
            print("Los datos de ejemplo ya existen en la base de datos.")
            return

    vehiculo_srv = VehiculoService()
    suscripcion_srv = SuscripcionService()
    estacionamiento_srv = EstacionamientoService()

    ahora = datetime.now()

    # Primer caso de Ejemplo.
    vehiculo_srv.registrar_vehiculo("ABCD14", "Jorge Nuñez", "+56958276675")
    ing_min = ahora - timedelta(hours=3)
    estacionamiento_srv.registrar_ingreso("ABCD14", modalidad="minuto", fecha_ingreso=ing_min)
    estacionamiento_srv.registrar_salida("ABCD14", fecha_salida=ing_min + timedelta(minutes=1, seconds=10))

    # Segundo caso de Ejemplo.
    vehiculo_srv.registrar_vehiculo("BGDA23", "Maite Díaz", "mdiaz@uct.cl")
    ing_dia1 = ahora - timedelta(days=4)
    estacionamiento_srv.registrar_ingreso("BGDA23", modalidad="diaria", fecha_ingreso=ing_dia1)
    estacionamiento_srv.registrar_salida("BGDA23", fecha_salida=ing_dia1 + timedelta(hours=24))

    ing_dia2 = ahora - timedelta(days=2)
    estacionamiento_srv.registrar_ingreso("BGDA23", modalidad="diaria", fecha_ingreso=ing_dia2)
    estacionamiento_srv.registrar_salida("BGDA23", fecha_salida=ing_dia2 + timedelta(hours=24, minutes=1))

    # Tercer caso de Ejemplo.
    vehiculo_srv.registrar_vehiculo("CDEF34", "Patricio Morales", "+56912349876")
    suscripcion_srv.contratar_suscripcion("CDEF34", fecha_inicio=ahora - timedelta(days=5))
    estacionamiento_srv.registrar_ingreso("CDEF34", fecha_ingreso=ahora - timedelta(minutes=45))

    # Cuarto caso de Ejemplo.
    vehiculo_srv.registrar_vehiculo("DWTR45", "Ana Torres", "ana.torres@mail.com")
    inicio_sus_vencida = ahora - timedelta(days=30, hours=2)
    suscripcion_srv.contratar_suscripcion("DWTR45", fecha_inicio=inicio_sus_vencida)
    # Ingreso 1 hora antes de vencer la suscripción y salió 1 hora después de haberle vencido
    estacionamiento_srv.registrar_ingreso("DWTR45", fecha_ingreso=ahora - timedelta(hours=3))
    estacionamiento_srv.registrar_salida("DWTR45", fecha_salida=ahora - timedelta(hours=1))

    # Quinto caso de Ejemplo.
    vehiculo_srv.registrar_vehiculo("EF1635", "Luis Soto", "56908701761")
    estacionamiento_srv.registrar_ingreso("EF1635", modalidad="minuto", fecha_ingreso=ahora - timedelta(minutes=18))

    print("Datos de ejemplo cargados correctamente (vehículos, suscripciones, estadías y pagos).")

if __name__ == "__main__":
    cargar_datos_ejemplo()