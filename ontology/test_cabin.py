"""A provider-independent field with explicit permission and evidence boundaries."""
from pathlib import Path

import yaml
import ports


FIELD = yaml.safe_load((Path(__file__).parent / "fields/cabin.yaml").read_text())


def test_each_entity_has_one_owner_and_all_links_resolve():
    entities = FIELD["entities"]
    names = [name for domain in FIELD["domains"].values() for name in domain]
    assert sorted(names) == sorted(entities)
    for entity in entities.values():
        for target in entity.get("links", {}).values():
            assert set(target if isinstance(target, list) else [target]) <= entities.keys()


def test_identity_and_comfort_are_separate_from_observations():
    entities = FIELD["entities"]
    assert entities["physical_seat"]["class"] == "asset"
    assert "person" not in entities["observation"]["links"]["about"]
    assert "person" not in entities["assignment"]["links"].values()
    assert entities["identification"]["links"]["authorized_by"] == "permission"
    assert entities["preference"]["links"]["use_authorized_by"] == "permission"
    assert set(FIELD["values"]["basis"]) == {"measured", "reported", "inferred", "desired", "target"}
    assert entities["result"]["links"]["confirmed_by"] == "observation"


def test_action_ceiling_and_reuse_of_music_deed():
    access = FIELD["access"]
    assert [access[k]["ceiling"] for k in ("comfort", "convenience", "excluded")] == [
        "propose", "describe", "none"]
    assert "assignment_change" in access["shared_effect"]["invalidate_on"]
    assert "withdrawal" in access["profile_use"]["invalidate_on"]
    music = ports.read(Path(__file__).parents[1] / "devices/music")
    assert FIELD["operations"]["quieter"] == music["offers"]["QUIETER"]
