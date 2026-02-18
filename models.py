from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


likes = db.Table('likes',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('breed_id', db.Integer, db.ForeignKey('breed.id'), primary_key=True)
)



class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)  # Added for admin access
    cart_items = db.relationship('CartItem', backref='user', lazy=True)
    liked_breeds = db.relationship('Breed', secondary=likes, backref='fans', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def save():
        return super().save()
    
    def has_liked(self, breed):
        # Using .filter() is more efficient than 'in' for large databases
        return self.liked_breeds.filter(likes.c.breed_id == breed.id).count() > 0

    def like(self, breed):
        if not self.has_liked(breed):
            self.liked_breeds.append(breed)

    def unlike(self, breed):
        if self.has_liked(breed):
            self.liked_breeds.remove(breed)

    
@property
def likes_count(self):
    return len(self.fans) # 'fans' is the backref from your User relationship



class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(100), nullable=True)

class Kitten(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    breed = db.Column(db.String(100), nullable=False)
    age = db.Column(db.String(50), nullable=False)
    image = db.Column(db.String(100), nullable=True)

class Breed(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(100), nullable=True)

class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    product = db.relationship('Product')



class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    order_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)  # Date of order
    status = db.Column(db.String(20), default='pending', nullable=False)  # Options: 'pending', 'on_transit', 'delivered'
    tracking_number = db.Column(db.String(100), nullable=True)  # Optional tracking number
    is_delivered = db.Column(db.Boolean, default=False, nullable=False)  # Delivery checkbox (True when delivered)
    user = db.relationship('User', backref='orders')
    items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    product = db.relationship('Product')

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    method = db.Column(db.String(20), nullable=False)  # 'bank_transfer' or 'card'
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending', nullable=False)  # 'pending', 'completed', 'failed'
    # Bank Transfer Fields
    bank_name = db.Column(db.String(100), nullable=True)
    account_number = db.Column(db.String(50), nullable=True)
    account_holder = db.Column(db.String(100), nullable=True)
    # Card Payment Fields
    card_number = db.Column(db.String(20), nullable=True)  # Masked for storage
    card_expiry = db.Column(db.String(10), nullable=True)  # MM/YY
    card_cvv = db.Column(db.String(5), nullable=True)  # Not stored in real apps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    proof_file = db.Column(db.String(200), nullable=True) 
    order = db.relationship('Order', backref='payment')

