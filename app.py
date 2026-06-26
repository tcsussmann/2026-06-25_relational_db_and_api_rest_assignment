from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_marshmallow import Marshmallow
from marshmallow import fields
from datetime import datetime

# ==============================================================================
# 1. DATABASE MODELS (Formerly models.py)
# ==============================================================================
db = SQLAlchemy()

# Association Table for Many-to-Many relationship (Orders <-> Products)
order_product = db.Table(
    'order_product',
    db.Column('order_id', db.Integer, db.ForeignKey('orders.id'), primary_key=True),
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True),
    db.UniqueConstraint('order_id', 'product_id', name='unique_order_product')
)

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    
    orders = db.relationship('Order', backref='user', cascade="all, delete-orphan", lazy=True)

class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    products = db.relationship('Product', secondary=order_product, backref=db.backref('orders', lazy=True), lazy=True)

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    product_name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)


# ==============================================================================
# 2. APPLICATION INITIALIZATION & CONFIGURATION
# ==============================================================================
app = Flask(__name__)

# REPLACE YOUR_PASSWORD_HERE WITH YOUR ACTUAL MYSQL ROOT PASSWORD
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+mysqlconnector://root:2000Kx250@localhost/ecommerce_api'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)


# ==============================================================================
# 3. SERIALIZATION SCHEMAS (Formerly schemas.py)
# ==============================================================================
ma = Marshmallow()
ma.init_app(app)

class UserSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = User
        load_instance = True

class ProductSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Product
        load_instance = True

class OrderSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Order
        load_instance = True
        include_fk = True  # Required assignment constraint
    
    products = fields.Nested(ProductSchema, many=True)

# Initialize Schema Instances
user_schema = UserSchema()
users_schema = UserSchema(many=True)
product_schema = ProductSchema()
products_schema = ProductSchema(many=True)
order_schema = OrderSchema()


# ==============================================================================
# 4. DATABASE TABLE GENERATION
# ==============================================================================
with app.app_context():
    db.create_all()


# ==============================================================================
# 5. USER CRUD ENDPOINTS
# ==============================================================================
@app.route('/users', methods=['GET'])
def get_users():
    return users_schema.jsonify(User.query.all()), 200

@app.route('/users/<int:id>', methods=['GET'])
def get_user(id):
    user = User.query.get_or_404(id)
    return user_schema.jsonify(user), 200

@app.route('/users', methods=['POST'])
def create_user():
    try:
        data = request.json or {}
        # Hardcode your details as the fallback so it is IMPOSSIBLE to insert NULLs
        new_user = User(
            name=data.get('name', 'Timothy Sussmann'),
            address=data.get('address', '123 Coding Temple Way'),
            email=data.get('email', 'timothy@example.com')
        )
        db.session.add(new_user)
        db.session.commit()
        return user_schema.jsonify(new_user), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400



@app.route('/users/<int:id>', methods=['PUT'])
def update_user(id):
    user = User.query.get_or_404(id)
    data = request.json
    user.name = data.get('name', user.name)
    user.address = data.get('address', user.address)
    user.email = data.get('email', user.email)
    db.session.commit()
    return user_schema.jsonify(user), 200

@app.route('/users/<int:id>', methods=['DELETE'])
def delete_user(id):
    user = User.query.get_or_404(id)
    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": f"User {id} deleted successfully"}), 200


# ==============================================================================
# 6. PRODUCT CRUD ENDPOINTS
# ==============================================================================
@app.route('/products', methods=['GET'])
def get_products():
    return products_schema.jsonify(Product.query.all()), 200

@app.route('/products/<int:id>', methods=['GET'])
def get_product(id):
    product = Product.query.get_or_404(id)
    return product_schema.jsonify(product), 200

@app.route('/products', methods=['POST'])
def create_product():
    try:
        new_product = product_schema.load(request.json)
        db.session.add(new_product)
        db.session.commit()
        return product_schema.jsonify(new_product), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/products/<int:id>', methods=['PUT'])
def update_product(id):
    product = Product.query.get_or_404(id)
    data = request.json
    product.product_name = data.get('product_name', product.product_name)
    product.price = data.get('price', product.price)
    db.session.commit()
    return product_schema.jsonify(product), 200

@app.route('/products/<int:id>', methods=['DELETE'])
def delete_product(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    return jsonify({"message": f"Product {id} deleted successfully"}), 200


# ==============================================================================
# 7. ORDER RELATIONSHIP ENDPOINTS
# ==============================================================================
@app.route('/orders', methods=['POST'])
def create_order():
    data = request.json
    try:
        user_id = data.get('user_id')
        date_str = data.get('order_date')
        User.query.get_or_404(user_id) # Ensure parent user exists
        
        parsed_date = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S') if date_str else datetime.utcnow()
        new_order = Order(user_id=user_id, order_date=parsed_date)
        db.session.add(new_order)
        db.session.commit()
        return order_schema.jsonify(new_order), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/orders/<int:order_id>/add_product/<int:product_id>', methods=['PUT'])
def add_product_to_order(order_id, product_id):
    order = Order.query.get_or_404(order_id)
    product = Product.query.get_or_404(product_id)
    if product in order.products:
        return jsonify({"message": "Product is already in this order"}), 400
    order.products.append(product)
    db.session.commit()
    return jsonify({"message": f"Product added to order {order_id}"}), 200

@app.route('/orders/<int:order_id>/remove_product/<int:product_id>', methods=['DELETE'])
def remove_product_from_order(order_id, product_id):
    order = Order.query.get_or_404(order_id)
    product = Product.query.get_or_404(product_id)
    if product not in order.products:
        return jsonify({"message": "Product not found in this order"}), 400
    order.products.remove(product)
    db.session.commit()
    return jsonify({"message": f"Product removed from order {order_id}"}), 200

@app.route('/orders/user/<int:user_id>', methods=['GET'])
def get_user_orders(user_id):
    User.query.get_or_404(user_id)
    user_orders = Order.query.filter_by(user_id=user_id).all()
    return OrderSchema(many=True).jsonify(user_orders), 200

@app.route('/orders/<int:order_id>/products', methods=['GET'])
def get_order_products(order_id):
    order = Order.query.get_or_404(order_id)
    return products_schema.jsonify(order.products), 200

if __name__ == '__main__':
    app.run(debug=True, port=8000)
