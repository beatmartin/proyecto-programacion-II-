from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from database.models import EstadiaModel, PagoModel, SuscripcionModel, VehiculoModel

class VehiculoRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def obtener_por_patente(self, patente: str) -> VehiculoModel | None:
        patente_norm = patente.strip().upper()
        consulta = select(VehiculoModel).where(VehiculoModel.patente == patente_norm)
        return self.session.scalars(consulta).first()

    def listar_todos(self) -> list[VehiculoModel]:
        consulta = select(VehiculoModel).order_by(VehiculoModel.patente)
        return list(self.session.scalars(consulta).all())


class SuscripcionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def obtener_vigente(self, vehiculo_id: int, fecha_referencia: datetime) -> SuscripcionModel | None:
        """Vigencia: fecha_inicio <= fecha_referencia < fecha_termino."""
        consulta = select(SuscripcionModel).where(
            SuscripcionModel.vehiculo_id == vehiculo_id,
            SuscripcionModel.fecha_inicio <= fecha_referencia,
            SuscripcionModel.fecha_termino > fecha_referencia,
        )
        return self.session.scalars(consulta).first()

    def existe_superposicion(
            self, vehiculo_id: int, fecha_inicio: datetime, fecha_termino: datetime  
    ) -> bool:
        """Verifica si existe alguna suscripción del vehículo cuyo rango se cruce con [inicio, termino)."""
        consulta = select(SuscripcionModel).where(
            SuscripcionModel.vehiculo_id == vehiculo_id,
            SuscripcionModel.fecha_inicio < fecha_termino,
            SuscripcionModel.fecha_termino > fecha_inicio,
        )
        return self.session.scalars(consulta).first() is not None

    def listar_todas(self) -> list[SuscripcionModel]:
        consulta = (
            select(SuscripcionModel)
            .options(joinedload(SuscripcionModel.vehiculo))
            .order_by(SuscripcionModel.fecha_inicio.desc())
        )
        return list(self.session.scalars(consulta).all())


class EstadiaRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def obtener_activa_por_vehiculo(self, vehiculo_id: int) -> EstadiaModel | None:
        consulta = (
            select(EstadiaModel)
            .options(joinedload(EstadiaModel.vehiculo))
            .where(
                EstadiaModel.vehiculo_id == vehiculo_id,
                EstadiaModel.fecha_salida.is_(None),
            )
        )
        return self.session.scalars(consulta).first()

    def listar_activas(self) -> list[EstadiaModel]:
        consulta = (
            select(EstadiaModel)
            .options(joinedload(EstadiaModel.vehiculo))
            .where(EstadiaModel.fecha_salida.is_(None))
            .order_by(EstadiaModel.fecha_ingreso.asc())
        )
        return list(self.session.scalars(consulta).all())

    def listar_historial(self) -> list[EstadiaModel]:
        consulta = (
            select(EstadiaModel)
            .options(joinedload(EstadiaModel.vehiculo), joinedload(EstadiaModel.pago))
            .order_by(EstadiaModel.fecha_ingreso.desc())
        )
        return list(self.session.scalars(consulta).all())


class PagoRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def listar_todos(self) -> list[PagoModel]:
        consulta = (
            select(PagoModel)
            .options(
                joinedload(PagoModel.estadia).joinedload(EstadiaModel.vehiculo),
                joinedload(PagoModel.suscripcion).joinedload(SuscripcionModel.vehiculo),
            )
            .order_by(PagoModel.fecha_pago.desc())
        )
        return list(self.session.scalars(consulta).all())