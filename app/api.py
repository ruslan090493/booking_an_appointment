from fastapi import APIRouter, Response, HTTPException
from app.schemas import SlotInput, Slot, Booking, BookingInput
from datetime import UTC, datetime
from app.storage.db import connect
import psycopg

router = APIRouter()

@router.get('/slots', response_model=list[Slot])
def free_slots():
    with connect() as db:
        rows = db.execute(
            """
            SELECT s.id, s.starts_at
            FROM slots s
            WHERE s.starts_at > now()
              AND NOT EXISTS (
                  SELECT 1 FROM bookings b
                  WHERE b.slot_id = s.id AND b.cancelled_at IS NULL
              )
            ORDER BY s.starts_at
            """
        ).fetchall()
    return [Slot(id=r["id"], starts_at=r["starts_at"]) for r in rows]

@router.post('/slots', response_model=Slot, status_code=201)
def create_slot(data: SlotInput) -> Slot:
    start_utc = data.starts_at.astimezone(UTC)
    if start_utc <= datetime.now(UTC):
        raise HTTPException(422, 'Время должно быть в будущем')
    if start_utc.minute not in (0, 30) or start_utc.second or start_utc.microsecond:
        raise HTTPException(422, 'Начало в 00 или 30 мин, секунды 00')

    with connect() as db:
        try:
            row = db.execute(
                "INSERT INTO slots(starts_at) VALUES (%s) RETURNING id, starts_at",
                (start_utc,),
            ).fetchone()
        except psycopg.errors.UniqueViolation:
            raise HTTPException(409, 'Окно уже существует')
    return Slot(id=row["id"], starts_at=row["starts_at"])

@router.post('/slots/{slot_id}/book', status_code=201, response_model=Booking)
def book_slot(slot_id: int, data: BookingInput):
    with connect() as db:
        slot = db.execute(
            "SELECT id, starts_at FROM slots WHERE id = %s", (slot_id,)
        ).fetchone()
        if slot is None:
            raise HTTPException(404, 'Окно не найдено')
        if slot["starts_at"] <= datetime.now(UTC):
            raise HTTPException(409, 'Время должно быть в будущем')
        try:
            db.execute(
                "INSERT INTO bookings(slot_id, student_name) VALUES (%s, %s)",
                (slot_id, data.student),
            )
        except psycopg.errors.UniqueViolation:
            raise HTTPException(409, 'Окно занято')
    return Booking(student=data.student, slot_id=slot_id)

@router.delete('/slots/{slot_id}/book', status_code=204)
def cancel_booking(slot_id: int):
    with connect() as db:
        slot = db.execute("SELECT id FROM slots WHERE id = %s", (slot_id,)).fetchone()
        if slot is None:
            raise HTTPException(404, 'Окно не найдено')
        row = db.execute(
            """
            UPDATE bookings
            SET cancelled_at = now()
            WHERE slot_id = %s AND cancelled_at IS NULL
            RETURNING id
            """,
            (slot_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(400, 'Слот пустой')