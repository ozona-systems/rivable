"""The key a Parallax command is signed with: ECDH on P-256 between your enrolled phone key and the vehicle's public
key, then HKDF-SHA256 (empty info) to 32 bytes. The result is the HMAC key protocol.envelope() uses.

Enroll the phone key once through the Rivian account (the same keypair the app enrolls); its private PEM is yours to
keep. The vehicle's public key and your identity id come from the account (getUserInfo / vas): vehiclePublicKey,
vasVehicleId, and the enrolled identityId. Account login itself is out of scope here — pair with rivian-python-client.
"""

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


def shared_key(phone_private_pem: str, vehicle_public_hex: str) -> bytes:
    """the 32-byte HMAC key for this phone key and this vehicle."""
    pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), bytes.fromhex(vehicle_public_hex))
    priv = serialization.load_pem_private_key(phone_private_pem.encode(), password=None)
    secret = priv.exchange(ec.ECDH(), pub)
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"").derive(secret)


def new_phone_key() -> tuple[str, str]:
    """a fresh P-256 keypair to enroll -> (private PEM, public point hex). Enroll the public hex as a phone key on
    your account; keep the private PEM."""
    priv = ec.generate_private_key(ec.SECP256R1())
    pem = priv.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption()).decode()
    pub = priv.public_key().public_bytes(serialization.Encoding.X962,
                                         serialization.PublicFormat.UncompressedPoint).hex()
    return pem, pub
