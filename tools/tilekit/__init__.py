"""Tile kit: what a tileset's own tiles draw, for restyling them in place. Nothing is read on import."""

PARTS = ('block', 'grid', 'area', 'shared')  # the parts of a review (review.plan)
# A tile model is named in 15 characters at most, one short of a resref's 16: the Toolset (v89.8193.37) saving an edited area
# turned every tile whose model's name was 16 characters long into another tile (the Motorpool Garage's six, ek_gr_garage_t00
# and on, each saved as tile 512; SRN_SPRAWLER, 2026-12-02). Its walkmesh has the model's name, so it is held to the same.
TILE_MODEL = 15


def require(condition, message):
    if not condition:
        raise ValueError(message)
