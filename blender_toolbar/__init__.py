"""BlenderToolbar add-on entry points."""

bl_info = {
    "name": "BlenderToolbar",
    "description": "Customizable horizontal toolbar for Blender",
    "version": (1, 0, 11),
    "blender": (5, 2, 0),
    "category": "Interface",
}


def register():
    """Enable the add-on."""
    from . import registration

    registration.register()


def unregister():
    """Disable the add-on."""
    from . import registration

    registration.unregister()
