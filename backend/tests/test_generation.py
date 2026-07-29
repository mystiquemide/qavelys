from io import BytesIO

from PIL import Image

import pytest

from app.generation import MAX_DECODED_IMAGE_PIXELS, _encode_for_promotion


def test_encode_for_promotion_converts_mislabeled_jpeg_to_png() -> None:
    source = BytesIO()
    Image.new("RGB", (32, 20), "blue").save(source, format="JPEG")

    promoted = _encode_for_promotion(source.getvalue(), "image/png")

    with Image.open(BytesIO(promoted)) as image:
        assert image.format == "PNG"
        assert image.size == (32, 20)


def test_encode_for_promotion_rejects_excessive_decoded_pixels(monkeypatch) -> None:
    source = BytesIO()
    Image.new("RGB", (32, 20), "blue").save(source, format="PNG")
    monkeypatch.setattr("app.generation.MAX_DECODED_IMAGE_PIXELS", 100)

    with pytest.raises(ValueError, match="pixel safety limit"):
        _encode_for_promotion(source.getvalue(), "image/png")
