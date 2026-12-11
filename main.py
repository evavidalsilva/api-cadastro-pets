
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from database import conectar
import bcrypt
import secrets
from datetime import datetime, timedelta
from schemas import LoginRequest, TutorCreate, TutorUpdate, PetCreate, PetUpdate


app = FastAPI(
    title="PetBluey - API de Cadastro de Pets",
    version="1.0.0",
    description="API para gerenciamento de tutores e pets da clínica PetBluey"
)

# Configuração da autenticação por token
security = HTTPBearer(auto_error=False)


def verificar_token(
    credenciais: HTTPAuthorizationCredentials = Depends(security)
):
    conexao = None
    cursor = None

    try:
        # Verifica se o usuário enviou um token
        if credenciais is None:
            raise HTTPException(
                status_code=401,
                detail="Token não informado."
            )

        token = credenciais.credentials

        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute(
            """
            SELECT Usuario_id, Expira_em
            FROM TOKENS
            WHERE Token__UNIQUE_ = %s
            """,
            (token,)
        )

        registro = cursor.fetchone()

       # Verifica se o token existe

        if not registro:
            raise HTTPException(
                status_code=401,
                detail="Token inválido."
            )

        # Verifica se o token expirou
        if registro["Expira_em"] <= datetime.now():
            raise HTTPException(
                status_code=401,
                detail="Token expirado."
            )

        # Retorna o ID do usuário autenticado
        return registro["Usuario_id"]

    except HTTPException:
        raise

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao verificar token: {str(erro)}"
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()

# ROTA INICIAL


@app.get("/")
def inicio():
    return {
        "mensagem": "API Cadastro de Pets funcionando!"
    }



# TESTE DE CONEXAO COM BANCO



@app.get("/teste-banco")
def testar_banco():
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute("SELECT DATABASE() AS banco")
        resultado = cursor.fetchone()

        return {
            "mensagem": "Conexão com MySQL realizada com sucesso!",
            "banco": resultado["banco"]
        }

    except Exception as erro:
        raise HTTPException(status_code=500, detail=str(erro))

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()



# LISTAR TODOS OS TUTORES


@app.get("/tutores")
def listar_tutores():
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute("SELECT * FROM tutores")
        tutores = cursor.fetchall()

        return {
            "total": len(tutores),
            "tutores": tutores
        }

    except Exception as erro:
        raise HTTPException(status_code=500, detail=str(erro))

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()



# CONSULTAR UM TUTOR PELO ID

@app.get("/tutores/{tutor_id}")
def consultar_tutor(tutor_id: int):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute(
            "SELECT * FROM tutores WHERE Tutor_id = %s",
            (tutor_id,)
        )

        tutor = cursor.fetchone()

        if tutor is None:
            raise HTTPException(
                status_code=404,
                detail="Tutor não encontrado."
            )

        return tutor

    except HTTPException:
        raise

    except Exception as erro:
        raise HTTPException(status_code=500, detail=str(erro))

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()


@app.post("/login")
def login(dados: LoginRequest):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute(
            """
            SELECT Usuario_id, Senha_hash
            FROM USUARIOS
            WHERE Email_UNIQUE_ = %s
            """,
            (dados.email,)
        )

        usuario = cursor.fetchone()

        if not usuario:
            raise HTTPException(
                status_code=401,
                detail="E-mail ou senha incorretos."
            )

        senha_correta = bcrypt.checkpw(
            dados.senha.encode("utf-8"),
            usuario["Senha_hash"].encode("utf-8")
        )

        if not senha_correta:
            raise HTTPException(
                status_code=401,
                detail="E-mail ou senha incorretos."
            )

        token = secrets.token_hex(32)
        expiracao = datetime.now() + timedelta(hours=2)

        cursor.execute(
            """
            INSERT INTO TOKENS (Usuario_id, Token__UNIQUE_, Expira_em)
            VALUES (%s, %s, %s)
            """,
            (usuario["Usuario_id"], token, expiracao)
        )

        conexao.commit()

        return {
            "token": token,
            "tipo": "Bearer",
            "expira_em": expiracao.isoformat()
        }

    except HTTPException:
        raise

    except Exception as erro:
        raise HTTPException(status_code=500, detail=str(erro))

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()


@app.post("/tutores")
def cadastrar_tutor(
    tutor: TutorCreate,
    usuario_id: int = Depends(verificar_token)
):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute(
            """
            INSERT INTO TUTORES (Nome, Telefone, Email)
            VALUES (%s, %s, %s)
            """,
            (tutor.nome, tutor.telefone, tutor.email)
        )

        conexao.commit()

        return {
            "mensagem": "Tutor cadastrado com sucesso!",
            "tutor_id": cursor.lastrowid
        }

    except Exception as erro:
        conexao.rollback()
        raise HTTPException(status_code=500, detail=str(erro))

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()



# ATUALIZAR DADOS DE UM TUTOR

@app.put("/tutores/{tutor_id}")
def atualizar_tutor(
    tutor_id: int,
    tutor: TutorUpdate,
    usuario_id: int = Depends(verificar_token)
):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        # Verifica se o tutor existe
        cursor.execute(
            "SELECT Tutor_id FROM TUTORES WHERE Tutor_id = %s",
            (tutor_id,)
        )

        registro = cursor.fetchone()

        if not registro:
            raise HTTPException(
                status_code=404,
                detail="Tutor não encontrado."
            )

        # Atualiza 

        cursor.execute(
            """
            UPDATE TUTORES
            SET Nome = %s, Telefone = %s, Email = %s
            WHERE Tutor_id = %s
            """,
            (tutor.nome, tutor.telefone, tutor.email, tutor_id)
        )

        conexao.commit()

        return {
            "mensagem": "Tutor atualizado com sucesso!",
            "tutor_id": tutor_id
        }

    except HTTPException:
        raise

    except Exception as erro:
        if conexao:
            conexao.rollback()
        raise HTTPException(status_code=500, detail=str(erro))

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()



# EXCLUIR UM TUTOR

@app.delete("/tutores/{tutor_id}")
def excluir_tutor(
    tutor_id: int,
    usuario_id: int = Depends(verificar_token)
):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        # Verifica se o tutor existe
        cursor.execute(
            "SELECT Tutor_id FROM TUTORES WHERE Tutor_id = %s",
            (tutor_id,)
        )

        registro = cursor.fetchone()

        if not registro:
            raise HTTPException(
                status_code=404,
                detail="Tutor não encontrado."
            )



        # Verifica se existem pets vinculados ao tutor
        cursor.execute(
            "SELECT COUNT(*) AS total FROM PETS WHERE Tutor_id = %s",
            (tutor_id,)
        )

        resultado = cursor.fetchone()

        if resultado["total"] > 0:
            raise HTTPException(
                status_code=409,
                detail="Não é possível excluir este tutor porque existem pets vinculados a ele."
            )



        # Exclui o tutor
        cursor.execute(
            "DELETE FROM TUTORES WHERE Tutor_id = %s",
            (tutor_id,)
        )

        conexao.commit()

        return {
            "mensagem": "Tutor excluído com sucesso!",
            "tutor_id": tutor_id
        }

    except HTTPException:
        raise

    except Exception as erro:
        if conexao:
            conexao.rollback()
        raise HTTPException(status_code=500, detail=str(erro))

    finally:
        if cursor:
            cursor.close()
        if conexao:
            conexao.close()


@app.post("/pets")
def cadastrar_pet(
    pet: PetCreate,
    usuario_id: int = Depends(verificar_token)
):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        # Verifica se o tutor existe
        cursor.execute(
            "SELECT Tutor_id FROM TUTORES WHERE Tutor_id = %s",
            (pet.tutor_id,)
        )

        tutor = cursor.fetchone()

        if not tutor:
            raise HTTPException(
                status_code=404,
                detail="Tutor não encontrado."
            )

        # Cadastra o pet
        cursor.execute(
            """
            INSERT INTO PETS
            (Nome, Especie, Raca, Data_nascimento, Peso_kg, Tutor_id)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                pet.nome,
                pet.especie,
                pet.raca,
                pet.data_nascimento,
                pet.peso_kg,
                pet.tutor_id
            )
        )

        pet_id = cursor.lastrowid
        conexao.commit()

        return {
            "mensagem": "Pet cadastrado com sucesso!",
            "pet_id": pet_id
        }

    except HTTPException:
        raise

    except Exception as erro:
        if conexao:
            conexao.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(erro)
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()



@app.get("/pets")
def listar_pets(
    usuario_id: int = Depends(verificar_token)
):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute("""
            SELECT
                Pets_id,
                Nome,
                Especie,
                Raca,
                Data_nascimento,
                Peso_kg,
                Tutor_id
            FROM PETS
            ORDER BY Pets_id
        """)

        pets = cursor.fetchall()

        return pets

    except Exception as erro:
        raise HTTPException(status_code=500, detail=str(erro))

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()



# CONSULTAR UM PET PELO ID

@app.get("/pets/{pet_id}")
def consultar_pet(
    pet_id: int,
    usuario_id: int = Depends(verificar_token)
):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute(
            "SELECT * FROM PETS WHERE Pets_id = %s",
            (pet_id,)
        )

        pet = cursor.fetchone()

        if pet is None:
            raise HTTPException(
                status_code=404,
                detail="Pet não encontrado."
            )

        return pet

    except HTTPException:
        raise

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=str(erro)
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()



# ATUALIZAR DADOS DE UM PET

@app.put("/pets/{pet_id}")
def atualizar_pet(
    pet_id: int,
    pet: PetUpdate,
    usuario_id: int = Depends(verificar_token)
):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        # Verifica se o pet existe
        cursor.execute(
            "SELECT Pets_id FROM PETS WHERE Pets_id = %s",
            (pet_id,)
        )

        registro = cursor.fetchone()

        if not registro:
            raise HTTPException(
                status_code=404,
                detail="Pet não encontrado."
            )

        # Verifica se o tutor existe
        cursor.execute(
            "SELECT Tutor_id FROM TUTORES WHERE Tutor_id = %s",
            (pet.tutor_id,)
        )

        tutor = cursor.fetchone()

        if not tutor:
            raise HTTPException(
                status_code=404,
                detail="Tutor não encontrado."
            )

        # Atualiza os dados do pet
        cursor.execute(
            """
            UPDATE PETS
            SET Nome = %s,
                Especie = %s,
                Raca = %s,
                Data_nascimento = %s,
                Peso_kg = %s,
                Tutor_id = %s
            WHERE Pets_id = %s
            """,
            (
                pet.nome,
                pet.especie,
                pet.raca,
                pet.data_nascimento,
                pet.peso_kg,
                pet.tutor_id,
                pet_id
            )
        )

        conexao.commit()

        return {
            "mensagem": "Pet atualizado com sucesso!",
            "pet_id": pet_id
        }

    except HTTPException:
        raise

    except Exception as erro:
        if conexao:
            conexao.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(erro)
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()



# EXCLUIR UM PET

@app.delete("/pets/{pet_id}")
def excluir_pet(
    pet_id: int,
    usuario_id: int = Depends(verificar_token)
):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        # Verifica se o pet existe
        cursor.execute(
            "SELECT Pets_id FROM PETS WHERE Pets_id = %s",
            (pet_id,)
        )

        registro = cursor.fetchone()

        if not registro:
            raise HTTPException(
                status_code=404,
                detail="Pet não encontrado."
            )

        # Exclui o pet
        cursor.execute(
            "DELETE FROM PETS WHERE Pets_id = %s",
            (pet_id,)
        )

        conexao.commit()

        return {
            "mensagem": "Pet excluído com sucesso!",
            "pet_id": pet_id
        }

    except HTTPException:
        raise

    except Exception as erro:
        if conexao:
            conexao.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(erro)
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


