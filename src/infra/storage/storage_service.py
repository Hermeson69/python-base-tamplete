import asyncio
from dataclasses import dataclass
from io import BytesIO
import time
from typing import Optional

from PIL import Image, ImageOps


@dataclass
class ProcessedImages:
    large: bytes
    content_type: str = "image/webp"


@dataclass
class ImageSize:
    width: int
    height: int


@dataclass
class ImageDimensions:
    large: ImageSize = ImageSize(width=512, height=512)


class ImageService:
    @staticmethod
    def _process_avatar_sync(buffer: bytes, dimensions: ImageDimensions) -> ProcessedImages:
        with Image.open(BytesIO(buffer)) as img:
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA")

            resized = ImageOps.fit(
                img,
                (dimensions.large.width, dimensions.large.height),
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.5),
            )

            output = BytesIO()
            resized.save(output, format="WEBP", quality=85)
            return ProcessedImages(large=output.getvalue(), content_type="image/webp")

    async def process_avatar(
        self,
        buffer: bytes,
        dimensions: Optional[ImageDimensions] = None,
    ) -> ProcessedImages:
        dims = dimensions or ImageDimensions()
        return await asyncio.to_thread(self._process_avatar_sync, buffer, dims)

    @staticmethod
    def generate_avatar_keys(user_public_id: str) -> dict[str, str]:
        timestamp = int(time.time() * 1000)
        return {
            "large": f"images/{user_public_id}/{timestamp}-lg.webp",
        }


image_service = ImageService()