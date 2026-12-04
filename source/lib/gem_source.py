# SPDX-License-Identifier: GPL-3.0-or-later


from __future__ import annotations

from typing import NamedTuple

import bpy
from bpy.types import Collection, Depsgraph, Object
from mathutils import Matrix, Vector

_EPS = 1e-9


class SourceGem(NamedTuple):
    name: str
    object: Object
    matrix: Matrix
    dimensions: Vector
    is_instance: bool

    @property
    def location(self) -> Vector:
        return self.matrix.translation

    @property
    def normal(self) -> Vector:
        return _axis(self.matrix, 2, Vector((0.0, 0.0, 1.0)))

    @property
    def radius(self) -> float:
        return max(self.dimensions.xy) / 2.0

    @property
    def cut(self) -> str:
        return self.object["gem"].get("cut", "ROUND")

    def basis(self) -> Matrix:
        z = self.normal
        x = _axis(self.matrix, 0, Vector((1.0, 0.0, 0.0)))
        x = (x - z * x.dot(z)).normalized()

        if x.length_squared <= _EPS:
            x = z.orthogonal().normalized()

        y = z.cross(x)
        basis = Matrix((x, y, z)).transposed().to_4x4()
        basis.translation = self.location

        return basis

    def signature(self) -> str:
        matrix_values = tuple(round(value, 6) for row in self.matrix for value in row)
        dim_values = tuple(round(value, 6) for value in self.dimensions)
        return f"{self.name}:{self.cut}:{matrix_values}:{dim_values}"


def get_collection_gems(coll: Collection, depsgraph: Depsgraph | None = None) -> list[SourceGem]:
    depsgraph = depsgraph or bpy.context.evaluated_depsgraph_get()
    members = set(coll.all_objects)
    gems = [
        SourceGem(ob.name, ob, ob.matrix_world.copy(), ob.dimensions.copy(), False)
        for ob in members
        if _is_gem(ob)
    ]

    for instance in depsgraph.object_instances:
        if not instance.is_instance:
            continue

        ob = instance.instance_object

        if not _is_gem(ob) or (ob.original not in members and instance.parent.original not in members):
            continue

        matrix = instance.matrix_world.copy()
        gems.append(SourceGem(ob.name, ob.original, matrix, _instance_dimensions(ob, matrix), True))

    gems.sort(key=lambda gem: (gem.name, gem.is_instance, tuple(round(value, 6) for value in gem.location)))

    return gems


def _is_gem(ob: Object) -> bool:
    return ob.type == "MESH" and "gem" in ob


def _instance_dimensions(ob: Object, matrix: Matrix) -> Vector:
    axes = zip(*ob.bound_box)
    return Vector((max(values) - min(values)) * abs(scale) for values, scale in zip(axes, matrix.to_scale()))


def _axis(matrix: Matrix, index: int, fallback: Vector) -> Vector:
    axis = matrix.to_3x3().col[index].copy()

    if axis.length_squared <= _EPS:
        return fallback

    return axis.normalized()
