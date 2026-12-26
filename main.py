from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, AwareDatetime, ConfigDict, StringConstraints
import os
from datetime import datetime, UTC
from typing import Annotated 
from app.storage.db import connect
import psycopg 

#сущность которая будет записываться
#сама запись
#где хранить данные? - csv файл

app = FastAPI(title='Запись на консультацию')

csv_path = Path(os.environ.get('CONSULTATIONS_CSV', 'slots.csv'))

lock = Lock()


FIELDNAMES = ['id', 'starts_at', 'student']



# описывает тело запроса, то что мы принимаем
class SlotInput(BaseModel):
    starts_at: AwareDatetime
    model_config = ConfigDict(extra='forbid')

class Slot(BaseModel):
    id: int
    starts_at: AwareDatetime

# описывает тело запроса, то что мы принимаем
class BookingInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    student: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)]

class Booking(BookingInput):
    slot_id: int 

def read_slots() -> list[dict]:
    '''Читает все записи из CSV-файла'''
    try:
        with csv_path.open(encoding='utf-8', newline='') as file:
            return list(csv.DictReader(file))
    except FileNotFoundError:
        return []

def write_slots(slots: list[dict]):
    with csv_path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(slots)


def find_slot(slots: list[dict], slot_id: int) -> dict:
    for slot in slots:
        if int(slot['id']) != slot_id:
            continue
        starts_at = datetime.fromisoformat(slot['starts_at'])
        if starts_at <= datetime.now(UTC):
            raise HTTPException(status_code=409, detail='Время должно быть в будущем')
        return slot
    raise HTTPException(status_code=404, detail='Окно не найдено')


#@app.get('/admin/slots', response_model=list[AdminSlots])
#def admin_slots():
#    ...
#ДОДЕЛАТЬ


@app.get('/slots', response_model=list[Slot])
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
    

@app.post('/slots', response_model=Slot, status_code=201)
def create_slot(data: SlotInput) -> Slot:
    start_utc = data.starts_at.astimezone(UTC)

    if start_utc <= datetime.now(UTC):
        raise HTTPException(status_code=422, detail='Время должно быть в будущем')
    if start_utc.minute not in (0, 30):
        raise HTTPException(status_code=422, detail='Начало в 00 или 30 мин')
    
    with connect() as db:
        try:
            row = db.execute(
                "INSERT INTO slots(starts_at) VALUES (%s) RETURNING id, starts_at",
                (start_utc,)
            ).fetchone()
        except psycopg.errors.UniqueViolation:
            raise HTTPException(status_code=409, detail='Окно уже существует')
    return Slot(id=row["id"], starts_at=row["starts_at"])


@app.post('/slots/{slot_id}/book', status_code=201, response_model=Booking)
def book_slot(slot_id: int, data: BookingInput):
    with connect() as db:
        slot = db.execute(
            "SELECT id, starts_at FROM slots WHERE id = %s",
            (slot_id,)
        ).fetchone()
        if slot is None:
            raise HTTPException(status_code=404, detail='Окно не найдено')
        if slot["starts_at"] <= datetime.now(UTC):
            raise HTTPException(status_code=409, detail='Время должно быть в будущем')

        try:
            db.execute(
                "INSERT INTO bookings(slot_id, student_name) VALUES (%s, %s)",
                (slot_id, data.student)
            )
        except psycopg.errors.UniqueViolation:
            raise HTTPException(status_code=409, detail='Окно занято')

    return Booking(student=data.student, slot_id=slot_id)   #Вышел из with ключ вернулся

#Проверить, есть ли вообще запись. Если в поле student пусто (''), значит, отменять нечего. Нужно вернуть ошибку 404 (или 400).
#Очистить поле student (присвоить пустую строку '').
#Сохранить файл и вернуть результат.

@app.delete('/slots/{slot_id}/book', status_code=204)
def cansel_booking(slot_id: int):
    with connect() as db:
        slot = db.execute(
            "SELECT id FROM slots WHERE id = %s",
            (slot_id,)
        ).fetchone()
        if slot is None:
            raise HTTPException(status_code=404, detail='Окно не найдено')

        row = db.execute(
            """
            UPDATE bookings
            SET cancelled_at = now()
            WHERE slot_id = %s AND cancelled_at IS NULL
            RETURNING id
            """,
            (slot_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=400, detail='Слот пустой')
#УДАЛЯЕТСЯ ПОСЛЕДНяя ЗАПИСЬ ПРЕДЫДУЩУЮ НЕ ОТМЕНИТЬ


if __name__ == '__main__':
    import uvicorn
    uvicorn.run('main:app')
