
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Product, Kitten, Breed, CartItem, Order, OrderItem, Payment
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import io
import os
from dotenv import load_dotenv
from wtforms import StringField, TextAreaField, PasswordField, SubmitField, FloatField, IntegerField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo
from flask_wtf.file import FileField, FileAllowed, FileRequired
from werkzeug.utils import secure_filename

from datetime import datetime



load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key')  # Fallback to hardcoded if env not set
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.abspath("instance/catplanet.db")}'  # Absolute path for reliability
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
migrate = Migrate(app, db)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Helper function to save uploaded images
def save_image(file):
    if file:
        filename = secure_filename(file.filename)
        upload_dir = os.path.join(app.root_path, 'static', 'images')
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, filename)
        file.save(file_path)
        return filename
    return None

# Single seed_data function
def seed_data():
    db.create_all()
    if not User.query.filter_by(email='admin@example.com').first():
        admin = User(username='admin', email='admin@example.com', is_admin=True)
        admin.set_password('securepassword')  # Change this to a strong password!
        db.session.add(admin)
        db.session.commit()
    
    if not Product.query.first():
        products = [
            Product(name='Cat Toy Ball', price=5.99, image=''),
            Product(name='Premium Cat Food', price=12.99, image='food1.jpg'),
        ]
        db.session.add_all(products)
        db.session.commit()
    
    if not Kitten.query.first():
        kittens = [
            Kitten(name='Whiskers', breed='Tabby', age='3 months', image='cat1.jpg'),
        ]
        db.session.add_all(kittens)
        db.session.commit()
    
    if not Breed.query.first():
        breeds = [
            Breed(name='Siamese', description='Vocal and affectionate.', image='siamese.jpg'),
            Breed(name='Persian', description='Fluffy and calm.', image='persian.jpg'),
        ]
        db.session.add_all(breeds)
        db.session.commit()

# CLI command for seeding (run with: flask seed)
@app.cli.command()
def seed():
    """Seed the database with initial data."""
    with app.app_context():
        seed_data()
    print("Database seeded successfully!")

# Helper to check admin status
def is_admin():
    return current_user.is_authenticated and current_user.is_admin

class UserForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    is_admin = SelectField('Is Admin', choices=[(False, 'No'), (True, 'Yes')], default=False, coerce=bool)
    submit = SubmitField('Save User')

class ProductForm(FlaskForm):
    name = StringField('Product Name', validators=[DataRequired()])
    price = FloatField('Price', validators=[DataRequired()])
    image = FileField('Image', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Images only!')])
    submit = SubmitField('Save Product')

class KittenForm(FlaskForm):
    name = StringField('Kitten Name', validators=[DataRequired()])
    breed = StringField('Breed', validators=[DataRequired()])
    age = StringField('Age', validators=[DataRequired()])
    image = FileField('Image', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Images only!')])
    submit = SubmitField('Save Kitten')

class BreedForm(FlaskForm):
    name = StringField('Breed Name', validators=[DataRequired()])
    description = TextAreaField('Description', validators=[DataRequired()])
    image = FileField('Image', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Images only!')])
    submit = SubmitField('Save Breed')

class CartItemForm(FlaskForm):
    user_id = IntegerField('User ID', validators=[DataRequired()])
    product_id = IntegerField('Product ID', validators=[DataRequired()])
    quantity = IntegerField('Quantity', default=1, validators=[DataRequired()])
    submit = SubmitField('Save Cart Item')

# Admin dashboard route
@app.route('/admin/')
@login_required
def admin():
    if not is_admin():
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('home'))  # Redirect to home or login
    
    # Fetch data for the dashboard
    users = User.query.all()
    products = Product.query.all()
    kittens = Kitten.query.all()
    breeds = Breed.query.all()
    cart_items = CartItem.query.all()
    
    return render_template('admin.html', 
                           users=users, 
                           products=products, 
                           kittens=kittens, 
                           breeds=breeds, 
                           cart_items=cart_items)

# Delete routes (one for each model)
@app.route('/admin/user/delete/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    user = User.query.get_or_404(user_id)
    if user == current_user:
        flash('Cannot delete yourself.', 'warning')
    else:
        db.session.delete(user)
        db.session.commit()
        flash('User deleted.', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/product/delete/<int:product_id>', methods=['POST'])
@login_required
def delete_product(product_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    product = Product.query.get_or_404(product_id)
    # Delete associated image file if exists
    if product.image:
        image_path = os.path.join(app.root_path, 'static', 'images', product.image)
        if os.path.exists(image_path):
            os.remove(image_path)
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted.', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/kitten/delete/<int:kitten_id>', methods=['POST'])
@login_required
def delete_kitten(kitten_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    kitten = Kitten.query.get_or_404(kitten_id)
    # Delete associated image file if exists
    if kitten.image:
        image_path = os.path.join(app.root_path, 'static', 'images', kitten.image)
        if os.path.exists(image_path):
            os.remove(image_path)
    db.session.delete(kitten)
    db.session.commit()
    flash('Kitten deleted.', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/breed/delete/<int:breed_id>', methods=['POST'])
@login_required
def delete_breed(breed_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    breed = Breed.query.get_or_404(breed_id)
    # Delete associated image file if exists
    if breed.image:
        image_path = os.path.join(app.root_path, 'static', 'images', breed.image)
        if os.path.exists(image_path):
            os.remove(image_path)
    db.session.delete(breed)
    db.session.commit()
    flash('Breed deleted.', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/cart_item/delete/<int:cart_item_id>', methods=['POST'])
@login_required
def delete_cart_item(cart_item_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    cart_item = CartItem.query.get_or_404(cart_item_id)
    db.session.delete(cart_item)
    db.session.commit()
    flash('Cart item deleted.', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/user/add', methods=['GET', 'POST'])
@login_required
def add_user():
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    
    form = UserForm()
    if form.validate_on_submit():
        new_user = User(username=form.username.data, email=form.email.data, is_admin=form.is_admin.data)
        new_user.set_password(form.password.data)
        db.session.add(new_user)
        db.session.commit()
        flash('User added successfully!', 'success')
        return redirect(url_for('admin'))
    
    return render_template('add_user.html', form=form)

@app.route('/admin/user/update/<int:user_id>', methods=['GET', 'POST'])
@login_required
def update_user(user_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    
    user = User.query.get_or_404(user_id)
    # obj=user pre-fills the form with existing user data for the GET request
    form = UserForm(obj=user)

    if form.validate_on_submit():
        # Prevent self-demotion
        if user == current_user and not form.is_admin.data:
            flash('Cannot remove admin status from yourself.', 'warning')
            return redirect(url_for('update_user', user_id=user_id))

        # Update attributes
        user.username = form.username.data
        user.email = form.email.data
        user.is_admin = form.is_admin.data
        
        # Only update password if a new one was provided
        if form.password.data:
            user.set_password(form.password.data)
            
        try:
            db.session.commit()
            flash('User updated successfully!', 'success')
            return redirect(url_for('admin'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred updating the user.', 'danger')

    return render_template('update_user.html', form=form, user=user)

# Product Add/Update/Delete
@app.route('/admin/product/add', methods=['GET', 'POST'])
@login_required
def add_product():
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    
    form = ProductForm()
    if form.validate_on_submit():
        filename = save_image(form.image.data)
        new_product = Product(name=form.name.data, price=form.price.data, image=filename)
        db.session.add(new_product)
        db.session.commit()
        flash('Product added successfully!', 'success')
        return redirect(url_for('admin'))
    
    return render_template('add_product.html', form=form)

@app.route('/admin/product/update/<int:product_id>', methods=['GET', 'POST'])
@login_required
def update_product(product_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    
    product = Product.query.get_or_404(product_id)
    form = ProductForm(obj=product)
    if form.validate_on_submit():
        product.name = form.name.data
        product.price = form.price.data
        if form.image.data:
            # Delete old image if exists
            if product.image:
                old_path = os.path.join(app.root_path, 'static', 'images', product.image)
                if os.path.exists(old_path):
                    os.remove(old_path)
            product.image = save_image(form.image.data)
        db.session.commit()
        flash('Product updated successfully!', 'success')
        return redirect(url_for('admin'))
    
    return render_template('update_product.html', form=form, product=product)

# Kitten Add/Update/Delete
@app.route('/admin/kitten/add', methods=['GET', 'POST'])
@login_required
def add_kitten():
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    
    form = KittenForm()
    if form.validate_on_submit():
        if not form.image.data:
            flash('Image is required for new kittens.', 'danger')
            return render_template('add_kitten.html', form=form)
        filename = save_image(form.image.data)
        new_kitten = Kitten(name=form.name.data, breed=form.breed.data, age=form.age.data, image=filename)
        db.session.add(new_kitten)
        db.session.commit()
        flash('Kitten added successfully!', 'success')
        return redirect(url_for('admin'))
    
    return render_template('add_kitten.html', form=form)



@app.route('/admin/kitten/update/<int:kitten_id>', methods=['GET', 'POST'])
@login_required
def update_kitten(kitten_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    
    kitten = Kitten.query.get_or_404(kitten_id)
    form = KittenForm(obj=kitten)
    if form.validate_on_submit():
        kitten.name = form.name.data
        kitten.breed = form.breed.data
        kitten.age = form.age.data
        if form.image.data:
            # Delete old image if exists
            if kitten.image:
                old_path = os.path.join(app.root_path, 'static', 'images', kitten.image)
                if os.path.exists(old_path):
                    os.remove(old_path)
            kitten.image = save_image(form.image.data)
        db.session.commit()
        flash('Kitten updated successfully!', 'success')
        return redirect(url_for('admin'))
    
    return render_template('update_kitten.html', form=form, kitten=kitten)

# Breed Add/Update/Delete
@app.route('/admin/breed/add', methods=['GET', 'POST'])
@login_required
def add_breed():
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    
    form = BreedForm()
    if form.validate_on_submit():
        filename = save_image(form.image.data)
        new_breed = Breed(name=form.name.data, description=form.description.data, image=filename)
        db.session.add(new_breed)
        db.session.commit()
        flash('Breed added successfully!', 'success')
        return redirect(url_for('admin'))
    
    return render_template('add_breed.html', form=form)

@app.route('/admin/breed/update/<int:breed_id>', methods=['GET', 'POST'])
@login_required
def update_breed(breed_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    
    breed = Breed.query.get_or_404(breed_id)
    form = BreedForm(obj=breed)
    if form.validate_on_submit():
        breed.name = form.name.data
        breed.description = form.description.data
        if form.image.data:
            # Delete old image if exists
            if breed.image:
                old_path = os.path.join(app.root_path, 'static', 'images', breed.image)
                if os.path.exists(old_path):
                    os.remove(old_path)
            breed.image = save_image(form.image.data)
        db.session.commit()
        flash('Breed updated successfully!', 'success')
        return redirect(url_for('admin'))
    
    return render_template('update_breed.html', form=form, breed=breed)

# Cart Item Add/Update/Delete
@app.route('/admin/cart_item/add', methods=['GET', 'POST'])
@login_required
def add_cart_item():
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    
    form = CartItemForm()
    if form.validate_on_submit():
        new_cart_item = CartItem(user_id=form.user_id.data, product_id=form.product_id.data, quantity=form.quantity.data)
        db.session.add(new_cart_item)
        db.session.commit()
        flash('Cart item added successfully!', 'success')
        return redirect(url_for('admin'))
    
    return render_template('add_cart_item.html', form=form)

@app.route('/admin/cart_item/update/<int:cart_item_id>', methods=['GET', 'POST'])
@login_required
def update_cart_item(cart_item_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    
    cart_item = CartItem.query.get_or_404(cart_item_id)
    form = CartItemForm(obj=cart_item)
    if form.validate_on_submit():
        cart_item.user_id = form.user_id.data
        cart_item.product_id = form.product_id.data
        cart_item.quantity = form.quantity.data
        db.session.commit()
        flash('Cart item updated successfully!', 'success')
        return redirect(url_for('admin'))
    
    return render_template('update_cart_item.html', form=form, cart_item=cart_item)


@app.route('/admin/orders')
@login_required
def admin_orders():
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    orders = Order.query.all()
    return render_template('admin_orders.html', orders=orders)

# Admin route to update order tracking
@app.route('/admin/order/update/<int:order_id>', methods=['GET', 'POST'])
@login_required
def update_order(order_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    
    order = Order.query.get_or_404(order_id)
    if request.method == 'POST':
        status = request.form.get('status')
        tracking_number = request.form.get('tracking_number')
        is_delivered = 'is_delivered' in request.form  # Checkbox
        if update_order_tracking(order_id, status=status, tracking_number=tracking_number, is_delivered=is_delivered):
            flash('Order tracking updated successfully!', 'success')
        else:
            flash('Error updating order tracking.', 'danger')
        return redirect(url_for('admin_orders'))
    
    return render_template('update_order.html', order=order)

# Admin route to delete an order
@app.route('/admin/order/delete/<int:order_id>', methods=['POST'])
@login_required
def delete_order(order_id):
    if not is_admin():
        flash('Access denied.', 'danger')
        return redirect(url_for('admin'))
    order = Order.query.get_or_404(order_id)
    db.session.delete(order)
    db.session.commit()
    flash('Order deleted.', 'success')
    return redirect(url_for('admin_orders'))


@app.route('/tracking_orders')
@login_required
def my_orders():
    orders = Order.query.filter_by(user_id=current_user.id).all()
    return render_template('my_orders.html', orders=orders)


@app.route('/admin/')
@login_required
def customer_order():
    if not is_admin():
        flash('Access denied: Admins only.', 'danger')
        return redirect(url_for('home'))  # Redirect to home or login
    
    # Fetch data for the dashboard
    users = User.query.all()
    products = Product.query.all()
    kittens = Kitten.query.all()
    breeds = Breed.query.all()
    cart_items = CartItem.query.all()
    orders = Order.query.all()  # NEW: Fetch orders for the dashboard
    
    return render_template('admin.html', 
                           users=users, 
                           products=products, 
                           kittens=kittens, 
                           breeds=breeds, 
                           cart_items=cart_items,
                           orders=orders) 



# Forms
class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

class ContactForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    message = TextAreaField('Message', validators=[DataRequired()])
    submit = SubmitField('Send')

# Module-level: Create instance dir and DB tables on app startup
with app.app_context():
    os.makedirs('instance', exist_ok=True)  # Ensure instance dir exists
    os.makedirs(os.path.join(app.root_path, 'static', 'images'), exist_ok=True)  # Ensure uploads dir exists
    db.create_all()  # Create tables

# Routes
@app.route('/')
def home():
    # Fetch all products, kittens, and breeds from the database
    products = Product.query.all()
    kittens = Kitten.query.all()
    breeds = Breed.query.all()
    
    # Prepare testimonials (static for now, but could be dynamic if stored in DB)
    testimonials = [
        {'text': 'Amazing products and fast shipping! My cat loves the toys.', 'author': 'Morayo', 'role': 'Verified Buyer'},
        {'text': 'My kitten is so beautiful', 'author': 'Chioma', 'role': 'Happy Owner'},
        {'text': 'Top-notch quality and great customer support. Highly recommend!', 'author': 'Seun', 'role': 'Repeat Customer'}
    ]
    
    # Pass the fetched data to the template
    return render_template('home.html', products=products, kittens=kittens, breeds=breeds, testimonials=testimonials)

@app.route('/shop')
def shop():
    products = Product.query.all()
    return render_template('shop.html', products=products)

@app.route('/add_to_cart/<int:product_id>')
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    cart_item = CartItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if cart_item:
        cart_item.quantity += 1
    else:
        cart_item = CartItem(user_id=current_user.id, product_id=product_id)
        db.session.add(cart_item)
    db.session.commit()
    flash('Added to cart!')
    return redirect(url_for('shop'))

@app.route('/cart')
@login_required
def cart():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    total = sum(item.product.price * item.quantity for item in cart_items)
    return render_template('cart.html', cart=cart_items, total=total)

# @app.route('/checkout', methods=['GET', 'POST'])
# @login_required
# def checkout():
#     cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
#     total = sum(item.product.price * item.quantity for item in cart_items)
#     if request.method == 'POST':
#         # Simulate payment processing (integrate real payment gateway like Stripe here)
#         CartItem.query.filter_by(user_id=current_user.id).delete()
#         db.session.commit()
#         flash('Order placed successfully!')
#         return redirect(url_for('home'))
#     return render_template('checkout.html', cart=cart_items, total=total)

@app.route('/kittens')
def kittens():
    kittens = Kitten.query.all()
    return render_template('kittens.html', kittens=kittens)

@app.route('/breeds')
def breeds():
    breeds = Breed.query.all()
    return render_template('breeds.html', breeds=breeds)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        flash('Message sent!')
        return redirect(url_for('contact'))
    return render_template('contact.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for('home'))
        flash('Invalid email or password.')
    return render_template('login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered.')
            return redirect(url_for('register'))
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please log in.')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)


@app.route('/rate_kitten/<int:kitten_id>', methods=['POST'])
@login_required
def rate_kitten(kitten_id):
    kitten = Kitten.query.get_or_404(kitten_id)
    rating = request.form.get('rating', type=int)
    if rating and 1 <= rating <= 5:
        # Assuming Kitten model has a rating field (add it if not present)
        kitten.rating = rating
        db.session.commit()
        flash('Rating submitted successfully!', 'success')
    else:
        flash('Invalid rating.', 'danger')
    return redirect(url_for('kittens'))


@app.route('/like_breed/<int:breed_id>', methods=['POST'])
@login_required
def like_breed(breed_id):
    breed = Breed.query.get_or_404(breed_id)
    
    # Logic to toggle the like
    # This assumes a Many-to-Many relationship between User and Breed
    if current_user.has_liked(breed):
        current_user.unlike(breed)
        flash(f"Removed like from {breed.name}", "info")
    else:
        current_user.like(breed)
        flash(f"You liked {breed.name}!", "success")
        
    db.session.commit()
    return redirect(request.referrer or url_for('order_breeds'))



# Helper function to update order tracking details
def update_order_tracking(order_id, status=None, tracking_number=None, is_delivered=None):
    """
    Updates tracking details for an order.
    - status: 'pending', 'on_transit', or 'delivered'
    - tracking_number: String for tracking info
    - is_delivered: Boolean for delivery checkbox
    Returns True if updated successfully, False otherwise.
    """
    order = Order.query.get(order_id)
    if not order:
        return False
    if status:
        order.status = status
    if tracking_number is not None:
        order.tracking_number = tracking_number
    if is_delivered is not None:
        order.is_delivered = is_delivered
    try:
        db.session.commit()
        return True
    except Exception as e:
        db.session.rollback()
        print(f"Error updating order tracking: {e}")
        return False
    

# Route to display payment page
@app.route('/payment/<int:order_id>', methods=['GET', 'POST'])
@login_required
def payment(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('home'))
    
    total = sum(item.product.price * item.quantity for item in order.items)
    
    if request.method == 'POST':
        method = request.form.get('method')
        if method == 'bank_transfer':
            # Simulate bank transfer processing
            payment = Payment(
                order_id=order_id,
                method='bank_transfer',
                amount=total,
                status='pending',  # Set to pending until proof is uploaded
                bank_name=request.form.get('bank_name'),
                account_number=request.form.get('account_number'),
                account_holder=request.form.get('account_holder')
            )
        elif method == 'card':
            # Simulate card payment processing
            payment = Payment(
                order_id=order_id,
                method='card',
                amount=total,
                status='completed',  # Card payments are immediate
                card_number=request.form.get('card_number')[-4:],  # Store last 4 digits only
                card_expiry=request.form.get('card_expiry'),
                card_cvv=None  # Never store CVV
            )
        else:
            flash('Invalid payment method.', 'danger')
            return redirect(url_for('payment', order_id=order_id))
        
        db.session.add(payment)
        if method == 'card':
            order.status = 'paid'  # Update order status for card
            db.session.commit()
            flash('Payment successful! Download your receipt.', 'success')
            return redirect(url_for('receipt', order_id=order_id))
        else:
            db.session.commit()
            flash('Payment initiated. Please upload proof of transfer.', 'info')
            return redirect(url_for('upload_proof', order_id=order_id))
    
    return render_template('payment.html', order=order, total=total)

class ProofUploadForm(FlaskForm):
    proof_file = FileField('Upload Proof of Payment (PDF or Image)', validators=[FileAllowed(['pdf', 'jpg', 'png', 'jpeg'], 'PDF or image files only!'), FileRequired()])
    submit = SubmitField('Upload Proof')



# New route for uploading proof of payment
@app.route('/upload_proof/<int:order_id>', methods=['GET', 'POST'])
@login_required
def upload_proof(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('home'))
    
    payment = Payment.query.filter_by(order_id=order_id).first()
    if not payment or payment.method != 'bank_transfer':
        flash('No pending proof upload for this order.', 'danger')
        return redirect(url_for('home'))
    
    form = ProofUploadForm()
    if form.validate_on_submit():
        file = form.proof_file.data
        if file:
            filename = secure_filename(file.filename)
            upload_dir = os.path.join(app.root_path, 'static', 'uploads')
            os.makedirs(upload_dir, exist_ok=True)
            file_path = os.path.join(upload_dir, f"{order_id}_{filename}")
            file.save(file_path)
            payment.proof_file = f"uploads/{order_id}_{filename}"
            payment.status = 'completed'
            order.status = 'paid'
            db.session.commit()
            flash('Proof uploaded successfully! Download your receipt.', 'success')
            return redirect(url_for('receipt', order_id=order_id))
    
    return render_template('upload_proof.html', form=form, order=order)

# Route to download receipt
@app.route('/receipt/<int:order_id>')
@login_required
def receipt(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('home'))
    
    payment = Payment.query.filter_by(order_id=order_id).first()
    if not payment:
        flash('Payment not found.', 'danger')
        return redirect(url_for('home'))
    
    # Generate PDF receipt
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.drawString(100, 750, f"Receipt for Order #{order.id}")
    c.drawString(100, 730, f"Date: {order.order_date.strftime('%Y-%m-%d %H:%M')}")
    c.drawString(100, 710, f"Customer: {order.user.username}")
    c.drawString(100, 690, f"Payment Method: {payment.method.replace('_', ' ').title()}")
    c.drawString(100, 670, f"Amount: ₦{payment.amount:,.2f}")
    c.drawString(100, 650, "Items:")
    y = 630
    for item in order.items:
        c.drawString(120, y, f"{item.product.name} x{item.quantity} - ₦{item.product.price * item.quantity:,.2f}")
        y -= 20
    c.save()
    buffer.seek(0)
    
    return send_file(buffer, as_attachment=True, download_name=f'receipt_order_{order.id}.pdf', mimetype='application/pdf')



@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    total = sum(item.product.price * item.quantity for item in cart_items)
    if request.method == 'POST':
        new_order = Order(user_id=current_user.id, status='pending', is_delivered=False)
        db.session.add(new_order)
        db.session.flush()
        for cart_item in cart_items:
            order_item = OrderItem(order_id=new_order.id, product_id=cart_item.product_id, quantity=cart_item.quantity)
            db.session.add(order_item)
        CartItem.query.filter_by(user_id=current_user.id).delete()
        db.session.commit()
        flash('Order created! Proceed to payment.', 'success')
        return redirect(url_for('payment', order_id=new_order.id))  # Redirect to payment
    return render_template('checkout.html', cart_items=cart_items, total=total)



@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True, port=8090)


