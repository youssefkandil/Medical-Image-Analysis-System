"""Move selected pixels over a background with their original footprint cleared."""

from dataclasses import dataclass, replace

import numpy as np

from algorithms.transformations import (
    applyMatrixToImage, transformPoint, translationMatrix,
)


@dataclass(frozen=True)
class SelectionLayer:
    base: np.ndarray
    patch: np.ndarray
    matrix: np.ndarray

    @classmethod
    def extract(cls, image, mask, bounds, background):
        x0, y0, x1, y1 = bounds
        crop = np.s_[y0:y1 + 1, x0:x1 + 1]
        patch = np.dstack((image[crop], mask[crop].astype(np.uint8)))
        base = image.copy()
        base[mask] = background
        return cls(base, patch, translationMatrix(x0, y0))

    @property
    def center(self):
        height, width = self.patch.shape[:2]
        return transformPoint((width - 1) / 2, (height - 1) / 2, self.matrix)

    def transform(self, matrix):
        pose = matrix @ self.matrix
        height, width = self.base.shape[:2]
        rgba = applyMatrixToImage(
            self.patch, pose, background=0, output_size=(width, height),
        )
        visible = rgba[:, :, 3] != 0
        output = self.base.copy()
        output[visible] = rgba[:, :, :3][visible]
        return output, visible, replace(self, matrix=pose)
