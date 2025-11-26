from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from datetime import datetime

from pydantic import BaseModel
from db.connection import get_db
from core.deps import verify_ingestion_key

router = APIRouter(
    prefix="/calls",
    tags=["Calls"]
)

# -----------------------------
# Schemas
# -----------------------------
class CallRecord(BaseModel):
    transcription: Optional[str] = None
    response_category: str
    timestamp: Optional[datetime] = None
    list_id: Optional[str] = None
    client_id: Optional[str] = None
    stage: Optional[str] = None


class BatchIngestion(BaseModel):
    server_ip: str
    extension: Optional[str] = None
    number: str                      
    records: List[CallRecord]


class CallOut(BaseModel):
    id: int
    server_id: int
    number: str
    transcription: Optional[str] = None
    response_category: str
    timestamp: datetime
    extension: Optional[str] = None
    list_id: Optional[str] = None
    client_id: Optional[str] = None
    stage: Optional[str] = None


# -----------------------------
# Helpers
# -----------------------------
def to_dict(row) -> dict:
    """Convert asyncpg.Record to dict and serialize datetime."""
    d = dict(row)
    if "timestamp" in d and d["timestamp"]:
        d["timestamp"] = d["timestamp"].isoformat()
    return d


# -----------------------------
# Server cache
# -----------------------------
server_cache = {}  # server_ip -> server_id


async def get_server_id(server_ip: str, conn):
    """Check cache first, then DB. Add to cache if found or inserted."""
    if server_ip in server_cache:
        return server_cache[server_ip]

    server_row = await conn.fetchrow("SELECT id FROM servers WHERE ip=$1", server_ip)
    if server_row:
        server_id = server_row["id"]
    else:
        server_row = await conn.fetchrow(
            "INSERT INTO servers (ip) VALUES ($1) RETURNING id", server_ip
        )
        server_id = server_row["id"]

    server_cache[server_ip] = server_id
    return server_id


# -----------------------------
# ROUTES
# -----------------------------
@router.post("/batch", summary="Batch ingest call records")
async def ingest_batch(
    payload: BatchIngestion,
    _: bool = Depends(verify_ingestion_key),
    pool=Depends(get_db)
):
    """Accepts batch call records where server_ip, extension, and number apply to all rows."""
    if not payload.records:
        raise HTTPException(status_code=400, detail="No records provided")
    
    server_ip = payload.server_ip
    extension = payload.extension
    number = payload.number  # << same for all

    async with pool.acquire() as conn:
        async with conn.transaction():
            server_id = await get_server_id(server_ip, conn)

            # Prepare rows for batch insert
            final_rows = []
            for rec in payload.records:
                final_rows.append((
                    server_id,
                    number,
                    rec.transcription,
                    rec.response_category,
                    rec.timestamp or datetime.utcnow(),
                    extension,
                    rec.list_id,
                    rec.client_id,
                    rec.stage
                ))

            # Insert batch
            await conn.executemany(
                """
                INSERT INTO calls
                (server_id, number, transcription, response_category, timestamp, extension, list_id, client_id, stage)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
                """,
                final_rows
            )

    return {
        "success": True,
        "server_id": server_id,
        "inserted": len(payload.records)
    }



@router.get("/", summary="List calls with filters + stats")
async def list_calls(
    server_id: Optional[int] = Query(None),
    number: Optional[str] = Query(None),
    extension: Optional[str] = Query(None),
    list_id: Optional[str] = Query(None),
    client_id: Optional[str] = Query(None),
    stage: Optional[str] = Query(None),
    response_category: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    search: Optional[str] = Query(None, description="Search in transcription (ILIKE)"),

    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=1000),

    pool=Depends(get_db)
):
    """
    Returns:
        - filtered & paginated call list
        - total count
        - category counts
    """

    conditions = []
    params = []

    # --------------------
    # Dynamic Filters
    # --------------------
    def add_filter(value, clause):
        nonlocal params
        if value is not None:
            params.append(value)
            conditions.append(clause.format(idx=len(params)))

    add_filter(server_id, "server_id = ${idx}")
    add_filter(number, "number = ${idx}")
    add_filter(extension, "extension = ${idx}")
    add_filter(list_id, "list_id = ${idx}")
    add_filter(client_id, "client_id = ${idx}")
    add_filter(stage, "stage = ${idx}")
    add_filter(response_category, "response_category = ${idx}")

    if start_date:
        params.append(start_date)
        conditions.append(f"timestamp >= ${len(params)}")

    if end_date:
        params.append(end_date)
        conditions.append(f"timestamp <= ${len(params)}")

    if search:
        params.append(f"%{search}%")
        conditions.append(f"transcription ILIKE ${len(params)}")

    # Build WHERE clause
    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    # --------------------
    # Queries
    # --------------------
    list_query = f"""
        SELECT *
        FROM calls
        {where_clause}
        ORDER BY timestamp DESC
        OFFSET ${len(params)+1}
        LIMIT ${len(params)+2}
    """

    total_query = f"""
        SELECT COUNT(*) AS total
        FROM calls
        {where_clause}
    """

    category_query = f"""
        SELECT response_category, COUNT(*) AS count
        FROM calls
        {where_clause}
        GROUP BY response_category
    """

    # Add skip / limit
    full_params = params + [skip, limit]

    async with pool.acquire() as conn:
        rows = await conn.fetch(list_query, *full_params)
        total_row = await conn.fetchrow(total_query, *params)
        cat_rows = await conn.fetch(category_query, *params)

    return {
        "items": [to_dict(r) for r in rows],
        "total": total_row["total"],
        "category_counts": {
            r["response_category"]: r["count"]
            for r in cat_rows
        }
    }


@router.get("/{call_id}", response_model=CallOut, summary="Get single call record by ID")
async def get_call(call_id: int, pool=Depends(get_db)):
    """Fetch a single call by ID."""
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM calls WHERE id=$1", call_id)
    if not row:
        raise HTTPException(status_code=404, detail="Call not found")
    return to_dict(row)
