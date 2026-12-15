from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, AwareDatetime, ConfigDict, StringConstraints
import os
from pathlib import Path
import csv
from datetime import datetime, UTC
from typing import Annotated 
from threading import Lock 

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
    with lock:  
        slots = read_slots()
    new_date = datetime.now(UTC)
    
    free: list[Slot] = []

    for slot in slots:
        if slot.get('student', '') != '':
            continue

        start_date = datetime.fromisoformat(slot['starts_at'])
        if start_date <= new_date:
            continue

        free.append(Slot(id=int(slot['id']), starts_at=start_date))

    free.sort(key=lambda slot: slot.starts_at)
    return free
    

@app.post('/slots', response_model=Slot, status_code=201)
def create_slot(data: SlotInput) -> Slot:
    with lock:
        start_utc = data.starts_at.astimezone(UTC)
        new_date = datetime.now(UTC)

        if start_utc <= new_date:
            raise HTTPException(status_code=422, detail='Время должно быть в будущем')

        if start_utc.minute not in (0, 30):
            raise HTTPException(status_code=422, detail='Начало в 00 или 30 мин')

        start_iso = start_utc.isoformat()
        slots = read_slots()

        for slot in slots:
            if slot['starts_at'] == start_iso:
                raise HTTPException(status_code=409, detail='Окно занято')

        new_id = max((int(slot['id']) for slot in slots ), default=0) + 1

        slots.append(
            {
                'id': str(new_id),
                'starts_at': start_iso,
                'student': '',
            }
        )

        write_slots(slots)
        return Slot(id=new_id, starts_at=start_utc)


@app.post('/slots/{slot_id}/book', status_code=201, response_model=Booking)
def book_slot(slot_id: int, data: BookingInput):
    with lock:    #Взял ключ
        slots = read_slots()    #Делаю дела
        slot = find_slot(slots, slot_id)
        if slot.get('student', '') != '':
            raise HTTPException(status_code=409, detail='Окно занято')
        slot['student'] = data.student
        write_slots(slots)
    return Booking(student=data.student, slot_id=slot_id)   #Вышел из with ключ вернулся

#Проверить, есть ли вообще запись. Если в поле student пусто (''), значит, отменять нечего. Нужно вернуть ошибку 404 (или 400).
#Очистить поле student (присвоить пустую строку '').
#Сохранить файл и вернуть результат.

@app.delete('/slots/{slot_id}/book', status_code=204, response_model=None)
def cansel_booking(slot_id: int):
    with lock:
        slots = read_slots()
        slot = find_slot(slots, slot_id)
        if slot.get('student', '') == '':
            raise HTTPException(status_code=400, detail='Слот пустой')
        slot['student'] = ''
        write_slots(slots)
        return None
#УДАЛЯЕТСЯ ПОСЛЕДНяя ЗАПИСЬ ПРЕДЫДУЩУЮ НЕ ОТМЕНИТЬ


if __name__ == '__main__':
    import uvicorn
    uvicorn.run('main:app')
