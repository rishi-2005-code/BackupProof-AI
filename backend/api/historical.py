from fastapi import APIRouter, HTTPException
from backend.engine.historical_events import historical_events, replay_event

router = APIRouter()

@router.get('/api/historical-events')
def events():
    return historical_events()

@router.get('/api/historical-events/{event_id}')
def replay(event_id: str):
    try:
        return replay_event(event_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail='Unknown historical event') from exc
