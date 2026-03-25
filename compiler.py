"""
Blockbench DSL to JSON Compiler

Parses DSL text and compiles it to valid Blockbench JSON.
"""

import re
import uuid
from dataclasses import dataclass, field
from typing import Optional


class ParseError(Exception):
    """Raised when DSL parsing or validation fails."""
    def __init__(self, message: str, line_number: Optional[int] = None):
        self.line_number = line_number
        if line_number is not None:
            super().__init__(f"Line {line_number}: {message}")
        else:
            super().__init__(message)


@dataclass
class Cube:
    """Represents a parsed cube element from DSL."""
    name: str
    size: tuple[int, int, int]  # (W, H, D)
    position: tuple[int, int, int]  # (x, y, z) - maps to "from" in Blockbench
    texture: str
    parent: Optional[str] = None
    offset: Optional[tuple[int, int, int]] = None

    def to_from(self) -> list[int]:
        """Return 'from' coordinates for Blockbench."""
        return list(self.position)

    def to_to(self) -> list[int]:
        """Return 'to' coordinates for Blockbench."""
        return [
            self.position[0] + self.size[0],
            self.position[1] + self.size[1],
            self.position[2] + self.size[2],
        ]


@dataclass
class Model:
    """Represents a parsed model from DSL."""
    name: str
    category: str
    cubes: list[Cube] = field(default_factory=list)


def parse_size(size_str: str) -> tuple[int, int, int]:
    """Parse size string like 'WxHxD' into tuple."""
    match = re.match(r'^(\d+)x(\d+)x(\d+)$', size_str.strip())
    if not match:
        raise ParseError(f"Invalid size format '{size_str}'. Expected WxHxD (e.g., 8x8x8)")
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def parse_position(pos_str: str) -> tuple[int, int, int]:
    """Parse position string like '[x, y, z]' into tuple."""
    pos_str = pos_str.strip()
    match = re.match(r'^\[(-?\d+),\s*(-?\d+),\s*(-?\d+)\]$', pos_str)
    if not match:
        raise ParseError(f"Invalid position format '{pos_str}'. Expected [x, y, z]")
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def parse_dsl(dsl_text: str) -> Model:
    """
    Parse DSL text into a Model object.

    DSL Format:
        MODEL "model_name"
        TYPE category

        CUBE "cube_name"
          size: WxHxD
          at: [x, y, z]
          texture: "texture_name"
          parent: "parent_name"   # optional
          offset: [ox, oy, oz]   # optional
    """
    lines = dsl_text.strip().split('\n')
    model = None
    cubes: list[Cube] = []
    current_cube: Optional[Cube] = None

    for line_num, raw_line in enumerate(lines, 1):
        line = raw_line.strip()

        # Skip empty lines and comments
        if not line or line.startswith('#'):
            continue

        # MODEL declaration
        model_match = re.match(r'^MODEL\s+"([^"]+)"$', line)
        if model_match:
            if model is not None:
                raise ParseError("Multiple MODEL declarations found. Expected exactly one.", line_num)
            model = Model(name=model_match.group(1), category="")
            continue

        # TYPE declaration
        type_match = re.match(r'^TYPE\s+(\w+)$', line)
        if type_match:
            if model is None:
                raise ParseError("TYPE declaration before MODEL. MODEL must come first.", line_num)
            model.category = type_match.group(1)
            continue

        # CUBE declaration
        cube_match = re.match(r'^CUBE\s+"([^"]+)"$', line)
        if cube_match:
            if model is None:
                raise ParseError("CUBE declaration before MODEL. MODEL must come first.", line_num)
            # Finalize previous cube if any
            if current_cube is not None:
                if current_cube.size == (0, 0, 0):
                    raise ParseError(f"CUBE '{current_cube.name}' is missing required field: size", line_num)
                if current_cube.position == (0, 0, 0) and current_cube.parent is None:
                    # Only error if no parent - position 0,0,0 might be intentional
                    pass
                if not current_cube.texture:
                    raise ParseError(f"CUBE '{current_cube.name}' is missing required field: texture", line_num)
                cubes.append(current_cube)
            current_cube = Cube(name=cube_match.group(1), size=(0, 0, 0), position=(0, 0, 0), texture="")
            continue

        # Field inside CUBE
        if current_cube is not None:
            field_match = re.match(r'^(\w+):\s*(.+)$', line)
            if not field_match:
                raise ParseError(f"Invalid field format: '{line}'", line_num)

            field_name = field_match.group(1)
            field_value = field_match.group(2).strip()

            if field_name == 'size':
                current_cube.size = parse_size(field_value)
            elif field_name == 'at':
                current_cube.position = parse_position(field_value)
            elif field_name == 'texture':
                tex_match = re.match(r'^"([^"]+)"$', field_value)
                if not tex_match:
                    raise ParseError(f"Invalid texture format '{field_value}'. Expected \"texture_name\"", line_num)
                current_cube.texture = tex_match.group(1)
            elif field_name == 'parent':
                parent_match = re.match(r'^"([^"]+)"$', field_value)
                if not parent_match:
                    raise ParseError(f"Invalid parent format '{field_value}'. Expected \"parent_name\"", line_num)
                current_cube.parent = parent_match.group(1)
            elif field_name == 'offset':
                current_cube.offset = parse_position(field_value)
            else:
                raise ParseError(f"Unknown field '{field_name}'. Valid fields: size, at, texture, parent, offset", line_num)
            continue

        # Line outside of MODEL or CUBE context
        raise ParseError(f"Unexpected line outside of MODEL or CUBE: '{line}'", line_num)

    # Finalize last cube if any
    if current_cube is not None:
        if current_cube.size == (0, 0, 0):
            raise ParseError(f"CUBE '{current_cube.name}' is missing required field: size", len(lines))
        if not current_cube.texture:
            raise ParseError(f"CUBE '{current_cube.name}' is missing required field: texture", len(lines))
        cubes.append(current_cube)

    if model is None:
        raise ParseError("No MODEL declaration found. DSL must start with MODEL \"name\"")

    if not model.category:
        raise ParseError("No TYPE declaration found. Expected TYPE category (e.g., TYPE hat)")

    model.cubes = cubes

    return model


def compile_dsl(dsl_text: str) -> tuple[dict, str | None]:
    """
    Parse DSL text and compile to valid Blockbench JSON.

    Returns (bb_json, None) on success, or (None, error_message) on failure.
    """
    try:
        model = parse_dsl(dsl_text)
        bb_json = compile_model(model)
        return bb_json, None
    except ParseError as e:
        return None, str(e)
    except Exception as e:
        return None, f"Unexpected error: {str(e)}"


def validate_bounds(value: int, field_name: str, cube_name: str) -> None:
    """Validate that a numeric value is within Blockbench bounds."""
    if not (-4096 <= value <= 4096):
        raise ParseError(f"{field_name} value {value} is out of bounds. Must be between -4096 and 4096 (Blockbench coordinate space).")


def compile_model(model: Model) -> dict:
    """Compile a Model object into Blockbench JSON format."""

    # Validate all cubes
    for cube in model.cubes:
        if cube.size == (0, 0, 0):
            raise ParseError(f"CUBE '{cube.name}' is missing required field: size")
        if cube.position == (0, 0, 0) and not cube.parent:
            # position (0,0,0) is valid, but warn if it seems unintentional
            pass
        if not cube.texture:
            raise ParseError(f"CUBE '{cube.name}' is missing required field: texture")

        # Validate bounds
        for i, coord in enumerate(cube.position):
            validate_bounds(coord, f"at[{i}]", cube.name)
        for i, dim in enumerate(cube.size):
            validate_bounds(dim, f"size[{'WDH'[i]}]", cube.name)

        # Validate parent exists
        if cube.parent:
            parent_exists = any(c.name == cube.parent for c in model.cubes)
            if not parent_exists:
                raise ParseError(f"CUBE '{cube.name}' references parent '{cube.parent}' which does not exist")

    # Build texture list
    textures = []
    texture_names = set()
    for cube in model.cubes:
        if cube.texture and cube.texture not in texture_names:
            textures.append({
                "uuid": str(uuid.uuid4()),
                "name": cube.texture,
                "path": f"textures/{cube.texture}.png",
                "folder": "textures",
                "source": "asset",
                "visible": True
            })
            texture_names.add(cube.texture)

    # Build elements
    elements = []
    cube_uuid_map = {}  # Map cube names to their UUIDs for parent references

    for cube in model.cubes:
        cube_uuid = str(uuid.uuid4())
        cube_uuid_map[cube.name] = cube_uuid

        element = {
            "uuid": cube_uuid,
            "name": cube.name,
            "from": cube.to_from(),
            "to": cube.to_to(),
            "autouv": 0,
            "color": 0,
            "locked": False,
            "visibility": True,
            "export": True,
        }

        # Handle parent relationship
        if cube.parent:
            element["parent"] = cube_uuid_map[cube.parent]
            if cube.offset:
                # Apply offset to the "from" and "to" coordinates
                element["origin"] = list(cube.offset)
            else:
                element["origin"] = [0, 0, 0]
        else:
            element["origin"] = list(cube.position)

        # Add texture reference
        if cube.texture:
            element["faces"] = {
                "down": {"texture": cube.texture, "uv": [0, 0, 16, 16]},
                "up": {"texture": cube.texture, "uv": [0, 0, 16, 16]},
                "north": {"texture": cube.texture, "uv": [0, 0, 16, 16]},
                "south": {"texture": cube.texture, "uv": [0, 0, 16, 16]},
                "west": {"texture": cube.texture, "uv": [0, 0, 16, 16]},
                "east": {"texture": cube.texture, "uv": [0, 0, 16, 16]},
            }

        elements.append(element)

    # Build outliner - flat list of element references for now
    # For parented elements, Blockbench uses the parent UUID reference
    outliner = []
    for cube in model.cubes:
        outliner.append(cube_uuid_map[cube.name])

    # Build the final Blockbench JSON
    bb_json = {
        "meta": {
            "format_version": "1.12",
            "creation_time": 1742937600,  # 2026-03-25 00:00:00 UTC
            "modification_time": 1742937600,
            "format_version_string": "1.12"
        },
        "name": model.name,
        "geometry": {
            "description": {
                "identifier": f"geometry.{model.name}",
                "texture_width": 16,
                "texture_height": 16,
                "visible_box": [1, 1, 1, 14, 15, 14],
                "camera_rotation": 0,
                "model_format": "free"
            }
        },
        "outliner": outliner,
        "elements": elements,
        "textures": textures,
    }

    return bb_json


# Example DSL for testing
EXAMPLE_DSL = '''
MODEL "test_model"
TYPE hat

CUBE "main_cube"
  size: 8x8x8
  at: [0, 0, 0]
  texture: "texture1"

CUBE "second_cube"
  size: 4x4x4
  at: [2, 8, 2]
  texture: "texture2"
  parent: "main_cube"
  offset: [0, 0, 0]
'''


if __name__ == "__main__":
    # Test the compiler with example DSL
    print("=== Testing DSL Parser ===")
    try:
        model = parse_dsl(EXAMPLE_DSL)
        print(f"Model name: {model.name}")
        print(f"Category: {model.category}")
        print(f"Cubes: {len(model.cubes)}")
        for cube in model.cubes:
            print(f"  - {cube.name}: size={cube.size}, at={cube.position}, texture={cube.texture}, parent={cube.parent}, offset={cube.offset}")
    except ParseError as e:
        print(f"ParseError: {e}")

    print("\n=== Testing DSL Compiler ===")
    try:
        bb_json = compile_dsl(EXAMPLE_DSL)
        print(f"Generated Blockbench JSON:")
        import json
        print(json.dumps(bb_json, indent=2))
    except ParseError as e:
        print(f"ParseError: {e}")
