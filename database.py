
import pymysql

def conectar():
    conexao = pymysql.connect(
        host="127.0.0.1",
        port=3307,
        user="root",
        password="",
        database="pets",
        cursorclass=pymysql.cursors.DictCursor
    )
    return conexao
