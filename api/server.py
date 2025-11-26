# routers/servers_router.py
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, IPvAnyAddress
from typing import List, Optional
import asyncpg

from db.connection import get_db
from core.deps import require_roles, get_current_user_id

router = APIRouter(prefix="/servers", tags=["Servers"])

# ==================================
# Schemas
# ==================================
class ServerCreate(BaseModel):
    ip: IPvAnyAddress
    alias: Optional[str] = None
    recording_url: Optional[str] = None


class ServerUpdate(BaseModel):
    ip: Optional[IPvAnyAddress] = None
    alias: Optional[str] = None
    recording_url: Optional[str] = None


class ServerOut(BaseModel):
    id: int
    ip: str
    alias: Optional[str] = None
    recording_url: Optional[str] = None


# ==================================
# Helpers
# ==================================
def to_dict(row: asyncpg.Record) -> dict:
    d = dict(row)
    if "ip" in d:
        d["ip"] = str(d["ip"])  # inet → string
    return d


# ==================================
# ROUTES
# ==================================

# CREATE SERVER
@router.post("/", response_model=ServerOut, status_code=status.HTTP_201_CREATED)
async def create_server(
    server: ServerCreate,
    db=Depends(get_db),
    user=Depends(require_roles(["admin"]))
):
    # Check duplicate IP
    exists = await db.fetchrow(
        "SELECT id FROM servers WHERE ip = $1",
        str(server.ip)
    )
    if exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Server with this IP already exists"
        )

    row = await db.fetchrow(
        """
        INSERT INTO servers (ip, alias, recording_url)
        VALUES ($1, $2, $3)
        RETURNING id, ip, alias, recording_url
        """,
        str(server.ip), server.alias, server.recording_url
    )

    return to_dict(row)


# LIST SERVERS
@router.get("/", response_model=List[ServerOut])
async def list_servers(
    db=Depends(get_db),
    user=Depends(require_roles(["admin", "user"]))
):
    rows = await db.fetch(
        "SELECT id, ip, alias, recording_url FROM servers ORDER BY id ASC"
    )
    return [to_dict(r) for r in rows]


# GET SERVER BY ID
@router.get("/{server_id}", response_model=ServerOut)
async def get_server(
    server_id: int,
    db=Depends(get_db),
    user=Depends(require_roles(["admin", "user"]))
):
    row = await db.fetchrow(
        "SELECT id, ip, alias, recording_url FROM servers WHERE id=$1",
        server_id
    )
    if not row:
        raise HTTPException(status_code=404, detail="Server not found")

    return to_dict(row)


# UPDATE SERVER
@router.put("/{server_id}", response_model=ServerOut)
async def update_server(
    server_id: int,
    server: ServerUpdate,
    db=Depends(get_db),
    user=Depends(require_roles(["admin"]))
):
    existing = await db.fetchrow(
        "SELECT id, ip, alias, recording_url FROM servers WHERE id=$1",
        server_id
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Server not found")

    new_ip = str(server.ip) if server.ip else str(existing["ip"])
    new_alias = server.alias if server.alias is not None else existing["alias"]
    new_recording_url = (
        server.recording_url
        if server.recording_url is not None
        else existing["recording_url"]
    )

    updated = await db.fetchrow(
        """
        UPDATE servers
        SET ip=$1, alias=$2, recording_url=$3
        WHERE id=$4
        RETURNING id, ip, alias, recording_url
        """,
        new_ip, new_alias, new_recording_url, server_id
    )

    return to_dict(updated)


# DELETE SERVER
@router.delete("/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_server(
    server_id: int,
    db=Depends(get_db),
    user=Depends(require_roles(["admin"]))
):
    result = await db.execute("DELETE FROM servers WHERE id=$1", server_id)

    if result == "DELETE 0":
        raise HTTPException(status_code=404, detail="Server not found")

    return
