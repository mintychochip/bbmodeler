import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

import compiler


# Minimal Blockbench .bb file structure reference
# The compiler.compile_dsl() function produces this structure
BLOCKBENCH_BB_STRUCTURE = {
    "meta": {
        "format_version": "1.12",
        "creation_time": None,  # filled by compiler
        "modification_time": None,  # filled by compiler
        "creator": "bb-vibecoder",
    },
    "name": "",  # model name
    "geometry": [
        {
            "uuid": None,  # generated uuid
            "name": "",  # cube name
            "type": "cube",
            "data": {
                "origin": [0, 0, 0],  # [x, y, z] from DSL "at"
                "size": [1, 1, 1],  # [w, h, d] from DSL "size"
                "uv_offset": [0, 0],
            },
        }
    ],
    "outliner": [],  # list of element uuids in hierarchy
    "textures": [
        {
            "uuid": None,
            "name": "front",
            "data": "data:image/png;base64,",
            "width": 16,
            "height": 16,
        }
    ],
    "display": {
        "third_person": {
            "rotation": [0, 0, 0],
            "translation": [0, 0, 0],
            "scale": [1, 1, 1],
        },
        "first_person": {
            "rotation": [0, 0, 0],
            "translation": [0, 0, 0],
            "scale": [1, 1, 1],
        },
    },
}

load_dotenv()

import os

NIM_API_KEY = os.getenv("NIM_API_KEY")
NIM_API_URL = os.getenv("NIM_API_URL")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

LIBRARY_FILE = Path(__file__).parent / "library.json"


def read_library() -> dict:
    if not LIBRARY_FILE.exists():
        return {"models": []}
    with open(LIBRARY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def write_library(data: dict) -> None:
    with open(LIBRARY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


DSL_EXAMPLES = """You are an expert Blockbench DSL generator. Given a user prompt, generate a valid Blockbench DSL model.

## DSL Syntax
```
MODEL "model_name"
TYPE category

CUBE "cube_name"
  size: WxHxD
  at: [x, y, z]
  texture: "texture_name"

CUBE "another_cube"
  size: WxHxD
  at: [x, y, z]
  parent: "cube_name"
  offset: [ox, oy, oz]
```

## Categories
hat, villager, machine, creature, building, vehicle, custom

## Rules
- Use only numeric values for size and position
- Size format: WIDTHxHEIGHTxDEPTH (e.g., 8x12x8)
- Position format: [x, y, z]
- All cubes use PIXEL units by default
- Texture name is optional, use "front" as default
- Parent cubes must be defined before children
- Coordinate space: 0-4096 in Blockbench

## Example
User: a wizard hat with a wide gold brim
DSL:
```
MODEL "wizard_hat"
TYPE hat

CUBE "brim"
  size: 16x2x16
  at: [-8, 0, -8]
  texture: "gold"

CUBE "crown"
  size: 10x14x10
  at: [-5, 2, -5]
  parent: "brim"
  offset: [0, 0, 0]
```
"""


class GenerateRequest(BaseModel):
    prompt: str


class LibrarySaveRequest(BaseModel):
    name: str
    prompt: str
    bb: dict


@app.post("/api/generate")
async def generate(req: GenerateRequest):
    if not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")

    if not NIM_API_KEY or not NIM_API_URL:
        raise HTTPException(status_code=503, detail="NIM API not configured")

    try:
        import httpx

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                NIM_API_URL,
                headers={
                    "Authorization": f"Bearer {NIM_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": os.getenv("NIM_MODEL", "minimax"),
                    "messages": [
                        {
                            "role": "system",
                            "content": DSL_EXAMPLES,
                        },
                        {
                            "role": "user",
                            "content": req.prompt,
                        },
                    ],
                    "max_tokens": 2048,
                    "temperature": 0.7,
                },
            )
            response.raise_for_status()
            result = response.json()
            dsl_text = result["choices"][0]["message"]["content"]
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=503,
            detail=f"NIM API error: {e.response.status_code} - {e.response.text}",
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"NIM API error: {str(e)}")

    # Parse DSL to Blockbench JSON
    bb_json, parse_error = compiler.compile_dsl(dsl_text)

    if parse_error:
        return JSONResponse(
            status_code=200,
            content={
                "success": False,
                "dsl": dsl_text,
                "bb": None,
                "error": parse_error,
            },
        )

    return {
        "success": True,
        "dsl": dsl_text,
        "bb": bb_json,
        "error": None,
    }


@app.get("/api/library")
async def get_library():
    data = read_library()
    return {"models": data.get("models", [])}


@app.post("/api/library")
async def save_to_library(req: LibrarySaveRequest):
    library = read_library()
    model_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()

    model_entry = {
        "id": model_id,
        "name": req.name,
        "prompt": req.prompt,
        "bb": req.bb,
        "created_at": created_at,
    }

    if "models" not in library:
        library["models"] = []
    library["models"].append(model_entry)
    write_library(library)

    return {"id": model_id, "created_at": created_at}


@app.get("/api/library/{model_id}")
async def get_library_model(model_id: str):
    library = read_library()
    models = library.get("models", [])

    for model in models:
        if model.get("id") == model_id:
            return model

    raise HTTPException(status_code=404, detail="Model not found")


@app.get("/api/library/{model_id}/download")
async def download_model(model_id: str):
    library = read_library()
    models = library.get("models", [])

    for model in models:
        if model.get("id") == model_id:
            bb_data = model.get("bb")
            if not bb_data:
                raise HTTPException(status_code=404, detail="Model has no bb data")

            # Create a temporary file for download
            temp_file = Path(__file__).parent / f"{model['name']}_{model_id}.bb"
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(bb_data, f, indent=2)

            return FileResponse(
                path=temp_file,
                media_type="application/json",
                filename=f"{model['name']}.bb",
                headers={"Content-Disposition": f"attachment; filename={model['name']}.bb"},
            )

    raise HTTPException(status_code=404, detail="Model not found")


@app.get("/")
async def root():
    return {"message": "bb-vibecoder API"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
