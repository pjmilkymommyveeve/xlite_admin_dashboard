# routers/recordings_router.py

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
import httpx

from db.connection import get_db
from core.deps import require_roles
import asyncpg

router = APIRouter(prefix="/recordings", tags=["Recordings"])


# -----------------------------
# Server cache
# -----------------------------

server_cache = {}  # server_id -> recording_url or None

# -----------------------------
# Helper
# -----------------------------

async def get_server_recording_url(server_id: int, db) -> str:
    """
    Fetch recording_url for a server.
    Uses cache; if not present or None, checks DB and updates cache.
    """
    if server_id in server_cache and server_cache[server_id]:
        return server_cache[server_id]

    
    row: asyncpg.Record = await db.fetchrow(
        "SELECT recording_url FROM servers WHERE id=$1", server_id
    )
    if not row or not row["recording_url"]:
        server_cache[server_id] = None
        raise HTTPException(status_code=404, detail="Server or recording URL not found")

    server_cache[server_id] = row["recording_url"]
    return row["recording_url"]
    

# -----------------------------
# ROUTE
# -----------------------------

@router.get("/")
async def fetch_recordings(
server_id: int = Query(..., description="ID of the server"),
date: str = Query(..., description="Date in YYYYMMDD format"),
extension: str = Query(..., description="Extension to filter recordings"),
number: Optional[str] = Query(None, description="Optional number to filter recordings"),
db=Depends(get_db),
user=Depends(require_roles(["admin", "user"]))
):
    """
    Fetch recordings from a given server for a specific date, extension, and optional number.
    """
    recording_url = await get_server_recording_url(server_id, db)

    
    # Build request to recording server
    params = {"date": date, "extension": extension}
    if number:
        params["number"] = number

    async with httpx.AsyncClient(timeout=20) as client:
        try:
            resp = await client.get(recording_url, params=params)
            resp.raise_for_status()
            data = resp.json()
        except httpx.RequestError as e:
            raise HTTPException(status_code=500, detail=f"Failed to contact server: {str(e)}")
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")

    

    return data
