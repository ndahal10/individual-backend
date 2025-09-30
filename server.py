from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime, timedelta
import sqlite3
from contextlib import contextmanager

app = Flask(__name__)
CORS(app)

DATABASE = 'movie_rental.db'

@contextmanager
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    with get_db() as conn:
        c = conn.cursor()
        
        # Create tables
        c.execute('''CREATE TABLE IF NOT EXISTS films (
            film_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            genre TEXT,
            rental_rate REAL,
            length INTEGER,
            rating TEXT
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS actors (
            actor_id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS film_actors (
            film_id INTEGER,
            actor_id INTEGER,
            FOREIGN KEY (film_id) REFERENCES films(film_id),
            FOREIGN KEY (actor_id) REFERENCES actors(actor_id),
            PRIMARY KEY (film_id, actor_id)
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            address TEXT,
            created_date TEXT
        )''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS rentals (
            rental_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            film_id INTEGER,
            rental_date TEXT,
            return_date TEXT,
            returned INTEGER DEFAULT 0,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
            FOREIGN KEY (film_id) REFERENCES films(film_id)
        )''')
        
        # Insert sample data
        c.execute("SELECT COUNT(*) FROM films")
        if c.fetchone()[0] == 0:
            films = [
                ("The Shawshank Redemption", "Two imprisoned men bond over years", "Drama", 4.99, 142, "R"),
                ("The Godfather", "The aging patriarch of an organized crime dynasty", "Crime", 4.99, 175, "R"),
                ("The Dark Knight", "Batman faces the Joker", "Action", 3.99, 152, "PG-13"),
                ("Pulp Fiction", "Various interconnected stories", "Crime", 4.99, 154, "R"),
                ("Forrest Gump", "The presidencies of Kennedy and Johnson", "Drama", 3.99, 142, "PG-13"),
                ("Inception", "A thief who steals corporate secrets", "Sci-Fi", 4.99, 148, "PG-13"),
                ("The Matrix", "A computer hacker learns about reality", "Sci-Fi", 3.99, 136, "R"),
                ("Goodfellas", "The story of Henry Hill", "Crime", 4.99, 146, "R"),
                ("Fight Club", "An insomniac and a soap salesman", "Drama", 3.99, 139, "R"),
                ("Interstellar", "A team explores a wormhole", "Sci-Fi", 4.99, 169, "PG-13")
            ]
            c.executemany("INSERT INTO films (title, description, genre, rental_rate, length, rating) VALUES (?, ?, ?, ?, ?, ?)", films)
            
            actors = [
                ("Morgan", "Freeman"), ("Tim", "Robbins"), ("Marlon", "Brando"),
                ("Al", "Pacino"), ("Christian", "Bale"), ("Heath", "Ledger"),
                ("John", "Travolta"), ("Samuel L.", "Jackson"), ("Tom", "Hanks"),
                ("Leonardo", "DiCaprio"), ("Keanu", "Reeves"), ("Robert", "De Niro"),
                ("Brad", "Pitt"), ("Edward", "Norton"), ("Matthew", "McConaughey")
            ]
            c.executemany("INSERT INTO actors (first_name, last_name) VALUES (?, ?)", actors)
            
            film_actors = [
                (1, 1), (1, 2), (2, 3), (2, 4), (3, 5), (3, 6),
                (4, 7), (4, 8), (5, 9), (6, 10), (7, 11),
                (8, 12), (9, 13), (9, 14), (10, 15)
            ]
            c.executemany("INSERT INTO film_actors (film_id, actor_id) VALUES (?, ?)", film_actors)
            
            customers = [
                ("John", "Doe", "john@email.com", "555-0101", "123 Main St", "2023-01-15"),
                ("Jane", "Smith", "jane@email.com", "555-0102", "456 Oak Ave", "2023-02-20"),
                ("Bob", "Johnson", "bob@email.com", "555-0103", "789 Pine Rd", "2023-03-10"),
                ("Alice", "Williams", "alice@email.com", "555-0104", "321 Elm St", "2023-04-05"),
                ("Charlie", "Brown", "charlie@email.com", "555-0105", "654 Maple Dr", "2023-05-12")
            ]
            c.executemany("INSERT INTO customers (first_name, last_name, email, phone, address, created_date) VALUES (?, ?, ?, ?, ?, ?)", customers)
            
            rentals = [
                (1, 1, "2024-01-15", "2024-01-22", 1),
                (1, 3, "2024-02-01", "2024-02-08", 1),
                (2, 1, "2024-02-10", "2024-02-17", 1),
                (2, 2, "2024-03-01", None, 0),
                (3, 4, "2024-03-15", "2024-03-22", 1),
                (3, 5, "2024-04-01", None, 0),
                (1, 6, "2024-05-01", "2024-05-08", 1),
                (2, 7, "2024-05-15", "2024-05-22", 1),
                (4, 1, "2024-06-01", "2024-06-08", 1),
                (5, 2, "2024-06-15", None, 0)
            ]
            c.executemany("INSERT INTO rentals (customer_id, film_id, rental_date, return_date, returned) VALUES (?, ?, ?, ?, ?)", rentals)
        
        conn.commit()

# Landing Page Endpoints
@app.route('/api/top-films', methods=['GET'])
def get_top_films():
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT f.film_id, f.title, f.description, f.genre, f.rental_rate, 
                   f.rating, COUNT(r.rental_id) as rental_count
            FROM films f
            LEFT JOIN rentals r ON f.film_id = r.film_id
            GROUP BY f.film_id
            ORDER BY rental_count DESC
            LIMIT 5
        ''')
        films = [dict(row) for row in c.fetchall()]
    return jsonify(films)

@app.route('/api/films/<int:film_id>', methods=['GET'])
def get_film_details(film_id):
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT f.*, COUNT(r.rental_id) as rental_count
            FROM films f
            LEFT JOIN rentals r ON f.film_id = r.film_id
            WHERE f.film_id = ?
            GROUP BY f.film_id
        ''', (film_id,))
        film = dict(c.fetchone())
        
        c.execute('''
            SELECT a.actor_id, a.first_name, a.last_name
            FROM actors a
            JOIN film_actors fa ON a.actor_id = fa.actor_id
            WHERE fa.film_id = ?
        ''', (film_id,))
        film['actors'] = [dict(row) for row in c.fetchall()]
    return jsonify(film)

@app.route('/api/top-actors', methods=['GET'])
def get_top_actors():
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT a.actor_id, a.first_name, a.last_name, COUNT(r.rental_id) as rental_count
            FROM actors a
            JOIN film_actors fa ON a.actor_id = fa.actor_id
            JOIN rentals r ON fa.film_id = r.film_id
            GROUP BY a.actor_id
            ORDER BY rental_count DESC
            LIMIT 5
        ''')
        actors = [dict(row) for row in c.fetchall()]
    return jsonify(actors)

@app.route('/api/actors/<int:actor_id>', methods=['GET'])
def get_actor_details(actor_id):
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT * FROM actors WHERE actor_id = ?', (actor_id,))
        actor = dict(c.fetchone())
        
        c.execute('''
            SELECT f.film_id, f.title, f.genre, f.rental_rate, COUNT(r.rental_id) as rental_count
            FROM films f
            JOIN film_actors fa ON f.film_id = fa.film_id
            LEFT JOIN rentals r ON f.film_id = r.film_id
            WHERE fa.actor_id = ?
            GROUP BY f.film_id
            ORDER BY rental_count DESC
            LIMIT 5
        ''', (actor_id,))
        actor['top_films'] = [dict(row) for row in c.fetchall()]
    return jsonify(actor)

# Films Page Endpoints
@app.route('/api/films/search', methods=['GET'])
def search_films():
    query = request.args.get('q', '')
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            SELECT DISTINCT f.film_id, f.title, f.description, f.genre, 
                   f.rental_rate, f.rating
            FROM films f
            LEFT JOIN film_actors fa ON f.film_id = fa.film_id
            LEFT JOIN actors a ON fa.actor_id = a.actor_id
            WHERE f.title LIKE ? OR f.genre LIKE ? 
               OR a.first_name LIKE ? OR a.last_name LIKE ?
        ''', (f'%{query}%', f'%{query}%', f'%{query}%', f'%{query}%'))
        films = [dict(row) for row in c.fetchall()]
    return jsonify(films)

@app.route('/api/rentals', methods=['POST'])
def create_rental():
    data = request.json
    rental_date = datetime.now().strftime('%Y-%m-%d')
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            INSERT INTO rentals (customer_id, film_id, rental_date, returned)
            VALUES (?, ?, ?, 0)
        ''', (data['customer_id'], data['film_id'], rental_date))
        conn.commit()
        rental_id = c.lastrowid
    return jsonify({'rental_id': rental_id, 'message': 'Rental created successfully'})

# Customer Page Endpoints
@app.route('/api/customers', methods=['GET'])
def get_customers():
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))
    search = request.args.get('search', '')
    
    with get_db() as conn:
        c = conn.cursor()
        offset = (page - 1) * per_page
        
        if search:
            c.execute('''
                SELECT * FROM customers
                WHERE customer_id LIKE ? OR first_name LIKE ? OR last_name LIKE ?
                LIMIT ? OFFSET ?
            ''', (f'%{search}%', f'%{search}%', f'%{search}%', per_page, offset))
        else:
            c.execute('SELECT * FROM customers LIMIT ? OFFSET ?', (per_page, offset))
        
        customers = [dict(row) for row in c.fetchall()]
        
        c.execute('SELECT COUNT(*) as total FROM customers')
        total = c.fetchone()['total']
    
    return jsonify({'customers': customers, 'total': total, 'page': page, 'per_page': per_page})

@app.route('/api/customers', methods=['POST'])
def create_customer():
    data = request.json
    created_date = datetime.now().strftime('%Y-%m-%d')
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            INSERT INTO customers (first_name, last_name, email, phone, address, created_date)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (data['first_name'], data['last_name'], data['email'], 
              data['phone'], data['address'], created_date))
        conn.commit()
        customer_id = c.lastrowid
    return jsonify({'customer_id': customer_id, 'message': 'Customer created successfully'})

@app.route('/api/customers/<int:customer_id>', methods=['GET'])
def get_customer_details(customer_id):
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT * FROM customers WHERE customer_id = ?', (customer_id,))
        customer = dict(c.fetchone())
        
        c.execute('''
            SELECT r.rental_id, r.rental_date, r.return_date, r.returned,
                   f.film_id, f.title, f.rental_rate
            FROM rentals r
            JOIN films f ON r.film_id = f.film_id
            WHERE r.customer_id = ?
            ORDER BY r.rental_date DESC
        ''', (customer_id,))
        customer['rentals'] = [dict(row) for row in c.fetchall()]
    return jsonify(customer)

@app.route('/api/customers/<int:customer_id>', methods=['PUT'])
def update_customer(customer_id):
    data = request.json
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            UPDATE customers
            SET first_name = ?, last_name = ?, email = ?, phone = ?, address = ?
            WHERE customer_id = ?
        ''', (data['first_name'], data['last_name'], data['email'], 
              data['phone'], data['address'], customer_id))
        conn.commit()
    return jsonify({'message': 'Customer updated successfully'})

@app.route('/api/customers/<int:customer_id>', methods=['DELETE'])
def delete_customer(customer_id):
    with get_db() as conn:
        c = conn.cursor()
        c.execute('DELETE FROM customers WHERE customer_id = ?', (customer_id,))
        conn.commit()
    return jsonify({'message': 'Customer deleted successfully'})

@app.route('/api/rentals/<int:rental_id>/return', methods=['PUT'])
def return_rental(rental_id):
    return_date = datetime.now().strftime('%Y-%m-%d')
    with get_db() as conn:
        c = conn.cursor()
        c.execute('''
            UPDATE rentals
            SET returned = 1, return_date = ?
            WHERE rental_id = ?
        ''', (return_date, rental_id))
        conn.commit()
    return jsonify({'message': 'Rental returned successfully'})

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)