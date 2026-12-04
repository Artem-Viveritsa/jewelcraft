# SPDX-License-Identifier: GPL-3.0-or-later


from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from math import cos, sin, tau

from bpy.types import Collection, Depsgraph, Object
from mathutils import Vector

from ...lib import gem_source
from .. import generator_mesh
from . import channels_nodes

PROP_SOURCE_COLLECTION = "jewelcraft_channels_source_collection"
PROP_SIGNATURE = "jewelcraft_channels_signature"

_EPS = 1e-9
_MAX_CONNECTIONS = 8192

_UPDATE_STATE = {}


@dataclass(slots=True)
class _ChannelSettings:
    radius_scale: float = channels_nodes.DEFAULT_RATIO
    max_gap: float = channels_nodes.DEFAULT_MAX_GAP
    offset: float = channels_nodes.DEFAULT_OFFSET
    curve_resolution: int = channels_nodes.DEFAULT_CURVE_RESOLUTION
    max_angle: float = channels_nodes.DEFAULT_MAX_ANGLE


def create_object(
    context,
    coll: Collection,
    source_coll: Collection,
    ratio: float = channels_nodes.DEFAULT_RATIO,
    max_gap: float = channels_nodes.DEFAULT_MAX_GAP,
    offset: float = channels_nodes.DEFAULT_OFFSET,
    curve_resolution: int = channels_nodes.DEFAULT_CURVE_RESOLUTION,
    max_angle: float = channels_nodes.DEFAULT_MAX_ANGLE,
) -> Object:
    ob = generator_mesh.create_object(
        context,
        coll,
        source_coll,
        "Channels Generator",
        "Channels",
        PROP_SOURCE_COLLECTION,
    )
    settings = _ChannelSettings(ratio, max_gap, offset, curve_resolution, max_angle)
    channels_nodes.new_modifier(context, ob, "Channels Generator", settings)

    handler_add()
    update_object(ob)

    return generator_mesh.select_object(context, ob)


def handler_add() -> None:
    generator_mesh.handler_add(channels_auto_update)


def handler_del() -> None:
    generator_mesh.handler_del(channels_auto_update)


def channels_auto_update(scene, depsgraph: Depsgraph) -> None:
    generator_mesh.auto_update(
        scene,
        depsgraph,
        PROP_SOURCE_COLLECTION,
        update_object,
        handler_del,
        _UPDATE_STATE,
    )


def update_object(ob: Object, depsgraph: Depsgraph | None = None, force: bool = False) -> None:
    modifier_values = _modifier_values(ob)

    if not generator_mesh.is_update_allowed(modifier_values, force):
        return

    source_coll = modifier_values["source_coll"]

    if source_coll is None:
        generator_mesh.clear_mesh(ob, PROP_SIGNATURE)
        return

    ob[PROP_SOURCE_COLLECTION] = source_coll.name

    gems = gem_source.get_collection_gems(source_coll, depsgraph)
    signature = _signature(ob, gems, modifier_values)

    if ob.get(PROP_SIGNATURE) == signature:
        return

    mesh_data = _build_channels_mesh(
        gems,
        modifier_values["Radius Scale"],
        modifier_values["Max Gap"],
        modifier_values["Max Angle"],
        modifier_values["Offset"],
        modifier_values["Curve Resolution"],
    )

    ob.data.clear_geometry()
    ob.data.from_pydata(*mesh_data)
    ob.data.update()
    ob[PROP_SIGNATURE] = signature


def _build_channels_mesh(
    gems: list[gem_source.SourceGem],
    radius_scale: float,
    max_gap: float,
    max_angle: float,
    offset: float,
    curve_resolution: int,
):
    verts = []
    faces = []
    resolution = max(3, int(curve_resolution))
    connection_count = 0

    for first, second in combinations(gems, 2):
        if first.radius <= _EPS or second.radius <= _EPS:
            continue

        distance = (first.location - second.location).length

        if distance > first.radius + second.radius + max_gap:
            continue

        if first.normal.angle(second.normal, 0.0) > max_angle + _EPS:
            continue

        first_point = first.location + first.normal * offset
        second_point = second.location + second.normal * offset
        first_channel_radius = first.radius * radius_scale
        second_channel_radius = second.radius * radius_scale

        if first_channel_radius <= _EPS or second_channel_radius <= _EPS:
            continue

        _append_channel(
            verts,
            faces,
            first_point,
            second_point,
            first_channel_radius,
            second_channel_radius,
            resolution,
        )

        connection_count += 1

        if connection_count > _MAX_CONNECTIONS:
            raise ValueError(
                "Too many channel connections found. Reduce Max Gap or collection size"
            )

    return verts, [], faces


def _append_channel(
    verts: list[Vector],
    faces: list[tuple[int, ...]],
    first_point: Vector,
    second_point: Vector,
    first_radius: float,
    second_radius: float,
    resolution: int,
) -> None:
    axis = second_point - first_point

    if axis.length_squared <= _EPS:
        return

    axis.normalize()
    normal, bitangent = _circle_basis(axis)
    first_start = len(verts)
    second_start = first_start + resolution

    ring_dirs = []

    for i in range(resolution):
        angle = tau * i / resolution
        ring_dirs.append(normal * cos(angle) + bitangent * sin(angle))

    verts.extend(first_point + direction * first_radius for direction in ring_dirs)
    verts.extend(second_point + direction * second_radius for direction in ring_dirs)

    for i in range(resolution):
        j = (i + 1) % resolution
        faces.append((first_start + i, first_start + j, second_start + j, second_start + i))

    faces.append(tuple(reversed(range(first_start, first_start + resolution))))
    faces.append(tuple(range(second_start, second_start + resolution)))


def _circle_basis(axis: Vector) -> tuple[Vector, Vector]:
    reference = Vector((0.0, 0.0, 1.0))

    if abs(axis.dot(reference)) > 0.999:
        reference = Vector((1.0, 0.0, 0.0))

    normal = axis.cross(reference)
    normal.normalize()
    bitangent = axis.cross(normal)
    bitangent.normalize()

    return normal, bitangent


def _modifier_values(ob: Object) -> dict:
    source_coll = generator_mesh.source_collection(ob, PROP_SOURCE_COLLECTION)
    values = _default_modifier_values()
    generator_mesh.apply_modifier_socket_values(
        values,
        generator_mesh.modifier(ob, channels_nodes),
        channels_nodes,
    )
    values["source_coll"] = source_coll
    return values


def _default_modifier_values() -> dict:
    return channels_nodes.settings_to_values(_ChannelSettings())


def _signature(generator: Object, gems: list[gem_source.SourceGem], modifier_values: dict) -> str:
    parts = generator_mesh.signature_parts(generator, modifier_values, PROP_SOURCE_COLLECTION)
    parts.extend(gem.signature() for gem in gems)
    return "|".join(parts)
