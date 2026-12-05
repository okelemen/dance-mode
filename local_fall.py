"""Keep each cut fragment near its own cut instead of remapping it to a heap.

This is intentionally independent of Blender so the spatial rule can be
checked before spending time on a cloud render.
"""

import numpy as np


def local_landing(p0, release, cut_plane, board_z, half_size, board_half, rng):
    """Return a local landing point for every source fragment.

    The lateral displacement is bounded by the fragment width and its drop
    height.  Cut fragments may settle a little but cannot travel to another
    part of the board or jump across the still intact object.
    """
    p0 = np.asarray(p0, dtype=np.float64)
    release = np.asarray(release, dtype=np.float64)
    cut_plane = np.asarray(cut_plane, dtype=np.float64)
    if p0.ndim != 2 or p0.shape[1] != 3 or len(release) != len(p0) or len(cut_plane) != len(p0):
        raise ValueError("Source, release and cut-plane arrays must describe the same fragments")
    hx, hy, hz = map(float, half_size)
    n = len(p0)
    height = np.maximum(p0[:, 2] - board_z, 0.0)
    max_shift = np.minimum(0.14, 0.07 + 0.20 * max(2 * hx, 2 * hy) + 0.03 * height)
    radius = max_shift * np.sqrt(rng.random(n))
    angle = rng.uniform(-np.pi, np.pi, n)
    target = p0.copy()
    target[:, 0] += radius * np.cos(angle)
    target[:, 1] += radius * np.sin(angle)
    # The released piece stays on the cut side; it does not slide across the
    # remaining solid material. Allow its own half-width at the cut plane.
    target[:, 0] = np.minimum(target[:, 0], np.maximum(p0[:, 0], cut_plane + hx))
    bx, by = board_half
    target[:, 0] = np.clip(target[:, 0], -bx + hx, bx - hx)
    target[:, 1] = np.clip(target[:, 1], -by + hy, by - hy)

    # Neighbouring landing cells can collect a small local pile, but there is
    # no global slot list or cross-board remapping. The source point remains
    # the animation origin and the bound above applies to every fragment.
    sx, sy = 2 * hx * 0.98, 2 * hy * 0.98
    ix = np.floor((target[:, 0] + bx) / sx).astype(np.int64)
    iy = np.floor((target[:, 1] + by) / sy).astype(np.int64)
    order = np.lexsort((release, p0[:, 2], iy, ix))
    same = (ix[order[1:]] == ix[order[:-1]]) & (iy[order[1:]] == iy[order[:-1]])
    starts = np.zeros(n, dtype=np.int64)
    if n > 1:
        starts[1:] = np.where(same, 0, np.arange(1, n))
    rank = np.empty(n, dtype=np.int64)
    rank[order] = np.arange(n) - np.maximum.accumulate(starts)
    # Dense chips settle into a low local heap. Full source-layer spacing made
    # narrow vertical towers that looked as if the object were still standing.
    target[:, 2] = board_z + hz * 0.94 + rank * 2 * hz * 0.42
    target[:, 2] = np.minimum(target[:, 2], p0[:, 2])
    lateral = np.linalg.norm(target[:, :2] - p0[:, :2], axis=1)
    if np.any(lateral > max_shift + 1e-6):
        raise AssertionError("Fragment moved farther than its local landing radius")
    return target, max_shift
