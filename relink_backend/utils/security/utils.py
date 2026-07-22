import os

from cryptography.fernet import Fernet
from dotenv import load_dotenv


def write_secret_credential_encryption_key_to_os():
    project_root = os.getcwd()
    env_path = os.path.join(project_root, "development.env")
    load_dotenv(dotenv_path=env_path)

    return True if os.environ.get("SECRET_CREDENTIAL_ENCRYPTION_KEY") else False


def get_secret_credential_encryption_key():
    if not os.environ.get("SECRET_CREDENTIAL_ENCRYPTION_KEY") and not write_secret_credential_encryption_key_to_os():
        assert False, "Environment variable 'SECRET_CREDENTIAL_ENCRYPTION_KEY' is not set."

    return os.environ["SECRET_CREDENTIAL_ENCRYPTION_KEY"]


def encrypt_secret_credential(text, encryption_key=None):
    encryption_key = encryption_key or get_secret_credential_encryption_key()
    f = Fernet(encryption_key.encode("utf-8"))
    return f.encrypt(text.encode("utf-8")).decode("utf-8")


def decrypt_secret_credential(encrypted_text, encryption_key=None):
    encryption_key = encryption_key or get_secret_credential_encryption_key()
    f = Fernet(encryption_key.encode("utf-8"))
    return f.decrypt(encrypted_text.encode("utf-8")).decode("utf-8")
