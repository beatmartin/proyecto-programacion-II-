from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.connection import Base

class VehiculoModel(Base):
    __tablename__ = "vehiculos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patente: Mapped[str] = mapped_column(String(15), unique=True, index=True, nullable=False)
    responsable: Mapped[str] = mapped_column(String(100), nullable=False)
    contacto: Mapped[str] = mapped_column(String(100), nullable=False)

    estadias: Mapped[list["EstadiaModel"]] = relationship(
        back_populates="vehiculo", cascade="all, delete-orphan"
    )
    suscripciones: Mapped[list["SuscripcionModel"]] = relationship(
        back_populates="vehiculo", cascade="all, delete-orphan"
    )

class EstadiaModel(Base):
    __tablename__ = "estadias"
    __table_args__ = (
        Index(
            "uq_estadia_activa",
            "vehiculo_id",
            unique=True,
            sqlite_where=text("fecha_salida IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehiculo_id: Mapped[int] = mapped_column(ForeignKey("vehiculos.id"), nullable=False)
    fecha_ingreso: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    fecha_salida: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    modalidad: Mapped[str] = mapped_column(String(20), nullable=False)
    monto_cobrado: Mapped[float | None] = mapped_column(Float, nullable=True)

    vehiculo: Mapped["VehiculoModel"] = relationship(back_populates="estadias")
    pago: Mapped["PagoModel | None"] = relationship(
        back_populates="estadia", uselist=False
    )

class SuscripcionModel(Base):
    __tablename__ = "suscripciones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehiculo_id: Mapped[int] = mapped_column(ForeignKey("vehiculos.id"), nullable=False)
    fecha_inicio: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    fecha_termino: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    monto: Mapped[float] = mapped_column(Float, nullable=False)

    vehiculo: Mapped["VehiculoModel"] = relationship(back_populates="suscripciones")
    pago: Mapped["PagoModel | None"] = relationship(
        back_populates="suscripcion", uselist=False
    )

class PagoModel(Base):
    __tablename__ = "pagos"
    __table_args__ = (
        CheckConstraint(
            "(estadia_id IS NULL) != (suscripcion_id IS NULL)",
            name="ck_pago_origen",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    fecha_pago: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    monto: Mapped[float] = mapped_column(Float, nullable=False)
    modalidad: Mapped[str] = mapped_column(String(20), nullable=False)

    estadia_id: Mapped[int | None] = mapped_column(
        ForeignKey("estadias.id"), unique=True, nullable=True
    )
    suscripcion_id: Mapped[int | None] = mapped_column(
        ForeignKey("suscripciones.id"), unique=True, nullable=True
    )

    estadia: Mapped["EstadiaModel | None"] = relationship(back_populates="pago")
    suscripcion: Mapped["SuscripcionModel | None"] = relationship(back_populates="pago")