import sys
import re
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPlainTextEdit, QPushButton, QTreeWidget, 
                               QTreeWidgetItem, QLabel, QLineEdit, QRadioButton, 
                               QButtonGroup, QMessageBox, QHeaderView, QStyledItemDelegate,
                               QStyleOptionViewItem, QAbstractItemView, QTextEdit)
from PySide6.QtCore import Qt, QModelIndex, QSize
from PySide6.QtGui import QColor, QTextDocument, QAbstractTextDocumentLayout, QPalette, QFont

class HTMLDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        options = QStyleOptionViewItem(option)
        self.initStyleOption(options, index)

        style = options.widget.style() if options.widget else QApplication.style()

        doc = QTextDocument()
        doc.setHtml(options.text)
        
        # Handle selection highlight
        if options.state & QStyle.State_Selected:
            painter.save()
            # Use custom selection color #aaff70 (light green)
            painter.fillRect(options.rect, QColor("#aaff70"))
            painter.restore()
        
        painter.save()
        painter.translate(options.rect.left(), options.rect.top())
        
        # Clip to the cell rect
        painter.setClipRect(0, 0, options.rect.width(), options.rect.height())
        
        # Render HTML
        ctx = QAbstractTextDocumentLayout.PaintContext()
        
        doc.documentLayout().draw(painter, ctx)
        painter.restore()

    def sizeHint(self, option, index):
        options = QStyleOptionViewItem(option)
        self.initStyleOption(options, index)
        
        doc = QTextDocument()
        doc.setHtml(options.text)
        
        return QSize(int(doc.idealWidth()), int(doc.size().height()))

    def createEditor(self, parent, option, index):
        # Only allow editing (selection) for the Details column (index 1)
        if index.column() != 1:
            return None
            
        editor = QTextEdit(parent)
        editor.setReadOnly(True) # Read-only
        editor.setFrameShape(QFrame.NoFrame)
        editor.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        editor.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        # Match the font
        font = index.model().data(index, Qt.FontRole)
        if font:
            editor.setFont(font)
        else:
            editor.setFont(QFont("Consolas", 10))
            
        # Match background to selection color if selected, else transparent/white
        # Actually, when editing, the cell is usually painted by the editor.
        # We want it to look like the cell.
        palette = editor.palette()
        # If we want it to look "selected", we can set the base color.
        # But usually, when you double click, it enters "edit mode" which might look different.
        # Let's keep it simple: White background (or default) so text is readable.
        # Or if we want to mimic the selection color:
        # palette.setColor(QPalette.Base, QColor("#aaff70"))
        # editor.setPalette(palette)
        
        return editor

    def setEditorData(self, editor, index):
        # Get the HTML text
        # Note: The model returns the HTML string for DisplayRole
        html_text = index.model().data(index, Qt.DisplayRole)
        editor.setHtml(html_text)
        
        # Ensure the text cursor is at the start or selects all?
        # Usually selecting all is good for copy.
        editor.selectAll()

    def updateEditorGeometry(self, editor, option, index):
        editor.setGeometry(option.rect)

# Need QStyle for State_Selected
from PySide6.QtWidgets import QStyle, QFrame

class Node:
    def __init__(self, text, level):
        self.text = text
        self.level = level
        self.children = []
        self.details = []

    def add_child(self, child):
        self.children.append(child)

    def add_detail(self, detail):
        self.details.append(detail)

class Parser:
    def parse(self, text):
        lines = text.split('\n')
        root_nodes = []
        stack = [] 

        for line in lines:
            if not line.strip():
                continue
            
            prefix_match = re.match(r'^([\s\|]*)', line)
            prefix = prefix_match.group(1) if prefix_match else ""
            level = prefix.count('|')
            content = line[len(prefix):].strip()
            
            if not content:
                continue

            is_node = False
            if re.match(r"^\w+ - '.*'", content) or re.match(r"^\w+ - \w+", content):
                is_node = True
            elif level == 0 and not stack:
                 if " - " in content:
                     is_node = True
            
            if level == 0 and not stack and content:
                 is_node = True

            if is_node:
                new_node = Node(content, level)
                while stack and stack[-1][0] >= level:
                    stack.pop()
                
                if stack:
                    parent = stack[-1][1]
                    parent.add_child(new_node)
                else:
                    root_nodes.append(new_node)
                
                stack.append((level, new_node))
            else:
                if stack:
                    stack[-1][1].add_detail(content)

        return root_nodes

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("UI Tree Structure Converter (PySide6)")
        self.resize(1200, 800)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # 1. Input Area
        layout.addWidget(QLabel("Paste UI Tree Structure Here:"))
        self.input_text = QPlainTextEdit()
        self.input_text.setFixedHeight(150)
        
        # Set font for Input
        input_font = QFont("Consolas", 9)
        self.input_text.setFont(input_font)
        
        layout.addWidget(self.input_text)

        # 2. Controls
        control_layout = QHBoxLayout()
        
        self.convert_btn = QPushButton("Convert to Tree")
        self.convert_btn.clicked.connect(self.convert)
        control_layout.addWidget(self.convert_btn)
        
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self.clear)
        control_layout.addWidget(self.clear_btn)
        
        # Spacer
        control_layout.addSpacing(20)
        
        # Search
        control_layout.addWidget(QLabel("Search:"))
        self.search_input = QLineEdit()
        self.search_input.returnPressed.connect(self.search)
        control_layout.addWidget(self.search_input)
        
        self.radio_exact = QRadioButton("Exact")
        self.radio_exact.setChecked(True)
        self.radio_regex = QRadioButton("Regex")
        
        self.bg = QButtonGroup(self)
        self.bg.addButton(self.radio_exact)
        self.bg.addButton(self.radio_regex)
        
        control_layout.addWidget(self.radio_exact)
        control_layout.addWidget(self.radio_regex)
        
        self.find_btn = QPushButton("Find")
        self.find_btn.clicked.connect(self.search)
        control_layout.addWidget(self.find_btn)
        
        layout.addLayout(control_layout)

        # 3. Tree Widget
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Node", "Details"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeToContents) # Allow horizontal scroll
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tree.header().setStretchLastSection(False) # Important for horizontal scroll
        
        # Enable editing triggers
        self.tree.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        
        # Connect double click signal to force edit
        self.tree.itemDoubleClicked.connect(self.on_item_double_clicked)
        
        # Set Delegate
        self.delegate = HTMLDelegate()
        self.tree.setItemDelegate(self.delegate)
        
        # Set Font to Consolas to match Tkinter version and ensure alignment
        font = self.tree.font()
        font.setFamily("Consolas")
        font.setPointSize(10)
        self.tree.setFont(font)
        
        layout.addWidget(self.tree)

        # Colors
        self.colors = [
            'black', '#00008B', '#006400', '#8B0000', '#800080', 
            '#8B4513', '#FF8C00', '#2F4F4F', '#4B0082', '#A52A2A'
        ]

        # Store raw nodes to rebuild/search
        self.current_nodes = []

    def on_item_double_clicked(self, item, column):
        # Force edit on double click for Details column
        if column == 1:
            self.tree.editItem(item, column)

    def clear(self):
        self.input_text.clear()
        self.tree.clear()
        self.current_nodes = []

    def convert(self):
        self.tree.clear()
        text = self.input_text.toPlainText()
        parser = Parser()
        try:
            self.current_nodes = parser.parse(text)
            self.populate_tree(self.current_nodes)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to parse: {str(e)}")

    def populate_tree(self, nodes, parent=None):
        for node in nodes:
            item = QTreeWidgetItem(parent) if parent else QTreeWidgetItem(self.tree)
            
            # Store raw text in a custom way if needed, but we put HTML in DisplayRole for Delegate
            # Initial state: Just color, no highlight
            color = self.colors[node.level] if node.level < len(self.colors) else 'black'
            
            # Escape HTML special chars in text
            safe_text = self.escape_html(node.text)
            html_text = f"<span style='color:{color};'>{safe_text}</span>"
            
            item.setText(0, html_text)
            
            # Details
            details_str = " | ".join(node.details)
            safe_details = self.escape_html(details_str)
            # Details should match the level color (same as Tkinter version)
            item.setText(1, f"<span style='color:{color};'>{safe_details}</span>")
            
            # Store raw text for searching
            item.setData(0, Qt.UserRole, node.text)
            item.setData(1, Qt.UserRole, details_str)
            item.setData(0, Qt.UserRole + 1, color) # Store color for restoration
            
            # We need to set flags.
            item.setFlags(item.flags() | Qt.ItemIsEditable)
            
            item.setExpanded(True)
            
            self.populate_tree(node.children, item)

    def escape_html(self, text):
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def search(self):
        query = self.search_input.text()
        mode = "exact" if self.radio_exact.isChecked() else "regex"
        
        # Helper to process items recursively
        iterator = QTreeWidgetItemIterator(self.tree)
        first_match = None
        
        while iterator.value():
            item = iterator.value()
            
            # Retrieve raw text and color
            raw_text = item.data(0, Qt.UserRole)
            raw_details = item.data(1, Qt.UserRole)
            color = item.data(0, Qt.UserRole + 1)
            
            if not raw_text: # Safety check
                iterator += 1
                continue

            # Highlight logic
            new_html_text = self.highlight_text(raw_text, query, mode, color)
            new_html_details = self.highlight_text(raw_details, query, mode, 'gray')
            
            item.setText(0, new_html_text)
            item.setText(1, new_html_details)
            
            # Check if matched (if html contains background-color)
            if "background-color" in new_html_text or "background-color" in new_html_details:
                if not first_match:
                    first_match = item
                
                # Ensure visible
                parent = item.parent()
                while parent:
                    parent.setExpanded(True)
                    parent = parent.parent()

            iterator += 1

        if first_match:
            self.tree.scrollToItem(first_match)
            self.tree.setCurrentItem(first_match)
        elif query:
            # If query exists but no match found
            pass 

    def highlight_text(self, text, query, mode, color):
        if not query:
            return f"<span style='color:{color};'>{self.escape_html(text)}</span>"
        
        safe_text = self.escape_html(text)
        
        # We need to find matches in the original text, then insert spans.
        # But since we escaped the text, indices might shift. 
        # Easier strategy: Find in original, split, escape parts, join.
        
        if mode == 'exact':
            pattern = re.escape(query)
            flags = re.IGNORECASE
        else:
            pattern = query
            flags = re.IGNORECASE
            
        try:
            # We use a placeholder for the highlight to avoid escaping issues
            # But regex replacement is tricky if we want to preserve case of the match?
            # Actually, we want to highlight the ACTUAL text found.
            
            def replace_func(match):
                found = match.group(0)
                # Escape the found text just in case
                safe_found = self.escape_html(found)
                return f"<span style='background-color: yellow; color: black;'>{safe_found}</span>"
            
            # We must apply regex on the UNESCAPED text, but return ESCAPED text with tags.
            # This is complex because we need to escape the non-matched parts too.
            
            # Alternative: Split by regex
            # re.split with capturing group returns [non-match, match, non-match, ...]
            
            parts = re.split(f"({pattern})", text, flags=flags)
            
            result = f"<span style='color:{color};'>"
            for part in parts:
                if not part: continue
                
                # Check if this part matches the query
                is_match = False
                if mode == 'exact':
                    if part.lower() == query.lower():
                        is_match = True
                else:
                    if re.fullmatch(pattern, part, flags=flags):
                        is_match = True
                
                safe_part = self.escape_html(part)
                if is_match:
                    result += f"<span style='background-color: yellow; color: black;'>{safe_part}</span>"
                else:
                    result += safe_part
            result += "</span>"
            return result

        except re.error:
            return f"<span style='color:{color};'>{safe_text}</span>"

from PySide6.QtWidgets import QTreeWidgetItemIterator

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
