"""Photo checks: type, empty file, 2 MB limit, storage failure. Object storage is mocked."""
import pytest

from app.services import photo_service
from tests.builders import MB, photo


@pytest.fixture
def storage(mocker):
    repo = mocker.patch.object(photo_service, "ImageRepository").return_value
    repo.putImageByURL.side_effect = lambda data, content_type, key: (key, None)
    return repo


@pytest.mark.parametrize("size, filename, error", [
    (100, "me.gif", "Photo must be PNG, JPG or WEBP."),
    (0, "me.png", "Photo file is empty."),
    (2 * MB + 1, "me.png", "Photo is too large (max 2 MB)."),
])
def test_bad_photo_is_rejected_and_not_stored(storage, size, filename, error):
    assert photo_service.save_photo(photo(size, filename)) == (None, error)
    storage.putImageByURL.assert_not_called()


def test_2mb_png_is_stored(storage):
    key, err = photo_service.save_photo(photo(2 * MB))

    assert err is None
    assert key.startswith("photos/") and key.endswith(".png")
    data, content_type, _ = storage.putImageByURL.call_args.args
    assert (len(data), content_type) == (2 * MB, "image/png")


def test_storage_failure_gives_a_friendly_error(storage):
    storage.putImageByURL.side_effect = RuntimeError("storage down")

    assert photo_service.save_photo(photo(10)) == (None, "Photo upload failed. Try again later.")
