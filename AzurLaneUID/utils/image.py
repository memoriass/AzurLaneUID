from pathlib import Path

from PIL import Image

TEXT_PATH = Path(__file__).parent.parent / 'aluid_help' / 'texture2d'


def get_footer():
    return Image.open(TEXT_PATH / 'footer.png')
