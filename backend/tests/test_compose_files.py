import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def images(folder):
    compose = (ROOT / folder / "docker-compose.yml").read_text()
    return re.sub(r"\$\{REGISTRY[^}]*\}", "REGISTRY", "\n".join(re.findall(r"image: (.+)", compose)))


def test_server_pulls_the_images_that_ci_pushes():
    assert images("deploy") == images("local")


def test_server_nginx_config_keeps_everything_in_the_image_one():
    image = (ROOT / "frontend" / "nginx.conf").read_text().rstrip().removesuffix("}")
    assert (ROOT / "deploy" / "nginx.conf").read_text().startswith(image)
