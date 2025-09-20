#!/usr/bin/env python3
"""
Desktop To-Do List Application with Notifications
A simple, user-friendly task management application with reminders.
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, timedelta
import json
import threading
import time

# Safe import for notifications - may not work in headless environments
try:
    from plyer import notification as plyer_notification
except Exception:
    plyer_notification = None


class Task:
    """Represents a single task with all its properties."""
    
    def __init__(self, title, description="", due_date=None, priority="Medium", completed=False, task_id=None):
        self.id = task_id or str(int(time.time() * 1000))  # Unique timestamp-based ID
        self.title = title
        self.description = description
        self.due_date = due_date
        self.priority = priority
        self.completed = completed
        self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def to_dict(self):
        """Convert task to dictionary for JSON storage."""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'due_date': self.due_date,
            'priority': self.priority,
            'completed': self.completed,
            'created_at': self.created_at
        }
    
    @classmethod
    def from_dict(cls, data):
        """Create task from dictionary."""
        task = cls(
            title=data['title'],
            description=data.get('description', ''),
            due_date=data.get('due_date'),
            priority=data.get('priority', 'Medium'),
            completed=data.get('completed', False),
            task_id=data.get('id')
        )
        task.created_at = data.get('created_at', task.created_at)
        return task


class TodoApp:
    """Main application class for the To-Do List."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("To-Do List with Notifications")
        self.root.geometry("800x600")
        # Windows XP Luna Blue theme colors
        self.root.configure(bg='#ECE9D8')  # Classic Windows XP background
        
        # Configure Windows XP style
        self.configure_xp_style()
        
        self.tasks = []
        self.notification_thread = None
        self.running = True
        self.tasks_lock = threading.Lock()
        self.notified_tasks = set()  # Track tasks already notified
        
        self.setup_ui()
        self.load_tasks()
        self.start_notification_checker()
    
    def configure_xp_style(self):
        """Configure Windows XP visual style."""
        # Windows XP color palette
        self.xp_colors = {
            'bg': '#ECE9D8',           # Main background (beige)
            'panel': '#D4D0C8',        # Panel background (light gray)
            'button': '#D4D0C8',       # Button background
            'button_active': '#316AC5', # Active button (XP blue)
            'text': '#000000',         # Text color
            'highlight': '#316AC5',    # Highlight blue
            'taskbar': '#245EDC',      # XP taskbar blue
            'white': '#FFFFFF',        # White background
            'border': '#ACA899'        # Border color
        }
        
        # Configure ttk styles for XP look
        style = ttk.Style()
        
        # Try to use classic theme if available
        available_themes = style.theme_names()
        if 'winnative' in available_themes:
            style.theme_use('winnative')
        elif 'clam' in available_themes:
            style.theme_use('clam')
        
        # Configure button style
        style.configure('XP.TButton',
                       background=self.xp_colors['button'],
                       foreground=self.xp_colors['text'],
                       font=('MS Sans Serif', 8, 'normal'),
                       relief='raised',
                       borderwidth=1)
        
        style.map('XP.TButton',
                 background=[('active', self.xp_colors['button_active']),
                           ('pressed', '#2952A3')],
                 foreground=[('active', 'white'),
                           ('pressed', 'white')])
        
        # Configure frame style
        style.configure('XP.TFrame',
                       background=self.xp_colors['bg'],
                       relief='flat')
        
        # Configure label style
        style.configure('XP.TLabel',
                       background=self.xp_colors['bg'],
                       foreground=self.xp_colors['text'],
                       font=('MS Sans Serif', 8, 'normal'))
        
        style.configure('Title.TLabel',
                       background=self.xp_colors['bg'],
                       foreground=self.xp_colors['highlight'],
                       font=('MS Sans Serif', 12, 'bold'))
        
        # Configure status bar style
        style.configure('XP.Status.TLabel',
                       background=self.xp_colors['panel'],
                       foreground=self.xp_colors['text'],
                       font=('MS Sans Serif', 8, 'normal'),
                       relief='sunken')
        
        # Configure treeview style
        style.configure('XP.Treeview',
                       background=self.xp_colors['white'],
                       foreground=self.xp_colors['text'],
                       font=('MS Sans Serif', 8, 'normal'),
                       fieldbackground=self.xp_colors['white'])
        
        # Configure treeview heading style (canonical name)
        style.configure('Treeview.Heading',
                       background=self.xp_colors['panel'],
                       foreground=self.xp_colors['text'],
                       font=('MS Sans Serif', 8, 'bold'),
                       relief='raised')
        
        # Configure treeview selection highlighting
        style.map('XP.Treeview',
                 background=[('selected', self.xp_colors['highlight'])],
                 foreground=[('selected', 'white')])
        
        # Configure combobox style
        style.configure('XP.TCombobox',
                       background=self.xp_colors['white'],
                       foreground=self.xp_colors['text'],
                       font=('MS Sans Serif', 8, 'normal'),
                       fieldbackground=self.xp_colors['white'])
        
        style.map('XP.TCombobox',
                 selectbackground=[('!disabled', self.xp_colors['highlight'])],
                 selectforeground=[('!disabled', 'white')])
    
    def setup_ui(self):
        """Set up the user interface."""
        # Main frame with XP styling
        main_frame = ttk.Frame(self.root, padding="10", style='XP.TFrame')
        main_frame.grid(row=0, column=0, sticky='nsew')
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Title with XP styling (no emojis for authentic XP look)
        title_label = ttk.Label(main_frame, text="To-Do List Manager", 
                               style='Title.TLabel')
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 10))
        
        # Button frame with XP styling
        button_frame = ttk.Frame(main_frame, style='XP.TFrame')
        button_frame.grid(row=1, column=0, sticky='nw', padx=(0, 10))
        
        # Buttons with XP styling
        ttk.Button(button_frame, text="Add Task", 
                  command=self.add_task, style='XP.TButton').grid(row=0, column=0, pady=2, sticky='ew')
        ttk.Button(button_frame, text="Edit Task", 
                  command=self.edit_task, style='XP.TButton').grid(row=1, column=0, pady=2, sticky='ew')
        ttk.Button(button_frame, text="Delete Task", 
                  command=self.delete_task, style='XP.TButton').grid(row=2, column=0, pady=2, sticky='ew')
        ttk.Button(button_frame, text="Toggle Complete", 
                  command=self.toggle_complete, style='XP.TButton').grid(row=3, column=0, pady=2, sticky='ew')
        
        # Separator
        ttk.Separator(button_frame, orient='horizontal').grid(row=4, column=0, pady=10, sticky='ew')
        
        # Filter options with XP styling
        ttk.Label(button_frame, text="Filter:", style='XP.TLabel').grid(row=5, column=0, sticky='w')
        self.filter_var = tk.StringVar(value="All")
        filter_combo = ttk.Combobox(button_frame, textvariable=self.filter_var,
                                   values=["All", "Pending", "Completed", "High Priority"],
                                   style='XP.TCombobox', state="readonly")
        filter_combo.grid(row=6, column=0, pady=2, sticky='ew')
        filter_combo.bind('<<ComboboxSelected>>', self.apply_filter)
        
        # Task list frame with XP styling
        list_frame = ttk.Frame(main_frame, style='XP.TFrame')
        list_frame.grid(row=1, column=1, columnspan=2, sticky='nsew')
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        
        # Treeview for tasks with XP styling
        columns = ('Title', 'Priority', 'Due Date', 'Status')
        self.tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15, style='XP.Treeview')
        
        # Configure columns
        self.tree.heading('Title', text='Task Title')
        self.tree.heading('Priority', text='Priority')
        self.tree.heading('Due Date', text='Due Date')
        self.tree.heading('Status', text='Status')
        
        self.tree.column('Title', width=300)
        self.tree.column('Priority', width=100)
        self.tree.column('Due Date', width=150)
        self.tree.column('Status', width=100)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.grid(row=0, column=0, sticky='nsew')
        scrollbar.grid(row=0, column=1, sticky='ns')
        
        # Status bar with XP styling
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, 
                              anchor=tk.W, style='XP.Status.TLabel')
        status_bar.grid(row=2, column=0, columnspan=3, sticky='ew', pady=(10, 0))
    
    def add_task(self):
        """Add a new task."""
        dialog = TaskDialog(self.root, "Add New Task")
        if dialog.result:
            task_data = dialog.result
            new_task = Task(
                title=task_data['title'],
                description=task_data['description'],
                due_date=task_data['due_date'],
                priority=task_data['priority']
            )
            with self.tasks_lock:
                self.tasks.append(new_task)
            self.save_tasks()
            self.refresh_task_list()
            self.status_var.set(f"Added task: {new_task.title}")
    
    def edit_task(self):
        """Edit the selected task."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a task to edit.")
            return
        
        task_id = selected[0]  # Use the iid which is our task.id
        task = next((t for t in self.tasks if t.id == task_id), None)
        
        if task:
            dialog = TaskDialog(self.root, "Edit Task", task)
            if dialog.result:
                task_data = dialog.result
                with self.tasks_lock:
                    task.title = task_data['title']
                    task.description = task_data['description']
                    task.due_date = task_data['due_date']
                    task.priority = task_data['priority']
                    # Reset notification status if due date changed
                    if task.id in self.notified_tasks:
                        self.notified_tasks.discard(task.id)
                self.save_tasks()
                self.refresh_task_list()
                self.status_var.set(f"Updated task: {task.title}")
    
    def delete_task(self):
        """Delete the selected task."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a task to delete.")
            return
        
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this task?"):
            task_id = selected[0]  # Use the iid which is our task.id
            task = next((t for t in self.tasks if t.id == task_id), None)
            if task:
                self.tasks = [t for t in self.tasks if t.id != task_id]
                with self.tasks_lock:
                    self.notified_tasks.discard(task_id)  # Remove from notified set
                self.save_tasks()
                self.refresh_task_list()
                self.status_var.set(f"Deleted task: {task.title}")
    
    def toggle_complete(self):
        """Toggle completion status of selected task."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a task to mark as complete/incomplete.")
            return
        
        task_id = selected[0]  # Use the iid which is our task.id
        task = next((t for t in self.tasks if t.id == task_id), None)
        
        if task:
            with self.tasks_lock:
                task.completed = not task.completed
                # Reset notification status when task is completed/uncompleted
                if task.id in self.notified_tasks:
                    self.notified_tasks.discard(task.id)
            self.save_tasks()
            self.refresh_task_list()
            status = "completed" if task.completed else "pending"
            self.status_var.set(f"Marked task as {status}: {task.title}")
    
    def apply_filter(self, event=None):
        """Apply filter to task list."""
        self.refresh_task_list()
    
    def refresh_task_list(self):
        """Refresh the task list display."""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Filter tasks
        filter_value = self.filter_var.get()
        filtered_tasks = self.tasks
        
        if filter_value == "Pending":
            filtered_tasks = [t for t in self.tasks if not t.completed]
        elif filter_value == "Completed":
            filtered_tasks = [t for t in self.tasks if t.completed]
        elif filter_value == "High Priority":
            filtered_tasks = [t for t in self.tasks if t.priority == "High"]
        
        # Add filtered tasks to tree
        for task in filtered_tasks:
            status = "Completed" if task.completed else "Pending"
            due_display = task.due_date if task.due_date else "No due date"
            
            # Color code by priority
            tags = []
            if task.priority == "High":
                tags.append("high_priority")
            elif task.completed:
                tags.append("completed")
            
            # Use task.id as the item identifier, display title in values
            self.tree.insert('', 'end', iid=task.id, values=(task.title, task.priority, due_display, status), tags=tags)
        
        # Configure tags with XP colors
        self.tree.tag_configure("high_priority", background="#FFE4E1", foreground="#8B0000")  # Light red for high priority
        self.tree.tag_configure("completed", background="#F0FFF0", foreground="#006400")     # Light green for completed
    
    def start_notification_checker(self):
        """Start the background thread for checking notifications."""
        self.notification_thread = threading.Thread(target=self.check_notifications, daemon=True)
        self.notification_thread.start()
    
    def check_notifications(self):
        """Check for tasks that need notifications."""
        while self.running:
            current_time = datetime.now()
            
            # Create a thread-safe snapshot of tasks
            with self.tasks_lock:
                tasks_snapshot = list(self.tasks)
            
            for task in tasks_snapshot:
                if task.completed or not task.due_date or task.id in self.notified_tasks:
                    continue
                
                try:
                    due_date = datetime.strptime(task.due_date, "%Y-%m-%d %H:%M")
                    time_diff = due_date - current_time
                    
                    # Notify if task is due within 15 minutes
                    if timedelta(0) <= time_diff <= timedelta(minutes=15):
                        self.send_notification(task)
                        with self.tasks_lock:
                            self.notified_tasks.add(task.id)  # Mark as notified
                except ValueError:
                    continue
            
            # Clean up notified_tasks for completed or overdue tasks
            with self.tasks_lock:
                current_task_ids = {task.id for task in self.tasks if not task.completed and task.due_date}
                self.notified_tasks &= current_task_ids
            
            time.sleep(30)  # Check every 30 seconds
    
    def send_notification(self, task):
        """Send a desktop notification for a task."""
        try:
            if plyer_notification and callable(getattr(plyer_notification, "notify", None)):
                plyer_notification.notify(
                    title=f"Task Reminder",
                    message=f"Task '{task.title}' is due soon!\nPriority: {task.priority}",
                    timeout=10
                )
            else:
                # Fallback for environments without notification support
                print(f"Task Reminder: '{task.title}' is due soon! Priority: {task.priority}")
        except Exception as e:
            print(f"Notification error: {e}")
    
    def save_tasks(self):
        """Save tasks to JSON file."""
        try:
            with open('tasks.json', 'w') as f:
                json.dump([task.to_dict() for task in self.tasks], f, indent=2)
        except Exception as e:
            messagebox.showerror("Save Error", f"Could not save tasks: {e}")
    
    def load_tasks(self):
        """Load tasks from JSON file."""
        try:
            with open('tasks.json', 'r') as f:
                task_data = json.load(f)
                self.tasks = [Task.from_dict(data) for data in task_data]
                self.refresh_task_list()
                self.status_var.set(f"Loaded {len(self.tasks)} tasks")
        except FileNotFoundError:
            self.status_var.set("No saved tasks found - starting fresh")
        except Exception as e:
            messagebox.showerror("Load Error", f"Could not load tasks: {e}")
    
    def on_closing(self):
        """Handle application closing."""
        self.running = False
        self.save_tasks()
        self.root.destroy()


class TaskDialog:
    """Dialog for adding/editing tasks."""
    
    def __init__(self, parent, title, task=None):
        self.result = None
        
        # Create dialog window with XP styling
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("420x320")
        self.dialog.configure(bg='#ECE9D8')  # XP background
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Apply XP style to dialog
        self.xp_colors = {
            'bg': '#ECE9D8',
            'button': '#D4D0C8',
            'text': '#000000',
            'white': '#FFFFFF'
        }
        
        # Center the dialog
        self.dialog.geometry("+%d+%d" % (parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))
        
        self.setup_dialog(task)
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def setup_dialog(self, task):
        """Set up the dialog interface."""
        main_frame = ttk.Frame(self.dialog, padding="15", style='XP.TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title with XP styling
        ttk.Label(main_frame, text="Task Title:", style='XP.TLabel').grid(row=0, column=0, sticky='w', pady=2)
        self.title_var = tk.StringVar(value=task.title if task else "")
        title_entry = tk.Entry(main_frame, textvariable=self.title_var, width=35,
                              font=('MS Sans Serif', 8), bg=self.xp_colors['white'])
        title_entry.grid(row=0, column=1, pady=2, sticky='ew')
        title_entry.focus()
        
        # Description with XP styling
        ttk.Label(main_frame, text="Description:", style='XP.TLabel').grid(row=1, column=0, sticky='nw', pady=2)
        self.description_text = tk.Text(main_frame, height=4, width=35,
                                       font=('MS Sans Serif', 8), bg=self.xp_colors['white'],
                                       relief='sunken', borderwidth=2)
        self.description_text.grid(row=1, column=1, pady=2, sticky='ew')
        if task and task.description:
            self.description_text.insert('1.0', task.description)
        
        # Priority with XP styling
        ttk.Label(main_frame, text="Priority:", style='XP.TLabel').grid(row=2, column=0, sticky='w', pady=2)
        self.priority_var = tk.StringVar(value=task.priority if task else "Medium")
        priority_combo = ttk.Combobox(main_frame, textvariable=self.priority_var,
                                     values=["Low", "Medium", "High"], state="readonly",
                                     style='XP.TCombobox', font=('MS Sans Serif', 8))
        priority_combo.grid(row=2, column=1, pady=2, sticky='ew')
        
        # Due date with XP styling
        ttk.Label(main_frame, text="Due Date (YYYY-MM-DD HH:MM):", style='XP.TLabel').grid(row=3, column=0, sticky='w', pady=2)
        self.due_date_var = tk.StringVar(value=task.due_date if task and task.due_date else "")
        due_date_entry = tk.Entry(main_frame, textvariable=self.due_date_var, width=35,
                                 font=('MS Sans Serif', 8), bg=self.xp_colors['white'])
        due_date_entry.grid(row=3, column=1, pady=2, sticky='ew')
        
        # Buttons with XP styling
        button_frame = ttk.Frame(main_frame, style='XP.TFrame')
        button_frame.grid(row=4, column=0, columnspan=2, pady=20)
        
        save_btn = tk.Button(button_frame, text="Save", command=self.save_task,
                            font=('MS Sans Serif', 8), bg=self.xp_colors['button'],
                            relief='raised', borderwidth=2, padx=20)
        save_btn.pack(side='left', padx=5)
        
        cancel_btn = tk.Button(button_frame, text="Cancel", command=self.cancel,
                              font=('MS Sans Serif', 8), bg=self.xp_colors['button'],
                              relief='raised', borderwidth=2, padx=20)
        cancel_btn.pack(side='left', padx=5)
        
        # Configure grid weights
        main_frame.columnconfigure(1, weight=1)
    
    def save_task(self):
        """Save the task data."""
        title = self.title_var.get().strip()
        if not title:
            messagebox.showerror("Error", "Task title is required!")
            return
        
        description = self.description_text.get('1.0', tk.END).strip()
        priority = self.priority_var.get()
        due_date = self.due_date_var.get().strip()
        
        # Validate due date format
        if due_date:
            try:
                datetime.strptime(due_date, "%Y-%m-%d %H:%M")
            except ValueError:
                messagebox.showerror("Error", "Invalid date format! Use YYYY-MM-DD HH:MM")
                return
        
        self.result = {
            'title': title,
            'description': description,
            'priority': priority,
            'due_date': due_date if due_date else None
        }
        
        self.dialog.destroy()
    
    def cancel(self):
        """Cancel the dialog."""
        self.dialog.destroy()


def main():
    """Main function to run the application."""
    root = tk.Tk()
    app = TodoApp(root)
    
    # Handle window closing
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    # Start the GUI event loop
    root.mainloop()


if __name__ == "__main__":
    main()