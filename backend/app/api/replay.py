"""
Replay API: fetch JSONL replay files
"""
from fastapi import APIRouter

router = APIRouter(prefix="/replay", tags=["replay"])

@router.get("/{match_id}")
async def get_replay(match_id: str):
    """Get replay JSONL for a match"""
    # TODO: Implement
    return {"match_id": match_id, "lines": []}

