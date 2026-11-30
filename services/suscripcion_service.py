from datetime import datetime
from database.connection import SessionLocal
from database.models import PagoModel, SuscripcionModel
from database.repositories import SuscripcionRepository, VehiculoRepository
from domain.pago import Pago
from domain.suscripcion import Suscripcion

class SuscripcionService:
    def contratar_suscripcion(
            self,
            patente: str,
            fecha_inicio: datetime,
            monto: int | None = None,
    ) -> SuscripcionModel:
        entidad = Suscripcion(patente=patente, fecha_inicio=fecha_inicio, monto=monto)
        fecha_registro = datetime.now()

        with SessionLocal() as session:
            vehiculo_repo = VehiculoRepository(session)
            suscripcion_repo = SuscripcionRepository(session)

            vehiculo = vehiculo_repo.obtener_por_patente(entidad.patente)
            if vehiculo is None:
                raise ValueError(
                    f"El vehículo {entidad.patente} no está registrado. Regístrelo primero."
                )

            if suscripcion_repo.existe_superposicion(
                vehiculo.id, entidad.fecha_inicio, entidad.fecha_termino
            ):
                raise ValueError(
                    f"El vehículo {entidad.patente} ya tiene una suscripción que se superpone con ese período."
                )

            try:
                nueva_suscripcion = SuscripcionModel(
                    vehiculo_id=vehiculo.id,
                    fecha_inicio=entidad.fecha_inicio,
                    fecha_termino=entidad.fecha_termino,
                    monto=entidad.monto,
                )
                session.add(nueva_suscripcion)
                session.flush()

                pago_dominio = Pago(
                    monto=int(entidad.monto),
                    fecha_pago=fecha_registro,
                    modalidad=entidad.modalidad,
                    patente=entidad.patente,
                    suscripcion_id=nueva_suscripcion.id,
                )

                pago_asociado = PagoModel(
                    fecha_pago=pago_dominio.fecha_pago,
                    monto=pago_dominio.monto,
                    modalidad=pago_dominio.modalidad,
                    suscripcion_id=nueva_suscripcion.id,
                )
                session.add(pago_asociado)

                session.commit()
                session.refresh(nueva_suscripcion)
                return nueva_suscripcion
            except Exception:
                session.rollback()
                raise

    def listar_suscripciones(self) -> list[SuscripcionModel]:
        with SessionLocal() as session:
            repo = SuscripcionRepository(session)
            return repo.listar_todas()