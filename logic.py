import sqlite3
from config import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import cartopy.crs as ccrs


class DB_Map():
    def __init__(self, database):
        self.database = database
        self.user_colors = {}
    
    def create_user_table(self):
        conn = sqlite3.connect(self.database)
        with conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS users_cities (
                                user_id INTEGER,
                                city_id TEXT,
                                marker_color TEXT DEFAULT 'green',
                                FOREIGN KEY(city_id) REFERENCES cities(id)
                            )''')
            conn.execute('''CREATE TABLE IF NOT EXISTS user_settings (
                                user_id INTEGER PRIMARY KEY,
                                default_color TEXT DEFAULT 'green'
                            )''')
            conn.commit()

    def add_city(self, user_id, city_name, color='green'):
        conn = sqlite3.connect(self.database)
        with conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM cities WHERE city=?", (city_name,))
            city_data = cursor.fetchone()
            if city_data:
                city_id = city_data[0]  
                conn.execute('INSERT INTO users_cities (user_id, city_id, marker_color) VALUES (?, ?, ?)', 
                           (user_id, city_id, color))
                conn.commit()
                return 1
            else:
                return 0
    
    def update_city_color(self, user_id, city_name, color):
        conn = sqlite3.connect(self.database)
        with conn:
            cursor = conn.cursor()
            cursor.execute('''UPDATE users_cities 
                            SET marker_color = ?
                            WHERE user_id = ? AND city_id = (
                                SELECT id FROM cities WHERE city = ?
                            )''', (color, user_id, city_name))
            conn.commit()
            return cursor.rowcount > 0
    
    def set_default_color(self, user_id, color):
        conn = sqlite3.connect(self.database)
        with conn:
            conn.execute('''INSERT OR REPLACE INTO user_settings (user_id, default_color) 
                           VALUES (?, ?)''', (user_id, color))
            conn.commit()
    
    def get_default_color(self, user_id):
        conn = sqlite3.connect(self.database)
        with conn:
            cursor = conn.cursor()
            cursor.execute('SELECT default_color FROM user_settings WHERE user_id = ?', (user_id,))
            result = cursor.fetchone()
            return result[0] if result else 'green'
    
    def get_city_color(self, user_id, city_name):
        conn = sqlite3.connect(self.database)
        with conn:
            cursor = conn.cursor()
            cursor.execute('''SELECT marker_color 
                            FROM users_cities 
                            WHERE user_id = ? AND city_id = (
                                SELECT id FROM cities WHERE city = ?
                            )''', (user_id, city_name))
            result = cursor.fetchone()
            return result[0] if result else self.get_default_color(user_id)
    
    def select_cities(self, user_id):
        conn = sqlite3.connect(self.database)
        with conn:
            cursor = conn.cursor()
            cursor.execute('''SELECT cities.city 
                            FROM users_cities  
                            JOIN cities ON users_cities.city_id = cities.id
                            WHERE users_cities.user_id = ?''', (user_id,))
            cities = [row[0] for row in cursor.fetchall()]
            return cities
    
    def select_cities_with_colors(self, user_id):
        conn = sqlite3.connect(self.database)
        with conn:
            cursor = conn.cursor()
            cursor.execute('''SELECT cities.city, users_cities.marker_color
                            FROM users_cities  
                            JOIN cities ON users_cities.city_id = cities.id
                            WHERE users_cities.user_id = ?''', (user_id,))
            return cursor.fetchall()

    def get_coordinates(self, city_name):
        conn = sqlite3.connect(self.database)
        with conn:
            cursor = conn.cursor()
            cursor.execute('''SELECT lat, lng
                            FROM cities  
                            WHERE city = ?''', (city_name,))
            coordinates = cursor.fetchone()
            return coordinates

    def create_grapf(self, path, cities_with_colors):
        ax = plt.axes(projection=ccrs.PlateCarree())
        ax.stock_img()
        

        if cities_with_colors and isinstance(cities_with_colors[0], tuple):
            cities_data = cities_with_colors
        else:

            cities_data = [(city, 'green') for city in cities_with_colors]
        
        for city, color in cities_data:
            coordinates = self.get_coordinates(city)
            if coordinates:
                lat, lng = coordinates
                plt.plot([lng], [lat],
                        color=color, linewidth=2, marker='o',
                        transform=ccrs.Geodetic(),
                        markersize=8)
                plt.text(lng - 3, lat - 12, city,
                        horizontalalignment='right',
                        transform=ccrs.Geodetic(),
                        fontsize=10,
                        color=color)
        plt.savefig(path, dpi=150, bbox_inches='tight')
        plt.close()
    
    def get_available_colors(self):
        return {
            'red': '🔴 Красный',
            'green': '🟢 Зеленый',
            'blue': '🔵 Синий',
            'yellow': '🟡 Желтый',
            'purple': '🟣 Фиолетовый',
            'orange': '🟠 Оранжевый',
            'cyan': 'Циановый',
            'magenta': 'Маджента'
        }

    def draw_distance(self, city1, city2):
        pass


if __name__=="__main__":
    m = DB_Map(DATABASE)
    m.create_user_table()
    m.create_grapf('test.png', [('Moscow', 'red')])