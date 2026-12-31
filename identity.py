"""Issue one TLS server certificate. Never serialize the CA signing key."""
from datetime import datetime, timedelta, timezone
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import rsa
from mitmproxy.certs import create_ca
from run import NAMES


def issue(state):
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    leaf = state / "claude.pem"
    root = state / "fingerless-claude.crt"
    if leaf.exists() and root.exists():
        return root
    if leaf.exists() or root.exists():
        raise RuntimeError("Incomplete identity. Remove old trust before replacing it.")
    issuer, ca = create_ca("Fingerless Claude", "Fingerless Claude One-Shot CA", 3072)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "claude.ai")]))
        .issuer_name(ca.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(n) for n in NAMES]), critical=False)
        .add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(issuer.public_key()), critical=False)
        .sign(issuer, hashes.SHA256())
    )
    with leaf.open("xb") as f:
        f.write(cert.public_bytes(ser.Encoding.PEM))
        f.write(key.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption()))
    root.write_bytes(ca.public_bytes(ser.Encoding.PEM))
    return root
