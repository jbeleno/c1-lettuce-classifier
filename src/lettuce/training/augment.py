"""Random changes that a camera in another tray could make to the same pod."""

import torch
from torch import Tensor


def _between(low: float, high: float, shape: tuple[int, ...], like: Tensor) -> Tensor:
    return low + (high - low) * torch.rand(shape, device=like.device)


def _mirror(photos: Tensor, axis: int) -> Tensor:
    chosen = torch.randint(2, (len(photos), 1, 1, 1), device=photos.device).bool()
    return torch.where(chosen, photos.flip(axis), photos)


def _move(photos: Tensor) -> Tensor:
    """Turns up to 10 degrees, zooms up to 20 % and shifts up to 10 %."""
    count = len(photos)
    angle = _between(-0.175, 0.175, (count,), photos)
    zoom = _between(0.8, 1.2, (count,), photos)
    shift = _between(-0.1, 0.1, (count, 2), photos)
    cos, sin = zoom * angle.cos(), zoom * angle.sin()
    across = torch.stack([cos, -sin, shift[:, 0]], dim=1)
    down = torch.stack([sin, cos, shift[:, 1]], dim=1)
    grid = _grid(torch.stack([across, down], dim=1), photos)
    return torch.nn.functional.grid_sample(
        photos, grid, padding_mode="reflection", align_corners=False
    )


def _grid(moves: Tensor, photos: Tensor) -> Tensor:
    return torch.nn.functional.affine_grid(moves, list(photos.shape), align_corners=False)


def _relight(photos: Tensor) -> Tensor:
    count = len(photos)
    light = _between(0.75, 1.25, (count, 1, 1, 1), photos)
    contrast = _between(0.8, 1.2, (count, 1, 1, 1), photos)
    colour = _between(0.92, 1.08, (count, 3, 1, 1), photos)
    middle = photos.mean((1, 2, 3), keepdim=True)
    return (((photos - middle) * contrast + middle) * light * colour).clamp(0, 1)


def vary(photos: Tensor) -> Tensor:
    return _relight(_move(_mirror(_mirror(photos, 3), 2)))
