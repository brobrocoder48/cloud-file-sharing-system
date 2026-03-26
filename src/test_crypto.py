import os
from crypto_utils import (
    generate_rsa_key_pair, generate_aes_key, encrypt_file_data, 
    decrypt_file_data, encrypt_aes_key_with_rsa, decrypt_aes_key_with_rsa
)

def test_encryption_flow():
    print("Testing RSA Key Pair Generation...")
    priv_pem, pub_pem = generate_rsa_key_pair()
    
    print("Testing AES Key Generation...")
    aes_key = generate_aes_key()
    
    print("Testing File Data Encryption/Decryption...")
    sample_data = b"Hello, World! This is secret data."
    ciphertext, iv = encrypt_file_data(sample_data, aes_key)
    decrypted_data = decrypt_file_data(ciphertext, aes_key, iv)
    assert decrypted_data == sample_data, "Data decryption failed!"
    print("✓ Data encryption/decryption successful.")
    
    print("Testing AES Key Encryption/Decryption with RSA...")
    encrypted_aes_key = encrypt_aes_key_with_rsa(aes_key, pub_pem)
    decrypted_aes_key = decrypt_aes_key_with_rsa(encrypted_aes_key, priv_pem)
    assert decrypted_aes_key == aes_key, "AES Key decryption failed!"
    print("✓ AES Key encryption/decryption successful.")
    
if __name__ == "__main__":
    test_encryption_flow()
    print("\nAll crypto tests passed successfully!")
