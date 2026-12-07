"""
The items of the mod made after items of Dofus 3 (resources, equipment, and the materials made of resources like the
gobball cloth): their names in French and English, taken from the game, and their item model. Their 16x16 textures are
drawn by hand (tools/textures/gobball_drops.py, gobball_set.py) after the Dofus icons extracted with the names.

The Dofus data comes from E:/Desktop/dofus-tools/objets: objets.json (names, level, type, description) and
icones/<itemId>.png, extracted with
    dofus-tools/.venv/Scripts/python -I -X utf8 dofus-tools/d3_extract/item_info.py dofus-tools/objets <itemId>...

Writes, for each item of ITEMS:
- assets/dofuscraft/items/<id>.json and models/item/<id>.json, its texture at textures/item/<folder>/<id>.png;
- its name in lang/fr_fr.json and lang/en_us.json: a name there gets its new value, a new name goes after the last item
  name, the line endings of the file stay. The item of a block (block=True) has the name of its block;
- the names of the sets of SETS.
The items themselves are registered in DofusItemRegistry (DofusBlockRegistry for the blocks).

Run with: python tools/items/dofus_items.py. Only the standard library is needed.
"""
import json
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ASSETS = REPO / "src/client/resources/assets/dofuscraft"
DOFUS = Path("E:/Desktop/dofus-tools/objets")


@dataclass
class Item:
    id: str
    dofus: int | None  # the Dofus item it is made after, None for a fusion of the mod
    folder: str  # of its texture, under textures/item
    fr: str | None = None  # the names of a material of the mod; those of the Dofus item otherwise
    en: str | None = None
    block: bool = False  # the item of a block of the same id, named as it


ITEMS = [
    # the drops of the gobball family (Bouftous, level 19 to 30 in Dofus)
    Item("gobball_wool", 384, "drop"),
    Item("gobbly_horn", 383, "drop"),
    Item("black_gobbly_wool", 885, "drop"),
    Item("gobball_war_chief_wool", 882, "drop"),
    Item("black_gobball_leather", 884, "drop"),
    Item("royal_gobball_leather", 886, "drop"),
    Item("royal_gobball_wool", 880, "drop"),
    Item("gobball_blood", 2455, "drop"),  # dropped by all of them
    # the drops of the snappers (Pichons, level 16 to 20 in Dofus)
    Item("suntan_lotion", 13727, "drop"),  # brown snapper
    Item("prize_fin", 13494, "drop"),  # blue snapper
    Item("beach_towel", 13487, "drop"),  # white snapper
    Item("marine_conch", 13726, "drop"),  # green snapper
    Item("glacial_fluid", 13502, "drop"),  # kloon snapper
    Item("slimy_scale", 8680, "drop"),  # dropped by all of them
    Item("sponge_mob_skin", 8682, "drop"),  # Mob l'Éponge, their boss
    # harvest resources
    Item("nettle", 421, "resource", block=True),  # Ortie, Alchimiste level 1
    # the gobball set (Panoplie du Bouftou, level 20): the hammer (2416) and the shield (18666) have their textures,
    # not their items yet
    Item("gobball_hat", 2411, "equipment"),
    Item("gobball_cape", 2414, "equipment"),
    Item("gobball_amulet", 2425, "equipment"),
    Item("gobball_ring", 2419, "equipment"),
    Item("gobball_belt", 2428, "equipment"),
    Item("gobball_boots", 2422, "equipment"),
    # the materials of the gobball set, made of gobball drops and harvest resources in the job workshops
    Item("gobball_cloth", None, "fusion", "Tissu de Bouftou", "Gobball Cloth"),
    Item("gobball_felt", None, "fusion", "Feutre de Bouftou", "Gobball Felt"),
    Item("molded_gobbly_horn", None, "fusion", "Corne moulée", "Molded Gobbly Horn"),
]

# the sets: their names in French and English
SETS = {
    "gobball": ("Panoplie du Bouftou", "Gobball Set"),
}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", "utf-8")


def set_names(lang_file, names):
    """Puts the names in a lang file, in place for a key there; a new key goes after the last one of its kind
    (item.dofuscraft., item_set.dofuscraft.…), or after the last item name."""
    raw = lang_file.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(newline)

    def entries():
        return {line.strip().split('"')[1]: i for i, line in enumerate(lines) if line.strip().startswith('"')}

    for key, value in names.items():
        text = f'  "{key}": {json.dumps(value, ensure_ascii=False)},'
        found = entries()
        if key in found:
            lines[found[key]] = text
        else:
            kind = key.rsplit(".", 1)[0] + "."
            last = max((i for k, i in found.items() if k.startswith(kind)),
                       default=max((i for k, i in found.items() if k.startswith("item.")), default=max(found.values())))
            lines.insert(last + 1, text)
    # a comma after every entry but the last one
    found = sorted(entries().values())
    for i in found:
        lines[i] = lines[i].rstrip().rstrip(",") + ("," if i != found[-1] else "")
    lang_file.write_bytes(newline.join(lines).encode("utf-8"))


def main():
    dofus = {entry["id"]: entry for entry in json.loads((DOFUS / "objets.json").read_text("utf-8"))}
    names = {"fr": {}, "en": {}}
    for item in ITEMS:
        entry = dofus[item.dofus] if item.dofus is not None else {}
        key = f"{'block' if item.block else 'item'}.dofuscraft.{item.id}"
        names["fr"][key] = item.fr or entry["fr"]
        names["en"][key] = item.en or entry["en"]
        write_json(ASSETS / "items" / f"{item.id}.json",
                   {"model": {"type": "minecraft:model", "model": f"dofuscraft:item/{item.id}"}})
        write_json(ASSETS / "models/item" / f"{item.id}.json",
                   {"parent": "item/generated", "textures": {"layer0": f"dofuscraft:item/{item.folder}/{item.id}"}})
        if not (ASSETS / "textures/item" / item.folder / f"{item.id}.png").exists():
            print("no texture yet for", item.id)
    for set_id, (fr, en) in SETS.items():
        names["fr"][f"item_set.dofuscraft.{set_id}"] = fr
        names["en"][f"item_set.dofuscraft.{set_id}"] = en
    set_names(ASSETS / "lang/fr_fr.json", names["fr"])
    set_names(ASSETS / "lang/en_us.json", names["en"])


if __name__ == "__main__":
    main()
