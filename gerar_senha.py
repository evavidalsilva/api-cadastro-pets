
import bcrypt
from getpass import getpass

senha = getpass("Digite a nova senha: ")

senha_hash = bcrypt.hashpw(
    senha.encode("utf-8"),
    bcrypt.gensalt()
)

print("\nHash gerado:")
print(senha_hash.decode("utf-8"))
