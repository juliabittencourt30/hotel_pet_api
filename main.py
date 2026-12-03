
import logging

from fastapi import FastAPI, HTTPException, Path, Request
from fastapi.responses import JSONResponse
from mysql.connector import Error as MySQLError
from pydantic import BaseModel, Field

from database import executar_sql


app = FastAPI(title="API Hotel Pet")


@app.exception_handler(MySQLError)
def erro_de_banco(request: Request, exc: MySQLError):
    logging.getLogger("uvicorn.error").error("Erro de BD: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro em acesso ao BD"},
    )


# MODELOS DOS DADOS

class Tutor(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    telefone: str = Field(min_length=1, max_length=20)


class Pet(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    especie: str = Field(min_length=1, max_length=50)
    tutorId: int = Field(gt=0)


# FUNÇÕES PARA REPRESENTAR OS DADOS

def representar_tutores(tutor):
    return {
        "id": tutor["id"],
        "nome": tutor["nome"],
        "telefone": tutor["telefone"]
    }


def representar_pets(pet):
    return {
        "id": pet["id"],
        "nome": pet["nome"],
        "especie": pet["especie"],
        "tutorId": pet["tutorId"]
    }


# 1. LISTAR TUTORES

@app.get("/listartutores")
def listar_tutores():
    sql = "SELECT * FROM tutores"
    tutores = executar_sql(sql)

    return {
        "dados": [representar_tutores(tutor) for tutor in tutores],
        "instrucaosql": {
            "sql": sql,
            "parametros": []
        }
    }


# 2. CONSULTAR TUTOR POR ID

@app.get("/consultartutor/{id}")
def consultar_tutor(id: int = Path(gt=0)):
    sql = "SELECT * FROM tutores WHERE id = %s"
    parametros = (id,)

    tutores = executar_sql(sql, parametros)

    if not tutores:
        raise HTTPException(
            status_code=404,
            detail="Tutor não encontrado."
        )

    return {
        "dados": representar_tutores(tutores[0]),
        "instrucaosql": {
            "sql": sql,
            "parametros": list(parametros)
        }
    }


# 3. CRIAR TUTOR

@app.post("/criartutor")
def criar_tutor(tutor: Tutor):
    sql = """
        INSERT INTO tutores (nome, telefone)
        VALUES (%s, %s)
    """
    parametros = (tutor.nome, tutor.telefone)

    resultado = executar_sql(sql, parametros)

    sql_consulta = "SELECT * FROM tutores WHERE id = %s"
    tutor_criado = executar_sql(sql_consulta, (resultado["id"],))

    return {
        "dados": representar_tutores(tutor_criado[0]),
        "instrucaosql": {
            "sql": sql,
            "parametros": list(parametros)
        }
    }


# 4. ATUALIZAR TUTOR

@app.put("/atualizatutor/{id}")
def atualizar_tutor(tutor: Tutor, id: int = Path(gt=0)):
    sql_consulta = "SELECT * FROM tutores WHERE id = %s"
    tutor_existente = executar_sql(sql_consulta, (id,))

    if not tutor_existente:
        raise HTTPException(
            status_code=404,
            detail="Tutor não encontrado."
        )

    sql = """
        UPDATE tutores
        SET nome = %s, telefone = %s
        WHERE id = %s
    """
    parametros = (tutor.nome, tutor.telefone, id)

    executar_sql(sql, parametros)

    tutor_atualizado = executar_sql(sql_consulta, (id,))

    return {
        "dados": representar_tutores(tutor_atualizado[0]),
        "instrucaosql": {
            "sql": sql,
            "parametros": list(parametros)
        }
    }


# 5. EXCLUIR TUTOR

@app.delete("/excluitutor/{id}")
def excluir_tutor(id: int = Path(gt=0)):
    sql_consulta = "SELECT * FROM tutores WHERE id = %s"
    tutor = executar_sql(sql_consulta, (id,))

    if not tutor:
        raise HTTPException(
            status_code=404,
            detail="Tutor não encontrado."
        )

    sql_pets = "SELECT * FROM pets WHERE tutorId = %s"
    pets = executar_sql(sql_pets, (id,))

    if pets:
        raise HTTPException(
            status_code=409,
            detail="Não é possível excluir o tutor porque ele possui pets cadastrados."
        )

    sql = "DELETE FROM tutores WHERE id = %s"
    parametros = (id,)

    executar_sql(sql, parametros)

    return {
        "mensagem": "Tutor excluído com sucesso.",
        "instrucaosql": {
            "sql": sql,
            "parametros": list(parametros)
        }
    }


# 6. LISTAR PETS

@app.get("/listarpets")
def listar_pets():
    sql = "SELECT * FROM pets"
    pets = executar_sql(sql)

    return {
        "dados": [representar_pets(pet) for pet in pets],
        "instrucaosql": {
            "sql": sql,
            "parametros": []
        }
    }


# 7. CONSULTAR PET POR ID

@app.get("/consultarpet/{id}")
def consultar_pet(id: int = Path(gt=0)):
    sql = "SELECT * FROM pets WHERE id = %s"
    parametros = (id,)

    pets = executar_sql(sql, parametros)

    if not pets:
        raise HTTPException(
            status_code=404,
            detail="Pet não encontrado."
        )

    return {
        "dados": representar_pets(pets[0]),
        "instrucaosql": {
            "sql": sql,
            "parametros": list(parametros)
        }
    }


# 8. CRIAR PET

@app.post("/criarpet")
def criar_pet(pet: Pet):
    sql_tutor = "SELECT * FROM tutores WHERE id = %s"
    tutor = executar_sql(sql_tutor, (pet.tutorId,))

    if not tutor:
        raise HTTPException(
            status_code=404,
            detail="Tutor não encontrado."
        )

    sql = """
        INSERT INTO pets (nome, especie, tutorId)
        VALUES (%s, %s, %s)
    """
    parametros = (pet.nome, pet.especie, pet.tutorId)

    resultado = executar_sql(sql, parametros)

    sql_consulta = "SELECT * FROM pets WHERE id = %s"
    pet_criado = executar_sql(sql_consulta, (resultado["id"],))

    return {
        "dados": representar_pets(pet_criado[0]),
        "instrucaosql": {
            "sql": sql,
            "parametros": list(parametros)
        }
    }


# 9. ATUALIZAR PET

@app.put("/atualizapet/{id}")
def atualizar_pet(pet: Pet, id: int = Path(gt=0)):
    sql_consulta = "SELECT * FROM pets WHERE id = %s"
    pet_existente = executar_sql(sql_consulta, (id,))

    if not pet_existente:
        raise HTTPException(
            status_code=404,
            detail="Pet não encontrado."
        )

    sql_tutor = "SELECT * FROM tutores WHERE id = %s"
    tutor = executar_sql(sql_tutor, (pet.tutorId,))

    if not tutor:
        raise HTTPException(
            status_code=404,
            detail="Tutor não encontrado."
        )

    sql = """
        UPDATE pets
        SET nome = %s, especie = %s, tutorId = %s
        WHERE id = %s
    """
    parametros = (pet.nome, pet.especie, pet.tutorId, id)

    executar_sql(sql, parametros)

    pet_atualizado = executar_sql(sql_consulta, (id,))

    return {
        "dados": representar_pets(pet_atualizado[0]),
        "instrucaosql": {
            "sql": sql,
            "parametros": list(parametros)
        }
    }


# 10. EXCLUIR PET

@app.delete("/excluipet/{id}")
def excluir_pet(id: int = Path(gt=0)):
    sql_consulta = "SELECT * FROM pets WHERE id = %s"
    pet = executar_sql(sql_consulta, (id,))

    if not pet:
        raise HTTPException(
            status_code=404,
            detail="Pet não encontrado."
        )

    sql = "DELETE FROM pets WHERE id = %s"
    parametros = (id,)

    executar_sql(sql, parametros)

    return {
        "mensagem": "Pet excluído com sucesso.",
        "instrucaosql": {
            "sql": sql,
            "parametros": list(parametros)
        }
    }
