from pydantic import BaseModel, ConfigDict, StringConstraints, AwareDatetime
from typing import Annotated
from datetime import datetime

class SlotInput(BaseModel):
    starts_at: AwareDatetime
    model_config = ConfigDict(extra='forbid')
    
class Slot(BaseModel):
    id: int
    starts_at: AwareDatetime

class BookingInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    student: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)]

class Booking(BookingInput):
    slot_id: int