"""The phone key, and the shared key a command is signed with: ECDH on P-256 between our key and the vehicle's, then
HKDF-SHA256 (no salt, empty info) to 32 bytes. docs/parallax.md
"""

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


def shared_key(phone_private_pem: str, vehicle_public_hex: str) -> bytes:
    """what signs messages from this phone key to this vehicle"""
    pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), bytes.fromhex(vehicle_public_hex))
    priv = serialization.load_pem_private_key(phone_private_pem.encode(), password=None)
    secret = priv.exchange(ec.ECDH(), pub)
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"").derive(secret)


def new_phone_key() -> tuple[str, str]:
    """-> (private PEM, public hex). The PEM is the secret; the public half goes to Rivian"""
    priv = ec.generate_private_key(ec.SECP256R1())
    pem = priv.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption()).decode()
    return pem, public_hex(pem)


def public_hex(private_pem: str) -> str:
    priv = serialization.load_pem_private_key(private_pem.encode(), password=None)
    return priv.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint).hex()
