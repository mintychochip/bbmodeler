# bb-vibecoder — Proof of Concept Spec

## Overview

A web-based tool for conversational Blockbench model generation. Users describe a model in plain English, an LLM generates a DSL representation, a compiler converts it to a valid `.bb` file, and the result can be downloaded or saved to a personal library.

**Goal:** Validate the concept end-to-end in <1 day of work.

---

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  Web UI     │────▶│  Python API  │────▶│  MiniMax    │
│  (1 HTML)   │◀────│  (1 Python)  │◀────│  NIM        │
└─────────────┘     └──────────────┘     └─────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  library.json│
                    └─────────────┘
```

**Stack:**
- Frontend: Single `index.html` (Vanilla JS + Tailwind CDN)
- Backend: Single `server.py` (Python + FastAPI)
- Model: MiniMax via NVIDIA NIM
- Storage: `library.json` (local file)

---

## The DSL (Intermediate Representation)

The model outputs DSL text. The compiler converts it to Blockbench JSON.

### DSL Format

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
  parent: "cube_name"   # optional, relative positioning
  offset: [ox, oy, oz] # optional, offset from parent
```

### Categories (for context injection)
- `hat`
- `villager`
- `machine`
- `creature`
- `building`
- `vehicle`
- `custom`

### Compiler Rules
1. Parse DSL into structured objects
2. Validate required fields (name, size, position)
3. Validate cube bounds (0-4096 in Blockbench coordinate space)
4. Generate valid Blockbench JSON with proper meta fields
5. Return error messages for unparseable lines

---

## API Endpoints

### `POST /api/generate`
**Request:**
```json
{"prompt": "a wizard hat with a wide gold brim"}
```
**Response:**
```json
{
  "success": true,
  "dsl": "MODEL \"wizard_hat\"\nTYPE hat\n...",
  "bb": { /* valid Blockbench JSON */ },
  "error": null
}
```

### `GET /api/library`
**Response:**
```json
{
  "models": [
    {"id": "uuid", "name": "wizard_hat", "prompt": "...", "created_at": "..."}
  ]
}
```

### `POST /api/library`
**Request:**
```json
{"name": "wizard_hat", "prompt": "...", "bb": {...}}
```
**Response:**
```json
{"id": "uuid", "created_at": "..."}
```

### `GET /api/library/<id>`
**Response:** The full saved model object including `bb` data.

### `GET /api/library/<id>/download`
**Response:** File download of `.bb` JSON file.

---

## Frontend UI

Single page with:

1. **Header** — "bb-vibecoder" title
2. **Chat area** — scrollable history of prompts + generated results
3. **Input bar** — text input + send button
4. **Result card** — shows generated model preview (text representation) + download button + save to library button
5. **Library sidebar** (toggleable) — list of saved models, click to load

### Interaction Flow
1. User types prompt → appears in chat
2. "Generating..." state shown
3. Result appears — shows DSL output + compiled .bb preview
4. User can: Download .bb | Save to library | Ask for revision
5. Saved models appear in sidebar

---

## Frontend → Backend Contract

The frontend only speaks JSON. Backend handles all LLM interaction.

---

## Error Handling

- **LLM returns unparseable DSL** → return DSL as-is + error message, frontend shows "Couldn't parse, try rephrasing"
- **NIM API failure** → return 503 + error message
- **Invalid cube dimensions** → compiler catches, returns specific error
- **Empty prompt** → 400 bad request

---

## File Structure

```
bbmodeler/
  server.py          # FastAPI backend (all endpoints)
  compiler.py        # DSL → .bb conversion logic
  index.html         # Frontend SPA
  library.json       # Saved models (created at runtime)
  .env               # NIM_API_KEY, NIM_ENDPOINT
```

---

## Environment Variables

```
NIM_API_KEY=...
NIM_API_URL=https://api.nim NVIDIA.com/...  # per NIM docs
```

---

## Success Criteria (PoC)

- [ ] User can type a prompt and receive a valid .bb file
- [ ] Generated .bb file opens in Blockbench without errors
- [ ] User can save models to local library
- [ ] User can download saved models as .bb files
- [ ] Basic error messages shown when generation fails
