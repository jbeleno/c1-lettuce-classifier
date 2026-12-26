from dataclasses import replace

from lettuce.model import HERE, Reader, reader


def test_it_is_sure_from_the_limit_of_its_settings(tray_photo):
    published = reader()
    (answer,) = published.read([tray_photo])
    for limit, sure in ((answer.confidence, True), (answer.confidence + 1e-6, False)):
        settings = replace(published.settings, sure_from=limit)
        assert Reader(HERE / "model.onnx", settings).read([tray_photo])[0].sure is sure
