import json
import re
from pathlib import Path

from pydantic import ValidationError

from .models import RubbleScene

SCENARIOS_DIR = (
    Path(__file__).resolve().parents[2] / "data" / "rubble" / "scenarios"
)
SCENE_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]+")


def load_scenario(scene_id: str) -> RubbleScene:
    if not SCENE_ID_PATTERN.fullmatch(scene_id):
        raise ValueError("scenario ID may contain only letters, numbers, '_' and '-'")

    scenario_path = SCENARIOS_DIR / f"{scene_id}.json"
    try:
        contents = scenario_path.read_text(encoding="utf-8")
    except FileNotFoundError as error:
        raise FileNotFoundError(f"scenario {scene_id!r} was not found") from error
    except OSError as error:
        raise ValueError(f"could not read scenario {scene_id!r}: {error}") from error

    try:
        payload = json.loads(contents)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"scenario {scene_id!r} contains invalid JSON at line "
            f"{error.lineno}, column {error.colno}"
        ) from error

    try:
        scene = RubbleScene.model_validate(payload)
    except ValidationError as error:
        raise ValueError(f"scenario {scene_id!r} failed validation: {error}") from error

    if scene.scene_id != scene_id:
        raise ValueError(
            f"scenario ID in file ({scene.scene_id!r}) does not match "
            f"requested ID ({scene_id!r})"
        )

    return scene
