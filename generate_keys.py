import streamlit_authenticator as stauth

# Daftar password yang ingin di-hash
passwords_to_hash = ["password_anda_1", "password_anda_2"]

# Buat objek Authenticate sementara (argumennya tidak penting untuk hashing)
# Metode hashing sekarang adalah bagian dari objek ini
authenticator = stauth.Authenticate(dict(), '', '')

# Lakukan hashing menggunakan metode .hash_password() dari objek tersebut
hashed_passwords = authenticator.hash_password(passwords_to_hash)

print("Hashed passwords:")
print(hashed_passwords)