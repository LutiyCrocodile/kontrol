import sys
import hashlib
import MySQLdb as mdb
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QTableWidget, QTableWidgetItem, QTabWidget,
                             QTextEdit, QComboBox, QMessageBox, QDialog,
                             QFileDialog, QHeaderView, QFormLayout,
                             QGroupBox, QStackedWidget)
from PyQt6.QtCore import Qt, QDateTime
from PyQt6.QtGui import QFont
from datetime import datetime


# Класс для окна авторизации
class LoginWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Авторизация")
        self.setFixedSize(300, 200)

        layout = QVBoxLayout()

        form_layout = QFormLayout()
        self.login_edit = QLineEdit()
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        form_layout.addRow("Логин:", self.login_edit)
        form_layout.addRow("Пароль:", self.password_edit)

        layout.addLayout(form_layout)

        self.login_btn = QPushButton("Войти")
        self.login_btn.clicked.connect(self.authenticate)
        layout.addWidget(self.login_btn)

        self.setLayout(layout)
        self.db_connection = DatabaseConnection()

    def authenticate(self):
        login = self.login_edit.text()
        password = self.password_edit.text()

        if not login or not password:
            QMessageBox.warning(self, "Ошибка", "Заполните все поля")
            return

        user = self.db_connection.authenticate_user(login, password)
        if user:
            self.accept()
            return user
        else:
            QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль")
            return None


# Класс для подключения к базе данных
class DatabaseConnection:
    def __init__(self):
        self.connection = None
        self.connect()

    def connect(self):
        try:
            self.connection = mdb.connect(
                "localhost",
                "root",
                "",
                "kontrol"
            )
        except Exception as e:
            print(f"Ошибка подключения к базе данных: {e}")

    def authenticate_user(self, login, password):
        try:
            cursor = self.connection.cursor()
            password_hash = hashlib.md5(password.encode()).hexdigest()

            cursor.execute(
                "SELECT id, login, role FROM users WHERE login = %s AND password_hash = %s",
                (login, password_hash)
            )
            user = cursor.fetchone()
            cursor.close()

            if user:
                return {'id': user[0], 'login': user[1], 'role': user[2]}
            return None
        except Exception as e:
            print(f"Ошибка аутентификации: {e}")
            return None

    def get_user_tickets(self, user_id):
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT t.id, t.equipment_type, t.model, t.problem_description, 
                       t.status, t.priority, t.created_at
                FROM tickets t
                WHERE t.user_id = %s
                ORDER BY t.created_at DESC
            """, (user_id,))
            tickets = cursor.fetchall()
            cursor.close()
            return tickets
        except Exception as e:
            print(f"Ошибка получения заявок: {e}")
            return []

    def get_all_tickets(self):
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT t.id, t.equipment_type, t.model, t.problem_description, 
                       t.status, t.priority, t.created_at, t.client_name
                FROM tickets t
                ORDER BY t.created_at DESC
            """)
            tickets = cursor.fetchall()
            cursor.close()
            return tickets
        except Exception as e:
            print(f"Ошибка получения всех заявок: {e}")
            return []

    def create_ticket(self, user_id, equipment_type, model, problem_description, client_name, client_phone):
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO tickets (user_id, equipment_type, model, problem_description, client_name, client_phone)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (user_id, equipment_type, model, problem_description, client_name, client_phone))
            ticket_id = True
            self.connection.commit()
            cursor.close()
            return ticket_id
        except Exception as e:
            print(f"Ошибка создания заявки: {e}")
            return None

    def update_ticket_status(self, ticket_id, status):
        try:
            cursor = self.connection.cursor()
            cursor.execute(f"""UPDATE tickets SET status = '{status}', updated_at = CURRENT_TIMESTAMP WHERE id = {ticket_id}""")
            self.connection.commit()
            cursor.close()
            return True
        except Exception as e:
            print(f"Ошибка обновления статуса: {e}")
            return False


# Главное окно приложения
class MainWindow(QMainWindow):
    def __init__(self, user_data):
        super().__init__()
        self.user_data = user_data
        self.db_connection = DatabaseConnection()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle(f"Система учета заявок на ремонт - {self.user_data['login']} ({self.user_data['role']})")
        self.setGeometry(100, 100, 1000, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # Создаем вкладки в зависимости от роли пользователя
        self.tabs = QTabWidget()

        if self.user_data['role'] == 'user':
            self.setup_user_tabs()
        elif self.user_data['role'] == 'operator':
            self.setup_operator_tabs()
        elif self.user_data['role'] == 'master':
            self.setup_master_tabs()

        layout.addWidget(self.tabs)

    def setup_user_tabs(self):
        # Вкладка для просмотра заявок
        self.user_tickets_tab = QWidget()
        user_layout = QVBoxLayout(self.user_tickets_tab)

        # Кнопка для создания новой заявки
        new_ticket_btn = QPushButton("Создать новую заявку")
        new_ticket_btn.clicked.connect(self.show_create_ticket_dialog)
        user_layout.addWidget(new_ticket_btn)

        # Таблица с заявками пользователя
        self.user_tickets_table = QTableWidget()
        self.user_tickets_table.setColumnCount(7)
        self.user_tickets_table.setHorizontalHeaderLabels([
            "ID", "Тип оборудования", "Модель", "Описание проблемы",
            "Статус", "Приоритет", "Дата создания"
        ])
        user_layout.addWidget(self.user_tickets_table)

        self.tabs.addTab(self.user_tickets_tab, "Мои заявки")
        self.load_user_tickets()

    def setup_operator_tabs(self):
        # Вкладка для управления заявками
        operator_tab = QWidget()
        operator_layout = QVBoxLayout(operator_tab)

        # Таблица со всеми заявками
        self.all_tickets_table = QTableWidget()
        self.all_tickets_table.setColumnCount(8)
        self.all_tickets_table.setHorizontalHeaderLabels([
            "ID", "Тип оборудования", "Модель", "Описание проблемы",
            "Статус", "Приоритет", "Дата создания", "Клиент"
        ])
        operator_layout.addWidget(self.all_tickets_table)

        # Кнопки для оператора
        btn_layout = QHBoxLayout()
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(self.load_all_tickets)
        btn_layout.addWidget(refresh_btn)

        operator_layout.addLayout(btn_layout)

        self.tabs.addTab(operator_tab, "Управление заявками")
        self.load_all_tickets()

    def setup_master_tabs(self):
        # Вкладка для мастера
        master_tab = QWidget()
        master_layout = QVBoxLayout(master_tab)

        # Таблица с заявками для мастера
        self.master_tickets_table = QTableWidget()
        self.master_tickets_table.setColumnCount(8)
        self.master_tickets_table.setHorizontalHeaderLabels([
            "ID", "Тип оборудования", "Модель", "Описание проблемы",
            "Статус", "Приоритет", "Дата создания", "Клиент"
        ])
        master_layout.addWidget(self.master_tickets_table)

        # Кнопки для мастера
        btn_layout = QHBoxLayout()
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(self.load_all_tickets)
        btn_layout.addWidget(refresh_btn)

        status_btn = QPushButton("Изменить статус")
        status_btn.clicked.connect(self.change_ticket_status)
        btn_layout.addWidget(status_btn)

        master_layout.addLayout(btn_layout)

        self.tabs.addTab(master_tab, "Мои задачи")
        self.load_all_tickets()

    def load_user_tickets(self):
        tickets = self.db_connection.get_user_tickets(self.user_data['id'])
        self.user_tickets_table.setRowCount(len(tickets))

        for row, ticket in enumerate(tickets):
            for col, value in enumerate(ticket):
                self.user_tickets_table.setItem(row, col, QTableWidgetItem(str(value)))

    def load_all_tickets(self):
        tickets = self.db_connection.get_all_tickets()
        if self.user_data['role'] == 'operator':
            table = self.all_tickets_table
        else:
            table = self.master_tickets_table

        table.setRowCount(len(tickets))

        for row, ticket in enumerate(tickets):
            for col, value in enumerate(ticket):
                table.setItem(row, col, QTableWidgetItem(str(value)))

    def show_create_ticket_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Создание новой заявки")
        dialog.setFixedSize(400, 500)

        layout = QVBoxLayout()
        form_layout = QFormLayout()

        equipment_type_edit = QLineEdit()
        model_edit = QLineEdit()
        problem_edit = QTextEdit()
        client_name_edit = QLineEdit()
        client_phone_edit = QLineEdit()

        form_layout.addRow("Тип оборудования:", equipment_type_edit)
        form_layout.addRow("Модель:", model_edit)
        form_layout.addRow("Описание проблемы:", problem_edit)
        form_layout.addRow("ФИО клиента:", client_name_edit)
        form_layout.addRow("Телефон клиента:", client_phone_edit)

        layout.addLayout(form_layout)

        btn_layout = QHBoxLayout()
        create_btn = QPushButton("Создать")
        cancel_btn = QPushButton("Отмена")

        create_btn.clicked.connect(lambda: self.create_ticket(
            equipment_type_edit.text(),
            model_edit.text(),
            problem_edit.toPlainText(),
            client_name_edit.text(),
            client_phone_edit.text(),
            dialog
        ))
        cancel_btn.clicked.connect(dialog.reject)

        btn_layout.addWidget(create_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        dialog.setLayout(layout)
        dialog.exec()

    def create_ticket(self, equipment_type, model, problem, client_name, client_phone, dialog):
        if not all([equipment_type, problem, client_name]):
            QMessageBox.warning(self, "Ошибка", "Заполните обязательные поля")
            return

        ticket_id = self.db_connection.create_ticket(
            self.user_data['id'],
            equipment_type,
            model,
            problem,
            client_name,
            client_phone
        )

        if ticket_id:
            QMessageBox.information(self, "Успех", "Заявка успешно создана")
            dialog.accept()
            self.load_user_tickets()
        else:
            QMessageBox.warning(self, "Ошибка", "Не удалось создать заявку")

    def change_ticket_status(self):
        selected_items = self.master_tickets_table.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Ошибка", "Выберите заявку")
            return

        ticket_id = selected_items[0].text()

        dialog = QDialog(self)
        dialog.setWindowTitle("Изменение статуса заявки")
        dialog.setFixedSize(300, 150)

        layout = QVBoxLayout()
        form_layout = QFormLayout()

        status_combo = QComboBox()
        status_combo.addItems(["новый", "в работе", "ожидает запчасти", "выполнено", "отменено"])

        form_layout.addRow("Новый статус:", status_combo)
        layout.addLayout(form_layout)

        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        cancel_btn = QPushButton("Отмена")

        save_btn.clicked.connect(lambda: self.save_ticket_status(
            ticket_id, status_combo.currentText(), dialog
        ))
        cancel_btn.clicked.connect(dialog.reject)

        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        dialog.setLayout(layout)
        dialog.exec()

    def save_ticket_status(self, ticket_id, status, dialog):
        if self.db_connection.update_ticket_status(ticket_id, status):
            QMessageBox.information(self, "Успех", "Статус заявки обновлен")
            dialog.accept()
            self.load_all_tickets()
        else:
            QMessageBox.warning(self, "Ошибка", "Не удалось обновить статус")


# Основная функция приложения
def main():
    app = QApplication(sys.argv)

    login_window = LoginWindow()
    if login_window.exec() == QDialog.DialogCode.Accepted:
        user_data = login_window.db_connection.authenticate_user(
            login_window.login_edit.text(),
            login_window.password_edit.text()
        )
        if user_data:
            main_window = MainWindow(user_data)
            main_window.show()
            sys.exit(app.exec())
        else:
            QMessageBox.critical(None, "Ошибка", "Ошибка аутентификации")
            sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()