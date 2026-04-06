# BBModeler

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10-blue?style=flat-square&logo=python&color=3776AB" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.100-green?style=flat-square&logo=fastapi&color=009688" alt="FastAPI">
  <img src="https://img.shields.io/badge/Blockbench-Minecraft%20Models-orange?style=flat-square" alt="Blockbench">
</p>

<p align="center">
  <strong>🧊 Blockbench DSL Compiler & Model Server</strong>
</p>

<p align="center">
  Write Minecraft models in a simple DSL and compile them to Blockbench JSON format.
</p>

---

## ✨ Features

- **📝 Simple DSL** — Human-readable syntax for defining cubes, sizes, and textures
- **🔄 DSL to JSON** — Compile DSL code to valid Blockbench `.bb` format
- **🌐 REST API** — FastAPI server for remote compilation and model management
- **📦 Model Library** — Store and retrieve compiled models
- **✅ Validation** — Built-in bounds checking and error reporting
- **🎨 Texture Management** — Automatic texture reference generation
- **🐍 Pure Python** — No Blockbench required to create models

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| **Language** | Python 3.10+ |
| **Web Framework** | FastAPI |
| **Server** | Uvicorn |
| **Validation** | Pydantic |
| **Output Format** | Blockbench JSON |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/mintychochip/bbmodeler.git
cd bbmodeler

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
```

### Usage

#### CLI Compilation

```python
from compiler import compile_dsl

dsl_code = '''
MODEL "MySword"
TYPE weapon

CUBE "handle"
size: 1,4,1
at: 0,0,0
texture: "oak_planks"

CUBE "blade"
size: 1,8,2
at: 0,4,0
texture: "iron_ingot"
parent: "handle"
'''

bb_json, error = compile_dsl(dsl_code)
if error:
    print(f"Error: {error}")
else:
    print("Compilation successful!")
    # Save to file
    with open("MySword.bb", "w") as f:
        import json
        json.dump(bb_json, f, indent=2)
```

#### Running the Server

```bash
# Start the FastAPI server
python server.py

# Or with uvicorn directly
uvicorn server:app --reload --port 8000
```

The server will be available at `http://localhost:8000`

---

## 📖 DSL Syntax

```
MODEL "model_name"          # Required: Model identifier
TYPE category               # Required: Category (hat, weapon, block, etc.)

CUBE "cube_name"            # Start a new cube definition
  size: W,H,D               # Required: Width, Height, Depth
  at: X,Y,Z                 # Required: Position coordinates
  texture: "texture_name"    # Required: Texture reference
  parent: "parent_cube"      # Optional: Parent cube for hierarchy
  offset: X,Y,Z             # Optional: Offset from parent
```

### Example: Simple Helmet

```
MODEL "KnightHelmet"
TYPE hat

CUBE "base"
size: 8,2,8
at: -4,0,-4
texture: "iron_helmet"

CUBE "top"
size: 8,6,8
at: -4,2,-4
texture: "iron_helmet"
parent: "base"

CUBE "visor"
size: 8,2,1
at: -4,3,3
texture: "chainmail"
parent: "base"
```

---

## 🔌 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/compile` | POST | Compile DSL to Blockbench JSON |
| `/models` | GET | List all stored models |
| `/models/{id}` | GET | Retrieve specific model |
| `/docs` | GET | Swagger UI documentation |

### Example API Request

```bash
curl -X POST http://localhost:8000/compile \
  -H "Content-Type: text/plain" \
  -d 'MODEL "Test"\nTYPE block\nCUBE "test"\nsize: 16,16,16\nat: 0,0,0\ntexture: "stone"'
```

---

## 📁 Project Structure

```
bbmodeler/
├── compiler.py          # DSL parser and Blockbench JSON generator
├── server.py            # FastAPI web server
├── library.json         # Local model storage
├── requirements.txt     # Python dependencies
├── .env.example         # Environment template
└── docs/                # Documentation
```

---

## 🎯 Use Cases

- **Procedural Generation** — Generate models programmatically
- **Batch Conversion** — Convert multiple DSL files to Blockbench format
- **Web-Based Editors** — Build online model editors using the API
- **Version Control** — Store models as text (DSL) instead of binary JSON
- **Education** — Learn 3D modeling with simplified syntax

---

## 🤝 Contributing

Contributions welcome!

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests (if available)
5. Submit a Pull Request

---

## 📄 License

MIT License

---

<p align="center">
  Made for Minecraft modelers 🎮
</p>
