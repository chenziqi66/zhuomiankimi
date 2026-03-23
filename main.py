import sys
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QListWidget, 
                             QListWidgetItem, QLineEdit, QTextEdit, QComboBox, 
                             QDateEdit, QDialog, QFormLayout, QMessageBox, 
                             QMenuBar, QMenu, QFileDialog, QFrame, QSplitter,
                             QCheckBox, QGroupBox, QScrollArea)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QAction, QIcon, QFont
from database import TaskDatabase
from datetime import datetime


class TaskDialog(QDialog):
    def __init__(self, parent=None, task=None):
        super().__init__(parent)
        self.task = task
        self.setWindowTitle("编辑任务" if task else "添加新任务")
        self.setMinimumWidth(400)
        self.setup_ui()
        
        if task:
            self.load_task_data()
    
    def setup_ui(self):
        layout = QFormLayout(self)
        
        # 标题
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("输入任务标题...")
        layout.addRow("标题*:", self.title_input)
        
        # 描述
        self.description_input = QTextEdit()
        self.description_input.setPlaceholderText("输入任务描述...")
        self.description_input.setMaximumHeight(100)
        layout.addRow("描述:", self.description_input)
        
        # 截止日期
        date_layout = QHBoxLayout()
        self.has_due_date = QCheckBox("启用截止日期")
        self.has_due_date.setChecked(False)
        self.due_date_input = QDateEdit()
        self.due_date_input.setCalendarPopup(True)
        self.due_date_input.setDate(QDate.currentDate())
        self.due_date_input.setEnabled(False)
        self.has_due_date.toggled.connect(self.due_date_input.setEnabled)
        date_layout.addWidget(self.has_due_date)
        date_layout.addWidget(self.due_date_input, stretch=1)
        layout.addRow("截止日期:", date_layout)
        
        # 优先级
        self.priority_input = QComboBox()
        self.priority_input.addItems(["high", "medium", "low"])
        self.priority_input.setCurrentText("medium")
        layout.addRow("优先级:", self.priority_input)
        
        # 状态
        self.status_input = QComboBox()
        self.status_input.addItems(["pending", "completed"])
        self.status_input.setCurrentText("pending")
        layout.addRow("状态:", self.status_input)
        
        # 按钮
        button_layout = QHBoxLayout()
        self.save_btn = QPushButton("保存")
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 8px 20px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                padding: 8px 20px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        """)
        
        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.cancel_btn)
        layout.addRow("", button_layout)
        
        self.save_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
    
    def load_task_data(self):
        self.title_input.setText(self.task.get("title", ""))
        self.description_input.setText(self.task.get("description", ""))
        
        due_date = self.task.get("due_date", "")
        if due_date:
            try:
                self.has_due_date.setChecked(True)
                date = QDate.fromString(due_date, "yyyy-MM-dd")
                self.due_date_input.setDate(date)
            except:
                self.has_due_date.setChecked(False)
        else:
            self.has_due_date.setChecked(False)
        
        self.priority_input.setCurrentText(self.task.get("priority", "medium"))
        self.status_input.setCurrentText(self.task.get("status", "pending"))
    
    def get_task_data(self):
        due_date = self.due_date_input.date().toString("yyyy-MM-dd") if self.has_due_date.isChecked() else ""
        return {
            "title": self.title_input.text().strip(),
            "description": self.description_input.toPlainText().strip(),
            "due_date": due_date,
            "priority": self.priority_input.currentText(),
            "status": self.status_input.currentText()
        }


class TaskItemWidget(QWidget):
    def __init__(self, task, parent=None):
        super().__init__(parent)
        self.task = task
        self.setup_ui()
    
    def setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(10)
        
        # 复选框
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(self.task["status"] == "completed")
        layout.addWidget(self.checkbox)
        
        # 任务信息
        info_layout = QVBoxLayout()
        
        # 标题
        title_text = self.task["title"]
        if self.task["status"] == "completed":
            title_text = f"<s>{title_text}</s>"
        self.title_label = QLabel(title_text)
        font = QFont()
        font.setPointSize(11)
        font.setBold(True)
        self.title_label.setFont(font)
        info_layout.addWidget(self.title_label)
        
        # 描述和日期
        desc_text = self.task.get("description", "")[:50]
        if len(self.task.get("description", "")) > 50:
            desc_text += "..."
        
        due_date = self.task.get("due_date", "")
        date_text = f" | 截止: {due_date}" if due_date else ""
        
        self.desc_label = QLabel(f"{desc_text}{date_text}")
        self.desc_label.setStyleSheet("color: #666;")
        info_layout.addWidget(self.desc_label)
        
        layout.addLayout(info_layout, stretch=1)
        
        # 优先级标签
        priority = self.task.get("priority", "medium")
        priority_colors = {
            "high": "#ff4444",
            "medium": "#ff9800",
            "low": "#4caf50"
        }
        self.priority_label = QLabel(priority.upper())
        self.priority_label.setStyleSheet(f"""
            QLabel {{
                background-color: {priority_colors.get(priority, '#999')};
                color: white;
                padding: 3px 8px;
                border-radius: 10px;
                font-size: 10px;
            }}
        """)
        layout.addWidget(self.priority_label)


class TaskManagerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = TaskDatabase()
        self.current_filter = {"priority": None, "status": None}
        self.current_sort = "created_at"
        self.selected_task_id = None
        self.setup_ui()
        self.load_tasks()
        self.update_statistics()
    
    def setup_ui(self):
        self.setWindowTitle("个人任务管理器")
        self.setMinimumSize(1000, 700)
        
        # 设置样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QPushButton {
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
                font-size: 13px;
            }
            QLineEdit, QTextEdit, QComboBox, QDateEdit {
                padding: 6px;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            QListWidget {
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            QListWidget::item {
                border-bottom: 1px solid #eee;
            }
            QListWidget::item:selected {
                background-color: #e3f2fd;
            }
        """)
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 主布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # 左侧边栏
        sidebar = self.create_sidebar()
        main_layout.addWidget(sidebar)
        
        # 主内容区
        content_area = self.create_content_area()
        main_layout.addWidget(content_area, stretch=1)
        
        # 设置比例
        main_layout.setStretchFactor(sidebar, 0)
        main_layout.setStretchFactor(content_area, 1)
    
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        export_action = QAction("导出 JSON", self)
        export_action.triggered.connect(self.export_tasks)
        file_menu.addAction(export_action)
        
        import_action = QAction("导入 JSON", self)
        import_action.triggered.connect(self.import_tasks)
        file_menu.addAction(import_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
    
    def create_sidebar(self):
        sidebar = QFrame()
        sidebar.setFixedWidth(250)
        sidebar.setStyleSheet("""
            QFrame {
                background-color: #2c3e50;
                color: white;
            }
            QPushButton {
                background-color: transparent;
                color: white;
                text-align: left;
                padding: 12px 20px;
                border: none;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #34495e;
            }
            QLabel {
                color: white;
                padding: 10px 15px;
            }
        """)
        
        layout = QVBoxLayout(sidebar)
        layout.setSpacing(5)
        layout.setContentsMargins(0, 20, 0, 20)
        
        # 标题
        title = QLabel("📋 任务管理器")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        layout.addSpacing(20)
        
        # 统计信息
        self.stats_label = QLabel()
        self.stats_label.setStyleSheet("""
            font-size: 13px; 
            color: #bdc3c7;
            background-color: #34495e;
            border-radius: 8px;
            margin: 0 10px;
            padding: 15px;
        """)
        self.stats_label.setWordWrap(True)
        layout.addWidget(self.stats_label)
        
        layout.addSpacing(20)
        
        # 筛选按钮
        filter_label = QLabel("📁 筛选")
        filter_label.setStyleSheet("font-weight: bold; color: #bdc3c7;")
        layout.addWidget(filter_label)
        
        self.all_btn = QPushButton("📋 全部任务")
        self.all_btn.clicked.connect(lambda: self.set_filter(None, None))
        layout.addWidget(self.all_btn)
        
        self.pending_btn = QPushButton("⏳ 待办任务")
        self.pending_btn.clicked.connect(lambda: self.set_filter(None, "pending"))
        layout.addWidget(self.pending_btn)
        
        self.completed_btn = QPushButton("✅ 已完成")
        self.completed_btn.clicked.connect(lambda: self.set_filter(None, "completed"))
        layout.addWidget(self.completed_btn)
        
        self.high_priority_btn = QPushButton("🔥 高优先级")
        self.high_priority_btn.clicked.connect(lambda: self.set_filter("high", "pending"))
        layout.addWidget(self.high_priority_btn)
        
        layout.addSpacing(20)
        
        # 优先级筛选
        priority_label = QLabel("🏷️ 按优先级")
        priority_label.setStyleSheet("font-weight: bold; color: #bdc3c7;")
        layout.addWidget(priority_label)
        
        self.priority_high_btn = QPushButton("🔴 高")
        self.priority_high_btn.clicked.connect(lambda: self.set_filter("high", None))
        layout.addWidget(self.priority_high_btn)
        
        self.priority_medium_btn = QPushButton("🟡 中")
        self.priority_medium_btn.clicked.connect(lambda: self.set_filter("medium", None))
        layout.addWidget(self.priority_medium_btn)
        
        self.priority_low_btn = QPushButton("🟢 低")
        self.priority_low_btn.clicked.connect(lambda: self.set_filter("low", None))
        layout.addWidget(self.priority_low_btn)
        
        layout.addStretch()
        
        # 添加任务按钮
        add_btn = QPushButton("➕ 新建任务")
        add_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                text-align: center;
                padding: 15px;
                font-size: 14px;
                font-weight: bold;
                margin: 0 15px;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
        """)
        add_btn.clicked.connect(self.add_task)
        layout.addWidget(add_btn)
        
        return sidebar
    
    def create_content_area(self):
        content = QFrame()
        content.setStyleSheet("background-color: #ecf0f1;")
        
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 顶部工具栏
        toolbar = QHBoxLayout()
        
        # 搜索框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 搜索任务...")
        self.search_input.setFixedWidth(300)
        self.search_input.textChanged.connect(self.search_tasks)
        toolbar.addWidget(self.search_input)
        
        toolbar.addStretch()
        
        # 排序选择
        sort_label = QLabel("排序:")
        toolbar.addWidget(sort_label)
        
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["创建时间", "截止日期", "优先级"])
        self.sort_combo.currentIndexChanged.connect(self.change_sort)
        toolbar.addWidget(self.sort_combo)
        
        layout.addLayout(toolbar)
        
        # 任务列表
        self.task_list = QListWidget()
        self.task_list.setSpacing(5)
        self.task_list.itemClicked.connect(self.on_task_clicked)
        layout.addWidget(self.task_list)
        
        # 底部按钮栏
        bottom_bar = QHBoxLayout()
        
        self.edit_btn = QPushButton("✏️ 编辑")
        self.edit_btn.setStyleSheet("background-color: #3498db; color: white;")
        self.edit_btn.clicked.connect(self.edit_task)
        self.edit_btn.setEnabled(False)
        bottom_bar.addWidget(self.edit_btn)
        
        self.toggle_btn = QPushButton("✓ 标记完成")
        self.toggle_btn.setStyleSheet("background-color: #27ae60; color: white;")
        self.toggle_btn.clicked.connect(self.toggle_task_status)
        self.toggle_btn.setEnabled(False)
        bottom_bar.addWidget(self.toggle_btn)
        
        self.delete_btn = QPushButton("🗑️ 删除")
        self.delete_btn.setStyleSheet("background-color: #e74c3c; color: white;")
        self.delete_btn.clicked.connect(self.delete_task)
        self.delete_btn.setEnabled(False)
        bottom_bar.addWidget(self.delete_btn)
        
        bottom_bar.addStretch()
        
        layout.addLayout(bottom_bar)
        
        return content
    
    def set_filter(self, priority, status):
        self.current_filter = {"priority": priority, "status": status}
        self.load_tasks()
    
    def change_sort(self, index):
        sort_options = ["created_at", "due_date", "priority"]
        self.current_sort = sort_options[index]
        self.load_tasks()
    
    def load_tasks(self):
        self.task_list.clear()
        
        tasks = self.db.get_all_tasks(
            priority=self.current_filter.get("priority"),
            status=self.current_filter.get("status"),
            sort_by=self.current_sort
        )
        
        search_text = self.search_input.text().lower()
        if search_text:
            tasks = [t for t in tasks if search_text in t["title"].lower() 
                     or search_text in t.get("description", "").lower()]
        
        for task in tasks:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, task["id"])
            
            widget = TaskItemWidget(task)
            widget.checkbox.stateChanged.connect(
                lambda state, tid=task["id"]: self.on_checkbox_changed(tid, state)
            )
            
            item.setSizeHint(widget.sizeHint())
            self.task_list.addItem(item)
            self.task_list.setItemWidget(item, widget)
    
    def on_checkbox_changed(self, task_id, state):
        task = self.db.get_task(task_id)
        if task:
            new_status = "completed" if state == Qt.CheckState.Checked else "pending"
            if task["status"] != new_status:
                self.db.update_task(task_id, status=new_status)
                self.load_tasks()
                self.update_statistics()
    
    def on_task_clicked(self, item):
        self.selected_task_id = item.data(Qt.ItemDataRole.UserRole)
        self.edit_btn.setEnabled(True)
        self.toggle_btn.setEnabled(True)
        self.delete_btn.setEnabled(True)
        
        task = self.db.get_task(self.selected_task_id)
        if task:
            self.toggle_btn.setText("↩ 标记未完成" if task["status"] == "completed" else "✓ 标记完成")
    
    def add_task(self):
        dialog = TaskDialog(self)
        result = dialog.exec()
        if result == 1:  # QDialog.Accepted
            data = dialog.get_task_data()
            if data["title"]:
                self.db.add_task(**data)
                self.load_tasks()
                self.update_statistics()
            else:
                QMessageBox.warning(self, "警告", "任务标题不能为空！")
    
    def edit_task(self):
        if self.selected_task_id is None:
            return
        
        task = self.db.get_task(self.selected_task_id)
        if not task:
            return
        
        dialog = TaskDialog(self, task)
        result = dialog.exec()
        if result == 1:  # QDialog.Accepted
            data = dialog.get_task_data()
            if data["title"]:
                self.db.update_task(self.selected_task_id, **data)
                self.load_tasks()
                self.update_statistics()
            else:
                QMessageBox.warning(self, "警告", "任务标题不能为空！")
    
    def toggle_task_status(self):
        if self.selected_task_id is None:
            return
        
        self.db.toggle_task_status(self.selected_task_id)
        self.load_tasks()
        self.update_statistics()
        
        task = self.db.get_task(self.selected_task_id)
        if task:
            self.toggle_btn.setText("↩ 标记未完成" if task["status"] == "completed" else "✓ 标记完成")
    
    def delete_task(self):
        if self.selected_task_id is None:
            return
        
        reply = QMessageBox.question(
            self, "确认删除", 
            "确定要删除这个任务吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_task(self.selected_task_id)
            self.selected_task_id = None
            self.load_tasks()
            self.update_statistics()
            self.edit_btn.setEnabled(False)
            self.toggle_btn.setEnabled(False)
            self.delete_btn.setEnabled(False)
    
    def search_tasks(self):
        self.load_tasks()
    
    def update_statistics(self):
        stats = self.db.get_statistics()
        stats_text = f"""📊 统计信息

总任务: {stats['total']}    待办: {stats['pending']}
已完成: {stats['completed']}    高优先级: {stats['high_priority']}"""
        self.stats_label.setText(stats_text)
    
    def export_tasks(self):
        filepath, _ = QFileDialog.getSaveFileName(
            self, "导出任务", "tasks.json", "JSON Files (*.json)"
        )
        if filepath:
            try:
                self.db.export_to_json(filepath)
                QMessageBox.information(self, "成功", "任务已导出！")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出失败: {str(e)}")
    
    def import_tasks(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "导入任务", "", "JSON Files (*.json)"
        )
        if filepath:
            try:
                self.db.import_from_json(filepath)
                self.load_tasks()
                self.update_statistics()
                QMessageBox.information(self, "成功", "任务已导入！")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导入失败: {str(e)}")


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    # 设置全局字体
    font = QFont("Microsoft YaHei", 10)
    app.setFont(font)
    
    window = TaskManagerApp()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
