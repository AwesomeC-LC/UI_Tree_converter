import tkinter as tk
from tkinter import ttk, messagebox
import re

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
        stack = [] # Tuple of (level, Node)

        # Regex to match the tree structure
        # Matches lines like: "    |    | TitleBar - ''    (L1884, T206, R3042, B248)"
        # Captures: indentation, content
        
        for line in lines:
            if not line.strip():
                continue
            
            # Calculate level based on indentation and pipes
            # The format seems to be sets of "    |" or "    "
            # Let's count the number of "|" or just the leading spaces/pipes length
            
            # Clean up the line to find the actual content start
            # The structure uses "    |" as a level indicator.
            # Example:
            # Level 0: "Dialog - ..."
            # Level 1: "   | TitleBar..." (3 spaces + | + 1 space = 5 chars?)
            # Let's look at the file content again.
            # 1: Dialog ...
            # 4:    |
            # 5:    | TitleBar ...
            # 7:    |    |
            # 8:    |    | Menu ...
            
            # It seems each level adds "    |" (4 spaces + pipe).
            # Actually, let's just count the occurrences of "|" at the start, 
            # OR count leading spaces.
            
            stripped_line = line.strip()
            if stripped_line == '|': 
                # This is just a connector line, ignore or use for structure check?
                # In the example, these lines seem to just visually connect.
                continue
            
            # Determine level
            # We can count the number of "    |" sequences or similar.
            # But the first line "Dialog" has no pipes.
            # The second line "   | TitleBar" has 1 pipe.
            # The third line "   |    | Menu" has 2 pipes.
            
            pipe_count = line.count('|')
            # However, the content itself might contain pipes? Unlikely for this format but possible.
            # Let's count leading pipes.
            
            # Better approach: Count the length of the prefix that consists of spaces and pipes.
            prefix_match = re.match(r'^([\s\|]*)', line)
            prefix = prefix_match.group(1) if prefix_match else ""
            
            # Rough estimation: 1 level = 4-5 characters?
            # Let's try to infer level from the pipe count in the prefix.
            level = prefix.count('|')
            
            content = line[len(prefix):].strip()
            
            if not content:
                continue

            # Check if this is a "main" node line (starts with Type - Name)
            # or a detail line (list or child_window call)
            # The example shows:
            # Node: "TitleBar - '' ..."
            # Detail: "['TitleBar']"
            # Detail: "child_window(...)"
            
            # Heuristic: If it looks like "Word - '...'", it's a node.
            # Otherwise it's a detail.
            
            is_node = False
            if re.match(r"^\w+ - '.*'", content) or re.match(r"^\w+ - \w+", content):
                is_node = True
            elif level == 0 and not stack: # The very first line might not have the dash format perfectly or might be the root
                 # Example: "Dialog - 'Awesome Translate Software'..."
                 if " - " in content:
                     is_node = True
            
            # Special case for the root which might not have pipes
            if level == 0 and not stack and content:
                 is_node = True

            if is_node:
                new_node = Node(content, level)
                
                # Adjust stack
                while stack and stack[-1][0] >= level:
                    stack.pop()
                
                if stack:
                    parent = stack[-1][1]
                    parent.add_child(new_node)
                else:
                    root_nodes.append(new_node)
                
                stack.append((level, new_node))
            else:
                # It's a detail line, append to the last node on stack
                # Note: The detail line might have the same indentation/level as the node
                # or slightly different, but it belongs to the current "active" node at this level.
                if stack:
                    # If the level is deeper than the current stack top, it might be a detail of the top
                    # If it's the same level, it's definitely a detail of the top (since we just pushed the node)
                    stack[-1][1].add_detail(content)

        return root_nodes

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("UI Tree Structure Converter")
        self.root.geometry("1000x800")

        # Configure styles
        self.style = ttk.Style()
        self.style.configure("Treeview", rowheight=25, font=('Consolas', 10))
        self.style.configure("Treeview.Heading", font=('Arial', 10, 'bold'))

        # Layout - Main Container
        main_frame = ttk.Frame(root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 1. Input Area
        input_label = ttk.Label(main_frame, text="Paste UI Tree Structure Here:")
        input_label.pack(anchor=tk.W)

        self.input_text = tk.Text(main_frame, height=10, width=100, font=('Consolas', 9))
        self.input_text.pack(fill=tk.X, pady=(0, 10))

        # 2. Control Area (Convert + Search)
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))

        # Convert/Clear Buttons
        convert_btn = ttk.Button(control_frame, text="Convert to Tree", command=self.convert)
        convert_btn.pack(side=tk.LEFT)
        
        clear_btn = ttk.Button(control_frame, text="Clear", command=self.clear)
        clear_btn.pack(side=tk.LEFT, padx=5)

        # Search Controls
        ttk.Separator(control_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        ttk.Label(control_frame, text="Search:").pack(side=tk.LEFT)
        
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(control_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind('<Return>', lambda e: self.search())

        self.search_mode = tk.StringVar(value="exact")
        ttk.Radiobutton(control_frame, text="Exact", variable=self.search_mode, value="exact").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(control_frame, text="Regex", variable=self.search_mode, value="regex").pack(side=tk.LEFT)

        search_btn = ttk.Button(control_frame, text="Find", command=self.search)
        search_btn.pack(side=tk.LEFT, padx=5)

        # 3. Treeview Area with Grid Layout for Scrollbars
        tree_container = ttk.Frame(main_frame)
        tree_container.pack(fill=tk.BOTH, expand=True)
        
        # Configure grid weights
        tree_container.columnconfigure(0, weight=1)
        tree_container.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(tree_container)
        self.tree.grid(row=0, column=0, sticky='nsew')

        # Scrollbars
        tree_scroll_y = ttk.Scrollbar(tree_container, orient=tk.VERTICAL, command=self.tree.yview)
        tree_scroll_y.grid(row=0, column=1, sticky='ns')
        
        tree_scroll_x = ttk.Scrollbar(tree_container, orient=tk.HORIZONTAL, command=self.tree.xview)
        tree_scroll_x.grid(row=1, column=0, sticky='ew')

        self.tree.configure(yscrollcommand=tree_scroll_y.set, xscrollcommand=tree_scroll_x.set)

        # Define columns
        self.tree['columns'] = ('Details')
        self.tree.column('#0', width=400, minwidth=200, stretch=False) # stretch=False is key for horizontal scroll
        self.tree.column('Details', width=600, minwidth=200, stretch=False)
        self.tree.heading('#0', text='Node', anchor=tk.W)
        self.tree.heading('Details', text='Details', anchor=tk.W)

        # Define tags for colors
        self.colors = [
            'black', '#00008B', '#006400', '#8B0000', '#800080', 
            '#8B4513', '#FF8C00', '#2F4F4F', '#4B0082', '#A52A2A'
        ]
        for i, color in enumerate(self.colors):
            self.tree.tag_configure(f'level{i}', foreground=color)
        
        self.tree.tag_configure('level_deep', foreground='black')
        self.tree.tag_configure('search_match', background='yellow', foreground='black')

    def clear(self):
        self.input_text.delete("1.0", tk.END)
        self.tree.delete(*self.tree.get_children())

    def convert(self):
        # Clear existing tree
        self.tree.delete(*self.tree.get_children())
        
        text = self.input_text.get("1.0", tk.END)
        parser = Parser()
        try:
            nodes = parser.parse(text)
            self.populate_tree(nodes)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to parse input: {str(e)}")

    def populate_tree(self, nodes, parent=""):
        for node in nodes:
            # Determine tag based on level
            tag = f'level{node.level}' if node.level < 10 else 'level_deep'
            
            # Format details for the second column
            details_str = " | ".join(node.details)
            
            item_id = self.tree.insert(parent, 'end', text=node.text, values=(details_str,), tags=(tag,), open=True)
            
            self.populate_tree(node.children, item_id)

    def search(self):
        query = self.search_var.get()
        if not query:
            return

        mode = self.search_mode.get()
        
        # Reset highlights
        self.reset_highlights()

        # Traverse and highlight
        found_any = False
        first_item = None

        # Helper to traverse tree
        def traverse(item_id):
            nonlocal found_any, first_item
            
            item = self.tree.item(item_id)
            text = item['text']
            values = item['values']
            details = str(values[0]) if values else ""
            
            match = False
            if mode == 'exact':
                if query.lower() in text.lower() or query.lower() in details.lower():
                    match = True
            elif mode == 'regex':
                try:
                    if re.search(query, text, re.IGNORECASE) or re.search(query, details, re.IGNORECASE):
                        match = True
                except re.error:
                    messagebox.showerror("Regex Error", "Invalid Regular Expression")
                    return

            if match:
                # Apply highlight tag
                # We need to preserve the level color if possible, but Treeview tags priority is order of creation?
                # Actually, we can just add the search_match tag.
                # To ensure it's visible, we might need to re-apply it or ensure it's last.
                tags = list(item['tags'])
                if 'search_match' not in tags:
                    tags.append('search_match')
                self.tree.item(item_id, tags=tags)
                
                # Expand parent to make sure it's visible
                parent_id = self.tree.parent(item_id)
                while parent_id:
                    self.tree.item(parent_id, open=True)
                    parent_id = self.tree.parent(parent_id)
                
                if not first_item:
                    first_item = item_id
                found_any = True

            # Recurse
            for child in self.tree.get_children(item_id):
                traverse(child)

        for child in self.tree.get_children(''):
            traverse(child)

        if first_item:
            self.tree.see(first_item)
            self.tree.selection_set(first_item)
        elif query:
            messagebox.showinfo("Search", "No matches found.")

    def reset_highlights(self):
        def traverse(item_id):
            item = self.tree.item(item_id)
            tags = list(item['tags'])
            if 'search_match' in tags:
                tags.remove('search_match')
                self.tree.item(item_id, tags=tags)
            
            for child in self.tree.get_children(item_id):
                traverse(child)

        for child in self.tree.get_children(''):
            traverse(child)

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
