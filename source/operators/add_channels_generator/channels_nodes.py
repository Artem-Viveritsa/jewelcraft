# SPDX-License-Identifier: GPL-3.0-or-later


from math import pi, radians

from bpy.types import GeometryNodeTree, NodesModifier

from .. import generator_nodes


NODE_GROUP_NAME = "JewelCraft Channels Between Gemstones"
SCHEMA_KEY = "jewelcraft_channels_schema"

SOCKET_COLLECTION = "Gem Collection"
SOCKET_RATIO = "Radius Scale"
SOCKET_MAX_GAP = "Max Gap"
SOCKET_MAX_ANGLE = "Max Angle"
SOCKET_OFFSET = "Offset"
SOCKET_CURVE_RESOLUTION = "Curve Resolution"

DEFAULT_RATIO = 0.4
DEFAULT_MAX_GAP = 0.5
DEFAULT_MAX_ANGLE = radians(45.0)
DEFAULT_OFFSET = 0.0
DEFAULT_CURVE_RESOLUTION = 32

DESCRIPTION_COLLECTION = "Collection containing gem objects"

SOCKETS = (
    (SOCKET_COLLECTION, "NodeSocketCollection", None, None, None, DESCRIPTION_COLLECTION),
    generator_nodes.INTERACTIVE_SOCKET,
    (SOCKET_RATIO, "NodeSocketFloat", DEFAULT_RATIO, 0.01, 10.0, "Channel radius relative to gem radius"),
    (
        SOCKET_MAX_GAP,
        "NodeSocketFloat",
        DEFAULT_MAX_GAP,
        0.0,
        1000.0,
        "Largest distance between gem outlines for a channel to be created",
    ),
    (
        SOCKET_MAX_ANGLE,
        "NodeSocketFloat",
        DEFAULT_MAX_ANGLE,
        0.0,
        pi,
        "Largest angle between gem normals for a channel to be created",
        "ANGLE",
    ),
    (
        SOCKET_OFFSET,
        "NodeSocketFloat",
        DEFAULT_OFFSET,
        -1000.0,
        1000.0,
        "Move channel ends along the gem normal",
        "DISTANCE",
    ),
    (
        SOCKET_CURVE_RESOLUTION,
        "NodeSocketInt",
        DEFAULT_CURVE_RESOLUTION,
        3,
        128,
        "Number of segments around the channel",
    ),
)

SETTINGS_SOCKET_ATTRS = (
    (SOCKET_RATIO, "radius_scale"),
    (SOCKET_MAX_GAP, "max_gap"),
    (SOCKET_MAX_ANGLE, "max_angle"),
    (SOCKET_OFFSET, "offset"),
    (SOCKET_CURVE_RESOLUTION, "curve_resolution"),
)


def ensure_node_group() -> GeometryNodeTree:
    return generator_nodes.ensure_node_group(
        NODE_GROUP_NAME,
        SCHEMA_KEY,
        SOCKETS,
    )


def build_node_group(ng: GeometryNodeTree) -> GeometryNodeTree:
    return generator_nodes.build_node_group(ng, SCHEMA_KEY, SOCKETS)


def new_modifier(context, ob, name: str, settings) -> NodesModifier:
    values = settings_to_values(settings)
    return generator_nodes.new_modifier(context, ob, name, ensure_node_group, values)


def settings_to_values(settings) -> dict:
    return generator_nodes.settings_to_values(settings, SETTINGS_SOCKET_ATTRS)


socket_identifiers = generator_nodes.socket_identifiers
