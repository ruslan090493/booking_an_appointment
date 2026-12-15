
class SlotCreate(BaseModel):
    '''Модель для создания нового слота'''
    starts_at: str = Field(..., description="Дата и время консультации (например, '2026-12-05 14:00')")

class SlotBook(BaseModel):
    '''Модель для записи на консультацию'''
    student: str = Field(..., min_length=1, description="Имя студента, записывающегося на консультацию")

class SlotSchema(BaseModel):
    '''Модель для ответа API'''
    id: int
    starts_at: str
    student: Optional[str] = None

def read_slots() -> list[dict]:
    '''Читает все записи из CSV-файла'''
    try:
        with csv_path.open(encoding='utf-8', newline='') as file:
            return list(csv.DictReader(file))
    except FileNotFoundError:
        return []

def write_slots(slots: list[dict]):
    '''Перезаписывает csv файл'''
    with csv_path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(slots)

def get_next_id(slots: list[dict]) -> int:
    '''Генерирует новый id для слота'''
    if not slots:
        return 1
    return max(int(slot['id']) for slot in slots) + 1

#CRUD 

@app.get('/slots', response_model=List[SlotSchema], tags='🗄')
def free_slots():
    '''Получить список всех СВОБОДНЫХ слотов (student пустой)'''
    slots = read_slots()
    free = [slot for slot in slots if not slot.get('student')]
    return free

@app.get('/slots/all', response_model=List[SlotSchema], tags='🗄')
def all_slots():
    '''Получить список ВСЕХ слотов (для администратора)'''
    return read_slots()

@app.post('/slots', response_model=SlotSchema, status_code=201, tags='🗄')
def create_slot(payload: SlotCreate):
    '''Создать новый слот (администратор)'''
    slots = read_slots()

    try:
        datetime.strptime(payload.starts_at, '%Y-%m-%d %H:%M')
    except ValueError:
        raise HTTPException(status_code=400, detail='Неверный формат даты. Используйте YYYY-MM-DD HH:MM')

    new_slot = {
        'id': get_next_id(slots),
        'starts_at': payload.starts_at,
        'student': ''
    }

    slots.append(new_slot)
    write_slots(slots)
    return new_slot

@app.post('/slots/{slot_id}/book', response_model=SlotSchema, tags='🗄')
def book_slot(slot_id: int, payload: SlotBook):
    '''Записаться на консультацию (студент)'''
    slots = read_slots()

    slot = next((s for s in slots if int(s['id']) == slot_id), None)
    if not slot:
        raise HTTPException(status_code=404, detail='Слот не найден')

    if slot.get('student'):
        raise HTTPException(status_code=400, detail='Этот слот уже занят')

    slot['student'] = payload.student
    write_slots(slots)
    return slot

@app.delete('/slots/{slot_id}/book', response_model=SlotSchema, tags='🗄')
def cancel_booking(slot_id: int):
    'Отменить запись (слот снова становится свободным)'
    slots = read_slots()

    slot = next((s for s in slots if int(s['id']) == slot_id), None)
    if not slot:
        raise HTTPException(status_code=404, detail='Слот не найден')

    if not slot.get('student'):
        raise HTTPException(status_code=400, detail='Слот и так свободен')

    slot['student'] = ''
    write_slots(slots)
    return slot




if __name__ == '__main__':
    import uvicorn
    uvicorn.run('main:app', reload=True)


            
#crud операции
#@app.get('/slots')
#def free_slots():
#    ...
##@app.post('/')
#...
#@app.post('/')

#@app.delete('/')


