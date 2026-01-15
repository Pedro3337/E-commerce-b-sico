from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import (
    JWTManager, create_access_token,
    jwt_required, get_jwt_identity
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# CONFIGURAÇÕES
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = "segredo-super-seguro"

db = SQLAlchemy(app)
jwt = JWTManager(app)

# =======================
# MODELOS (TABELAS)
# =======================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    senha = db.Column(db.String(200))


class Produto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100))
    preco = db.Column(db.Float)
    user_id = db.Column(db.Integer)


class Carrinho(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    produto_id = db.Column(db.Integer)

# =======================
# ROTAS DE AUTENTICAÇÃO
# =======================

@app.route("/register", methods=["POST"])
def register():
    data = request.json
    senha_hash = generate_password_hash(data["senha"])

    user = User(
        nome=data["nome"],
        email=data["email"],
        senha=senha_hash
    )

    db.session.add(user)
    db.session.commit()

    return jsonify({"msg": "Usuário criado com sucesso"}), 201


@app.route("/login", methods=["POST"])
def login():
    data = request.json
    user = User.query.filter_by(email=data["email"]).first()

    if not user or not check_password_hash(user.senha, data["senha"]):
        return jsonify({"msg": "Credenciais inválidas"}), 401

    token = create_access_token(identity=user.id)
    return jsonify({"token": token})


# =======================
# PRODUTOS
# =======================

@app.route("/produtos", methods=["POST"])
@jwt_required()
def criar_produto():
    user_id = get_jwt_identity()
    data = request.json

    produto = Produto(
        nome=data["nome"],
        preco=data["preco"],
        user_id=user_id
    )

    db.session.add(produto)
    db.session.commit()

    return jsonify({"msg": "Produto criado"})


@app.route("/produtos", methods=["GET"])
def listar_produtos():
    produtos = Produto.query.all()
    lista = []

    for p in produtos:
        lista.append({
            "id": p.id,
            "nome": p.nome,
            "preco": p.preco,
            "vendedor": p.user_id
        })

    return jsonify(lista)


# =======================
# CARRINHO
# =======================

@app.route("/carrinho", methods=["POST"])
@jwt_required()
def adicionar_carrinho():
    user_id = get_jwt_identity()
    data = request.json

    item = Carrinho(
        user_id=user_id,
        produto_id=data["produto_id"]
    )

    db.session.add(item)
    db.session.commit()

    return jsonify({"msg": "Produto adicionado ao carrinho"})


@app.route("/carrinho", methods=["GET"])
@jwt_required()
def ver_carrinho():
    user_id = get_jwt_identity()
    itens = Carrinho.query.filter_by(user_id=user_id).all()

    resposta = []

    for item in itens:
        produto = Produto.query.get(item.produto_id)
        resposta.append({
            "produto": produto.nome,
            "preco": produto.preco
        })

    return jsonify(resposta)


@app.route("/carrinho/<int:id>", methods=["DELETE"])
@jwt_required()
def remover_carrinho(id):
    item = Carrinho.query.get(id)
    db.session.delete(item)
    db.session.commit()

    return jsonify({"msg": "Item removido"})


# =======================
# INICIALIZAÇÃO
# =======================

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
