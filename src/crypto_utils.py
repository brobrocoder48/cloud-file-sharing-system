import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization

def generate_rsa_key_pair():
    """Generates an RSA 2048-bit key pair."""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    public_key = private_key.public_key()
    
    # Serialize to PEM
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    return private_pem, public_pem

def generate_aes_key():
    """Generates a random 256-bit (32 byte) AES key."""
    return AESGCM.generate_key(bit_length=256)

def encrypt_file_data(data: bytes, aes_key: bytes) -> tuple[bytes, bytes]:
    """Encrypts file data using AES-GCM-256. Returns (ciphertext, iv)."""
    aesgcm = AESGCM(aes_key)
    iv = os.urandom(12)  # Standard 96-bit nonce
    ciphertext = aesgcm.encrypt(iv, data, None)
    return ciphertext, iv

def decrypt_file_data(ciphertext: bytes, aes_key: bytes, iv: bytes) -> bytes:
    """Decrypts AES-GCM-256 ciphertext."""
    aesgcm = AESGCM(aes_key)
    return aesgcm.decrypt(iv, ciphertext, None)

def encrypt_aes_key_with_rsa(aes_key: bytes, public_pem: bytes) -> bytes:
    """Encrypts the AES key using an RSA public key."""
    public_key = serialization.load_pem_public_key(public_pem)
    
    encrypted_key = public_key.encrypt(
        aes_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return encrypted_key

def decrypt_aes_key_with_rsa(encrypted_aes_key: bytes, private_pem: bytes) -> bytes:
    """Decrypts the AES key using an RSA private key."""
    private_key = serialization.load_pem_private_key(private_pem, password=None)
    
    decrypted_key = private_key.decrypt(
        encrypted_aes_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return decrypted_key
