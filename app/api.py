from fastapi import APIRouter, Response
from schemas import SlotInput

router = APIRouter()

@router.post('/slots', status_code=201)
def create_slot(data: SlotInput) -> Slot:
    ...
