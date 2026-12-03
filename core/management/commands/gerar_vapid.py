import base64

from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from django.core.management.base import BaseCommand
from py_vapid import Vapid


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


class Command(BaseCommand):
    help = "Gera o par de chaves VAPID para colar no .env."

    def handle(self, *args, **kw):
        v = Vapid()
        v.generate_keys()
        priv = v.private_key.private_numbers().private_value.to_bytes(32, "big")
        pub = v.public_key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
        self.stdout.write(f"VAPID_PUBLIC_KEY={b64(pub)}\nVAPID_PRIVATE_KEY={b64(priv)}")
