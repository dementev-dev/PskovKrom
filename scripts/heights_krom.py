"""heights_krom.py — создание и обновление рельефа в L_Krom через LandscapeEditorSubsystem UE 5.9.

После terrain_krom.py запустить python scripts/ue_run.py scripts/heights_krom.py.
Проверяем объединённую карту высот после импорта, включая границы всех прокси.
"""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import krom_geo as geo  # noqa: E402

LEVEL = "/Game/Krom/Maps/L_Krom"
SRC = Path(geo.REPO) / "build/terrain/heightmap_L_Krom.r16"
SIZE = 2017
PROXIES = 64


def landscape(sub, actors):
    lands = list(sub.get_landscapes())
    if not lands:
        if any(isinstance(a, unreal.LandscapeStreamingProxy) for a in actors.get_all_level_actors()):
            raise RuntimeError("есть прокси без Landscape — проверьте загрузку уровня")
        # Центр у собора. По каждой оси 16 компонентов × 2 секции × 63 квадрата + 1 вершина.
        land = sub.create_landscape(unreal.Vector(), unreal.Rotator(), unreal.Vector(100, 100, 100),
                                    unreal.IntPoint(16, 16), 2, 63, None, 2)
        unreal.log("[heights_krom] создан Landscape")
        return land
    if len(lands) != 1:
        raise RuntimeError(f"ожидается один Landscape, найдено {len(lands)}")
    return lands[0]


def main():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != LEVEL:
        raise RuntimeError(f"откройте {LEVEL} перед импортом высот")
    if not SRC.is_file() or SRC.stat().st_size != SIZE * SIZE * 2:
        raise RuntimeError(f"нужен {SRC} размером {SIZE} × {SIZE} — сначала terrain_krom.py")
    saving = unreal.EditorLoadingAndSavingUtils
    dirty = list(saving.get_dirty_map_packages()) + list(saving.get_dirty_content_packages())
    if dirty:
        raise RuntimeError(f"сначала сохраните изменения уровня и ассетов: {dirty[0].get_name()}")
    sub = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    land = landscape(sub, actors)
    proxies = [a for a in actors.get_all_level_actors() if isinstance(a, unreal.LandscapeStreamingProxy)]
    if len(proxies) != PROXIES:
        raise RuntimeError(f"загружено {len(proxies)} прокси из {PROXIES} — сначала level_krom.py (LoadAll)")
    size = sub.get_landscape_resolution(land)
    if (size.x, size.y) != (SIZE, SIZE):
        raise RuntimeError(f"неверное разрешение Landscape: {size}")
    if (land.get_actor_location() != unreal.Vector(-100800, -100800, 0)
            or land.get_actor_scale3d() != unreal.Vector(100, 100, 100)
            or land.get_actor_rotation() != unreal.Rotator()):
        raise RuntimeError("проверьте начало координат и масштаб Landscape")

    # Пустое имя при выгрузке — все слои вместе. UE завершает пересчёт перед чтением.
    with TemporaryDirectory(dir=SRC.parent) as tmp:
        check = Path(tmp) / "check.r16"
        expected = SRC.read_bytes()
        sub.export_heightmap_to_file(land, "", str(check))
        if check.read_bytes() != expected:
            sub.import_heightmap_from_file(land, "Layer", str(SRC))
            check = Path(tmp) / "after.r16"
            sub.export_heightmap_to_file(land, "", str(check))
            if check.read_bytes() != expected:
                raise RuntimeError("высоты после импорта отличаются от исходных, уровень не сохранён")
            unreal.log("[heights_krom] высоты обновлены")

    # D-042: в отдельном процессе рендера дальние прокси иначе исчезают.
    for actor in [land, *proxies]:
        if actor.get_editor_property("is_spatially_loaded"):
            actor.set_editor_property("is_spatially_loaded", False)
    if not saving.save_dirty_packages(True, True):
        raise RuntimeError("не удалось сохранить пакеты")
    unreal.log(f"[heights_krom] done: {SIZE * SIZE} точек совпали, прокси {len(proxies)}")


if __name__ == "__main__":
    main()
