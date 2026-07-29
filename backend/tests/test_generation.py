from io import BytesIO

from PIL import Image

from app.generation import _encode_for_promotion


def test_encode_for_promotion_converts_mislabeled_jpeg_to_png() -> None:
    source = BytesIO()
    Image.new("RGB", (32, 20), "blue").save(source, format="JPEG")

    promoted = _encode_for_promotion(source.getvalue(), "image/png")

    with Image.open(BytesIO(promoted)) as image:
        assert image.format == "PNG"
        assert image.size == (32, 20)
