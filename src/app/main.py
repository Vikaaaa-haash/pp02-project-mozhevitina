# Изменения для ветки feature/new-design
import sys
import os
import shutil
import uuid
import psycopg2
sys.path.append(os.path.join(os.path.dirname(__file__), 'src', 'logic')) 
import logging
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, 
    QVBoxLayout, QHBoxLayout, QLabel, QScrollArea, QPushButton, QMessageBox, QComboBox, QLineEdit, QAbstractItemView, QDateEdit
)
from PySide6.QtWidgets import QDialog, QSpinBox, QTableWidget, QTableWidgetItem, QHeaderView
from PySide6.QtWidgets import QStackedWidget
from PySide6.QtWidgets import QSizePolicy
from PySide6.QtCore import QPropertyAnimation
from PySide6.QtWidgets import QGraphicsOpacityEffect
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtCore import Qt
from database import Database
from PySide6.QtWidgets import QFileDialog
from PySide6.QtCore import QStandardPaths
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'logic'))
from discount import calculate_price
# Константы для расчетов
DISCOUNT_RATE = 0.75 # Ставка скидки (25%)

# Настройка логирования
logging.basicConfig(
    filename='app.log',
    level=logging.WARNING,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


def create_card(product, main_window):
    p_id = product[0]
    category = product[1]
    subcategory = product[2]
    image_name = product[3]
    name = product[4]
    production = product[5]
    description = product[6]
    composition = product[7]
    price = product[8]
    
    # Остаток
    try:
        stock = int(product[9]) if len(product) > 9 and product[9] is not None else 0
    except (ValueError, TypeError):
        stock = 0

    # Скидка из базы
    try:
        discount_percent = int(product[10]) if len(product) > 10 and product[10] is not None else 0
    except (ValueError, TypeError):
        discount_percent = 0

    # Считаем новую цену на основе скидки из БД 
    old_price = float(price)
    if discount_percent > 0:
        new_price = old_price - (old_price * discount_percent / 100)
    else:
        new_price = old_price

    # Картинка
    if image_name and str(image_name).strip() != "":
        image_path = f"resources/{image_name}"
    else:
        image_path = None

    if image_path and os.path.exists(image_path):
        pixmap = QPixmap(image_path)
    else:
        if image_name:
            logging.warning(f"Файл не найден: {image_name}. Использована заглушка.")
        pixmap = QPixmap("resources/picture.png")

        # ПАРА 40 
    try:
        stock_val = int(stock)
    except (ValueError, TypeError):
        stock_val = 0

    # 1. Если товара нет на складе (stock == 0) -> голубой
    if stock_val == 0:
        bg_color = "#ADD8E6" 
    # 2. Иначе, если остаток меньше 3 -> красный
    elif stock_val < 3:
        bg_color = "#FF8080"
    # 3. Иначе -> белый
    else:
        bg_color = "#FFFFFF"

    # Создание карточки
    card = QWidget()
    card = QWidget()
    card.setStyleSheet(f"""
        QWidget {{
            background-color: {bg_color};
            border: 1px solid #70B2AF;
            border-radius: 5px;
        }}
    """)
    card.setMinimumHeight(120) 
    main_layout = QHBoxLayout()
    main_layout.setContentsMargins(15, 15, 15, 15)
    
    # Картинка
    image_label = QLabel()
    image_label.setFixedSize(100, 100)
    image_label.setAlignment(Qt.AlignCenter)
    if not pixmap.isNull():
        image_label.setPixmap(pixmap.scaled(100, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation))
    else:
        image_label.setText("[НЕТ ФОТО]")
    main_layout.addWidget(image_label)
    
    # Текстовая часть
    text_layout = QVBoxLayout()
    text_layout.setAlignment(Qt.AlignTop) # Прижимаем текст к верху, чтобы он не расползался
    text_layout.setSpacing(5)
    
    title = QLabel(f"{production} | {name}")
    title.setStyleSheet("font-size: 16px; font-weight: bold; color: #000000; border: none;")
    text_layout.addWidget(title)
    
    cat_label = QLabel(f"Категория: {category}")
    cat_label.setStyleSheet("color: #555555; border: none;")
    text_layout.addWidget(cat_label)
    
    comp_label = QLabel(f"Состав: {composition}")
    comp_label.setStyleSheet("color: #555555; border: none;")
    text_layout.addWidget(comp_label)
    
    stock_label = QLabel(f"В наличии: {stock} шт.")
    text_color = "#8B0000" if stock_val < 3 else "#555555"
    stock_label.setStyleSheet(f"color: {text_color}; font-weight: bold; border: none;")
    text_layout.addWidget(stock_label)
    
    main_layout.addLayout(text_layout)
    
    # БЛОК С ЦЕНАМИ (ПАРА 40)
    price_layout = QVBoxLayout()
    price_layout.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

    # 1. СТАРАЯ ЦЕНА (Перечеркнутая и красная)
    old_price_label = QLabel(f"<s>{int(old_price)} ₽</s>")
    old_price_label.setStyleSheet("color: red; font-size: 14px; border: none;")
    old_price_label.setAlignment(Qt.AlignRight)
    price_layout.addWidget(old_price_label)

    # 2. Скрываем старую цену, если скидки нет
    if discount_percent > 0 and stock_val > 0:
        old_price_label.show()
    else:
        old_price_label.hide()

    # 3. ИТОГОВАЯ ЦЕНА
    if discount_percent > 0:
        new_price_label = QLabel(f"{int(new_price)} ₽")
    else:
        new_price_label = QLabel(f"{int(new_price)} ₽")
        
    if stock_val == 0:
        # Если нет на складе — серая цена (игнорируем скидку)
        new_price_label.setStyleSheet("color: #888888; font-weight: bold; font-size: 18px; border: none;")
    elif discount_percent > 15:
        # Если есть на складе и скидка > 15% — зеленая цена
        new_price_label.setStyleSheet("color: #2E8B57; font-weight: bold; font-size: 18px; border: none;")
    else:
        # Иначе — черная цена
        new_price_label.setStyleSheet("color: black; font-weight: bold; font-size: 18px; border: none;")
        
    new_price_label.setAlignment(Qt.AlignRight)
    price_layout.addWidget(new_price_label)

    main_layout.addLayout(price_layout)
    card.setLayout(main_layout)

    card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    effect = QGraphicsOpacityEffect(card)
    card.setGraphicsEffect(effect)
    
    card.anim = QPropertyAnimation(effect, b"opacity")
    card.anim.setDuration(200)
    
    def enter_event(event):
        card.anim.setStartValue(1.0)
        card.anim.setEndValue(0.9) # Делаем прозрачность чуть меньше, чтобы не было резко
        card.anim.start()
        QWidget.enterEvent(card, event)
        
    def leave_event(event):
        card.anim.setStartValue(0.9)
        card.anim.setEndValue(1.0)
        card.anim.start()
        QWidget.leaveEvent(card, event)

    card.enterEvent = enter_event
    card.leaveEvent = leave_event

    # --- ДОМАШНЕЕ ЗАДАНИЕ: БЛОКИРОВКА ---
    # Если товара нет на складе, делаем карточку полупрозрачной (визуальная блокировка)
    if stock_val == 0:
        card.setEnabled(False)
        card.setStyleSheet(card.styleSheet() + " opacity: 0.7;") 

    # Клик по карточке открывает диалог
    def on_card_click(event):
        if event.button() == Qt.LeftButton:
            main_window.open_product_dialog(product)
    
    card.mousePressEvent = on_card_click

    return card


class ProductDialog(QDialog):
    def __init__(self, product, parent=None):
        super().__init__(parent)
        self.product = product
        self.setWindowTitle("Карточка товара")
        self.resize(800, 600)
        self.setStyleSheet("background-color: #f4f6f8;") 
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # --- БЛОК 1: Название и основная инфа ---
        title = QLabel(f"<b>{product[2]} | {product[4]}</b>") # Производство | Название
        title.setStyleSheet("font-size: 20px; color: #333; background: transparent;")
        layout.addWidget(title)
        
        info_text = QLabel(f"<b>Категория:</b> {product[1]}<br><br><b>В наличии:</b> {product[9]} шт.<br><br><b>Цена:</b> {product[8]} ₽")
        info_text.setStyleSheet("font-size: 14px; color: #333; background: transparent;")
        layout.addWidget(info_text)
        
        # --- БЛОК 2: Картинка и описание ---
        middle_layout = QHBoxLayout()
        
        # Картинка 
        self.img_label = QLabel()
        self.img_label.setFixedSize(200, 200)
        
        img_path = f"resources/{product[3]}" if product[3] else ""
        pixmap = QPixmap(img_path)
        
        if not pixmap.isNull():
            self.img_label.setPixmap(pixmap.scaled(200, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.img_label.setText("Нет фото")
            self.img_label.setAlignment(Qt.AlignCenter)
            

        middle_layout.addWidget(self.img_label)

        # Описание и состав
        desc_layout = QVBoxLayout()
        desc_layout.addWidget(QLabel(f"<b>Описание:</b><br>{product[6]}"))
        desc_layout.addWidget(QLabel(f"<b>Состав:</b><br>{product[7]}"))
        middle_layout.addLayout(desc_layout)
        
        layout.addLayout(middle_layout)
        
        # --- БЛОК 3: Выбор варианта  ---
        layout.addWidget(QLabel("<b>Выберите вариант:</b>"))
        self.size_combo = QComboBox()
        self.size_combo.addItems(["Стандарт", "Размер 16", "Размер 17", "Размер 18"]) # Пока просто для вида
        layout.addWidget(self.size_combo)
        
        # --- БЛОК 4: Количество ---
        layout.addWidget(QLabel("<b>Количество:</b>"))
        self.qty_spin = QSpinBox()
        self.qty_spin.setRange(1, int(product[9]) if product[9] > 0 else 1)
        self.qty_spin.setStyleSheet("padding: 5px; font-size: 14px;")
        layout.addWidget(self.qty_spin)
        
        # --- БЛОК 5: Кнопки ---
        btn_layout = QVBoxLayout()

        # --- Кнопка "В корзину" ---
        self.cart_btn = QPushButton("В корзину")
        self.cart_btn.setStyleSheet("""
            QPushButton {
                background-color: #5cb85c;
                color: white;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #4cae4c;
            }
        """)
        self.cart_btn.clicked.connect(self.add_to_cart)
        btn_layout.addWidget(self.cart_btn)

        # Кнопка "Удалить" (только для администратора)
        if self.parent().role == "Администратор":
            self.delete_btn = QPushButton("Удалить товар")
            self.delete_btn.setStyleSheet("background-color: #FF8080; color: white; font-weight: bold; padding: 10px; border-radius: 5px;")
            self.delete_btn.clicked.connect(self.delete_product)
            layout.addWidget(self.delete_btn)
        
        # Кнопка "Загрузить изображение"
        self.add_btn = QPushButton("Загрузить изображение")
        self.add_btn.setStyleSheet("""
            QPushButton {
                background-color: #cccccc;
                color: #333333;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #b3b3b3;
            }
        """)
        self.add_btn.clicked.connect(self.load_image)
        btn_layout.addWidget(self.add_btn)
        
        # Кнопка "Закрыть" 
        self.close_btn = QPushButton("Закрыть")
        self.close_btn.setStyleSheet("""
            QPushButton {
                background-color: #70B2AF;
                color: white;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #5a9c99;
            }
        """)
        self.close_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.close_btn)
        
        layout.addLayout(btn_layout)

    def delete_product(self):
        reply = QMessageBox.question(
            self, "Удаление", 
            "Вы уверены, что хотите удалить этот товар?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        conn = self.parent().db.get_connection()
        cursor = conn.cursor()
        try:
            # Удаляем остатки со склада
            cursor.execute("DELETE FROM stock_items WHERE product_id = %s", (self.product[0],))
            # Удаляем сам товар
            cursor.execute("DELETE FROM products WHERE id = %s", (self.product[0],))
            
            conn.commit()
            QMessageBox.information(self, "Успех", "Товар удалён!")
            self.parent().load_products()
            self.accept()
            
        except psycopg2.errors.ForeignKeyViolation:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", "Товар нельзя удалить: он есть в заказах")
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", f"Ошибка при удалении: {e}")

        finally:
            cursor.close()
            self.parent().db.release_connection(conn)

    def add_to_cart(self):
        qty = self.qty_spin.value()
        name = self.product[4]
        price = self.product[8]
        product_id = self.product[0]
        
        # Вызываем главное окно ОДИН раз
        self.parent().add_to_cart(name, qty, price, product_id)

        # Закрываем карточку
        self.accept()

    def load_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите изображение", "", "Images (*.png *.jpg *.jpeg)"
        )
        if not file_path:
            return

        # Проверка, что это картинка
        if QPixmap(file_path).isNull():
            QMessageBox.warning(self, "Ошибка", "Файл не является изображением")
            return

        # Копируем в папку resources
        target_name = f"user_{uuid.uuid4().hex[:6]}{file_path[-4:]}"
        target_path = os.path.join("resources", target_name)
        
        try:
            shutil.copy2(file_path, target_path)
            
            # Обновляем БД
            conn = self.parent().db.get_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE products SET image = %s WHERE id = %s", (target_name, self.product[0]))
            conn.commit()
            cursor.close()
            self.parent().db.release_connection(conn)
            
            # Обновляем картинку на экране
            self.img_label.setPixmap(QPixmap(target_path).scaled(150, 150, Qt.KeepAspectRatio))
            QMessageBox.information(self, "Успех", "Изображение обновлено!")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить: {e}")

    def get_data(self):
        return self.qty_spin.value()


class AddOrderDialog(QDialog):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Добавить заказ")
        self.resize(600, 500)
        self.order_id = None # ID созданного заказа
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # 1. Выбор клиента и статуса 
        layout.addWidget(QLabel("Клиент:"))
        self.client_combo = QComboBox()
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, last_name || ' ' || first_name FROM users WHERE role = 'Клиент'")
        for user in cursor.fetchall():
            self.client_combo.addItem(user[1], user[0])
        cursor.close()
        self.db.release_connection(conn)
        layout.addWidget(self.client_combo)

        layout.addWidget(QLabel("Статус:"))
        self.status_combo = QComboBox()
        self.status_combo.addItems(["Новый", "В обработке", "Завершён"])
        self.status_combo.setCurrentIndex(0)
        layout.addWidget(self.status_combo)

        self.btn_create = QPushButton("Создать заказ")
        self.btn_create.clicked.connect(self.create_order)
        layout.addWidget(self.btn_create)

        # 2. Поиск товара
        layout.addWidget(QLabel("Поиск товара:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Введите название...")
        self.search_input.textChanged.connect(self.search_products)
        layout.addWidget(self.search_input)

        # 3. Таблица найденных товаров
        self.products_table = QTableWidget()
        self.products_table.setColumnCount(3)
        self.products_table.setHorizontalHeaderLabels(["Название", "Цена", "Остаток"])
        self.products_table.cellClicked.connect(self.select_product)
        layout.addWidget(self.products_table)

        # Выбор размера 
        layout.addWidget(QLabel("Размер:"))
        self.size_combo = QComboBox()
        self.size_combo.addItems(["Стандарт", "Размер 16", "Размер 17", "Размер 18"]) 
        layout.addWidget(self.size_combo)

        # 4. Выбор количества и кнопка добавления
        layout.addWidget(QLabel("Количество:"))
        self.qty_spin = QSpinBox()
        self.qty_spin.setMinimum(1)
        self.qty_spin.setMaximum(1)
        layout.addWidget(self.qty_spin)

        self.btn_add_item = QPushButton("Добавить в заказ")
        self.btn_add_item.clicked.connect(self.add_item_to_order)
        layout.addWidget(self.btn_add_item)

        # Кнопка "Закрыть"
        self.btn_close = QPushButton("Закрыть")
        self.btn_close.clicked.connect(self.accept)
        layout.addWidget(self.btn_close)

    def create_order(self):
        user_id = self.client_combo.currentData()
        status = self.status_combo.currentText()
        
        conn = self.db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO orders (order_date, user_id, status) VALUES (CURRENT_DATE, %s, %s) RETURNING order_id",
                (user_id, status)
            )
            self.order_id = cursor.fetchone()[0]
            conn.commit()
            QMessageBox.information(self, "Успех", f"Заказ №{self.order_id} создан! Теперь добавьте товары.")
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", f"Ошибка: {e}")
        finally:
            cursor.close()
            self.db.release_connection(conn)

    def search_products(self):
        search = self.search_input.text().strip()
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id, p.name, p.price, 
                   COALESCE((SELECT SUM(quantity) FROM stock_items WHERE product_id = p.id), 0)
            FROM products p
            WHERE p.name ILIKE %s
        """, (f"%{search}%",))
        products = cursor.fetchall()
        cursor.close()
        self.db.release_connection(conn)

        self.products_table.setRowCount(len(products))
        for row, p in enumerate(products):
            self.products_table.setItem(row, 0, QTableWidgetItem(p[1]))
            self.products_table.setItem(row, 1, QTableWidgetItem(str(p[2])))
            self.products_table.setItem(row, 2, QTableWidgetItem(str(p[3])))

    def select_product(self, row, column):
        name = self.products_table.item(row, 0).text()
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id, p.price, 
                   COALESCE((SELECT SUM(quantity) FROM stock_items WHERE product_id = p.id), 0)
            FROM products p WHERE p.name = %s
        """, (name,))
        p = cursor.fetchone()
        
        if p:
            self.selected_product_id = p[0]
            self.selected_price = p[1]
            self.qty_spin.setMaximum(int(p[2]) if p[2] > 0 else 1)
            
            # Загружаем размеры
            self.size_combo.clear()
            cursor.execute("""
                SELECT DISTINCT v.name 
                FROM stock_items s
                JOIN product_variation v ON s.variation_id = v.variation_id
                WHERE s.product_id = %s
            """, (self.selected_product_id,))
            variants = cursor.fetchall()
            if variants:
                for v in variants:
                    self.size_combo.addItem(v[0])
            else:
                self.size_combo.addItem("16")
                
        cursor.close()
        self.db.release_connection(conn)

    def add_item_to_order(self):
        if not self.order_id:
            QMessageBox.warning(self, "Ошибка", "Сначала создайте заказ")
            return
        if not hasattr(self, 'selected_product_id'):
            QMessageBox.warning(self, "Ошибка", "Выберите товар")
            return

        qty = self.qty_spin.value()
        conn = self.db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (%s, %s, %s, %s)",
                (self.order_id, self.selected_product_id, qty, self.selected_price)
            )
            conn.commit()
            QMessageBox.information(self, "Успех", "Товар добавлен в заказ!")
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", f"Ошибка: {e}")
        finally:
            cursor.close()
            self.db.release_connection(conn)

class EditOrderDialog(QDialog):
    def __init__(self, db, order_id, parent=None):
        super().__init__(parent)
        self.db = db
        self.order_id = order_id
        self.setWindowTitle("Редактировать заказ")
        self.resize(400, 300)
        self.setup_ui()
        self.load_order_data()
        self.load_items()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Дата заказа
        layout.addWidget(QLabel("Дата заказа:"))
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        layout.addWidget(self.date_edit)

        self.save_date_btn = QPushButton("Сохранить дату")
        self.save_date_btn.clicked.connect(self.save_date)
        layout.addWidget(self.save_date_btn)

        # Таблица состава заказа
        layout.addWidget(QLabel("Состав заказа:"))
        self.items_table = QTableWidget()
        self.items_table.setColumnCount(4)
        self.items_table.setHorizontalHeaderLabels(["Товар", "Кол-во", "Сумма", "ID"])
        self.items_table.setColumnHidden(3, True)
        layout.addWidget(self.items_table)
        
        self.delete_item_btn = QPushButton("Удалить позицию")
        self.delete_item_btn.clicked.connect(self.remove_item)
        layout.addWidget(self.delete_item_btn)
        
        # Клиент
        layout.addWidget(QLabel("Клиент:"))
        self.client_combo = QComboBox()
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, last_name || ' ' || first_name FROM users WHERE role = 'Клиент'")
        for user in cursor.fetchall():
            self.client_combo.addItem(user[1], user[0])
        cursor.close()
        self.db.release_connection(conn)
        layout.addWidget(self.client_combo)
        
        # Статус
        layout.addWidget(QLabel("Статус:"))
        self.status_combo = QComboBox()
        self.status_combo.addItems(["Новый", "В обработке", "Завершён"])
        layout.addWidget(self.status_combo)
        
        # Кнопки
        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("Сохранить")
        self.save_btn.clicked.connect(self.save_order)
        btn_layout.addWidget(self.save_btn)
        
        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(btn_layout)

    def load_items(self):
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT oi.order_item_id, p.name, oi.quantity, (oi.quantity * oi.price) AS total
            FROM order_items oi
            LEFT JOIN products p ON oi.product_id = p.id
            WHERE oi.order_id = %s
        """, (self.order_id,))
        items = cursor.fetchall()
        cursor.close()
        self.db.release_connection(conn)
        
        self.items_table.setRowCount(len(items))
        for row, item in enumerate(items):
            self.items_table.setItem(row, 0, QTableWidgetItem(item[1] or "Товар удален"))
            self.items_table.setItem(row, 1, QTableWidgetItem(str(item[2])))
            self.items_table.setItem(row, 2, QTableWidgetItem(str(item[3])))
            # Скрытый ID позиции
            self.items_table.setItem(row, 3, QTableWidgetItem(str(item[0])))
        self.items_table.setColumnHidden(3, True)

    def save_date(self):
        new_date = self.date_edit.date().toString("yyyy-MM-dd")
        conn = self.db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE orders SET order_date = %s WHERE order_id = %s", (new_date, self.order_id))
            conn.commit()
            QMessageBox.information(self, "Успех", "Дата обновлена!")
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", f"Ошибка: {e}")
        finally:
            cursor.close()
            self.db.release_connection(conn)

    def load_order_data(self):
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT order_date, user_id, status FROM orders WHERE order_id = %s", (self.order_id,))
        order = cursor.fetchone()
        cursor.close()
        self.db.release_connection(conn)
        
        if order:
            self.date_edit.setDate(order[0])
            # Ищем клиента в комбобоксе по ID
            index = self.client_combo.findData(order[1])
            if index >= 0:
                self.client_combo.setCurrentIndex(index)
            # Устанавливаем статус
            status_index = self.status_combo.findText(order[2] if order[2] else "Новый")
            if status_index >= 0:
                self.status_combo.setCurrentIndex(status_index)

    def remove_item(self):
        row = self.items_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите позицию")
            return
        item = self.items_table.item(row, 3) 
        if not item:
            QMessageBox.warning(self, "Ошибка", "Не удалось получить ID позиции")
            return
            
        item_id = int(self.items_table.item(row, 3).text()) # Берем из скрытой колонки
        
        conn = self.db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM order_items WHERE order_item_id = %s", (item_id,))
            conn.commit()
            QMessageBox.information(self, "Успех", "Позиция удалена!")
            self.load_items() # Обновляем таблицу
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", f"Ошибка: {e}")
        finally:
            cursor.close()
            self.db.release_connection(conn)

    def save_order(self):
        date = self.date_edit.date().toString("yyyy-MM-dd")
        user_id = self.client_combo.currentData()
        status = self.status_combo.currentText()
        
        conn = self.db.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE orders SET order_date = %s, user_id = %s, status = %s 
                WHERE order_id = %s
            """, (date, user_id, status, self.order_id))
            conn.commit()
            QMessageBox.information(self, "Успех", "Заказ обновлён!")
            self.parent().load_orders() # Обновляем список в главном окне
            self.accept()
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", f"Ошибка: {e}")
        finally:
            cursor.close()
            self.db.release_connection(conn)

class MainWindow(QMainWindow):
    def __init__(self, role_id=None, full_name=None, user_id=None):
        super().__init__()
        self.setStyleSheet("""
            QMainWindow {
                background-color: #FFFFFF;
                font-family: Calibri;
            }
        """)
        self.role_id = role_id
        self.role = role_id  
        self.full_name = full_name
        self.user_id = user_id
        self.cart = []
        self.db = Database()
        
        self.setWindowTitle("Ювелирный — Каталог")
        self.resize(900, 700)
        self.setWindowIcon(QIcon("resources/icon.ico"))
        
        self.setup_ui()
        self.setup_role_interface()

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout()
        central.setLayout(main_layout)
        
        # --- HEADER ---
        header_widget = QWidget()
        header_widget.setStyleSheet("background-color: #D2F6E7;")
        top_layout = QHBoxLayout(header_widget)
        top_layout.setContentsMargins(10, 5, 10, 5) 
        
        logo = QLabel()
        pixmap = QPixmap("resources/logo.png")
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaled(50, 50, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        top_layout.addWidget(logo)
        
        title = QLabel("Ювелирный магазин")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #70B2AF; margin-left: 10px;")
        top_layout.addWidget(title)
        
        top_layout.addStretch()

        if self.full_name:
            self.icon_label = QLabel()
            icon = self.style().standardIcon(self.style().StandardPixmap.SP_MessageBoxInformation)
            self.icon_label.setPixmap(icon.pixmap(24, 24))
            top_layout.addWidget(self.icon_label)

            self.fio_label = QLabel(f"{self.full_name} ({self.role_id})")
            self.fio_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #333333; margin-right: 15px; margin-left: 5px;")
            top_layout.addWidget(self.fio_label)

        # Кнопки ролей
        self.order_button = QPushButton("Оформить заказ")
        self.manager_button = QPushButton("Заказы (менеджер)")
        self.admin_button = QPushButton("Админ-панель")
        
        # Привязка кнопок к действиям
        self.order_button.clicked.connect(lambda: self.switch_page(3))
        self.manager_button.clicked.connect(lambda: [self.load_orders(), self.stacked_widget.setCurrentIndex(1)])
        self.admin_button.clicked.connect(lambda: self.switch_page(1))   # Админ-панель -> Туда же
        
        for btn in [self.order_button, self.manager_button, self.admin_button]:
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #70B2AF;
                    color: white;
                    font-family: Calibri;
                    border-radius: 4px;
                    padding: 5px 10px;
                }
                QPushButton:hover {
                    background-color: #5a9c99;
                }
            """)

        
        top_layout.addWidget(self.order_button)
        top_layout.addWidget(self.manager_button)
        top_layout.addWidget(self.admin_button)

        # Кнопка Выход
        self.logout_button = QPushButton("Выход")
        self.logout_button.setStyleSheet("background-color: #FF8080; color: white; font-weight: bold; padding: 5px 15px;")
        self.logout_button.clicked.connect(self.logout)
        self.back_button = QPushButton("Назад")
        self.back_button.setStyleSheet("background-color: #FFB347; color: white; font-weight: bold; padding: 5px 15px;")
        self.back_button.clicked.connect(self.go_back)
        top_layout.addWidget(self.back_button)
        top_layout.addWidget(self.logout_button)
        
        main_layout.addWidget(header_widget)


        filter_layout = QHBoxLayout()
        
        # 1. Поиск
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по названию...")
        self.search_input.textChanged.connect(self.load_products)
        filter_layout.addWidget(self.search_input, 2) # 2 - чтобы поиск занимал больше места
        
        # 2. Фильтр по категориям
        self.filter_combo = QComboBox()
        self.filter_combo.addItem("Все категории")
        categories = self.db.get_categories() 
        self.filter_combo.addItems(categories)
        self.filter_combo.currentIndexChanged.connect(self.load_products)
        filter_layout.addWidget(self.filter_combo, 1)
        
        # 3. Сортировка
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["По возрастанию", "По убыванию", "По названию (А-Я)"])
        self.sort_combo.currentIndexChanged.connect(self.load_products)
        filter_layout.addWidget(self.sort_combo, 1)

        # Фильтр по производителю 
        self.prod_combo = QComboBox()
        self.prod_combo.addItem("Все производители")
        productions = self.db.get_productions()
        self.prod_combo.addItems(productions)
        self.prod_combo.currentIndexChanged.connect(self.load_products)
        filter_layout.addWidget(self.prod_combo, 1) 
        
        # Добавляем всю панель в главный слой
        main_layout.addLayout(filter_layout)

        # --- НАВИГАЦИЯ (QStackedWidget) ---
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # Страница 0: Каталог
        self.catalog_page = QWidget()
        catalog_page_layout = QVBoxLayout()
        catalog_page_layout.setContentsMargins(0, 0, 0, 0)
        
    
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        catalog_container = QWidget()
        self.catalog_layout = QVBoxLayout() 
        self.catalog_layout.setSpacing(10) 
        self.catalog_layout.setAlignment(Qt.AlignTop)
        catalog_container.setLayout(self.catalog_layout) 
        self.scroll.setWidget(catalog_container)
        
        catalog_page_layout.addWidget(self.scroll)
        self.catalog_page.setLayout(catalog_page_layout)
        self.stacked_widget.addWidget(self.catalog_page) # Индекс 0

        # Страница 1: Заказы (таблица)
        self.orders_page = QWidget()
        orders_layout = QVBoxLayout()
        self.orders_table = QTableWidget()
        self.orders_table.setColumnCount(5)
        self.orders_table.setHorizontalHeaderLabels(["Дата", "ФИО клиента", "Сумма", "Статус", "ID"])
        self.orders_table.setColumnHidden(4, True)
        self.orders_table.setSelectionBehavior(QAbstractItemView.SelectRows) # Выделение строки
        self.orders_table.cellClicked.connect(self.on_order_click) # Клик по заказу
        orders_layout.addWidget(self.orders_table)
        self.orders_page.setLayout(orders_layout)
        self.stacked_widget.addWidget(self.orders_page) # Индекс 1

        # Кнопка редактирования заказа (только для администратора)
        self.edit_order_btn = QPushButton("Редактировать заказ")
        self.edit_order_btn.clicked.connect(self.open_edit_order)
        orders_layout.addWidget(self.edit_order_btn)

        # Кнопка удаления заказа (только для администратора)
        self.delete_order_btn = QPushButton("Удалить заказ")
        self.delete_order_btn.clicked.connect(self.delete_order)
        orders_layout.addWidget(self.delete_order_btn)


        # Кнопка добавления заказа
        self.add_order_btn = QPushButton("Добавить заказ")
        self.add_order_btn.clicked.connect(self.open_add_order)
        orders_layout.addWidget(self.add_order_btn)

        # Таблица состава заказа
        self.details_table = QTableWidget()
        self.details_table.setColumnCount(4)
        self.details_table.setHorizontalHeaderLabels(["Товар", "Кол-во", "Цена", "Сумма"])
        orders_layout.addWidget(self.details_table)
        
        # Итоговая сумма
        self.orders_total_label = QLabel("Итого: 0 ₽")
        self.orders_total_label.setStyleSheet("font-size: 16px; font-weight: bold;") # <--- ЗДЕСЬ
        orders_layout.addWidget(self.orders_total_label)

        # Страница 2: Карточка товара 
        self.product_page = QWidget()
        product_layout = QVBoxLayout()
        product_layout.addWidget(QLabel("Страница товара (в разработке)"))
        self.product_page.setLayout(product_layout)
        self.stacked_widget.addWidget(self.product_page) # Индекс 2


        # Страница 3: Корзина
        self.cart_page = QWidget()
        cart_layout = QVBoxLayout()
        # Таблица корзины
        self.cart_table = QTableWidget()
        self.cart_table.setColumnCount(5)
        self.cart_table.setHorizontalHeaderLabels(["Наименование", "Количество", "Цена", "Сумма", "ID"])
        self.cart_table.setColumnHidden(4, True) 
        self.cart_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        cart_layout.addWidget(self.cart_table)

        # Поле для изменения количества
        qty_layout = QHBoxLayout()
        qty_layout.addWidget(QLabel("Новое количество:"))
        self.change_qty_spin = QSpinBox()
        self.change_qty_spin.setMinimum(1)
        qty_layout.addWidget(self.change_qty_spin)
        
        self.btn_change_qty = QPushButton("Изменить")
        self.btn_change_qty.clicked.connect(self.change_quantity)
        qty_layout.addWidget(self.btn_change_qty)
        
        cart_layout.addLayout(qty_layout)

        # Надпись для Итого
        self.total_label = QLabel("Итого: 0 ₽")
        self.total_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #333; margin-top: 10px;")
        cart_layout.addWidget(self.total_label)

        # Кнопка Удалить
        self.remove_btn = QPushButton("Удалить выбранный товар")
        self.remove_btn.setStyleSheet("background-color: #FF8080; color: white; font-weight: bold; padding: 10px; border-radius: 5px;")
        self.remove_btn.clicked.connect(self.remove_from_cart)
        cart_layout.addWidget(self.remove_btn)
        
        self.checkout_btn = QPushButton("Оформить заказ")
        self.checkout_btn.clicked.connect(self.checkout)
        cart_layout.addWidget(self.checkout_btn)
        
        self.cart_page.setLayout(cart_layout)
        self.stacked_widget.addWidget(self.cart_page) # Индекс 3

        # Добавляем QStackedWidget в главный слой
        main_layout.addWidget(self.stacked_widget)
        
        # Говорим главному слою, что каталог должен занимать всё место
        main_layout.setStretchFactor(self.stacked_widget, 1)

        self.load_products()

        self.load_orders() # Загружаем заказы в таблицу

    def setup_role_interface(self):
        # По умолчанию скрываем все кнопки (Гость)
        self.order_button.hide()
        self.manager_button.hide()
        self.admin_button.hide()
        
        # Показываем кнопки по роли
        if self.role_id == "Клиент":
            self.order_button.show()
        elif self.role_id == "Менеджер":
            self.order_button.show()
            self.manager_button.show()
        elif self.role_id == "Администратор":
            self.order_button.show()
            self.manager_button.show()
            self.admin_button.show()
        if self.role_id == "Администратор":
            self.edit_order_btn.show()
        else:
            self.edit_order_btn.hide()

        if self.role_id == "Администратор":
            self.delete_order_btn.show()
        else:
            self.delete_order_btn.hide()

    def load_products(self):
        """
        Загружает товары из базы данных и отрисовывает карточки в каталоге.
        Учитывает текущие значения фильтров, поиска и сортировки.
        """
        # 1. Получаем значения из фильтров
        search_text = self.search_input.text()
        current_category = self.filter_combo.currentText()
        current_prod = self.prod_combo.currentText()
        current_sort = self.sort_combo.currentText()
        
        # 2. Очищаем каталог
        while self.catalog_layout.count():
            item = self.catalog_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
                
        # 3. Получаем все товары из БД
        products = self.db.get_products(search=search_text, category=current_category, production=current_prod, sort_order=current_sort)
        

        unique_products = []
        seen_names = set() 
        
        for product in products:
            name = product[4] 
            if name not in seen_names:
                unique_products.append(product)
                seen_names.add(name)
                
        # 5. Рисуем только уникальные карточки
        for product in unique_products:
            card = create_card(product, self)
            self.catalog_layout.addWidget(card)
            
        self.catalog_layout.addStretch()

    def on_order_click(self, row, column):
        order_id = int(self.orders_table.item(row, 4).text()) # Берем ID из 5-й колонки
        self.load_order_details(order_id)
        self.load_total(order_id)

    def logout(self):
        reply = QMessageBox.question(
            self, "Выход", "Вы уверены, что хотите выйти?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            from login_window import LoginWindow
            self.login_window = LoginWindow(self.db)
            self.login_window.show()
            self.close()

    def load_orders(self):
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT o.order_id, o.order_date, 
                   CONCAT_WS(' ', u.last_name, u.first_name, u.middle_name) AS full_name,
                   COALESCE(SUM(oi.quantity * oi.price), 0) AS total,
                   o.status
            FROM orders o
            LEFT JOIN users u ON o.user_id = u.id
            LEFT JOIN order_items oi ON o.order_id = oi.order_id
            GROUP BY o.order_id, u.last_name, u.first_name, u.middle_name, o.status
            ORDER BY o.order_date DESC
        """)
        orders = cursor.fetchall()
        cursor.close()
        self.db.release_connection(conn)
        
        self.orders_table.setRowCount(len(orders))
        for row, order in enumerate(orders):
            self.orders_table.setItem(row, 0, QTableWidgetItem(str(order[1]))) # Дата
            self.orders_table.setItem(row, 1, QTableWidgetItem(order[2] or "Неизвестно")) # ФИО
            self.orders_table.setItem(row, 2, QTableWidgetItem(str(order[3]))) # Сумма
            self.orders_table.setItem(row, 3, QTableWidgetItem(order[4] or "Новый")) # СТАТУС
            self.orders_table.setItem(row, 4, QTableWidgetItem(str(order[0]))) #  ID ЗАКАЗА

    def open_edit_order(self):
        row = self.orders_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите заказ")
            return
        
        order_id = int(self.orders_table.item(row, 4).text())
        dialog = EditOrderDialog(self.db, order_id, self)
        if dialog.exec() == QDialog.Accepted:
            self.load_orders() # <--- Обновляем список

    def delete_order(self):
        row = self.orders_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите заказ")
            return
        
        # Берем ID из скрытой 5-й колонки
        order_id = int(self.orders_table.item(row, 4).text())
        
        # Подтверждение
        reply = QMessageBox.question(
            self, "Удаление", 
            "Вы уверены, что хотите удалить заказ?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return
        
        conn = self.db.get_connection()
        cursor = conn.cursor()
        try:
            # 1. Сначала удаляем состав заказа
            cursor.execute("DELETE FROM order_items WHERE order_id = %s", (order_id,))
            # 2. Потом сам заказ
            cursor.execute("DELETE FROM orders WHERE order_id = %s", (order_id,))
            
            conn.commit()
            QMessageBox.information(self, "Успех", "Заказ удалён!")
            self.load_orders() # Обновляем список
            
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", f"Ошибка при удалении: {e}")
        finally:
            cursor.close()
            self.db.release_connection(conn)

    def open_add_order(self):
        dialog = AddOrderDialog(self.db, self)
        if dialog.exec() == QDialog.Accepted:
            self.load_orders() 

    def load_order_details(self, order_id):
        if not order_id:
            return
            
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COALESCE(p.name, 'Товар удален') AS name, 
                   oi.quantity, oi.price, 
                   (oi.quantity * oi.price) AS total
            FROM order_items oi
            LEFT JOIN products p ON oi.product_id = p.id
            WHERE oi.order_id = %s
        """, (order_id,))
        items = cursor.fetchall()
        cursor.close()
        self.db.release_connection(conn)
        
        self.details_table.setRowCount(len(items))
        for row, item in enumerate(items):
            self.details_table.setItem(row, 0, QTableWidgetItem(item[0]))
            self.details_table.setItem(row, 1, QTableWidgetItem(str(item[1])))
            self.details_table.setItem(row, 2, QTableWidgetItem(str(item[2])))
            self.details_table.setItem(row, 3, QTableWidgetItem(str(item[3])))

    def load_total(self, order_id):
        if not order_id:
            return
            
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COALESCE(SUM(quantity * price), 0) FROM order_items WHERE order_id = %s", (order_id,))
        total = cursor.fetchone()[0]
        print(f"DEBUG: Найдено total = {total}")
        cursor.close()
        self.db.release_connection(conn)
        
        self.orders_total_label.setText(f"Итого: {total} ₽")

    def open_product_dialog(self, product):
        dialog = ProductDialog(product, self)
        dialog.exec() 
        self.load_products() 
        
    def add_to_cart(self, name, quantity, price, product_id):
        print(f"DEBUG: Добавляем товар {name}, ID={product_id}")
        self.cart.append({"name": name, "qty": quantity, "price": price, "id": product_id})
        # Проверяем, есть ли уже такой товар в корзине
        for row in range(self.cart_table.rowCount()):
            if self.cart_table.item(row, 4).text() == str(product_id): # Сравниваем ID
                # Если есть, увеличиваем количество
                current_qty = int(self.cart_table.item(row, 1).text())
                new_qty = current_qty + quantity
                self.cart_table.setItem(row, 1, QTableWidgetItem(str(new_qty)))
                self.cart_table.setItem(row, 3, QTableWidgetItem(str(new_qty * price)))
                self.update_total()
                return 

        # Если товара нет, добавляем новую строку
        row = self.cart_table.rowCount()
        self.cart_table.insertRow(row)
        self.cart_table.setItem(row, 0, QTableWidgetItem(name))
        self.cart_table.setItem(row, 1, QTableWidgetItem(str(quantity)))
        self.cart_table.setItem(row, 2, QTableWidgetItem(str(price)))
        self.cart_table.setItem(row, 3, QTableWidgetItem(str(quantity * price)))
        self.cart_table.setItem(row, 4, QTableWidgetItem(str(product_id)))
        self.update_total()

        QMessageBox.information(self, "Успех", f"Товар '{name}' добавлен в корзину!")

    def remove_from_cart(self):
        row = self.cart_table.currentRow()
        if row >= 0:
            del self.cart[row] # Удаляем из списка
            self.cart_table.removeRow(row) # Удаляем из таблицы
            self.update_total()

    def change_quantity(self):
        row = self.cart_table.currentRow()
        if row >= 0:
            new_qty = self.change_qty_spin.value()
            price = float(self.cart_table.item(row, 2).text())
            
            # Обновляем количество и сумму в таблице
            self.cart_table.setItem(row, 1, QTableWidgetItem(str(new_qty)))
            self.cart_table.setItem(row, 3, QTableWidgetItem(str(new_qty * price)))
            
            # Обновляем данные в списке self.cart 
            self.cart[row]["qty"] = new_qty
            
            self.update_total()

    def update_total(self):
        total = 0
        for row in range(self.cart_table.rowCount()):
            total += float(self.cart_table.item(row, 3).text())
        if self.cart_table.rowCount() == 0:
            self.total_label.setText("Итого: 0 ₽")
        else:
            self.total_label.setText(f"Итого: {total} ₽")

    def remove_from_cart(self):
        row = self.cart_table.currentRow()
        if row >= 0:
            self.cart_table.removeRow(row)
            self.update_total()

    def checkout(self):
        if len(self.cart) == 0:
            QMessageBox.warning(self, "Ошибка", "Корзина пуста")
            return

        conn = self.db.get_connection()
        cursor = conn.cursor()
        try:
            # --- 1. ПРОВЕРКА ОСТАТКОВ (перед заказом) ---
            for item in self.cart:
                product_id = item["id"]
                qty = item["qty"]
                print(f"DEBUG: Обновляем товар ID={product_id}, Количество={qty}") 
                
                # Суммируем остатки по всем размерам (stock_items)
                cursor.execute("SELECT COALESCE(SUM(quantity), 0) FROM stock_items WHERE product_id = %s", (product_id,))
                stock = cursor.fetchone()[0]
                
                if stock < qty:
                    QMessageBox.critical(self, "Ошибка", f"Недостаточно товара (ID {product_id}) на складе. В наличии: {stock}")
                    return

            # --- 2. СОХРАНЕНИЕ ЗАКАЗА ---
            cursor.execute(
                "INSERT INTO orders (order_date, user_id) VALUES (CURRENT_DATE, %s) RETURNING order_id",
                (self.user_id,)
            )
            order_id = cursor.fetchone()[0]

            # --- 3. СОХРАНЕНИЕ СОСТАВА И ОБНОВЛЕНИЕ ОСТАТКОВ (в цикле) ---
            for item in self.cart:
                product_id = item["id"]
                qty = item["qty"]
                price = item["price"]
                
                # Сохраняем состав заказа
                cursor.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (%s, %s, %s, %s)",
                    (order_id, product_id, qty, price)
                )
                
                # Уменьшаем остатки на складе
                cursor.execute(
                    "UPDATE stock_items SET quantity = quantity - %s WHERE product_id = %s",
                    (qty, product_id)
                )
                
                # Проверяем, что запись обновилась
                if cursor.rowcount == 0:
                    raise Exception(f"Нет остатков для товара (ID {product_id})")

            # --- 4. ПОДТВЕРЖДАЕМ ИЗМЕНЕНИЯ ---
            conn.commit()
            QMessageBox.information(self, "Успех", "Заказ успешно оформлен!")

            # Очищаем корзину и обновляем каталог
            self.cart = []
            self.cart_table.setRowCount(0)
            self.update_total()
            self.load_products() # Обновляем каталог, чтобы увидеть новые остатки

        except Exception as e:
            # --- 5. ОТКАТЫВАЕМ ПРИ ОШИБКЕ ---
            conn.rollback()
            QMessageBox.critical(self, "Ошибка", f"Ошибка при сохранении: {e}")
        finally:
            cursor.close()
            self.db.release_connection(conn)

    def go_back(self):
        # Всегда возвращаемся в каталог (индекс 0)
        self.switch_page(0)

    def switch_page(self, index):
        self.stacked_widget.setCurrentIndex(index)
        if index == 0:
            self.setWindowTitle("Ювелирный — Каталог")
        elif index == 1:
            self.setWindowTitle("Ювелирный — Заказы")


    def closeEvent(self, event):
        if self.db:
            self.db.close_all()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    from login_window import LoginWindow
    
    db = Database()
    window = LoginWindow(db)
    window.show()
    
    sys.exit(app.exec())