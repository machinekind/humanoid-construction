"""Rigid changes of coordinates between the supplier and working documents."""

import FreeCAD as App


def source_frame(part):
    """Placement of the source axes in the part, in millimetres.

    A source point becomes SourceFrame * point in the editable model.
    A link that must reproduce the source pose needs the inverse on the
    right. Shared library parts can also have a separate mating offset.
    """
    return getattr(part, "SourceFrame", App.Placement())


def in_source_frame(shape, part):
    # Only change the location. A deep copy can change the tolerances of
    # imported edges and make a valid wire fail the original shape check.
    return shape.transformed(source_frame(part).inverse().toMatrix())


def fit_model(view):
    """Look from the front left with the vertical axis upright."""
    # setCameraOrientation animates the transition. A save during that
    # animation would persist an intermediate camera angle.
    rotation = App.Rotation(App.Vector(), App.Vector(0, 0, 1), App.Vector(1, 1, 0.82), "ZYX")
    view.getCameraNode().orientation.setValue(*rotation.Q)
    view.fitAll()
