
import asyncio
import secrets
import string
import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Private Group Chat")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

rooms = {}
lock = asyncio.Lock()

CHARACTERS = string.ascii_uppercase + string.digits


class NameRequest(BaseModel):
    name: str = Field(min_length=1, max_length=24)


class MessageRequest(BaseModel):
    name: str = Field(min_length=1, max_length=24)
    message: str = Field(min_length=1, max_length=2000)


def make_code():
    while True:
        code = "".join(secrets.choice(CHARACTERS) for _ in range(6))
        if code not in rooms:
            return code


def clean_name(name):
    return " ".join(name.split())[:24]


@app.get("/")
async def home():
    return {"service": "Private Group Chat", "status": "online"}


@app.get("/api/health")
async def health():
    return {"status": "online", "service": "Private Group Chat"}


@app.post("/api/rooms")
async def create_room(data: NameRequest):
    name = clean_name(data.name)

    if not name:
        raise HTTPException(400, "Invalid name")

    async with lock:
        code = make_code()

        rooms[code] = {
            "members": [name],
            "messages": [],
            "next_id": 1,
            "created": time.time()
        }

    return {"success": True, "code": code, "room_code": code}


@app.post("/api/room/{code}/join")
async def join_room(code: str, data: NameRequest):
    code = code.upper()
    name = clean_name(data.name)

    async with lock:
        room = rooms.get(code)

        if room is None:
            raise HTTPException(404, "Room not found")

        if name not in room["members"]:
            if len(room["members"]) >= 30:
                raise HTTPException(400, "Room is full")

            room["members"].append(name)

    return {"success": True, "code": code}


@app.get("/api/room/{code}/updates")
async def updates(code: str, after: int = 0):
    code = code.upper()

    async with lock:
        room = rooms.get(code)

        if room is None:
            raise HTTPException(404, "Room not found")

        messages = [
            item for item in room["messages"]
            if item["id"] > after
        ]

        return {"success": True, "messages": messages}


@app.post("/api/room/{code}/messages")
async def send_message(code: str, data: MessageRequest):
    code = code.upper()
    name = clean_name(data.name)
    message = data.message.strip()

    if not message:
        raise HTTPException(400, "Empty message")

    async with lock:
        room = rooms.get(code)

        if room is None:
            raise HTTPException(404, "Room not found")

        if name not in room["members"]:
            raise HTTPException(403, "Join the room first")

        item = {
            "id": room["next_id"],
            "message_id": room["next_id"],
            "timestamp": time.time(),
            "name": name,
            "username": name,
            "message": message,
            "text": message
        }

        room["next_id"] += 1
        room["messages"].append(item)

        if len(room["messages"]) > 1000:
            room["messages"] = room["messages"][-800:]

    return {"success": True, "message": item}


@app.post("/api/room/{code}/leave")
async def leave_room(code: str, data: NameRequest):
    code = code.upper()
    name = clean_name(data.name)

    async with lock:
        room = rooms.get(code)

        if room is not None:
            if name in room["members"]:
                room["members"].remove(name)

            if not room["members"]:
                del rooms[code]

    return {"success": True}


@app.get("/api/room/{code}")
async def room_info(code: str):
    code = code.upper()

    async with lock:
        room = rooms.get(code)

        if room is None:
            raise HTTPException(404, "Room not found")

        return {
            "code": code,
            "members": room["members"],
            "member_count": len(room["members"])
        }
